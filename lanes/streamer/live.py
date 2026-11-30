#!/usr/bin/env python3
"""Live clipper: record up to --max streams from a watchlist into a rolling buffer, watch their chat,
and render a Seam-style clip whenever chat explodes.

  .venv/bin/python pipeline/live.py ludwig kaicenat xqc yt:IShowSpeed caseoh_ [--max 4] [--minutes 0]
  (plain name = Twitch login, yt:HANDLE = YouTube channel @HANDLE; order = priority)
  Every 2 min the slot picker records the top --max live channels (any game or category; an optional focus from
  config/topic.json goes first, see topic.py).
  On a spike the clip is cut at once (before the 4-min buffer rotates), scored, and renders best-first.

Per channel: streamlink -> ffmpeg 6 s segments (last 4 min kept on disk, rest auto-deleted)
             anonymous chat -> spike detector (talk vs game) -> render queue (one render at a time).
"""
import argparse, glob, json, os, queue, re, shutil, signal, subprocess, sys, threading, time
from datetime import datetime, timezone

LANE_DIR = os.path.dirname(os.path.abspath(__file__))
HERE = os.path.join(os.path.dirname(os.path.dirname(LANE_DIR)), "pipeline")   # shared engine: render_seam.py, fonts, models
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from chat import Chat, YTChat, SpikeDetector  # noqa: E402
from facecam import find_cam  # noqa: E402
import facecam  # noqa: E402
import topic  # noqa: E402
from score import moment_score, audio_points, MIN_SCORE  # noqa: E402
from audiospike import AudioSpike  # noqa: E402  (2nd trigger: the streamer's own big reactions)

PY = os.path.join(ROOT, ".venv", "bin", "python")
STREAMLINK = os.path.join(ROOT, ".venv", "bin", "streamlink")
SEG = 6          # seconds per buffer segment
KEEP = 240       # seconds of buffer kept per channel
PRE = 42   # seconds before the chat spike (renderer trims to the story)
POST = 9   # seconds after: the reaction + chat flood
POST_TALK = 24  # talk/story moments: chat spikes mid-story, the explanation + payoff come later (18 Nov: Kai/Lucia cut off)


POST_FILE = os.path.join(ROOT, "output", "live", "post.json")


def _capture():
    import clipcfg
    return clipcfg.get("capture")


def _skip_audio():
    """29 Nov (PERFORMANCE.md: trigger=audio 0% hit): config formats.skip_audio_only_triggers."""
    try:
        import clipcfg
        return bool(clipcfg.get("formats").get("skip_audio_only_triggers", True))
    except Exception:
        return True


def post_for(ev):
    """Seconds recorded after the spike (the ANCHOR). config/clipping.json capture.post / post_talk (20 Nov audit:
    candidates reach up to +120 s; boundary.py picks the real end). output/live/post.json (post-mortem) can only
    LENGTHEN it, never shorten it below the config. Capped so pre + post fit the ring buffer."""
    try:
        cfg = json.load(open(POST_FILE))
    except Exception:
        cfg = {}
    k = "talk" if ev.get("type") == "talk" else "game"
    cap = _capture()
    base = float(cap.get("post_talk" if k == "talk" else "post", 125))
    return min(max(base, float(cfg.get(k, 0) or 0)), KEEP - SEG * 2 - pre_for())


def pre_for():
    """Seconds recorded BEFORE the spike (context): config capture.pre, post.json "pre" may only raise it."""
    try:
        pm = float(json.load(open(POST_FILE)).get("pre", 0) or 0)
    except Exception:
        pm = 0.0
    return min(max(float(_capture().get("pre", PRE)), pm), 100.0)

QUALITY = os.environ.get("QUALITY", "1080p60,1080p,best")  # slow Wi-Fi: QUALITY=720p60,720p,best (~half the bandwidth)
AUDIO_MIN_CHAT = 5  # chat points (of 60) an audio moment needs: chat reacted in the 15 s after it
MAX_LAG = float(os.environ.get("MAX_LAG_MIN", 40)) * 60  # drop moments still unrendered after this

# ── Late-stream mode (19 Nov, ~10-12 h into launch day) ─────────────────────────────────────────────────────
# Chat is tired (viewers asleep or at work), so the prime-time spike bars almost never trip. Per channel, once it
# has been live LATE_H hours or its chat rate fell under LATE_RATE of its own peak: smaller chat jumps count, the
# render score bar drops by LATE_DROP, audio moments need almost no chat echo, and the context gate's frames
# (moment.py: is there a visible setup + beat on screen?) become the real judge.
# A streamer who is ASLEEP / AFK on stream (Kai keeps the stream running while he sleeps) loses the recording slot
# to an awake streamer; chat keeps being read, so the slot comes back when he wakes up.
LATE_H = float(os.environ.get("LATE_H", 10))
LATE_RATE = float(os.environ.get("LATE_RATE", 0.4))
LATE_DROP = int(os.environ.get("LATE_DROP", 12))     # score bar 50 -> 38, audio 40 -> 28
LATE_AUDIO_CHAT = 2                                    # chat points an audio moment needs in late mode (prime: 5)
# sleep OR away-from-keyboard talk (19 Nov 10:50 Kai chat: "he just stopped playing", "come back", "get up")
SLEEP_CHAT = re.compile(r"\b(sleep\w*|asleep|zzz+|nap(ping)?|wake (him |her )?up|he'?s out cold|knocked out|passed out|"
                        r"snor\w+|resident ?sleeper|afk|brb|come back+|get up|where(?:'?s| is| did) (?:he|she|kai|case|bro)|"
                        r"(?:he|she|bro) (?:left|gone|dipped|stopped playing)|stopped playing|empty (?:chair|room)|"
                        r"is (?:he|she) (?:back|there|ok))\b|😴|💤|🛌", re.I)
SLEEP_TITLE = re.compile(r"sleep|zzz|😴|💤|\bafk\b|\bbrb\b|be right back", re.I)
STATE = {}  # ch -> {"peak": viewers, "rate_peak": chat msgs/min, "since": first live, "late", "asleep", "votes", "why"}
PEAKS = os.path.join(ROOT, "output", "live", "peaks.json")  # survives live.py restarts (same stream = same start)


def _peaks():
    try:
        return json.load(open(PEAKS))
    except Exception:
        return {}


def chan_state(ch):
    return STATE.setdefault(ch, {"peak": 0, "rate_peak": 0.0, "since": None, "late": False, "asleep": False,
                                 "votes": 0, "why": ""})


def save_peaks():
    try:
        json.dump({c: {"peak": s["peak"], "rate_peak": round(s["rate_peak"], 1), "since": s["since"],
                       "asleep": s["asleep"], "votes": s["votes"]}
                   for c, s in STATE.items() if s["since"]}, open(PEAKS, "w"))
    except Exception:
        pass


def judge_fatigue(ch, chat, viewers=None, started=None, title=""):
    """Update STATE[ch] from the last 5 min of chat (+ Helix viewers/uptime when known). Returns the state.
    Asleep needs 2 checks in a row (4 min) to free a slot, and 2 awake checks to win it back, so it can't flap."""
    s, now = chan_state(ch), time.time()
    if s["since"] is None:  # first look since a restart: pick up this stream's peaks if it's the same stream
        old = _peaks().get(ch) or {}
        if old.get("since") and (not started or abs(old["since"] - started) < 120):
            s.update(peak=old.get("peak", 0), rate_peak=old.get("rate_peak", 0.0),
                     asleep=bool(old.get("asleep")), votes=old.get("votes", 0))
            started = started or old["since"]
    s["since"] = started or s["since"] or now
    msgs = chat.window(now - 300, now) if chat else []
    if chat and now - chat.started < 300:  # chat just (re)connected: the 5-min window is still filling up,
        s["why"] = "chat warming up"       # so a "thin chat" would be fake (11:04 restart flagged everyone late)
        return s
    rate = len(msgs) / 5
    # rate peak = best 10-min average seen, decays 2 %/check so one raid hours ago doesn't pin it
    s["rate_peak"] = max(rate, s["rate_peak"] * 0.98)
    if viewers:
        s["peak"] = max(s["peak"], viewers)
    hours = (now - s["since"]) / 3600
    sleepy = sum(1 for m in msgs if SLEEP_CHAT.search(m))
    dropped = bool(viewers and s["peak"] and viewers < 0.35 * s["peak"])
    thin = s["rate_peak"] >= 20 and rate < LATE_RATE * s["rate_peak"]
    # a busy chat telling him "go to sleep" (CaseOh 10:50: 17 of 471) is an AWAKE streamer: the share bar stays at
    # 10 %, and a viewer drop only counts together with a thin chat
    asleep_now = bool(SLEEP_TITLE.search(title or "")) or (len(msgs) >= 10 and sleepy >= max(4, 0.08 * len(msgs))) \
        or (dropped and thin and sleepy >= 3)
    # a vote flips straight past zero, so 2 checks in a row really are enough either way (was up to 4 = 8 min)
    s["votes"] = min(2, max(0, s["votes"]) + 1) if asleep_now else max(-2, min(0, s["votes"]) - 1)
    if s["votes"] >= 2:
        s["asleep"] = True
    elif s["votes"] <= -2:
        s["asleep"] = False
    s["late"] = hours >= LATE_H or thin or dropped
    s["why"] = (f"{hours:.1f}h live, chat {rate:.0f}/min (peak {s['rate_peak']:.0f})"
                + (f", {viewers:,} viewers (peak {s['peak']:,})" if viewers else "") + (f", {sleepy} sleep msgs" if sleepy else ""))
    return s


def _iou(a, b):
    ax, ay, aw, ah = a; bx, by, bw, bh = b
    ix = max(0, min(ax + aw, bx + bw) - max(ax, bx)); iy = max(0, min(ay + ah, by + bh) - max(ay, by))
    u = aw * ah + bw * bh - ix * iy
    return ix * iy / u if u else 0.0


def _cam_ok(c):
    return bool(c) and c[2] >= 160 and c[3] >= 140 and 0.9 <= c[2] / c[3] <= 2.2


def stable_cam(src, prev=None, ch=""):
    """Facecam only if two halves of the clip agree on it (18 Nov: single detections sometimes landed on a tree or a
    HUD sliver and got cached for 10 min, which showed up as random zooms). Disagreement keeps the last good box.
    24 Nov: the face nearest the channel's usual cam spot (facecam.home) wins while it is on screen, so a
    co-streamer's picture-in-picture (KAI VS SPEED) can't replace the owner's cam."""
    near = facecam.home(ch) if ch else None
    try:
        d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src],
                                 capture_output=True, text=True).stdout.strip())
    except ValueError:
        d = 0.0
    a, b = (find_cam(src, 0.0, d / 2, near), find_cam(src, d / 2, d, near)) if d > 8 else (find_cam(src, near=near), None)
    if near:  # the owner's cam is still on screen at its usual spot: keep it, whatever else has a face
        imgs = list(facecam.frames(src, n=8))
        if imgs:
            H, W = imgs[0].shape[:2]
            agreed = _cam_ok(a) and _cam_ok(b) and _iou(a, b) >= 0.3
            if not (agreed and facecam.at_home(a, ch, W, H)):
                hb, hh = facecam.home_cam(imgs, ch)
                if hb and hh >= 4 and _cam_ok(hb):
                    return hb, f"home spot, face in {hh}/8 ({a} vs {b})"
    if _cam_ok(a) and _cam_ok(b) and _iou(a, b) >= 0.3:
        return tuple(int(round((x + y) / 2)) & ~1 for x, y in zip(a, b)), "confirmed"
    if prev and _cam_ok(prev):
        return prev, f"unsure ({a} vs {b}), keeping last good"
    if d <= 8 and _cam_ok(a):
        return a, "short clip, single check"
    return None, f"unsure ({a} vs {b})"


CAMS_FILE = os.path.join(ROOT, "output", "live", "cams.json")


def load_cams(max_age=6 * 3600):
    """Last good facecam per channel, kept across restarts (18 Nov 23:40: a restart wiped CaseOh's box, his next
    detection was 'unsure' with no fallback, so his clips came out without his face)."""
    try:
        d = json.load(open(CAMS_FILE))
        return {c: tuple(v["rect"]) for c, v in d.items() if time.time() - v.get("ts", 0) < max_age and v.get("rect")}
    except Exception:
        return {}


def save_cam(ch, rect):
    try:
        d = json.load(open(CAMS_FILE)) if os.path.exists(CAMS_FILE) else {}
        d[ch] = {"rect": list(rect), "ts": time.time()}
        tmp = CAMS_FILE + ".tmp"
        json.dump(d, open(tmp, "w"))
        os.replace(tmp, CAMS_FILE)
    except Exception as e:
        log(f"[{ch}] could not save facecam: {e}")


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def is_yt(ch):
    return ch.startswith("yt:")


def name(ch):
    return ch[3:] if is_yt(ch) else ch


TWITCH_LOGIN = re.compile(r"[a-z0-9_]{1,25}")
YT_HANDLE = re.compile(r"[A-Za-z0-9._-]{3,30}")
QUALITY_RE = re.compile(r"[A-Za-z0-9_+-]+(,[A-Za-z0-9_+-]+)*")


def valid_channel(ch):
    return bool(YT_HANDLE.fullmatch(name(ch)) if is_yt(ch) else TWITCH_LOGIN.fullmatch(ch))


def stream_url(ch):
    return f"https://www.youtube.com/@{name(ch)}/live" if is_yt(ch) else f"twitch.tv/{ch}"


def choose(live, watch, slots, group=(), group_max=0):
    """Focus streams first (config/topic.json, if any), then watchlist order; at most `group_max` channels from `group` (e.g. the German
    streamers for the DE channel), so they get one slot without pushing the English streamers out.
    Asleep/AFK streamers are left out entirely (their stream is live, but nothing happens on it)."""
    live = {c: v for c, v in live.items() if not chan_state(c)["asleep"]}
    ranked = sorted(live, key=lambda c: (not live[c][0], watch.index(c)))
    chosen, used = [], 0
    for c in ranked:
        if len(chosen) >= slots:
            break
        if c in group:
            if used >= group_max:
                continue
            used += 1
        chosen.append(c)
    return set(chosen)


def slot_picker(watch, recs, slots, every=120, group=(), group_max=0, dets=None, auds=None):
    """Every 2 min: which watchlist channels are live, and in which category? Record the best `slots` of them:
    focus streams first (if a focus is set), then watchlist order. Each live channel's category goes to
    output/live/streams.json so every clip knows what it is about. Twitch via Helix (.env keys); YouTube via yt-dlp.
    Without working Helix keys every Twitch channel counts as live and the first `slots` are recorded."""
    try:
        from twitch_api import Helix
        helix = Helix()
    except Exception as e:
        helix = None
        log(f"slot picker: no Twitch API ({e}); recording the first {slots} channels in order")
    while True:
        live = {}  # ch -> (is_focus, what)
        cats = {}  # channel name -> {category, title}
        info = {}  # ch -> (viewers, started epoch, title) for the fatigue check
        tw = [c for c in watch if not is_yt(c)]
        if tw and not helix:
            try:  # retry the API every pass; one failed token must not freeze the slots for hours
                from twitch_api import Helix
                helix = Helix()
            except Exception:
                pass
        if helix and tw:
            try:
                for login, s in helix.live(tw).items():
                    # 25 Nov: category decides; the title only when there is no category (angryginge13 sat in
                    # Just Chatting with "GTA6 MARATHON" in the title and got a GTA-only slot)
                    foc = topic.is_focus(s.get("game_name") or s.get("title"))
                    live[login.lower()] = (foc, f"{s.get('game_name')} {s.get('viewer_count', 0):,}{' ★' + topic.FOCUS if foc else ''}")
                    cats[login.lower()] = {"category": s.get("game_name") or "", "title": s.get("title") or ""}
                    try:
                        st = datetime.strptime(s["started_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()
                    except Exception:
                        st = None
                    info[login.lower()] = (s.get("viewer_count"), st, s.get("title") or "")
            except Exception as e:
                log(f"slot picker: Helix failed ({e}), keeping current slots; new token next pass")
                helix = None
                time.sleep(every)
                continue
        elif tw:
            live.update({c: (False, "?") for c in tw})
        for c in watch:
            if is_yt(c):
                try:
                    r = subprocess.run(["yt-dlp", "--no-warnings", "--js-runtimes", "node", "--print",
                                        "%(live_status)s|%(concurrent_view_count)s|%(release_timestamp)s|%(title)s",
                                        "--playlist-items", "1", stream_url(c)], capture_output=True, text=True, timeout=60)
                    st, vc, rt, title = (r.stdout.strip().split("|", 3) + ["", "", ""])[:4]
                except subprocess.TimeoutExpired:
                    st, vc, rt, title = ("is_live", "", "", "?") if recs[c].on else ("", "", "", "")  # keep a running slot on a slow check
                if st == "is_live":
                    live[c] = (topic.is_focus(title), title[:40])
                    cats[name(c).lower()] = {"category": "", "title": title}
                    info[c] = (int(vc) if vc.isdigit() else None, float(rt) if rt.replace(".", "").isdigit() else None, title)
        for c in live:  # who is asleep / deep into a long stream?
            v, st, title = info.get(c, (None, None, ""))
            v0 = chan_state(c)["votes"]
            s = judge_fatigue(c, dets[c].chat if dets else None, v, st, title)
            if s["votes"] > v0 and not s["asleep"]:
                log(f"[{c}] 💤? looks asleep/AFK ({s['votes']}/2 checks): {s['why']}")
            was = (dets[c].late, recs[c].on and s["asleep"]) if dets else (False, False)
            if dets and dets[c].late != s["late"]:
                dets[c].late = s["late"]
                log(f"[{c}] {'🌙 late-stream mode ON' if s['late'] else '☀️ late-stream mode off'}: {s['why']}")
            if auds:
                auds[c].per_hour = 6 if s["late"] else 4  # fewer chat echoes late: let a few more screams through
            if was[1]:
                log(f"[{c}] 💤 asleep/AFK → slot goes to an awake streamer: {s['why']}")
        save_peaks()
        try:
            topic.save_streams(cats)
        except OSError as e:
            log(f"slot picker: could not save stream categories ({e})")
        for c in watch:
            if c not in live:
                STATE.pop(c, None)  # offline: next stream starts fresh
                if dets:
                    dets[c].late = False
        # focus-only mode (config/topic.json "only"): streams outside the focus never get a slot
        chosen = choose({c: v for c, v in live.items() if v[0]} if topic.ONLY else live, watch, slots, group, group_max)
        for c in watch:
            recs[c].set(c in chosen, live.get(c, (False, ""))[1])
        time.sleep(every)


class Recorder:
    def __init__(self, ch, buf_root, on=True):
        self.ch, self.dir = ch, os.path.join(buf_root, ch.replace(":", "_"))
        os.makedirs(self.dir, exist_ok=True)
        self.procs = []  # [streamlink, ffmpeg], each in its own session
        self.on = on
        threading.Thread(target=self._run, daemon=True).start()
        threading.Thread(target=self._clean, daemon=True).start()

    def set(self, on, what=""):
        if on == self.on:
            return
        self.on = on
        log(f"[{self.ch}] {'▶ recording slot' if on else '■ slot freed'} {what}")
        if not on:
            self._kill()

    def _kill(self):
        for p in self.procs:
            if p.poll() is None:
                try:
                    os.killpg(p.pid, signal.SIGTERM)
                except ProcessLookupError:
                    pass

    def stop(self):
        """End this run's recorder pair (and only it): used at shutdown instead of a machine-wide pkill."""
        self.on = False
        self._kill()

    def _run(self):
        while True:
            if not self.on:
                time.sleep(2)
                continue
            # 25 Nov: two argv processes joined by a pipe instead of a shell string, so a channel name or QUALITY can
            # never be read as shell syntax. Each gets its own session (a process can't join a group in another
            # session), and set()/stop() end both.
            # 24 Nov: never inherit live.py's stdout/stderr. start-live.sh pipes live.py into tee; recorders run in
            # their own session and outlive a killed live.py, so an inherited pipe kept tee open and start-live.sh
            # hung instead of restarting live.py. ffmpeg errors go to recorder.log in the buffer dir instead.
            with open(os.path.join(self.dir, "recorder.log"), "ab") as errlog:
                sl = subprocess.Popen([STREAMLINK, "--twitch-disable-ads", "--stdout", stream_url(self.ch), QUALITY],
                                      start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                      stderr=subprocess.DEVNULL)
                ff = subprocess.Popen(["ffmpeg", "-v", "error", "-i", "-", "-c", "copy", "-map", "0:v:0", "-map", "0:a:0",
                                       "-f", "segment", "-segment_time", str(SEG), "-reset_timestamps", "1",
                                       "-strftime", "1", os.path.join(self.dir, "%s.ts")],
                                      start_new_session=True, stdin=sl.stdout, stdout=subprocess.DEVNULL, stderr=errlog)
                sl.stdout.close()  # ffmpeg owns the read end: streamlink gets SIGPIPE if ffmpeg dies, ffmpeg EOF if it dies
            self.procs = [sl, ff]
            if not self.on:  # slot freed while we were starting
                self._kill()
            ff.wait()
            sl.wait()
            if self.on:
                log(f"[{self.ch}] stream ended/offline, retrying in 60 s")
                for _ in range(30):
                    if not self.on:
                        break
                    time.sleep(2)

    @staticmethod
    def _mtime(f):
        """Segment mtime, or None if the cleaner (or a restart) deleted it between glob and stat."""
        try:
            return os.path.getmtime(f)
        except FileNotFoundError:
            return None

    def _clean(self):
        while True:
            for f in glob.glob(os.path.join(self.dir, "*.ts")):
                m = self._mtime(f)
                if m is not None and time.time() - m > KEEP:
                    try:
                        os.remove(f)
                    except FileNotFoundError:
                        pass
            time.sleep(10)

    def live(self):
        segs = glob.glob(os.path.join(self.dir, "*.ts"))
        times = [m for m in map(self._mtime, segs) if m is not None]
        return bool(times) and time.time() - max(times) < 20

    def cut(self, t0, t1, out):
        """Concat the finished segments that overlap [t0, t1] (wall clock) into one file."""
        segs = sorted((int(os.path.basename(f)[:-3]), f) for f in glob.glob(os.path.join(self.dir, "*.ts")))
        pick = [f for st, f in segs if st + SEG > t0 and st < t1
                and (m := self._mtime(f)) is not None and time.time() - m > 1]
        if len(pick) < 3:
            return None
        lst = out + ".txt"
        open(lst, "w").write("".join(f"file '{f}'\n" for f in pick))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out])
        os.remove(lst)
        start_wall = int(os.path.basename(pick[0])[:-3])
        return out, max(0.0, t0 - start_wall)


def chat_reaction(chat, t, after=15):
    """Chat numbers for an audio moment: messages in the 15 s after it vs the 3 min before (chat reacts late)."""
    try:
        recent = chat.window(t, t + after)
        base = [len(chat.window(x, x + after)) for x in range(int(t - 180), int(t - after), int(after))]
        mu = sum(base) / len(base) if base else 0
        react = sum(1 for m in recent if re.search(r"(?i)lmao|lol|😂|💀|😭|kek|omega|^w+$|no way|bro|holy|what|\?\?\?|!!!", m))
        return {"ratio": round(len(recent) / max(mu, 0.5), 1), "msgs": len(recent), "react": react}
    except Exception:
        return {}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("channels", nargs="+")
    ap.add_argument("--out", default=os.path.join(ROOT, "output", "live"))
    ap.add_argument("--buf", default=os.path.join(ROOT, ".buffer"))
    ap.add_argument("--minutes", type=float, default=0, help="stop after N minutes (0 = run forever)")
    ap.add_argument("--max", type=int, default=4, help="recording slots (MacBook Air: 4); the rest of the watchlist waits")
    ap.add_argument("--test-clip", type=float, default=0, help="force one clip on the first live channel after N s (pipeline test)")
    ap.add_argument("--min-score", type=int, default=MIN_SCORE,
                    help="moment score 0-100 (chat 60 + audio 40) needed to render; below -> raw clip in low/, no render, no Haiku")
    ap.add_argument("--langs", default="", help="also make translated versions for the DE channel, e.g. de "
                    "(CLIP.de.mp4 ...). Rendered by a second worker only while no English render is waiting")
    ap.add_argument("--lang-min-score", type=int, default=70, help="only translate clips with at least this score")
    ap.add_argument("--native", default="", help="comma list of non-English streamers (e.g. German ones for the DE "
                    "channel): at most --native-max of them record at once, and all their clips get translated versions")
    ap.add_argument("--native-max", type=int, default=1)
    ap.add_argument("--audio-min-score", type=int, default=40,
                    help="score needed for an AUDIO-triggered moment (streamer reaction, no chat spike); 0 = audio trigger off")
    a = ap.parse_args()
    langs = [l for l in a.langs.split(",") if l and l != "en"]
    chans = list(dict.fromkeys(c if is_yt(c) else c.lower() for c in a.channels))
    bad = [c for c in chans if not valid_channel(c)]
    if bad:
        ap.error(f"not a Twitch login or yt:handle: {', '.join(map(repr, bad))}")
    if not QUALITY_RE.fullmatch(QUALITY):
        ap.error(f"QUALITY must be a comma list like 1080p60,720p,best, got {QUALITY!r}")
    os.makedirs(a.out, exist_ok=True)

    watch = chans  # priority order = the order you type them
    recs = {c: Recorder(c, a.buf, on=False) for c in watch}
    dets = {c: SpikeDetector(YTChat(name(c)) if is_yt(c) else Chat(c)) for c in watch}  # chat is cheap: read all
    cams = {}  # channel -> (rect, found_at)
    last_good = load_cams()  # channel -> rect, survives restarts
    if last_good:
        log(f"facecams from before the restart: {', '.join(f'{c}={r}' for c, r in last_good.items())}")
    auds = {c: AudioSpike(recs[c].dir, per_hour=4) for c in watch}  # 18 Nov 23:35: 6/h flooded (Trymacs 4 in 15 min)  # streamer screams / laughing fits chat missed
    chat_at = {c: [] for c in watch}   # chat spike times (moment clock), to drop audio duplicates
    audio_at = {c: [] for c in watch}  # audio moments that were cut, to drop chat duplicates
    jobs = queue.PriorityQueue()  # (-score, seq, ch, ev, src, off, cj): best moment renders first
    seq = iter(range(10 ** 9))
    logf = os.path.join(a.out, "clips.jsonl")
    log(f"watchlist {', '.join(watch)} → record the top {a.max} live" + (f" ({topic.FOCUS} first)" if topic.FOCUS else "") + f" → {a.out}")
    native = {c if is_yt(c) else c.lower() for c in a.native.split(",") if c}
    if native:
        log(f"native-language group (max {a.native_max} slot): {', '.join(sorted(native))}")
    threading.Thread(target=slot_picker, args=(watch, recs, a.max), kwargs={"group": native, "group_max": a.native_max, "dets": dets, "auds": auds},
                     daemon=True).start()

    busy = threading.Event()  # set while an English render runs
    tjobs = queue.PriorityQueue()  # (-score, seq, ch, out, kit): translations, best clip first

    def worker():
        while True:
            _, _, ch, ev, src, off, cj = jobs.get()
            busy.set()
            try:
                render(ch, ev, src, off, cj)
            except Exception as e:  # one bad clip must never kill the live loop
                log(f"[{ch}] render crashed: {e}")
            finally:
                busy.clear()
                jobs.task_done()

    def translator():
        """DE versions from the kit the English render left behind. Yields to English renders (speed first)."""
        while True:
            _, _, ch, out, kit = tjobs.get()
            try:
                while busy.is_set() or jobs.qsize():
                    time.sleep(2)
                t0 = time.time()
                r = subprocess.run([PY, os.path.join(HERE, "render_seam.py"), "--from-kit", kit, "--langs", ",".join(langs), "--keep-kit"],
                                   capture_output=True, text=True)
                made = [ln.split(": ", 1)[1].split("  banner")[0] for ln in r.stdout.splitlines() if ln.startswith("done [")]
                for m in made:
                    subprocess.run([PY, os.path.join(HERE, "thumbs.py"), m], capture_output=True)
                fails = [ln for ln in (r.stdout + r.stderr).splitlines() if "skipped" in ln or "failed" in ln]
                log(f"[{ch}] 🌍 {len(made)}/{len(langs)} translated ({time.time()-t0:.0f}s): "
                    + (", ".join(os.path.basename(m) for m in made) or "none") + (f"  ⚠️ {fails[-1][:120]}" if fails else ""))
            except Exception as e:
                log(f"[{ch}] translation crashed: {e}")
            finally:  # the kit stays: review.py deletes it once the clip's review is final (second chance)
                tjobs.task_done()

    def prepare(ch, ev):
        """Runs right after the spike (own thread): cut the source from the ring buffer BEFORE it rotates out,
        snapshot the chat, score it, then queue the render. Renders can lag minutes behind; the cut can't."""
        try:
            wait = ev["t"] + post_for(ev) + SEG + 2 - time.time()
            if wait > 0:
                time.sleep(wait)  # let the post-roll segments finish
            audio = ev.get("source") == "audio"
            if audio and _skip_audio():
                log(f"[{ch}] 🔊 audio moment +{ev.get('jump_db')} dB skipped (formats.skip_audio_only_triggers)")
                return
            if audio:
                if any(ev["t"] - 25 <= t <= ev["t"] + 30 for t in chat_at[ch]):
                    log(f"[{ch}] 🔊 audio moment +{ev['jump_db']} dB already caught by a chat spike, skipped")
                    return
                ev.update(chat_reaction(dets[ch].chat, ev["t"]))  # did chat react in the 15 s after?
                audio_at[ch].append(ev["t"])
            elif any(ev["t"] - 30 <= t <= ev["t"] for t in audio_at[ch]):
                log(f"[{ch}] chat spike is the same moment as an audio clip already cut, skipped")
                return
            stamp = datetime.fromtimestamp(ev["t"]).strftime("%H%M%S")
            day = datetime.now().strftime("%Y-%m-%d")
            odir = os.path.join(a.out, day, name(ch))
            os.makedirs(odir, exist_ok=True)
            src = os.path.join(a.buf, f"{name(ch)}_{stamp}_src.mp4")
            pre = ev.setdefault("pre", pre_for())
            got = recs[ch].cut(ev["t"] - pre, ev["t"] + post_for(ev), src)
            if not got:
                log(f"[{ch}] not enough buffer for this moment, skipped")
                return
            src, off = got
            sc = moment_score(ev, src, off, pre + post_for(ev), spike=pre)
            if audio:  # the trigger measured against the stream's last 2 min; the clip window may itself be loud
                a_pts = max(sc["audio"], round(audio_points(ev["jump_db"]), 1))
                sc.update(audio=a_pts, score=round(sc["chat"] + a_pts), jump_db=max(sc["jump_db"] or 0, ev["jump_db"]))
            ev["score"] = sc["score"]
            late = chan_state(ch)["late"]
            ev["late"] = late
            need = (a.audio_min_score if audio else a.min_score) - (LATE_DROP if late else 0)
            try:  # 24 Nov perf.py lessons (owner-enabled, from real views): per-streamer bar + global score floor
                import clipcfg
                pc = clipcfg.get("perf")
                need = max(need + pc["streamer_adjust"].get(ch.lower().removeprefix("yt:"), 0), pc["score_floor"])
            except Exception:
                pass
            # 18 Nov 23:35: audio clips with NO chat reaction were the weakest (Trymacs chat 0.0, all rejected).
            # Late in a stream chat is half asleep, so a small echo is enough; moment.py's frames judge the rest.
            quiet_chat = audio and sc["chat"] < (LATE_AUDIO_CHAT if late else AUDIO_MIN_CHAT)
            if not ev.get("forced") and (sc["score"] < need or quiet_chat):
                low = os.path.join(odir, "low")
                os.makedirs(low, exist_ok=True)
                keep = os.path.join(low, f"{stamp}_s{sc['score']:02d}.mp4")
                subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{off:.2f}", "-i", src, "-t", str(pre + post_for(ev)),
                                "-c", "copy", keep])
                os.remove(src)
                log(f"[{ch}] ⏭  {'🌙 ' if late else ''}{'🔊 chat did not react, ' if quiet_chat else ''}score {sc['score']} < {need} {'(audio) ' if audio else ''}(chat {sc['chat']} + audio {sc['audio']}), "
                    f"not rendered → {keep}")
                with open(logf, "a") as f:
                    f.write(json.dumps({"channel": ch, "file": keep, "skipped": True, **sc, "z": ev["z"],
                                        "source": ev.get("source", "chat"), "late": late,
                                        "ratio": ev["ratio"], "moment": ev["t"]}) + "\n")
                return
            t_win = ev["t"] - pre
            cj = os.path.join(a.buf, f"{name(ch)}_{stamp}_chat.json")
            json.dump([[m[0] - t_win, m[2], m[3], m[1]] for m in dets[ch].chat.window_full(t_win - 30, ev["t"] + post_for(ev))], open(cj, "w"))
            prio = 999 if ev.get("forced") else sc["score"]
            jobs.put((-prio, next(seq), ch, ev, src, off, cj))
            log(f"[{ch}] {'🌙 ' if late else ''}{'🔊 ' if audio else ''}score {sc['score']} (chat {sc['chat']} + audio {sc['audio']}) → render queue ({jobs.qsize()} waiting)")
        except Exception as e:
            log(f"[{ch}] cut failed: {e}")

    def render(ch, ev, src, off, cj):
        try:  # post-mortem (postmortem.py) may pause a streamer whose clips keep failing for unfixable reasons
            from postmortem import paused
            if paused(ch):
                log(f"[{ch}] ⏸ paused by the post-mortem (output/live/tuning.json), moment skipped")
                for f in (src, cj):
                    if os.path.exists(f):
                        os.remove(f)
                return
        except Exception:
            pass
        if time.time() - ev["t"] > MAX_LAG:  # queue backed up (peak, hot Mac): a late copy of a moment loses to faster clippers
            log(f"[{ch}] ⏭ dropped stale moment ({(time.time() - ev['t']) / 60:.0f} min old, score {ev.get('score', '?')})")
            for f in (src, cj):
                if os.path.exists(f):
                    os.remove(f)
            return
        if True:
            pre = ev.setdefault("pre", pre_for())
            stamp = datetime.fromtimestamp(ev["t"]).strftime("%H%M%S")
            odir = os.path.join(a.out, datetime.fromtimestamp(ev["t"]).strftime("%Y-%m-%d"), name(ch))
            if ch not in cams or time.time() - cams[ch][1] > 600:
                found, why = stable_cam(src, cams.get(ch, (None, 0))[0] or last_good.get(ch), ch)
                cams[ch] = (found, time.time())
                if found:
                    last_good[ch] = found
                    save_cam(ch, found)
                    if why == "confirmed":
                        facecam.note_home(ch, found)
                log(f"[{ch}] facecam: {found or 'none found → gameplay only'} ({why})")
            cam = cams[ch][0]
            # no facecam: render_seam keeps every shot on the gameplay (no centre-zoom guess, 18 Nov)
            out = os.path.join(odir, f"{stamp}.mp4")
            want_langs = bool(langs) and (ev.get("forced") or ch in native or (ev.get("score") or 0) >= a.lang_min_score)
            kit = os.path.splitext(out)[0] + ".kit"  # always kept: review.py re-renders from it for a second chance
            t0 = time.time()
            r = subprocess.run([PY, os.path.join(HERE, "render_seam.py"), src, "--cam", ",".join(map(str, cam)) if cam else "none",
                                "--start", f"{off:.2f}", "--len", str(pre + post_for(ev)), "--type", "auto", "--hint", ev["type"],
                                "--chat", cj, "--spike", str(pre), "--streamer", name(ch),
                                "--category", topic.stream_category(name(ch)),
                                "--link", f"youtube.com/@{name(ch)}" if is_yt(ch) else f"twitch.tv/{ch}", "--out", out]
                               + ["--kit", kit, "--trigger", json.dumps({
                                   "t": ev["t"], "source": ev.get("source", "chat"), "type": ev.get("type"),
                                   "score": ev.get("score"), "z": ev.get("z"), "ratio": ev.get("ratio"),
                                   "msgs": ev.get("msgs"), "react": ev.get("react"), "jump_db": ev.get("jump_db"),
                                   "late": ev.get("late", False), "pre_s": pre, "post_s": post_for(ev)}, default=str)],
                               capture_output=True, text=True)
            for f_ in (src, cj):  # the kit may hold a hard link to src (fallback re-render): only our name goes
                if os.path.exists(f_):
                    os.remove(f_)
            for d in glob.glob(os.path.join(odir, "seam_*")):
                shutil.rmtree(d, ignore_errors=True)
            if r.returncode == 3:  # context gate (moment.py): understood the moment, nothing a stranger would laugh at
                shutil.rmtree(kit, ignore_errors=True)
                log(f"[{ch}] ⏭ context gate skipped it: {r.stderr.strip().splitlines()[-1] if r.stderr.strip() else '?'}")
                return
            if r.returncode:
                log(f"[{ch}] render failed: {r.stderr.strip().splitlines()[-1] if r.stderr.strip() else '?'}")
                return
            subprocess.run([PY, os.path.join(HERE, "thumbs.py"), out], capture_output=True)  # free local thumbnail, ~1 s
            hook = next((ln[8:] for ln in r.stdout.splitlines() if ln.startswith("banner: ")), "")
            kind = next((ln[6:] for ln in r.stdout.splitlines() if ln.startswith("type: ")), ev["type"])
            ev["type"] = kind
            lag = time.time() - ev["t"]
            log(f"[{ch}] ✅ {ev['type']} clip ready in {lag:.0f}s after the moment (render {time.time()-t0:.0f}s): {out}  hook: {hook}")
            with open(logf, "a") as f:
                f.write(json.dumps({"channel": ch, "file": out, "type": ev["type"], "hook": hook, "score": ev.get("score"), "late": ev.get("late", False), "z": ev["z"],
                                    "source": ev.get("source", "chat"),
                                    "ratio": ev["ratio"], "moment": ev["t"], "ready": time.time()}) + "\n")
            if want_langs and os.path.isdir(kit):
                tjobs.put((-(ev.get("score") or 0), next(seq), ch, out, kit))

    def audio_loop():
        """Second trigger, own thread so decoding never delays chat checks: loud streamer reaction, no chat needed."""
        while True:
            for c in watch:
                if not recs[c].live():
                    auds[c].hist.clear()
                    continue
                try:
                    ev = auds[c].check()
                except Exception as e:
                    log(f"[{c}] audio trigger error: {e}")
                    continue
                if ev and c in cams and not cams[c][0]:
                    log(f"[{c}] 🔊 audio spike +{ev['jump_db']} dB skipped: no usable facecam for this channel "
                        "(its clips fail the layout check)")
                    continue
                if ev:
                    log(f"[{c}] 🔊 audio spike +{ev['jump_db']} dB burst / +{ev['streak_db']} dB streak → cutting "
                        f"(checks chat in {post_for(ev):.0f}s)")
                    threading.Thread(target=prepare, args=(c, ev), daemon=True).start()
            time.sleep(3)

    threading.Thread(target=worker, daemon=True).start()
    if a.audio_min_score:
        threading.Thread(target=audio_loop, daemon=True).start()
        log(f"audio trigger on: streamer reactions >= +10 dB (1 s) or +7 dB (3 s), max 4/h per channel, "
            f"min score {a.audio_min_score}, chat must react (>= {AUDIO_MIN_CHAT} chat pts), only channels with a facecam")
    if langs:
        threading.Thread(target=translator, daemon=True).start()
        log(f"translated versions: {', '.join(langs)} for clips scoring ≥ {a.lang_min_score} (after English renders)")
    end = time.time() + a.minutes * 60 if a.minutes else float("inf")
    last_status = 0
    t_start, forced = time.time(), False
    while time.time() < end:
        time.sleep(1)
        if a.test_clip and not forced and time.time() - t_start > a.test_clip:
            c = next((c for c in watch if recs[c].live()), None)
            if c:
                forced = True
                log(f"[{c}] 🧪 forced test clip → queued")
                ev = {"t": time.time(), "z": 0, "ratio": 0, "msgs": 0, "clip_calls": 0, "type": "talk", "chat": [], "forced": True}
                threading.Thread(target=prepare, args=(c, ev), daemon=True).start()
        for c in watch:
            if not recs[c].live():
                continue
            ev = dets[c].check()
            if ev:
                zz = sum(1 for m in ev["chat"] if SLEEP_CHAT.search(m))
                if chan_state(c)["asleep"] or zz >= max(2, 0.2 * len(ev["chat"])):
                    log(f"[{c}] 💤 chat spike is about the streamer sleeping/AFK ({zz} sleep msgs), not cut")
                    continue  # 19 Nov 10:46: Kai "why tf are we watching him sleep / Zzz" spike → score 58 clip
                chat_at[c] = [t for t in chat_at[c] if ev["t"] - t < 600] + [ev["t"]]
                log(f"[{c}] 🔥 chat spike z={ev['z']} x{ev['ratio']} ({ev['type']}) → cutting  |  {' / '.join(ev['chat'][-4:])[:160]}")
                threading.Thread(target=prepare, args=(c, ev), daemon=True).start()
        if time.time() - last_status > 120:
            last_status = time.time()
            log("status: " + ", ".join(f"{c}={'REC' if recs[c].live() else ('on' if recs[c].on else 'off')}"
                                       f"{'💤' if chan_state(c)['asleep'] else ('🌙' if dets[c].late else '')}" for c in watch)
                + f", render queue={jobs.qsize()}")
    log("time limit reached, waiting for queued renders…")
    time.sleep(max(post_for({"type": "talk"}), post_for({})) + SEG + 15)  # let in-flight cuts reach the queue
    jobs.join()  # wait until the last render has really finished
    shutil.rmtree(a.buf, ignore_errors=True)
    # 25 Nov: stop only the recorders and YouTube chat readers this run started (start-live.sh / launch.sh still
    # sweep orphans left by a live.py that was killed before it got here)
    for c in watch:
        recs[c].stop()
        getattr(dets[c].chat, "stop", lambda: None)()


if __name__ == "__main__":
    main()
