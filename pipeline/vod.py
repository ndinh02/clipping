#!/usr/bin/env python3
"""VOD catch-up: find the best moments of a finished stream from its chat, download ONLY those minutes,
score them (chat + audio) and render the winners with render_seam.py, exactly like live.py.

  .venv/bin/python pipeline/vod.py https://www.twitch.tv/videos/123456789 [--top 8] [--min-score 35]
  .venv/bin/python pipeline/vod.py https://www.youtube.com/watch?v=XXXX --streamer IShowSpeed
  options: --from 3600 --to 14400 (only part of the VOD, seconds) | --no-render (just cut + score)

Twitch VOD chat needs tools/twitchdl/TwitchDownloaderCLI (Twitch blocks anonymous GQL for VOD chat).
YouTube uses yt-dlp's live_chat replay. Section download idea from Clippy/clipfarm.
"""
import argparse, bisect, glob, json, os, re, signal, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from chat import SpikeDetector, YT_COLORS  # noqa: E402
from facecam import find_cam  # noqa: E402
import facecam  # noqa: E402
from score import chat_points, moment_score, MIN_SCORE  # noqa: E402
from yt_chat_analyze import load as load_yt_chat  # noqa: E402

PY = os.path.join(ROOT, ".venv", "bin", "python")
TDL = os.path.join(ROOT, "tools", "twitchdl", "TwitchDownloaderCLI")
import clipcfg  # noqa: E402
from fsutil import rmrf  # noqa: E402
_cap = clipcfg.get("capture")
PRE, POST = float(_cap.get("pre", 70)), float(_cap.get("post", 125))  # same anchor window as live.py (20 Nov audit)


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


class OfflineChat:
    """Same interface as chat.Chat, but over a finished chat log (times = seconds into the VOD)."""

    def __init__(self, msgs):
        self.msgs = sorted(msgs)  # (t, text, user, color)
        self.ts = [m[0] for m in self.msgs]
        self.started = 0.0

    def window_full(self, a, b):
        return self.msgs[bisect.bisect_left(self.ts, a): bisect.bisect_left(self.ts, b)]

    def window(self, a, b):
        return [m[1] for m in self.window_full(a, b)]


def twitch_chat(vid, work):
    path = os.path.join(work, "chat.json")
    if not os.path.exists(path):
        if not os.path.exists(TDL):
            sys.exit(f"TwitchDownloaderCLI missing at {TDL} (see WORKFLOW.md → VOD catch-up)")
        log("downloading Twitch chat…")
        subprocess.run([TDL, "chatdownload", "--id", vid, "-o", path, "--collision", "Overwrite"],
                       check=True, stdout=subprocess.DEVNULL)
    d = json.load(open(path, encoding="utf-8"))
    msgs = [(c["content_offset_seconds"], (c.get("message") or {}).get("body", ""),
             (c.get("commenter") or {}).get("display_name", "?"), (c.get("message") or {}).get("user_color") or "")
            for c in d.get("comments", [])]
    streamer = ((d.get("streamer") or {}).get("name") or "").lower()
    return msgs, streamer


COOKIES = os.path.join(ROOT, ".secrets", "youtube_cookies.txt")  # 24 Nov: YouTube bot wall on VODs; owner-exported


YT_BROWSER = os.environ.get("CLIP_YT_BROWSER", "chrome")  # 24 Nov (owner): read Chrome's live YouTube login at
# download time. An exported file goes stale within hours (YouTube rotates the cookies) and reusing a stale copy can
# sign Chrome out. CLIP_YT_BROWSER="" turns it off.


def yt_auth_options(url):
    """Cookie sources to try for YouTube, freshest first: Chrome's live session, then the exported file. Twitch: none."""
    if not re.search(r"youtube\.com|youtu\.be", url):
        return [[]]
    opts = [["--cookies-from-browser", YT_BROWSER]] if YT_BROWSER else []
    if os.path.exists(COOKIES):
        opts.append(["--cookies", COOKIES])
    return opts or [[]]


# ffmpeg (yt-dlp's section downloader) waits forever on a stalled HLS read: 18 downloads hung for up to 7 days
# (28 Dec). Give up after 60 s without data, which also covers a caller that was restarted and left them behind.
STALL_ARGS = ["--downloader-args", "ffmpeg_i:-rw_timeout 60000000"]


def _run_tree(cmd, timeout=None):
    """subprocess.run that, on timeout or interrupt, also kills the children (yt-dlp's ffmpeg)."""
    with subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                          start_new_session=True) as p:
        try:
            out, err = p.communicate(timeout=timeout)
        except BaseException:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            raise
    return subprocess.CompletedProcess(cmd, p.returncode, out, err)


def yt_dlp(args, url, timeout=None):
    """Run yt-dlp, trying each cookie source until one works. Returns the last CompletedProcess."""
    r = None
    for auth in yt_auth_options(url):
        try:
            r = _run_tree(["yt-dlp", "--no-warnings", "--js-runtimes", "node", *auth, *args, url], timeout)
        except subprocess.TimeoutExpired:
            log(f"yt-dlp ({' '.join(auth[:2]) or 'no cookies'}): timed out")
            continue
        if r.returncode == 0:
            return r
        err = (r.stderr.strip().splitlines() or ["?"])[-1]
        log(f"yt-dlp ({' '.join(auth[:2]) or 'no cookies'}): {err[:200]}")
    return r


def youtube_chat(url, work):
    base = os.path.join(work, "chat")
    path = base + ".live_chat.json"
    if not os.path.exists(path):
        log("downloading YouTube chat replay…")
        r = yt_dlp(["-q", "--skip-download", "--write-subs", "--sub-langs", "live_chat", "-o", base], url)
        if not r or r.returncode or not os.path.exists(path):
            raise SystemExit("chat replay download failed (see yt-dlp lines above)")
    msgs = [(m["t"], m["text"], m["user"], YT_COLORS[sum(map(ord, m["user"])) % len(YT_COLORS)])
            for m in load_yt_chat(path)]
    return msgs


def detect(chat, t_from, t_to):
    det = SpikeDetector(chat, cooldown=75, warmup=60)
    end = min(t_to, chat.ts[-1]) if chat.ts else 0
    evs, t = [], max(t_from, 200)  # detector needs ~3 min of history for its baseline
    while t <= end:
        ev = det.check(now=t)
        if ev:
            ev["chat_pts"] = chat_points(ev["ratio"], ev["msgs"], ev["react"])
            evs.append(ev)
        t += 1
    return evs


REACT = re.compile(r"face_with_tears|rolling_on_the_floor|skull|loudly_crying|😂|🤣|💀|😭|\blmf?ao+\b|\blo+l+\b|"
                   r"\bha(ha)+|\bno{3,}\b|\bwtf\b|\bomg\b|\bbro{2,}\b|\?{2,}|\bwh?a+t+\b", re.I)


def detect_react(msgs, t_from, t_to, bin_s=10, gap=600, pattern=None, min_msgs=20):
    """HUGE CHATS (24 Nov, IShowSpeed: 17 msg/s all stream, the rate never rises more than 1.8x, so rate spikes find
    nothing). What moves is the SHARE of laugh/shock messages (nooo, LMAO, 😂, ???): 3.7 % baseline -> 18-27 % on
    the moments. Peaks of that share over a 5-min trailing baseline, one per `gap` seconds, as detector-style events.
    pattern / min_msgs (27 Nov, gameplay lane): any other message class (stuck/bug, 'literally me'...) and a lower
    per-bin floor for smaller chats."""
    rx_ = pattern or REACT
    import statistics
    tot, rx = {}, {}
    for t, text, *_ in msgs:
        if t_from <= t <= t_to:
            i = int(t // bin_s)
            tot[i] = tot.get(i, 0) + 1
            if rx_.search(text):
                rx[i] = rx.get(i, 0) + 1
    if not tot:
        return []
    n = max(tot) + 1
    frac = [rx.get(i, 0) / max(1, tot.get(i, 0)) for i in range(n)]
    cand = []
    for i in range(30, n - 1):
        base = statistics.median(frac[i - 30:i]) or 0.01
        f = (frac[i] + frac[i + 1]) / 2
        if tot.get(i, 0) >= min_msgs:
            cand.append((f - base, f, base, i))
    cand.sort(reverse=True)
    evs = []
    for d, f, base, i in cand:
        if all(abs(i * bin_s - e["t"]) > gap for e in evs):
            m_ = tot.get(i, 0) + tot.get(i + 1, 0)
            evs.append({"t": float((i + 2) * bin_s), "z": round(d / max(base, 0.01), 1), "ratio": round(f / base, 1),
                        "msgs": m_, "react": round(f * m_), "type": "game"})
    for e in evs:
        e["chat_pts"] = chat_points(e["ratio"], e["msgs"], e["react"])
    return evs


SEARCH_LOOKUPS = 6   # mission-card lookups per VOD run (each reads up to 25 min of 360p VOD once, then it is cached)


def search_boost(url, t, category, short_by):
    """27 Nov (Studio): our top Short got 98% of its views from people searching the mission name. A moment that
    just missed --min-score gets config search_boost points when the mission card says it is inside a mission
    people search for (Breakfast Run +15, ...). Only looked up when the boost could lift it over the line.
    -> (points, mission name) or (0, '')."""
    try:
        import searchname, missionwatch
        hit = missionwatch.vod_lookup(url, t, category)
        pts = searchname.boost(hit.get("term"), category) if hit else 0
        return (pts, hit["term"]) if pts >= short_by else (0, "")
    except Exception as e:
        log(f"search boost lookup failed ({str(e)[:100]})")
        return 0, ""


def egg_boost(ev, category, short_by):
    """30 Nov: a moment that just missed --min-score whose viewer-clip titles (passed by the lane: clip_title /
    titles / clip_titles) name a searched Easter egg / side quest / cameo gets its config search_boost (UFO Easter
    Egg +10, Bigfoot via 'skunk ape' +8, ...). No lookup cost. Selection only: the title still needs on-screen / scan
    grounding (searchname.find). -> (points, name) or (0, '')."""
    try:
        import searchname
        rules = searchname.egg_rules(category)
        titles = [ev.get("clip_title") or ""] + list(ev.get("titles") or []) + list(ev.get("clip_titles") or [])
        pts, name = max((searchname.text_boost(t, rules=rules) for t in titles if t), default=(0, ""))
        return (pts, name) if pts >= short_by else (0, "")
    except Exception as e:
        log(f"easter egg boost failed ({str(e)[:100]})")
        return 0, ""


def media_duration(path):
    """Seconds of a media file, or 0.0 when ffprobe can't tell (missing, broken, 'N/A')."""
    for entry in ("format=duration", "stream=duration"):
        try:
            out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", entry, "-of", "csv=p=0", path],
                                 capture_output=True, text=True, timeout=60).stdout
        except (subprocess.TimeoutExpired, OSError):
            continue
        for tok in out.replace(",", "\n").split():
            try:
                d = float(tok)
            except ValueError:
                continue
            if d > 0:
                return d
    return 0.0


def download_section(url, t0, t1, out):
    # 1 Dec: an ohnepixel section download hung for hours (48-byte .part, no timeout) and an earlier try left a file
    # ffprobe reads as duration 'N/A', which crashed facecam. Cap the wait and only hand back a playable file.
    yt_dlp(["-q", "-f", "bv*[height<=1080]+ba/b[height<=1080]/b", "--merge-output-format", "mp4",
            "--download-sections", f"*{t0:.0f}-{t1:.0f}", *STALL_ARGS, "-o", out, "--force-overwrites"], url,
           timeout=max(600, int(4 * (t1 - t0))))
    if not os.path.exists(out):
        return None
    if media_duration(out) < 5:
        log(f"download {os.path.basename(out)}: no playable video (duration unreadable), dropped")
        try:
            os.remove(out)
        except OSError:
            pass
        return None
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--streamer", default="")
    ap.add_argument("--top", type=int, default=8, help="max clips to render")
    ap.add_argument("--min-score", type=int, default=MIN_SCORE)
    ap.add_argument("--from", dest="t_from", type=float, default=0)
    ap.add_argument("--to", dest="t_to", type=float, default=float("inf"))
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--category", default="", help="game/category for the titler (default: the focus game if the VOD "
                    "title matches it, see topic.py)")
    ap.add_argument("--signal", choices=["auto", "rate", "react"], default="auto",
                    help="chat signal: rate spikes, or the laugh/shock share (auto: react when chat > 8 msg/s)")
    ap.add_argument("--ad", action="store_true", help="paid campaign source (e.g. Rivet): label clips #ad #Werbung")
    ap.add_argument("--out", default=os.path.join(ROOT, "output", "vod"))
    ap.add_argument("--events", default="", help="JSON list of moments picked by a lane (t, type, z, ratio, msgs, "
                    "react, chat_pts, + any extra keys like bucket): skips chat detection, tried in the given order")
    ap.add_argument("--format", default="", help="render_seam.py format preset for every clip (feed_short, easter_egg, "
                    "jank, search_mission); empty = render_seam auto-routes per clip")
    ap.add_argument("--fresh", action="store_true", help="--top counts only clips made in this run, not earlier "
                    "'ok' entries in tried.json (Produce: the owner picked this moment, so a VOD's old clip must not use up the slot)")
    ap.add_argument("--suffix", default="", help="appended to clip file names, e.g. _v2 for a re-render (review keys "
                                                 "verdicts by path, so a re-render needs a new name)")
    a = ap.parse_args()

    m = re.search(r"twitch\.tv/videos/(\d+)", a.url)
    vid = m.group(1) if m else re.sub(r"\W", "", a.url.split("v=")[-1].split("/")[-1])[:20]
    work = os.path.join(a.out, vid)
    os.makedirs(work, exist_ok=True)
    if m and a.events and not os.path.exists(TDL):   # lane-picked moments need no chat (Twitch VOD chat needs TDL)
        msgs, streamer = [], ""
    elif m:
        msgs, streamer = twitch_chat(vid, work)
    else:
        msgs, streamer = youtube_chat(a.url, work), ""
    streamer = a.streamer or streamer or "streamer"
    if not a.category:  # 24 Nov: without it the titler guessed the game (Speed's GTA 6 finale tagged #gta4)
        try:
            import topic
            r = yt_dlp(["--skip-download", "--print", "title"], a.url, timeout=90)
            title = r.stdout.strip() if r and not r.returncode else ""
            ym = re.search(r"(?:v=|youtu\.be/|/live/|/shorts/)([\w-]{11})", a.url)
            if not title and ym:  # cookies rotate within hours; the Data API needs none (1 quota unit)
                import publish
                it = publish.service().videos().list(part="snippet", id=ym.group(1)).execute().get("items") or []
                title = it[0]["snippet"]["title"] if it else ""
            if topic.FOCUS and topic.is_focus(title):
                a.category = topic.FOCUS
            elif re.search(r"\bgta ?(6|vi)\b|grand theft auto vi\b", title, re.I):
                a.category = "Grand Theft Auto VI"
            log(f"category: {a.category or '(unknown)'}  ({title[:60]})")
        except Exception as e:
            log(f"category lookup failed: {e}")
    link = f"twitch.tv/{streamer}" if m else f"youtube.com/@{streamer}"
    log(f"{len(msgs)} chat messages; scanning for spikes…")

    if a.events:   # a lane already picked the moments (gameplay lane: bucketed chat signals)
        evs = json.load(open(a.events))
        log(f"{len(evs)} moments from {os.path.basename(a.events)}")
    rate = 0 if a.events else len([1 for mm in msgs if a.t_from <= mm[0] <= a.t_to]) / max(1.0, min(a.t_to, msgs[-1][0] if msgs else 1) - a.t_from)
    if a.events:
        pass
    elif a.signal == "react" or (a.signal == "auto" and rate > 8):
        log(f"huge chat ({rate:.0f} msg/s): picking moments by the laugh/shock share of chat")
        evs = detect_react(msgs, a.t_from, a.t_to)
    else:
        evs = detect(OfflineChat(msgs), a.t_from, a.t_to)
    if not a.events:
        evs.sort(key=lambda e: -e["chat_pts"])
    log(f"{len(evs)} spikes; checking the best {min(len(evs), a.top * 2)} with audio")

    done, cam = 0, None
    lookups_left = SEARCH_LOOKUPS
    try:
        import searchname
        boost_cap = searchname.max_boost(a.category) if a.category and searchname._section(a.category) else 0
    except Exception:
        boost_cap = 0
    logf = os.path.join(a.out, "clips.jsonl")
    tried_p = os.path.join(work, "tried.json")  # 24 Nov: moments already rendered or gate-skipped are not redone
    tried = json.load(open(tried_p)) if os.path.exists(tried_p) else {}
    # 4 Dec: Produce passes --fresh: earlier clips from this VOD made the loop break before the picked moment was tried
    done = 0 if a.fresh else sum(1 for v in tried.values() if v == "ok")
    for ev in evs[: a.top * 3]:
        if done >= a.top:
            break
        t0 = max(0.0, ev["t"] - PRE)
        tag = f"{int(ev['t'] // 3600):d}h{int(ev['t'] % 3600 // 60):02d}m{int(ev['t'] % 60):02d}s"
        if tag in tried:
            continue
        src = download_section(a.url, t0, ev["t"] + POST, os.path.join(work, f"{tag}_src.mp4"))
        if not src:
            log(f"[{tag}] download failed, skipped")
            continue
        sc = moment_score(ev, src, 0, None, spike=ev["t"] - t0)
        rec = {"vod": a.url, "channel": streamer if m else f"yt:{streamer}", "at": tag, **sc, "z": ev["z"], "ratio": ev["ratio"], "type": ev["type"],
               **{k: ev[k] for k in ("bucket", "lane", "topic_radar", "nostalgia", "search_target") if k in ev}}
        if 0 < a.min_score - sc["score"] <= boost_cap:
            pts, egg = egg_boost(ev, a.category, a.min_score - sc["score"])
            if pts:
                sc["score"] += pts
                rec.update(score=sc["score"], search_boost=pts, sidequest=egg)
                log(f"[{tag}] 🔎 viewer clips name '{egg}' (people search it): +{pts} → {sc['score']}")
        if 0 < a.min_score - sc["score"] <= boost_cap and lookups_left > 0:
            lookups_left -= 1
            pts, mission = search_boost(a.url, ev["t"], a.category, a.min_score - sc["score"])
            if pts:
                sc["score"] += pts
                rec.update(score=sc["score"], search_boost=pts, mission=mission)
                log(f"[{tag}] 🔎 inside the '{mission}' mission (people search it): +{pts} → {sc['score']}")
        if sc["score"] < a.min_score:
            os.makedirs(os.path.join(work, "low"), exist_ok=True)
            os.replace(src, os.path.join(work, "low", f"{tag}_s{sc['score']:02d}{a.suffix}.mp4"))
            tried[tag] = "low"
            json.dump(tried, open(tried_p, "w"))
            log(f"[{tag}] ⏭  score {sc['score']} (chat {sc['chat']} + audio {sc['audio']}) → low/")
            continue
        if a.no_render:
            done += 1
            keep = os.path.join(work, f"{tag}_s{sc['score']:02d}{a.suffix}.mp4")
            os.replace(src, keep)
            log(f"[{tag}] ✂️  score {sc['score']} → {keep}")
            rec["file"] = keep
        else:
            cam = cam or find_cam(src, near=facecam.home(streamer))  # 24 Nov: owner cam over a co-streamer PIP
            # no facecam found: render gameplay-only (--cam none), never a centre gameplay crop posing as the face.
            # cam stays None so the next event tries find_cam again.
            cam_arg = ",".join(map(str, cam)) if cam else "none"
            cj = os.path.join(work, f"{tag}_chat.json")
            json.dump([[mm[0] - t0, mm[2], mm[3], mm[1]] for mm in OfflineChat(msgs).window_full(t0 - 30, ev["t"] + POST)],
                      open(cj, "w"))
            out = os.path.join(work, f"{tag}_s{sc['score']:02d}{a.suffix}.mp4")
            log(f"[{tag}] score {sc['score']} (chat {sc['chat']} + audio {sc['audio']}) → rendering")
            r = subprocess.run([PY, os.path.join(HERE, "render_seam.py"), src, "--cam", cam_arg,
                                "--start", "0", "--len", f"{ev['t'] + POST - t0:.1f}", "--type", "auto", "--hint", ev["type"],
                                "--trigger", json.dumps({"t_vod": ev["t"], "vod": a.url, "source": "vod", "type": ev.get("type"),
                                                         "score": sc.get("score"), "z": ev.get("z"),
                                                         "ratio": ev.get("ratio"), "jump_db": sc.get("jump_db"),
                                                         **{k: ev[k] for k in ("bucket", "lane", "topic_radar", "nostalgia", "search_target") if k in ev}}),
                                "--chat", cj, "--spike", f"{ev['t'] - t0:.1f}", "--streamer", streamer,
                                "--link", link, "--category", a.category, "--out", out, "--kit", os.path.splitext(out)[0] + ".kit"] + (["--ad"] if a.ad else [])
                               + (["--format", a.format] if a.format else [])
                               + (["--ending"] if ev.get("ending") or clipcfg.is_ending(ev.get("clip_title", "")) else []),  # 23 Dec: not the desk term
                               capture_output=True, text=True)
            os.remove(cj)
            for d in glob.glob(os.path.join(work, "seam_*")):
                rmrf(d)
            if r.returncode:
                why = (r.stderr.strip().splitlines() or ['?'])[-1]
                log(f"[{tag}] {'⏭ context gate skipped it' if r.returncode == 3 else 'render failed'}: {why}")
                tried[tag] = "gate" if r.returncode == 3 else "failed"
                json.dump(tried, open(tried_p, "w"))
                # 30 Nov: tried.json means this moment is never redone, so drop the ~180 MB source and the
                # title/caption sidecars + .kit the renderer wrote before it stopped (they used to pile up)
                if os.path.exists(src):
                    os.remove(src)
                for f in glob.glob(glob.escape(os.path.splitext(out)[0]) + ".*"):
                    rmrf(f) if os.path.isdir(f) else os.remove(f)
                continue
            done += 1  # only finished clips count toward --top (a gate skip used to use up a slot)
            tried[tag] = "ok"
            json.dump(tried, open(tried_p, "w"))
            if os.path.exists(src):
                os.remove(src)
            rec["file"] = out
            rec["hook"] = next((ln[8:] for ln in r.stdout.splitlines() if ln.startswith("banner: ")), "")
            log(f"[{tag}] ✅ {out}  hook: {rec['hook']}")
        with open(logf, "a") as f:
            f.write(json.dumps(rec) + "\n")
    log(f"done: {done} clips in {work}")


if __name__ == "__main__":
    main()
