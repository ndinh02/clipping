#!/usr/bin/env python3
"""VOD STORY pass (owner, 19 Nov 01:10): when a watched stream ENDS, go back over its whole VOD, find the stretches
that make sense / are funny / are rage bait, and compile each one into a Short made of MANY cuts from the SAME context
(setup -> escalation -> payoff -> reaction), instead of one spike window.

Signals (Twitch VOD chat is not reachable anonymously): the viewers' own Twitch clips of that VOD (Helix, with
vod_offset + views) mark where the stream popped off. Clips close together = one context. For each context we
download only those minutes, transcribe them, and an LLM picks 3-8 cuts that tell one coherent story. The cuts are
glued into one source and rendered by render_seam.py --keep-cut (v7 style, context gate, review gate as usual).

  .venv/bin/python pipeline/vodstory.py ended                 # every watchlist stream that ended in the last 36 h
  .venv/bin/python pipeline/vodstory.py vod 2932443336 [--contexts 4]
  options: --dry (pick + print the cuts, no render) | --force (redo contexts already done)
"""
import argparse, datetime as dt, json, os, re, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from twitch_api import Helix  # noqa: E402

PY = os.path.join(ROOT, ".venv", "bin", "python")
OUT = os.path.join(ROOT, "output", "vod", "stories")
LOG = os.path.join(ROOT, "output", "vod", "clips.jsonl")   # publish.py / review.py read this
DONE = os.path.join(OUT, "done.jsonl")
GERMAN = {"montanablack88", "trymacs", "zarbex"}   # DE channel group (live.py --native)
PAD_PRE, PAD_POST, WIN_MAX, GAP = 75, 40, 420, 120
STORY_MIN, STORY_MAX = 28.0, 58.0


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, check=True, **kw).stdout


def watchlist():
    try:
        args = open(os.path.join(ROOT, "output", "live", "loops", "live-args")).read().split()
        ch = [c for c in args if not c.startswith("-") and not c.startswith("yt:")]
        if ch:
            return [c.lower() for c in ch]
    except OSError:
        pass
    m = re.search(r"CHANNELS=\(([^)]*)\)", open(os.path.join(ROOT, "start-live.sh")).read().split("||")[-1])
    return [c.lower() for c in m.group(1).split() if not c.startswith("yt:")]


DE_NSFW = re.compile(r"nackt|stripp|stripclub|puff|bordell|nutte|titten|möpse", re.I)


def nsfw(t):
    try:
        from overflow import nsfw_title
        return nsfw_title(t) or bool(DE_NSFW.search(t))
    except Exception:
        return bool(re.search(r"nackt|naked|nude|strip|boob|sex", t, re.I))


def done_keys():
    if not os.path.exists(DONE):
        return set()
    return {json.loads(l)["key"] for l in open(DONE) if l.strip()}


def mark(key, **kw):
    os.makedirs(OUT, exist_ok=True)
    with open(DONE, "a") as f:
        f.write(json.dumps({"key": key, "at": time.time(), **kw}) + "\n")


def ended(h, hours=36):
    """Watchlist streams that are offline now and whose last archive started within `hours` (focus-only config:
    only archives whose title matches the focus, see topic.py)."""
    W = watchlist()
    live = h.live(W)
    ids = h.user_ids(W)
    now = dt.datetime.now(dt.timezone.utc)
    out = []
    for l in W:
        if l in live or l not in ids:
            continue
        v = (h.get("videos", user_id=ids[l], type="archive", first=1)["data"] or [None])[0]
        if not v:
            continue
        age = (now - dt.datetime.fromisoformat(v["created_at"].replace("Z", "+00:00"))).total_seconds() / 3600
        import topic
        if age <= hours and (not topic.ONLY or topic.is_focus(v["title"])):
            out.append(v)
    return out


def secs(d):  # "7h19m10s" -> seconds
    return sum(int(n) * {"h": 3600, "m": 60, "s": 1}[u] for n, u in re.findall(r"(\d+)([hms])", d))


def contexts(h, v, n):
    """Cluster the VOD's viewer clips by time; each cluster = one context worth a story."""
    clips, cur = [], None
    while True:
        q = dict(broadcaster_id=v["user_id"], started_at=v["created_at"], first=100)
        if cur:
            q["after"] = cur
        r = h.get("clips", **q)
        clips += [c for c in r["data"] if c.get("video_id") == v["id"] and c.get("vod_offset") is not None]
        cur = (r.get("pagination") or {}).get("cursor")
        if not cur or len(clips) >= 300:
            break
    # Helix clip lists are flaky for fresh VODs (19 Nov: 54 clips at 01:25, 0 at 01:43) -> keep every list we saw
    cache = os.path.join(OUT, f"{v['id']}.clips.json")
    try:
        old = json.load(open(cache))
    except (OSError, ValueError):
        old = []
    seen = {c["id"]: c for c in old}
    seen.update({c["id"]: c for c in clips})
    clips = list(seen.values())
    if clips:
        os.makedirs(OUT, exist_ok=True)
        json.dump(clips, open(cache, "w"))
    clips.sort(key=lambda c: c["vod_offset"])
    groups = []
    for c in clips:
        a, b = c["vod_offset"], c["vod_offset"] + c["duration"]
        if groups and a - groups[-1]["b"] <= GAP:
            g = groups[-1]
            g["b"] = max(g["b"], b)
            g["clips"].append(c)
        else:
            groups.append({"a": a, "b": b, "clips": [c]})
    groups = [g for g in groups if not any(nsfw(c["title"]) for c in g["clips"])]  # owner: skip ALL NSFW contexts
    for g in groups:
        views = sorted((c["view_count"] for c in g["clips"]), reverse=True)
        g["score"] = views[0] + 0.5 * sum(views[1:]) + 3 * len(views)  # one huge clip or several mid ones
        top = max(g["clips"], key=lambda c: c["view_count"])
        lo, hi = g["a"] - PAD_PRE, g["b"] + PAD_POST
        if hi - lo > WIN_MAX:  # too long: centre on the most-viewed clip
            mid = top["vod_offset"] + top["duration"] / 2
            lo, hi = mid - WIN_MAX * 0.6, mid + WIN_MAX * 0.4
        g["lo"], g["hi"] = max(0, int(lo)), int(min(hi, secs(v["duration"])))
        g["top"] = top
    groups.sort(key=lambda g: -g["score"])
    return groups[:n]


def download(url, a, b, out):
    """Fetch ONLY the HLS segments covering a..b (yt-dlp --download-sections made ffmpeg crawl the whole VOD)."""
    import urllib.request
    try:
        m3u = sh(["yt-dlp", "--no-warnings", "-g", "-f", "best[height<=720]/best", url]).strip().splitlines()[0]
        pl = urllib.request.urlopen(m3u, timeout=30).read().decode()
    except Exception as e:
        log(f"playlist failed: {e}")
        return None
    base = m3u.rsplit("/", 1)[0] + "/"
    init = re.search(r'#EXT-X-MAP:URI="([^"]+)"', pl)
    segs, t, dur = [], 0.0, None
    for ln in pl.splitlines():
        if ln.startswith("#EXTINF:"):
            dur = float(ln[8:].split(",")[0])
        elif ln and not ln.startswith("#") and dur is not None:
            if t + dur > a and t < b:
                segs.append((t, ln))
            t += dur
            dur = None
    if not segs:
        log("no segments in range")
        return None
    raw = out + ".raw" + (".mp4" if init else ".ts")
    with open(raw, "wb") as f:
        for u in ([init.group(1)] if init else []) + [s_ for _, s_ in segs]:
            for k in range(3):
                try:
                    f.write(urllib.request.urlopen(base + u, timeout=30).read())
                    break
                except Exception as e:
                    if k == 2:
                        log(f"segment {u} failed: {e}")
                        return None
                    time.sleep(2)
    off = a - segs[0][0]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(0, off):.2f}", "-i", raw, "-t", f"{b - a:.2f}",
                    "-c", "copy", "-avoid_negative_ts", "make_zero", out], check=True)
    os.remove(raw)
    return out if os.path.exists(out) else None


def lines(words, gap=0.7, max_len=14):
    """Words -> timestamped lines for the LLM (break on pauses / length)."""
    out, cur = [], []
    for w in words:
        if cur and (w["s"] - cur[-1]["e"] > gap or len(cur) >= max_len):
            out.append(cur)
            cur = []
        cur.append(w)
    if cur:
        out.append(cur)
    return [(l[0]["s"], l[-1]["e"], " ".join(x["w"] for x in l)) for l in out]


def loud_peaks(src, length, top=8):
    from render_seam import audio_rms
    env = audio_rms(src, 0, length)
    if not len(env):
        return []
    step = length / len(env)
    idx = sorted(range(len(env)), key=lambda i: -env[i])
    peaks = []
    for i in idx:
        t = i * step
        if all(abs(t - p) > 8 for p in peaks):
            peaks.append(t)
        if len(peaks) >= top:
            break
    return sorted(round(p, 1) for p in peaks)


PROMPT = """You are the editor of a livestream Shorts channel (Gen Z voice). Below is a {L:.0f}-second stretch of {who}'s
stream ({lang}). Viewers clipped moments in it (their clip titles + times are strong hints of what popped off).

Build ONE vertical Short made of SEVERAL cuts from this same context: setup -> escalation -> payoff -> reaction.
It must make sense to a stranger who never saw the stream, and be FUNNY or RAGE BAIT (something that makes people
argue in the comments) or a huge moment. Drop dead air, menus, loading, off-topic talk and anything sexual/nude.
If the stretch is about a strip club, strippers, lap dances or nudity, answer skip.

Rules:
- 3 to 8 cuts, chronological, no overlap, each 2-15 s, starting and ending on line boundaries below (never mid-sentence).
- Total {smin:.0f}-{smax:.0f} s. The payoff must be inside a cut; keep 2-4 s of reaction after it.
- Only describe what the transcript/clip titles actually show. No invented events.
- If nothing here stands alone as funny/rage-bait/hype, answer {{"skip": "why"}}.

VIEWER CLIPS (seconds into this stretch, views, title):
{clips}

LOUDEST MOMENTS (s): {peaks}

TRANSCRIPT (start-end s: text):
{tr}

Reply with ONLY JSON:
{{"skip": null, "angle": "funny|ragebait|hype", "story": "one sentence: what happens, setup and payoff",
 "title": "Short title <= 60 chars (game name first on game streams), ends with ' - {who}'", "beat": <payoff second>,
 "cuts": [[start, end], ...]}}"""


def sheet(src, length, out, every=None):
    """Timestamped contact sheet of the whole context, so the editor SEES what happens (19 Nov: transcript-only
    picks kept failing the context gate with 'payoff not visible')."""
    every = every or max(5.0, length / 48)
    font = os.path.join(HERE, "fonts", next(f for f in sorted(os.listdir(os.path.join(HERE, "fonts")))
                                            if f.lower().endswith((".ttf", ".otf"))))
    vf = (f"fps=1/{every:.2f},scale=384:216,drawtext=fontfile='{font}':text='%{{eif\\:t+{every/2:.2f}\\:d}}s':"
          "x=6:y=6:fontsize=30:fontcolor=yellow:box=1:boxcolor=black@0.7,tile=8x6")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{every / 2:.2f}", "-i", src, "-vf", vf, "-frames:v", "1",
                    "-q:v", "4", out], check=True)
    return out


def pick(words, clips, peaks, length, who, lang, img=None):
    from llm import ask, claude_lean
    tr = "\n".join(f"{a:6.1f}-{b:6.1f}: {t}" for a, b, t in lines(words))
    cl = "\n".join(f"{c['_t']:6.1f}s  {c['view_count']:>6} views  {c['title']!r}" for c in clips)
    p = PROMPT.format(L=length, who=who, lang=lang, clips=cl or "(none)", peaks=peaks, tr=tr[:14000] or "(no speech)",
                      smin=STORY_MIN, smax=STORY_MAX)

    def ok(out):
        try:
            d = json.loads(re.search(r"\{.*\}", out, re.S).group(0))
            return bool(d.get("skip")) or len(d.get("cuts") or []) >= 2
        except Exception:
            return False

    out = None
    if img:  # editor with eyes: Haiku reads the contact sheet; text-only GLM/Haiku is the fallback
        pv = p.replace("Reply with ONLY JSON:", f"CONTACT SHEET: read the image {img} (48 frames left->right, top->bottom, "
                       "each labelled with its second in this stretch). Only build a story whose payoff you can SEE on "
                       "the frames (fight, crash, death, chase, fail, reveal) or a loud reaction to something visible; "
                       "avoid menus, maps, loading and full-screen camera talk. Cut times must match what is on screen."
                       "\n\nReply with ONLY JSON:")
        try:
            o = claude_lean(pv, "haiku", cwd=os.path.dirname(img), timeout=240)
            if ok(o):
                out, who_ = o, "haiku+sheet"
        except Exception as e:
            log(f"sheet editor failed ({str(e)[:120]}), text-only fallback")
    if out is None:
        out, who_ = ask(p, timeout=180, ok=ok)
    d = json.loads(re.search(r"\{.*\}", out, re.S).group(0))
    d["backend"] = who_
    return d


def clean_cuts(cuts, words, length):
    """Snap to word edges, sort, merge overlaps, enforce lengths and the total cap."""
    def snap_a(t):
        ws = [w["s"] for w in words if abs(w["s"] - t) <= 1.2]
        return max(0.0, (min(ws, key=lambda s: abs(s - t)) if ws else t) - 0.15)

    def snap_b(t):
        ws = [w["e"] for w in words if abs(w["e"] - t) <= 1.2]
        return min(length, (min(ws, key=lambda e: abs(e - t)) if ws else t) + 0.25)

    cs = sorted([snap_a(float(a)), snap_b(float(b))] for a, b in cuts if float(b) > float(a))
    out = []
    for a, b in cs:
        if out and a <= out[-1][1] + 0.3:
            out[-1][1] = max(out[-1][1], b)
        elif b - a >= 1.5:
            out.append([a, b])
    while sum(b - a for a, b in out) > STORY_MAX and len(out) > 1:  # cap: drop setup from the front first
        a, b = out[0]
        over = sum(b - a for a, b in out) - STORY_MAX
        if b - a - over >= 2:
            out[0][0] = a + over
        else:
            out.pop(0)
    return out


def concat(src, cuts, out):
    parts = "".join(f"[0:v]trim={a:.3f}:{b:.3f},setpts=PTS-STARTPTS[v{i}];[0:a]atrim={a:.3f}:{b:.3f},"
                    f"asetpts=PTS-STARTPTS[a{i}];" for i, (a, b) in enumerate(cuts))
    parts += "".join(f"[v{i}][a{i}]" for i in range(len(cuts))) + f"concat=n={len(cuts)}:v=1:a=1[v][a]"
    sh(["ffmpeg", "-v", "error", "-y", "-i", src, "-filter_complex", parts, "-map", "[v]", "-map", "[a]",
        "-c:v", "h264_videotoolbox", "-b:v", "10M", "-c:a", "aac", "-b:a", "192k", out])
    return out


def remap(t, cuts):
    acc = 0.0
    for a, b in cuts:
        if t < a:
            return acc
        if t <= b:
            return acc + t - a
        acc += b - a
    return acc


def big_faces(imgs, frac=0.13):
    """Frames that are a full-screen camera scene (a face wider than frac of the frame), not gameplay + facecam."""
    import cv2, facecam
    n = 0
    for img in imgs:
        g = cv2.cvtColor(cv2.resize(img, (640, int(640 * img.shape[0] / img.shape[1]))), cv2.COLOR_BGR2GRAY)
        fs = facecam.CASCADE.detectMultiScale(g, 1.1, 6, minSize=(int(640 * frac), int(640 * frac)))
        n += len(fs) > 0
    return n


def do_context(v, g, k, a):
    login = v["user_login"].lower()
    key = f"{v['id']}:{g['lo']}"
    wdir = os.path.join(OUT, login)
    os.makedirs(wdir, exist_ok=True)
    tag = f"{v['id']}_{g['lo'] // 3600}h{g['lo'] % 3600 // 60:02d}m_{time.strftime('%d%H%M')}"  # unique: review.py keys verdicts by file name
    url = f"https://www.twitch.tv/videos/{v['id']}"
    log(f"[{login}] context {k}: {g['lo']}-{g['hi']}s ({len(g['clips'])} viewer clips, top {g['top']['view_count']} "
        f"views {g['top']['title']!r})")
    tmp = tempfile.mkdtemp(prefix="story_", dir=wdir)
    try:
        src = download(url, g["lo"], g["hi"], os.path.join(tmp, "ctx.mp4"))
        if not src:
            mark(key, status="download_failed")
            return None
        length = float(sh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src]))
        from render_seam import transcribe
        words = transcribe(src, 0, length, tmp)
        for c in g["clips"]:
            c["_t"] = round(c["vod_offset"] - g["lo"], 1)
        peaks = loud_peaks(src, length)
        lang = "German" if login in GERMAN else "English"
        try:
            img = sheet(src, length, os.path.join(tmp, "sheet.jpg"))
        except Exception as e:
            log(f"contact sheet failed: {e}")
            img = None
        d = pick(words, g["clips"], peaks, length, v["user_name"], lang, img)
        if not d.get("skip") and nsfw(f"{d.get('story', '')} {d.get('title', '')}"):
            d["skip"] = f"NSFW context: {d.get('story', '')[:160]}"
        if d.get("skip"):
            log(f"[{login}] ⏭ editor skipped context: {d['skip']}")
            mark(key, status="skip", why=d["skip"])
            return None
        cuts = clean_cuts(d["cuts"], words, length)
        dur = sum(b - a for a, b in cuts)
        log(f"[{login}] {d.get('angle')} via {d['backend']}: {d.get('story')}\n    title: {d.get('title')}\n    "
            f"cuts: {' '.join(f'{a:.1f}-{b:.1f}' for a, b in cuts)} = {dur:.1f}s")
        if dur < 12 or not cuts:
            mark(key, status="too_short", dur=dur)
            return None
        # FACE PER CUT (19 Nov review: Monte switches full-screen cam <-> tiny corner cam, story cuts lost his face
        # -> LAYOUT fail). One box for the whole story; cuts without a face in it are dropped.
        import facecam
        fc = facecam.check_cam(src, cuts[0][0], cuts[-1][1], None, login, n=12, need=5)
        cam = fc["rect"]
        if not cam:
            log(f"[{login}] ⏭ no steady facecam in this context ({fc['how']})")
            mark(key, status="no_face", why=fc["how"])
            return None
        beat_raw = float(d.get("beat") or cuts[-1][1] - 3)
        keep = []
        for c_ in cuts:
            imgs = list(facecam.frames(src, n=4, t0=c_[0], t1=c_[1]))
            if facecam.face_frames(imgs, cam) >= 2 and big_faces(imgs) < 2:
                keep.append(c_)
        kept = sum(b - a_ for a_, b in keep)
        if len(keep) < len(cuts):
            log(f"[{login}] face check: kept {len(keep)}/{len(cuts)} cuts ({kept:.0f}/{dur:.0f}s)")
        if kept < max(15, 0.65 * dur) or not any(a_ - 1 <= beat_raw <= b + 1 for a_, b in keep):
            log(f"[{login}] ⏭ facecam missing over the story or the payoff (scene switches)")
            mark(key, status="no_face", why=f"kept {kept:.0f}/{dur:.0f}s")
            return None
        cuts, dur = keep, kept
        if a.dry:
            return None
        story = concat(src, cuts, os.path.join(tmp, "story.mp4"))
        beat = remap(beat_raw, cuts)
        out = os.path.join(wdir, f"{tag}.mp4")
        ctx = (f"Edited story from the VOD ({len(cuts)} cuts of one context): {d.get('story', '')} "
               f"Viewer clip titles: " + "; ".join(c["title"] for c in g["clips"][:6]))
        cmd = [PY, os.path.join(HERE, "render_seam.py"), story, "--cam", ",".join(map(str, cam)), "--start", "0",
               "--len", f"{dur:.2f}", "--type", "auto", "--hint", "game", "--spike", f"{beat:.1f}", "--keep-cut",
               "--streamer", login, "--link", f"twitch.tv/{login}", "--context", ctx[:900], "--out", out,
               "--kit", os.path.splitext(out)[0] + ".kit"]
        if login in GERMAN:
            cmd += ["--langs", "de"]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode:
            why = ((r.stderr or "").strip().splitlines() or ["?"])[-1]
            log(f"[{login}] {'⏭ context gate skipped it' if r.returncode == 3 else 'render failed'}: {why[:220]}")
            mark(key, status="gate" if r.returncode == 3 else "render_failed", why=why[:300])
            return None
        hook = next((ln[8:] for ln in r.stdout.splitlines() if ln.startswith("banner: ")), "")
        views = sum(c["view_count"] for c in g["clips"])
        rec = {"vod": url, "channel": login, "at": tag, "file": out, "type": "story", "source": "vod_story",
               "cuts": cuts, "story": d.get("story"), "angle": d.get("angle"), "hook": hook,
               "score": min(95, 60 + int(10 * (len(str(views)) - 1))), "views": views,
               "clip_titles": [c["title"] for c in g["clips"][:8]], "moment": time.time(), "ready": time.time()}
        with open(LOG, "a") as f:
            f.write(json.dumps(rec) + "\n")
        mark(key, status="ok", file=out)
        log(f"[{login}] ✅ {out} ({dur:.0f}s, {len(cuts)} cuts)")
        return out
    except Exception as e:
        log(f"[{login}] context failed: {e}")
        mark(key, status="error", why=str(e)[:200])
        return None
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        for d_ in [p for p in os.listdir(wdir) if p.startswith("seam_")]:
            shutil.rmtree(os.path.join(wdir, d_), ignore_errors=True)


def run_vod(h, v, a):
    done = set() if a.force else done_keys()
    if a.window:  # redo known contexts without the clip list: --window 13510-13736,2732-3152
        gs = []
        for w in a.window.split(","):
            lo, hi = map(int, w.split("-"))
            cl = [c for c in json.load(open(os.path.join(OUT, f"{v['id']}.clips.json")))
                  if lo <= c["vod_offset"] <= hi] if os.path.exists(os.path.join(OUT, f"{v['id']}.clips.json")) else []
            gs.append({"lo": lo, "hi": hi, "clips": cl, "top": max(cl, key=lambda c: c["view_count"]) if cl
                       else {"view_count": 0, "title": ""}})
        return [o for k, g in enumerate(gs, 1) if (o := do_context(v, g, k, a))]
    los = [int(k.split(":")[1]) for k in done if k.startswith(f"{v['id']}:")]
    gs = [g for g in contexts(h, v, a.contexts + 4)
          if a.force or not any(abs(g["lo"] - lo) <= 120 for lo in los)][: a.contexts]  # clip offsets drift a bit
    log(f"[{v['user_login']}] VOD {v['id']} ({v['duration']}): {len(gs)} contexts to edit")
    return [o for k, g in enumerate(gs, 1) if (o := do_context(v, g, k, a))]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["ended", "vod", "watch"])
    ap.add_argument("--every", type=float, default=20, help="watch: minutes between checks")
    ap.add_argument("vid", nargs="?")
    ap.add_argument("--contexts", type=int, default=4, help="stories per VOD")
    ap.add_argument("--hours", type=float, default=36)
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--window", default="", help="vod: explicit contexts lo-hi[,lo-hi] in VOD seconds")
    a = ap.parse_args()
    if a.cmd == "watch":  # launch.sh service "stories": re-check for ended streams forever (done.jsonl = no repeats)
        lock = os.path.join(OUT, "run.lock")
        os.makedirs(OUT, exist_ok=True)
        while True:
            busy = False
            try:
                busy = os.path.exists(lock) and (os.kill(int(open(lock).read()), 0) or True)
            except (OSError, ValueError):
                busy = False
            if busy:
                log("another vodstory run is busy, waiting")
            else:
                r = subprocess.run([sys.executable, os.path.abspath(__file__), "ended", "--contexts", str(a.contexts),
                                    "--hours", str(a.hours)])
                log(f"pass finished (exit {r.returncode})")
            time.sleep(a.every * 60)
    os.makedirs(OUT, exist_ok=True)
    open(os.path.join(OUT, "run.lock"), "w").write(str(os.getpid()))
    h = Helix()
    vods = ended(h, a.hours) if a.cmd == "ended" else h.get("videos", id=a.vid)["data"]
    log("ended streams: " + (", ".join(f"{v['user_login']} ({v['duration']})" for v in vods) or "none"))
    made = []
    for v in vods:
        made += run_vod(h, v, a)
    log(f"done: {len(made)} story clips")
    for m in made:
        print(m)


if __name__ == "__main__":
    main()
