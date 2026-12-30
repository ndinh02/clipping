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

LANE_DIR = os.path.dirname(os.path.abspath(__file__))
HERE = os.path.join(os.path.dirname(os.path.dirname(LANE_DIR)), "pipeline")   # shared engine: render_seam.py, fonts, models
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from twitch_api import Helix  # noqa: E402

PY = os.path.join(ROOT, ".venv", "bin", "python")
OUT = os.path.join(ROOT, "output", "vod", "stories")
LOG = os.path.join(ROOT, "output", "vod", "clips.jsonl")   # publish.py / review.py read this
DONE = os.path.join(OUT, "done.jsonl")
GERMAN = {"montanablack88", "trymacs", "zarbex"}   # German-speaking streamers: their clips are written in German context
PAD_PRE, PAD_POST, WIN_MAX, GAP = 75, 40, 420, 120
STORY_MIN, STORY_MAX = 28.0, 58.0   # fallback only: story_range() reads config boundary (30 Nov)
# JANK LANE (owner 25 Nov, research/GTA6-JANK-PLAN.md): the game itself is the joke (broken physics, weird NPCs,
# glitches, "13 years for this"). Short single-event gameplay-only clips with one meme line on top (render --meme).
JANK = re.compile(r"glitch|\bbug(s|ged|gy)?\b|physics|ragdoll|\bnpcs?\b|jank|\bbroken\b|t-?pose|floating|"
                  r"\bstuck\b|despawn|clip(ped|ping)? through|1[23] years|how is this|wtf is (this|that)|"
                  r"ghost car|flying car|\bnpc ai\b", re.I)
JANK_MIN, JANK_MAX = 7.0, 22.0


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, check=True, **kw).stdout


def watchlist():
    import lanes
    return [c.lower() for c in lanes.watchlist("streamer") if not c.startswith("yt:")]


DE_NSFW = re.compile(r"nackt|stripp|stripclub|\b(?:im|in den|ins|zum|ein(?:en)?|der|den) puff\b|bordell|nutte|titten|möpse", re.I)
# 25 Nov: bare 'puff' (DE: brothel) killed English jank stories ('a puff of smoke', 'a smoke puff'): German context only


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
        if age <= hours and (not topic.ONLY or topic.is_focus(v["title"]) or vod_is_gta(h, v)):
            out.append(v)
    return out


def backlog_due(h):
    """Continuity rule (owner, 24 Nov): when the big streamers are all offline, or live but quiet (no clip good
    enough to render for backlog.quiet_min), roll clips out of their recent VODs instead. Returns (logins, why)."""
    import clipcfg
    c = clipcfg.get("backlog")
    if not c.get("enabled", True):
        return [], "off"
    W = watchlist()
    live = {l.lower() for l in h.live(W)}
    since = time.time() - c["quiet_min"] * 60
    last = 0.0
    try:
        for l in open(os.path.join(ROOT, "output", "live", "clips.jsonl")).readlines()[-400:]:
            r = json.loads(l)
            if not r.get("skipped"):
                t = r.get("moment") or (os.path.getmtime(r["file"]) if os.path.exists(r.get("file", "")) else 0)
                last = max(last, t)
    except (OSError, ValueError):
        pass
    if live and last >= since:
        return [], f"{len(live)} live, last clip {int((time.time() - last) / 60)} min ago"
    raised = set()
    if c.get("skip_raised", True):
        try:
            raised = {k for k, v in clipcfg.get("perf")["streamer_adjust"].items() if v > 0}
        except Exception:
            pass
    logins = [l for l in W if l not in raised and l not in GERMAN]
    why = "everyone offline" if not live else f"{len(live)} live but quiet for {int((time.time() - last) / 60)} min"
    return logins, why


_GID = {}


def gta_game_id(h):
    if "gta" not in _GID:
        try:
            _GID["gta"] = h.get("games", name="Grand Theft Auto VI")["data"][0]["id"]
        except Exception:
            _GID["gta"] = None
    return _GID["gta"]


def vod_is_gta(h, v):
    """Titles lie ("🟨LOSING MY MIND🟨"); the viewers' clips carry the game the stream was in."""
    gid = gta_game_id(h)
    try:
        cl = [c for c in h.get("clips", broadcaster_id=v["user_id"], started_at=v["created_at"], first=100)["data"]
              if c.get("video_id") == v["id"]]
    except Exception:
        return False
    return bool(gid) and sum(c.get("game_id") == gid for c in cl) >= max(3, len(cl) // 4)


def secs(d):  # "7h19m10s" -> seconds
    return sum(int(n) * {"h": 3600, "m": 60, "s": 1}[u] for n, u in re.findall(r"(\d+)([hms])", d))


def contexts(h, v, n, max_clips=300, game_id=None):
    """Cluster the VOD's viewer clips by time; each cluster = one context worth a story."""
    clips, cur = [], None
    ended_at = None
    try:
        t0 = dt.datetime.fromisoformat(v["created_at"].replace("Z", "+00:00"))
        ended_at = (t0 + dt.timedelta(seconds=secs(v.get("duration") or "") + 48 * 3600)).strftime("%Y-%m-%dT%H:%M:%SZ")
    except Exception:
        pass
    while True:
        q = dict(broadcaster_id=v["user_id"], started_at=v["created_at"], first=100)
        if ended_at:
            q["ended_at"] = ended_at
        if cur:
            q["after"] = cur
        r = h.get("clips", **q)
        clips += [c for c in r["data"] if c.get("video_id") == v["id"] and c.get("vod_offset") is not None]
        cur = (r.get("pagination") or {}).get("cursor")
        if not cur or len(clips) >= max_clips:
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
    if game_id:  # mixed streams (Jynxzi: GTA then chess): only the stretches clipped while the game was on
        clips = [c for c in clips if c.get("game_id") == game_id]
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


PROMPT = """You are the editor of a livestream Shorts channel for 25-44-year-old gamers (dry, observant). Below is a {L:.0f}-second stretch of {who}'s
stream ({lang}). Viewers clipped moments in it (their clip titles + times are strong hints of what popped off).

Build ONE vertical Short made of SEVERAL cuts from this same context: setup -> escalation -> payoff -> reaction.
It must make sense to a stranger who never saw the stream, and be FUNNY or RAGE BAIT (something that makes people
argue in the comments) or a huge moment. Drop dead air, menus, loading, off-topic talk and anything sexual/nude.
If the stretch is about a strip club, strippers, lap dances or nudity, answer skip.

Rules:
- 2 to 6 cuts, chronological, no overlap, each 2-15 s, starting and ending on line boundaries below (never mid-sentence).
- Total {smin:.0f}-{smax:.0f} s, aim for about {aim:.0f} s: start late, only the setup a stranger needs. The payoff
  must be inside a cut; keep 2-4 s of reaction after it.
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
 "cuts": [[start, end], ...],
 "jank_at": null or the second where the GAME ITSELF does something visibly broken/absurd (physics, ragdoll, impossible
 vehicle, weird NPC, glitch), even if it is not your story}}"""


JANK_PROMPT = """You are the editor of a GTA 6 meme Shorts page. Below is a {L:.0f}-second stretch of gameplay from
{who}'s stream. Viewers clipped moments in it (their clip titles + times are hints). We only want the GAME being the
joke: broken physics, a ragdoll flying, a car/truck doing something impossible, an NPC acting weird or dumb, a glitch
(T-pose, floating, stuck, clipping through things, despawning), absurd bad luck, or something so janky people would
joke "Rockstar had 13 years for this". The streamer's face is NOT shown; his voice may stay if he reacts.

Build ONE short gameplay-only clip around ONE event:
- 1 or 2 cuts, chronological, total {smin:.0f}-{smax:.0f} s. The weird thing must start within the first 3 s of the
  clip (cut the walk-up), and keep 1-3 s after it. A second cut may ONLY be a replay of the same event.
- The weirdness must be VISIBLE without sound. The streamer just complaining or talking about bugs is not enough.
- Never menus, map, loading, cutscenes, story spoilers, anything sexual/nude.
- If there is no visible game jank here, answer {{"skip": "why"}}.

VIEWER CLIPS (seconds into this stretch, views, title):
{clips}

LOUDEST MOMENTS (s): {peaks}

TRANSCRIPT (start-end s: text):
{tr}

Reply with ONLY JSON:
{{"skip": null, "angle": "jank", "story": "one sentence: what the game does that is weird/broken",
 "title": "GTA 6 meme title <= 60 chars, never the streamer's name", "beat": <second the weird thing happens>,
 "cuts": [[start, end], ...]}}"""


def sheet(src, length, out, every=None, big=False):
    """Timestamped contact sheet of the whole context, so the editor SEES what happens (19 Nov: transcript-only
    picks kept failing the context gate with 'payoff not visible').
    big (jank, 25 Nov): a ragdoll/glitch lasts 1-3 s and is small on screen, and one 8x6 sheet is downscaled to
    ~200 px per frame for the model -> TWO 4x8 sheets (64 frames, ~2.5 s apart), each frame ~2x as large.
    Returns one path, or a list of two paths when big."""
    font = os.path.join(HERE, "fonts", next(f for f in sorted(os.listdir(os.path.join(HERE, "fonts")))
                                            if f.lower().endswith((".ttf", ".otf"))))

    def one(t0, span, every, tile, dst):
        vf = (f"fps=1/{every:.2f},scale=384:216,drawtext=fontfile='{font}':text='%{{eif\\:t+{t0 + every / 2:.2f}\\:d}}s':"
              f"x=6:y=6:fontsize=30:fontcolor=yellow:box=1:boxcolor=black@0.7,tile={tile}")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t0 + every / 2:.2f}", "-t", f"{span:.2f}", "-i", src,
                        "-vf", vf, "-frames:v", "1", "-q:v", "4", dst], check=True)
        return dst

    if big:
        every = max(2.0, length / 64)
        half = 32 * every
        base = os.path.splitext(out)[0]
        return [one(0.0, half, every, "4x8", base + "_1.jpg"),
                one(half, max(every, length - half), every, "4x8", base + "_2.jpg")]
    every = every or max(5.0, length / 48)
    return one(0.0, length, every, "8x6", out)


def story_range(search=False, game_only=False):
    """30 Nov (Nov Studio: Shorts Feed winners ran 44.5 s at 30.7% AVP): story totals follow the format's length caps
    (config formats.<format>.boundary over boundary), like every other clip. feed_short: 16-32 s, aim 24. Gameplay-only
    (easter_egg): 15-30 s. A context inside a searched mission (search_boost): search_mission, 28-48 s, aim 36.
    -> (min, max, aim). Old 28-58 s if the config can't be read."""
    try:
        import clipcfg
        b = dict(clipcfg.get("boundary"))
        fmt = "search_mission" if search else "easter_egg" if game_only else "feed_short"
        b.update((clipcfg.get("formats").get(fmt) or {}).get("boundary") or {})
        aim, hi = float(b["target_len"]), float(b["final_max"])
        return max(15.0, aim - 8.0), hi, aim
    except Exception:
        return STORY_MIN, STORY_MAX, (STORY_MIN + STORY_MAX) / 2


def pick(words, clips, peaks, length, who, lang, img=None, jank=False, hint=None, talk=None, search=False,
         game_only=False):
    from llm import ask, claude_lean
    tr = "\n".join(f"{a:6.1f}-{b:6.1f}: {t}" for a, b, t in lines(words))
    cl = "\n".join(f"{c['_t']:6.1f}s  {c['view_count']:>6} views  {c['title']!r}" for c in clips)
    smin, smax, aim = (JANK_MIN, JANK_MAX, JANK_MAX) if jank else story_range(search, game_only)
    p = (JANK_PROMPT if jank else PROMPT).format(
        L=length, who=who, lang=lang, clips=cl or "(none)", peaks=peaks, tr=tr[:14000] or "(no speech)",
        smin=smin, smax=smax, aim=aim)
    try:
        import clipcfg
        p = clipcfg.pronoun_note(who) + p
    except Exception:
        pass
    if not jank and talk:
        p = p.replace("Reply with ONLY JSON:", f"HINT: around {talk[0]}s {who} says '{talk[1]}', maybe recognizing a GTA 6 "
                      "trailer scene. If a cutscene there matches a trailer shot, centre the cut on that recognition (the "
                      "reaction is the content). Never an ending, a death or a big story reveal. Skip the hint if it "
                      "is not that.\n\nReply with ONLY JSON:")
    if jank and hint not in (None, "", "null"):
        p = p.replace("Reply with ONLY JSON:", f"HINT: another editor saw the game do something weird around {hint}s. "
                      "Check it on the frames; skip if it isn't really there.\n\nReply with ONLY JSON:")

    def ok(out):
        try:
            d = json.loads(re.search(r"\{.*\}", out, re.S).group(0))
            return bool(d.get("skip")) or len(d.get("cuts") or []) >= (1 if jank else 2)
        except Exception:
            return False

    out = None
    if img:  # editor with eyes: Haiku reads the contact sheet; text-only GLM/Haiku is the fallback
        imgs = img if isinstance(img, list) else [img]
        look = (f"CONTACT SHEETS: read BOTH images {imgs[0]} and {imgs[1]} (64 frames in order, the second sheet "
                "continues the first; left->right, top->bottom, each labelled with its second in this stretch). "
                if len(imgs) > 1 else f"CONTACT SHEET: read the image {imgs[0]} (48 frames left->right, top->bottom, "
                "each labelled with its second in this stretch). ")
        pv = p.replace("Reply with ONLY JSON:", look + ("Only pick a jank event you can SEE on the frames "
                       "(physics, ragdoll, impossible vehicle, weird NPC, glitch). " if jank else "") + "Only build a story whose payoff you can SEE on "
                       "the frames (fight, crash, death, chase, fail, reveal) or a loud reaction to something visible; "
                       "avoid menus, maps, loading and full-screen camera talk. Cut times must match what is on screen."
                       "\n\nReply with ONLY JSON:")
        try:
            o = claude_lean(pv, "haiku", cwd=os.path.dirname(imgs[0]), timeout=240)
            if ok(o):
                out, who_ = o, "haiku+sheet"
        except Exception as e:
            log(f"sheet editor failed ({str(e)[:120]}), text-only fallback")
    if out is None:
        out, who_ = ask(p, timeout=180, ok=ok)
    d = json.loads(re.search(r"\{.*\}", out, re.S).group(0))
    d["backend"] = who_
    return d


def clean_cuts(cuts, words, length, cap=STORY_MAX):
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
    while sum(b - a for a, b in out) > cap and len(out) > 1:  # cap: drop setup from the front first
        a, b = out[0]
        over = sum(b - a for a, b in out) - cap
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
    """Edit one context. Returns the list of clips made (0-2): the context's own lane (story or jank) and, for a
    story context, a JANK SWEEP of the same footage when something says the game itself got weird (25 Nov, owner:
    find jank from the video itself, not only from viewer clip titles)."""
    login = v["user_login"].lower()
    key = f"{v['id']}:{g['lo']}"
    wdir = os.path.join(OUT, login)
    os.makedirs(wdir, exist_ok=True)
    url = f"https://www.twitch.tv/videos/{v['id']}"
    log(f"[{login}] context {k}: {g['lo']}-{g['hi']}s ({len(g['clips'])} viewer clips, top {g['top']['view_count']} "
        f"views {g['top']['title']!r})")
    tmp = tempfile.mkdtemp(prefix="story_", dir=wdir)
    made = []
    try:
        src = download(url, g["lo"], g["hi"], os.path.join(tmp, "ctx.mp4"))
        if not src:
            mark(key, status="download_failed")
            return made
        length = 0.0
        for fargs in (["-show_entries", "format=duration"], ["-select_streams", "v:0", "-show_entries", "stream=duration"]):
            for ln in sh(["ffprobe", "-v", "error", *fargs, "-of", "csv=p=0", src]).strip().splitlines():
                try:
                    val = float(ln.strip())
                    if val > 0:
                        length = val
                        break
                except ValueError:
                    pass
            if length > 0:
                break
        if length <= 0:
            mark(key, status="bad_duration")
            return made
        from render_seam import transcribe
        words = transcribe(src, 0, length, tmp)
        for c in g["clips"]:
            c["_t"] = round(c["vod_offset"] - g["lo"], 1)
        ctx = dict(v=v, g=g, a=a, login=login, key=key, wdir=wdir, url=url, tmp=tmp, src=src, length=length,
                   words=words, peaks=loud_peaks(src, length), lang="German" if login in GERMAN else "English")
        jk = g.get("lane") == "jank"
        res = edit(ctx, "jank" if jk else "story")
        if res.get("out"):
            made.append(res["out"])
        if not jk and sweep_on():
            why = sweep_why(g, words, res.get("d") or {})
            if why:
                log(f"[{login}] 🔎 jank sweep ({why})")
                r2 = edit(ctx, "jank", hint=(res.get("d") or {}).get("jank_at"), avoid=res.get("cuts") if res.get("out") else None,
                          why=why)
                if r2.get("out"):
                    made.append(r2["out"])
        return made
    except Exception as e:
        log(f"[{login}] context failed: {e}")
        mark(key, status="error", why=str(e)[:200])
        return made
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        for d_ in [p for p in os.listdir(wdir) if p.startswith("seam_")]:
            shutil.rmtree(os.path.join(wdir, d_), ignore_errors=True)


# JANK SWEEP triggers. Words the streamer says when the GAME does something weird (Whisper transcript of the context).
JANK_TALK = re.compile(r"physics|glitch|\bbug(ged|gy)?\b|1[23] years|rockstar|t-?pose|floating|clipp(ed|ing) "
                       r"(through|in)|ragdoll|how did (that|this|he|she|it) (just )?happen|this game is (broken|so buggy)|"
                       r"what is (this|that) (npc|game)|\bnpcs? (is|are) (so )?(dumb|stupid|crazy|insane|broken)|"
                       r"why is (it|he|she|that|the car) (flying|floating|stuck)|game is broken", re.I)


def sweep_on():
    return bool(farm_cfg().get("jank_sweep", True))


def sweep_why(g, words, d):
    """Why the story footage deserves a jank look ('' = no reason; saves the extra editor call)."""
    if d.get("jank_at") not in (None, "", "null"):
        return f"story editor saw game jank at {d['jank_at']}s"
    said = " ".join(w["w"] for w in words)
    m = JANK_TALK.search(said)
    if m:
        return f"streamer said '{m.group(0)}'"
    t = next((c["title"] for c in g["clips"] if JANK.search(c["title"]) and not THIRST.search(c["title"])
              and not nsfw(c["title"])), None)
    if t:
        return f"viewer clip '{t}'"
    return ""


def edit(ctx, lane, hint=None, avoid=None, why=""):
    """Pick + cut + render one clip of `lane` from the downloaded context. -> {"out", "d", "cuts"}."""
    v, g, a, login, key, wdir, url, tmp, src, length, words = (ctx[x] for x in (
        "v", "g", "a", "login", "key", "wdir", "url", "tmp", "src", "length", "words"))
    jk = lane == "jank"
    sweep = jk and g.get("lane") != "jank"
    # the sweep marks under its own key (key + ":jank"): overwriting the story clip's entry would lose its ok state
    st = (lambda **kw: mark(key + ":jank", lane="jank", sweep=True, **kw)) if sweep else (lambda **kw: mark(key, **kw))
    tag = f"{v['id']}_{g['lo'] // 3600}h{g['lo'] % 3600 // 60:02d}m_{time.strftime('%d%H%M')}"  # unique: review.py keys verdicts by file name
    try:
        # jank: a ragdoll / glitch lasts 1-3 s and is small on screen -> denser, bigger frames (25 Nov tests:
        # the editor skipped with 'too small to confirm a physics break')
        img = sheet(src, length, os.path.join(tmp, "sheet_jk.jpg" if jk else "sheet.jpg"), big=jk)
    except Exception as e:
        log(f"contact sheet failed: {e}")
        img = None
    talk = None if jk else trailer_talk(words)
    if talk:
        log(f"[{login}] 🎬 trailer talk at {talk[0]}s: '{talk[1]}'")
    searched = bool(g.get("search")) and not jk   # inside a mission people search (search_boost): longer payoff
    d = pick(words, g["clips"], ctx["peaks"], length, v["user_name"], ctx["lang"], img, jank=jk, hint=hint, talk=talk,
             search=searched, game_only=bool(g.get("game_only")))
    if not d.get("skip") and nsfw(f"{d.get('story', '')} {d.get('title', '')}"):
        d["skip"] = f"NSFW context: {d.get('story', '')[:160]}"
    if d.get("skip"):
        log(f"[{login}] ⏭ {'jank sweep' if sweep else 'editor'} skipped context: {d['skip']}")
        st(status="skip", why=d["skip"])
        return {"d": d}
    cuts = clean_cuts(d["cuts"], words, length,
                      cap=JANK_MAX if jk else story_range(searched, bool(g.get("game_only")))[1])
    dur = sum(b - a_ for a_, b in cuts)
    log(f"[{login}] {d.get('angle')} via {d['backend']}: {d.get('story')}\n    title: {d.get('title')}\n    "
        f"cuts: {' '.join(f'{a_:.1f}-{b:.1f}' for a_, b in cuts)} = {dur:.1f}s")
    if dur < (JANK_MIN - 1 if jk else 12) or not cuts:
        st(status="too_short", dur=dur)
        return {"d": d}
    if avoid and dur and sum(max(0.0, min(b, b2) - max(a_, a2)) for a_, b in cuts for a2, b2 in avoid) > 0.5 * dur:
        log(f"[{login}] ⏭ jank sweep: same moment as the story clip just made")
        st(status="dup_of_story")
        return {"d": d}
    # FACE PER CUT (19 Nov review: Monte switches full-screen cam <-> tiny corner cam, story cuts lost his face
    # -> LAYOUT fail). One box for the whole story; cuts without a face in it are dropped.
    import facecam
    beat_raw = float(d.get("beat") or cuts[-1][1] - 3)
    go = bool(g.get("game_only")) or jk  # jank = always gameplay only
    if go:  # GAME-ONLY (24 Nov): no facecam on purpose; only drop cuts where the streamer's face fills the screen
        keep = [c_ for c_ in cuts if big_faces(list(facecam.frames(src, n=4, t0=c_[0], t1=c_[1]))) < 2]
        kept = sum(b - a_ for a_, b in keep)
        if kept < (max(JANK_MIN - 1, 0.8 * dur) if jk else max(15, 0.65 * dur)) or \
                not any(a_ - 1 <= beat_raw <= b + 1 for a_, b in keep):
            st(status="no_game", why=f"gameplay kept {kept:.0f}/{dur:.0f}s")
            return {"d": d}
        cuts, dur = keep, kept
    fc = {"rect": "none", "how": "game-only"} if go else facecam.check_cam(src, cuts[0][0], cuts[-1][1], None, login, n=12, need=5)
    cam = fc["rect"]
    if not cam:
        log(f"[{login}] ⏭ no steady facecam in this context ({fc['how']})")
        st(status="no_face", why=fc["how"])
        return {"d": d}
    keep = [] if not go else list(cuts)
    for c_ in ([] if go else cuts):
        imgs = list(facecam.frames(src, n=4, t0=c_[0], t1=c_[1]))
        if facecam.face_frames(imgs, cam) >= 2 and big_faces(imgs) < 2:
            keep.append(c_)
    kept = sum(b - a_ for a_, b in keep)
    if len(keep) < len(cuts):
        log(f"[{login}] face check: kept {len(keep)}/{len(cuts)} cuts ({kept:.0f}/{dur:.0f}s)")
    if kept < (JANK_MIN - 1 if jk else max(15, 0.65 * dur)) or not any(a_ - 1 <= beat_raw <= b + 1 for a_, b in keep):
        log(f"[{login}] ⏭ facecam missing over the story or the payoff (scene switches)")
        st(status="no_face", why=f"kept {kept:.0f}/{dur:.0f}s")
        return {"d": d}
    cuts, dur = keep, kept
    if a.dry:
        return {"d": d}
    story = concat(src, cuts, os.path.join(tmp, "jank.mp4" if jk else "story.mp4"))
    beat = remap(beat_raw, cuts)
    out = os.path.join(wdir, f"{tag}{'_jk' if jk else '_go' if go else ''}.mp4")  # perf.py 'format': _jk jank, _go game-only
    cx = (("JANK clip: GTA 6 itself is the joke (physics/NPC/glitch), gameplay only. " if jk else "") +
          f"Edited story from the VOD ({len(cuts)} cuts of one context): {d.get('story', '')} "
          f"Viewer clip titles: " + "; ".join(c["title"] for c in g["clips"][:6]))
    cmd = [PY, os.path.join(HERE, "render_seam.py"), story, "--cam", "none" if go else ",".join(map(str, cam)), "--start", "0",
           "--len", f"{dur:.2f}", "--type", "auto", "--hint", "game", "--spike", f"{beat:.1f}", "--keep-cut",
           "--streamer", login, "--link", f"twitch.tv/{login}", "--context", cx[:900], "--out", out,
           "--kit", os.path.splitext(out)[0] + ".kit"]
    if go:
        cmd.append("--game-only")
    if jk:
        cmd.append("--meme")
    elif searched and not go:
        cmd += ["--format", "search_mission"]  # 30 Nov: 3 s mission-name stamp for search clickers
    if g.get("ending"):
        cmd.append("--ending")
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        why_ = ((r.stderr or "").strip().splitlines() or ["?"])[-1]
        log(f"[{login}] {'⏭ context gate skipped it' if r.returncode == 3 else 'render failed'}: {why_[:220]}")
        st(status="gate" if r.returncode == 3 else "render_failed", why=why_[:300])
        return {"d": d}
    hook = next((ln[8:] for ln in r.stdout.splitlines() if ln.startswith("banner: ")), "")
    views = sum(c["view_count"] for c in g["clips"])
    rec = {"vod": url, "channel": login, "at": tag, "file": out, "type": "story", "source": "vod_story",
           "lane": "jank" if jk else "story", "sweep": why or None,
           "cuts": cuts, "story": d.get("story"), "angle": d.get("angle"), "hook": hook,
           "score": min(95, 60 + int(10 * (len(str(views)) - 1))), "views": views,
           "clip_titles": [c["title"] for c in g["clips"][:8]], "moment": time.time(), "ready": time.time()}
    with open(LOG, "a") as f:
        f.write(json.dumps(rec) + "\n")
    st(status="ok", file=out)
    log(f"[{login}] ✅ {out} ({dur:.0f}s, {len(cuts)} cuts)")
    return {"out": out, "d": d, "cuts": cuts}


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
        for g in gs:
            g["lane"] = "jank" if a.jank else "story"
        return [o for k, g in enumerate(gs, 1) for o in do_context(v, g, k, a)]
    los = [int(k.split(":")[1]) for k in done if k.startswith(f"{v['id']}:")]
    gs = [g for g in contexts(h, v, a.contexts + 4)
          if a.force or not any(abs(g["lo"] - lo) <= 120 for lo in los)][: a.contexts]  # clip offsets drift a bit
    for g in gs:
        g["lane"] = "jank" if a.jank or is_jank(g) else "story"
    log(f"[{v['user_login']}] VOD {v['id']} ({v['duration']}): {len(gs)} contexts to edit")
    return [o for k, g in enumerate(gs, 1) for o in do_context(v, g, k, a)]


# FARM (owner, 24 Nov): a finished 50-80 h playthrough holds hundreds of clip-worthy stretches, not 4 per VOD.
# Rank every context of every GTA archive VOD of the given streamers, round-robin across streamers (publish.py
# allows max 3 in a row from one streamer), and edit them one by one down to a viewer-clip view floor.
# Story-ending stretches are skipped up front: review.py FAILs big story spoilers anyway (wasted download+LLM).
import clipcfg  # noqa: E402  (story_focus: endings)
SPOILER = re.compile(r"\bend(ing|ed)?\b|final(e| mission| boss)|credits|last mission|beat(s|ing)? (the )?(game|gta)|"
                     r"\bdies\b|\bdeath of\b|betray|plot twist|spoiler", re.I)


# 29 Nov (owner, config cutscene_reactions): viewer clips saying he recognized a GTA 6 trailer scene (the Breakfast
# Run kind of nostalgia reaction). Ranking only: moment.py still holds cutscene-led renders for the owner.
TRAILER = re.compile(r"\b(trailer( ?[12])?|nostalgi\w*|chills|goosebumps|been waiting|years for this|childhood|"
                     r"tommy vercetti|the og|recreat\w*)\b", re.I)


# 29 Nov: viewer-clip titles almost never say it (3 of ~11k for the 12 women streamers), so also listen to the
# streamer: words she says when a cutscene matches a trailer shot. Hint only: the editor and moment.py still decide.
TRAILER_TALK = re.compile(r"\b(the trailer|from the trailer|in the trailer|trailer (one|two|1|2)|chills|goosebumps|"
                          r"nostalgi\w*|(been|was) waiting (for this|years)|years for this|childhood|"
                          r"i remember (this|that)|this is (it|the scene)|it'?s the scene)\b", re.I)


def trailer_talk(words):
    """(seconds, phrase) of the first trailer-recognition line in the context transcript, or None."""
    if not _cutscene_cfg().get("enabled"):
        return None
    for i, w in enumerate(words):
        line = " ".join(x["w"] for x in words[i:i + 6])
        m = TRAILER_TALK.match(line)
        if m:
            return round(float(w["s"]), 1), m.group(0)
    return None


def _cutscene_cfg():
    try:
        import clipcfg
        return clipcfg.get("cutscene_reactions") or {}
    except Exception:
        return {}


def nostalgia_boost():
    return float(_cutscene_cfg().get("boost", 10))


def nostalgia(g):
    return bool(_cutscene_cfg().get("enabled")) and any(TRAILER.search(c.get("title") or "") for c in g.get("clips", []))


FARM_CFG = os.path.join(OUT, "farm.json")  # edit live: add streamers the day after they finish the story
FARM_DEFAULT = {"logins": ["jasontheween", "lacy", "xqc"], "min_views": 20, "floors": {"jasontheween": 10},
                "exclude": ["kaicenat"], "buffer": 24, "hours": "00:00-24:00", "since": "2026-11-18",
                "jank_share": 0.0, "jank_sweep": False}
# 25 Nov: VOD is the main source now (big streamers done with live GTA 6): farm all day at nice 15, buffer 24.


def farm_cfg():
    if not os.path.exists(FARM_CFG):
        os.makedirs(OUT, exist_ok=True)
        json.dump(FARM_DEFAULT, open(FARM_CFG, "w"), indent=1)
    try:
        return {**FARM_DEFAULT, **json.load(open(FARM_CFG))}
    except ValueError:
        return dict(FARM_DEFAULT)


def streamer_weights():
    """Our own results decide how often a streamer's VOD stretches come up (research/VOD-POSTING-PLAN.md §3):
    weight = perf.py lift on the EN channel (n >= 3 settled posts), clamped 0.3-3; untested = 1.
    A streamer the perf lessons already punish (+20 score bar) gets 0 = not farmed."""
    w = {}
    try:
        rows = json.load(open(os.path.join(ROOT, "output", "perf", "report.json")))["platforms"]["youtube_en"]["tables"]["streamer"]
        for r in rows:
            if r["n"] >= 3:
                w[r["value"].lower()] = max(0.3, min(3.0, r["lift"]))
    except (OSError, ValueError, KeyError):
        pass
    # owner/market overrides in farm.json "weights" first, then perf.py >= +20 saturation penalties still enforce 0.0
    w.update({k.lower(): float(v) for k, v in (farm_cfg().get("weights") or {}).items()})
    try:
        import clipcfg
        for k, v in (clipcfg.get("perf").get("streamer_adjust") or {}).items():
            if v >= 20:
                w[k.lower()] = 0.0
    except Exception:
        pass
    return w


THIRST = re.compile(r"shower|jiggle|twerk|\bbbl\b|booty|thirst|cake|bikini|onlyfans|\bass\b|boobs?|titties|strip", re.I)


def is_jank(g):
    """A context whose viewers clipped the GAME being weird (JANK words in a clip title worth >= 1/4 of the top
    clip's views), never a thirst/NSFW clip ('jiggle physics')."""
    if not g.get("clips"):
        return False
    top = max(c["view_count"] for c in g["clips"])
    return any(JANK.search(c["title"]) and not THIRST.search(c["title"]) and not nsfw(c["title"])
               and c["view_count"] * 4 >= top for c in g["clips"])


def mix_lanes(q, share):
    """Keep each lane's order; jank contexts take `share` of the slots (stride, like the streamer round-robin)."""
    if share <= 0:
        return [g for g in q if g.get("lane") != "jank"]
    jk, st = [g for g in q if g.get("lane") == "jank"], [g for g in q if g.get("lane") != "jank"]
    out, nj = [], 0
    while jk or st:
        if jk and (not st or nj < share * (len(out) + 1)):
            out.append(jk.pop(0))
            nj += 1
        else:
            out.append(st.pop(0))
    return out


def search_boost(g):
    """27 Nov (Studio): our top Short got 98% of its views from people searching the mission name. Viewers often title
    their Twitch clips with it: a context whose viewer clips name a mission (pipeline/missionhunt.py, the searchname
    rules: generic names like 'Pool Boy' don't count from text) gets that mission's search_boost.
    Measured 27 Nov on 140 cached VODs: 3 of 66,242 viewer clips qualify, so this rarely fires. The OCR mission
    hunter (pipeline/missionscan.py, service missionscan) reads the mission title card on screen instead; a context
    inside a span it found gets that mission's boost too. -> (points, mission) or (0, '')."""
    best = (0, "")
    try:
        import missionhunt
        hits = missionhunt.hunt(g.get("clips", []))
        top = max(hits, key=lambda r: r["boost"], default=None)
        if top and top["boost"]:
            best = (top["boost"], top["term"])
    except Exception:
        pass
    try:
        import missionscan
        pts, term = missionscan.boost_at((g.get("v") or {}).get("id"), g["lo"], g["hi"])
        if pts > best[0]:
            best = (pts, term)
    except Exception:
        pass
    return best


def farm_queue(h, logins, since, min_views, floors=None, exclude=()):
    weights = streamer_weights()
    logins = [l for l in logins if l not in exclude and weights.get(l, 1.0) > 0]
    ids = h.user_ids(logins)
    per = {}
    for l in logins:
        if l not in ids:
            log(f"[farm] {l}: no Twitch id, skipped")
            continue
        # 24 Nov: the game comes from the viewer clips' game tag, not the VOD title (CaseOh: "🟨LOSING MY MIND🟨")
        vs = [v for v in h.get("videos", user_id=ids[l], type="archive", first=40)["data"] if v["created_at"] >= since]
        gid = gta_game_id(h)
        gs = []
        for v in vs:
            for g in contexts(h, v, 9999, max_clips=2000, game_id=gid):
                if g["top"]["view_count"] < (floors or {}).get(l, min_views):
                    continue
                ending = any(clipcfg.is_ending(c["title"]) for c in g["clips"])
                if not ending and any(SPOILER.search(c["title"]) for c in g["clips"]):
                    continue
                if THIRST.search(g["top"]["title"]):  # body/shower stretches: the NSFW gates kill them after the download
                    continue
                g["v"] = v
                g["game_only"] = l in set(farm_cfg().get("game_only") or [])
                g["lane"] = "jank" if is_jank(g) else "story"
                pts, term = search_boost(g)
                if pts:   # 27 Nov: a mission people search for ranks this stretch up (Breakfast Run +15 -> x2.5)
                    g["score"], g["search"] = g["score"] * (1 + pts / 10), term
                if nostalgia(g):  # 29 Nov (owner): he recognizes a trailer scene -> x(1 + boost/10), manual hold later
                    g["score"], g["nostalgia"] = g["score"] * (1 + nostalgia_boost() / 10), True
                if ending:  # 20 Dec (owner): players reached the ending; rendered but held for the owner
                    g["score"], g["ending"], g["lane"] = g["score"] * (1 + clipcfg.ending_boost() / 10), True, "story"
                gs.append(g)
        gs.sort(key=lambda g: -g["score"])
        per[l] = gs
        log(f"[farm] {l}: {len(vs)} VODs, {len(gs)} contexts >= {(floors or {}).get(l, min_views)} views, "
            f"weight {weights.get(l, 1.0):.1f}")
    # weighted round-robin (stride): a weight-3 streamer comes up 3x as often; each list stays peaks-first
    order, idx, pas = [], {l: 0 for l in per}, {l: 0.0 for l in per}
    while True:
        live_ = [l for l in per if idx[l] < len(per[l])]
        if not live_:
            return order
        l = min(live_, key=lambda x: (pas[x], -weights.get(x, 1.0)))
        order.append(per[l][idx[l]])
        idx[l] += 1
        pas[l] += 1.0 / max(weights.get(l, 1.0), 0.05)


def buffer_count():
    """VOD story clips that wait to be posted: rendered < 60 h ago, not posted on EN, not failed in review."""
    try:
        import publish
        done, failed = set(publish.posted()), publish.review_failed()
    except Exception:
        done, failed = set(), set()
    n = 0
    for ln in open(LOG) if os.path.exists(LOG) else []:
        try:
            c = json.loads(ln)
        except ValueError:
            continue
        f = c.get("file") or ""
        if (c.get("source") == "vod_story" and os.path.exists(f) and f not in done and f not in failed
                and time.time() - os.path.getmtime(f) < 60 * 3600):
            n += 1
    return n


def hms(t):
    return f"{t // 3600}h{t % 3600 // 60:02d}m{t % 60:02d}s"


def write_plan(q, logins, a):
    rows = [{"rank": n, "login": g["v"]["user_login"].lower(), "vod": g["v"]["id"], "vod_title": g["v"]["title"],
             "day": g["v"]["created_at"][:10], "lo": g["lo"], "hi": g["hi"], "score": round(g["score"]),
             "top_views": g["top"]["view_count"], "n_clips": len(g["clips"]), "lane": g.get("lane", "story"),
             "titles": [c["title"] for c in sorted(g["clips"], key=lambda c: -c["view_count"])[:5]],
             "url": f"https://www.twitch.tv/videos/{g['v']['id']}?t={hms(g['lo'])}"}
            for n, g in enumerate(q, 1)]
    json.dump(rows, open(os.path.join(OUT, "farm-plan.json"), "w"), indent=1, ensure_ascii=False)
    tiers = [(1000, "A (>=1000 views)"), (100, "B (100-999)"), (a.min_views, f"C ({a.min_views}-99)")]
    md = [f"# Farm plan ({time.strftime('%Y-%m-%d %H:%M')})", "",
          f"Story contexts from whole GTA 6 playthroughs, ranked by viewer-clip views, round-robin across streamers. "
          f"Story-ending stretches are left out (review FAILs spoilers). Nothing rendered. "
          f"Run: `vodstory.py farm {' '.join(logins)} --min-views {a.min_views} [--limit N]`", "",
          "| streamer | contexts | " + " | ".join(t for _, t in tiers) + " |", "|---|---|" + "---|" * len(tiers)]
    for l in logins:
        mine = [r for r in rows if r["login"] == l]
        cnt, prev = [], 10 ** 12
        for lo, _ in tiers:
            cnt.append(sum(lo <= r["top_views"] < prev for r in mine))
            prev = lo
        md.append(f"| {l} | {len(mine)} | " + " | ".join(map(str, cnt)) + " |")
    md += ["", f"Total {len(rows)} contexts. At ~96 s each that is ~{len(rows) * 96 / 3600:.0f} h of background "
           f"compute; at the story pass's ~20 % yield about {len(rows) // 5} clips.", ""]
    for l in logins:
        mine = [r for r in rows if r["login"] == l]
        md += [f"## {l} ({len(mine)})", "", "| # | day | at | views | clips | viewer clip titles |", "|---|---|---|---|---|---|"]
        for r in mine[: a.plan_top]:
            t = " · ".join(x.replace("|", "/")[:40] for x in r["titles"][:3])
            md.append(f"| {r['rank']} | {r['day'][5:]} | [{hms(r['lo'])}]({r['url']}) | {r['top_views']} | {r['n_clips']} | {t} |")
        if len(mine) > a.plan_top:
            md.append(f"| | | | | | …{len(mine) - a.plan_top} more in farm-plan.json |")
        md.append("")
    p = os.path.join(ROOT, "research", "FARM-PLAN.md")
    open(p, "w").write("\n".join(md))
    log(f"[farm] plan written: {p} + output/vod/stories/farm-plan.json")
    return []


def farm(h, a):
    logins = [l.lower() for l in a.logins]
    lock = os.path.join(OUT, "run.lock")
    cfg = farm_cfg()
    q = farm_queue(h, logins, a.since, a.min_views, cfg.get("floors"), cfg.get("exclude", []))
    done = done_keys()
    los = {}
    for kk in done:
        vid, lo = kk.split(":")[0], kk.split(":")[1]  # a jank-sweep key is "vid:lo:jank": same context, still done
        los.setdefault(vid, []).append(int(lo))
    q = [g for g in q if not any(abs(g["lo"] - lo) <= 120 for lo in los.get(g["v"]["id"], []))]
    q = mix_lanes(q, float(a.jank_share if a.jank_share is not None else cfg.get("jank_share", 0.25)))
    log(f"[farm] {len(q)} contexts to edit ({sum(g.get('lane') == 'jank' for g in q)} jank)" + (f" (stopping after {a.limit})" if a.limit else ""))
    if a.plan:  # plan only: no download, no LLM, no render -> farm-plan.json + FARM-PLAN.md
        return write_plan(q, logins, a)
    made = []
    for n, g in enumerate(q[: a.limit or None], 1):
        if a.buffer and (b := buffer_count()) >= a.buffer:
            log(f"[farm] buffer full ({b} VOD clips waiting to post), stopping")
            break
        if a.farm_hours and not in_hours(a.farm_hours):
            log(f"[farm] outside farm hours {a.farm_hours}, stopping")
            break
        while True:  # yield to the `stories` watcher / other vodstory runs between contexts
            try:
                p = int(open(lock).read())
                if p != os.getpid():
                    os.kill(p, 0)
                    time.sleep(30)
                    continue
            except (OSError, ValueError):
                pass
            break
        open(lock, "w").write(str(os.getpid()))
        try:
            o = do_context(g["v"], g, n, a)
        except Exception as e:  # one bad context must not end a day-long farm
            log(f"[farm] context failed: {e}")
            mark(f"{g['v']['id']}:{g['lo']}", status="error", why=str(e)[:200])
            o = []
        finally:
            try:
                os.remove(lock)
            except OSError:
                pass
        if o:
            made += o
            log(f"[farm] {len(made)} made / {n} tried")
    log(f"[farm] finished: {len(made)} story clips from {min(len(q), a.limit or len(q))} contexts")
    return made


def in_hours(span):
    from zoneinfo import ZoneInfo
    a_, b_ = ((int(x.split(":")[0]) * 60 + int(x.split(":")[1])) for x in span.split("-"))
    t = dt.datetime.now(ZoneInfo("Europe/Berlin"))
    m = t.hour * 60 + t.minute
    return a_ <= m < b_ if a_ <= b_ else (m >= a_ or m < b_)


def farm_watch():
    """launch.sh service "farm": inside farm hours (default all day since 25 Nov; was 03-09) top the VOD buffer up
    to `buffer` clips from farm.json's streamers. Re-reads farm.json every pass."""
    while True:
        cfg = farm_cfg()
        if in_hours(cfg["hours"]) and buffer_count() < cfg["buffer"]:
            r = subprocess.run([sys.executable, os.path.abspath(__file__), "farm", *cfg["logins"],
                                "--since", cfg["since"], "--min-views", str(cfg["min_views"]),
                                "--buffer", str(cfg["buffer"]), "--farm-hours", cfg["hours"]])
            log(f"[farm] pass finished (exit {r.returncode})")
        time.sleep(15 * 60)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["ended", "vod", "watch", "farm", "farm-watch"])
    ap.add_argument("logins", nargs="*", help="farm: Twitch logins whose whole playthrough to farm")
    ap.add_argument("--since", default="2026-11-18", help="farm: only archives created on/after this date")
    ap.add_argument("--min-views", type=int, default=20, help="farm: skip contexts whose best viewer clip has fewer")
    ap.add_argument("--limit", type=int, default=0, help="farm: stop after N contexts (0 = all)")
    ap.add_argument("--buffer", type=int, default=0, help="farm: stop once N VOD clips wait to be posted")
    ap.add_argument("--farm-hours", default="", help="farm: only work inside this Berlin span, e.g. 03:00-09:00")
    ap.add_argument("--plan", action="store_true", help="farm: only rank + write research/FARM-PLAN.md, edit nothing")
    ap.add_argument("--jank-share", type=float, default=None, help="farm: share of slots for jank contexts "
                    "(default farm.json jank_share 0.25; 1 = jank only, 0 = none)")
    ap.add_argument("--plan-top", type=int, default=40, help="farm --plan: rows per streamer in the markdown")
    ap.add_argument("--every", type=float, default=20, help="watch: minutes between checks")
    ap.add_argument("vid", nargs="?")
    ap.add_argument("--contexts", type=int, default=4, help="stories per VOD")
    ap.add_argument("--hours", type=float, default=36)
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--jank", action="store_true", help="vod: edit every context as a jank clip (one event, --meme)")
    ap.add_argument("--window", default="", help="vod: explicit contexts lo-hi[,lo-hi] in VOD seconds")
    a = ap.parse_args()
    if a.cmd == "vod" and not a.vid and a.logins:  # `vod 123`: the greedy logins list swallows the id
        a.vid = a.logins[0]
    if a.cmd == "farm-watch":
        return farm_watch()
    if a.cmd == "farm":
        if not a.logins:
            ap.error("farm needs Twitch logins, e.g. farm kaicenat xqc")
        os.makedirs(OUT, exist_ok=True)
        for m in farm(Helix(), a):
            print(m)
        return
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
                try:  # continuity: nobody worth clipping live -> farm recent VODs of the watchlist
                    import clipcfg
                    c = clipcfg.get("backlog")
                    logins, why = backlog_due(Helix())
                    if logins:
                        since = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=c["days"])).strftime("%Y-%m-%d")
                        log(f"backlog: {why} -> farming {c['per_pass']} VOD contexts ({', '.join(logins)})")
                        subprocess.run([sys.executable, os.path.abspath(__file__), "farm", *logins, "--since", since,
                                        "--min-views", str(c["min_views"]), "--limit", str(c["per_pass"])])
                    else:
                        log(f"backlog: not needed ({why})")
                except Exception as e:
                    log(f"backlog check failed: {e}")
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
