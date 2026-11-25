#!/usr/bin/env python3
"""Mission cards: which story mission a streamer is in, read off the screen (Apple Vision OCR).

25 Nov (owner: "use search to our advantage"): our top Short got 98% of its views from people searching the
mission name ('gta 6 breakfast run'). The mission title card shows only at the START of a mission, minutes before
most clips, so the clip's own frames rarely contain it. This module remembers it:

  The card is PINK text BOTTOM-RIGHT for ~2 s (colour from the OCR tool; white menu hints like 'PHOTO S...' are not
  cards), usually half under the facecam ('BREAKFAST RUN' reads 'ST RUN'),
  shown together with the first objective line bottom-centre ('Go to Hank's Waffles'). Only the bottom 16% of the
  frame is read; a cut-off piece that fits exactly one mission name counts.
  LIVE  `missionwatch.py watch` (launch.sh service 'missions'): every finished 6 s buffer segment of each GTA channel
        (.buffer/<ch>/<epoch>.ts) at 1 fps -> start/end cards appended to output/live/missions/<streamer>.jsonl.
  VOD   vod_lookup(url, t): one frame per 10 s over the last 25 min finds where objectives start, then ~18 s around
        the newest starts is downloaded and read at 2 fps; cached in output/live/missions/vod_<id>.json.
  USE   lookup(streamer, at) / vod_lookup(...) -> {'term', 'kind': 'mission', 'source': 'card', 'game'} for
        searchname.find(card=...). A MISSION PASSED / FAILED card after the start card ends it.

  python pipeline/missionwatch.py ocr IMG...               # raw OCR lines
  python pipeline/missionwatch.py scan VIDEO [--fps 2]      # every card / objective in a local video (testing)
  python pipeline/missionwatch.py vod URL SECONDS           # what the titler would get for a VOD clip
  python pipeline/missionwatch.py current STREAMER          # what a live clip right now would get
"""
import glob, json, os, re, subprocess, sys, tempfile, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
BIN = os.path.join(ROOT, "output", ".bin", "ocr")
SRC = os.path.join(ROOT, "tools", "ocr", "ocr.swift")
BUF = os.path.join(ROOT, ".buffer")
LOG = os.path.join(ROOT, "output", "live", "missions")
MAX_AGE = 25 * 60       # a mission card older than this no longer says where he is
END_RE = re.compile(r"\bmission (passed|failed|complete|completed)\b")


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def ocr_bin():
    if not os.path.exists(BIN) or os.path.getmtime(BIN) < os.path.getmtime(SRC):
        os.makedirs(os.path.dirname(BIN), exist_ok=True)
        subprocess.run(["swiftc", "-O", SRC, "-o", BIN], check=True, capture_output=True, timeout=600)
    return BIN


def ocr(paths):
    """-> {path: [ {text, conf, box}, ... ]}"""
    if not paths:
        return {}
    r = subprocess.run([ocr_bin(), *paths], capture_output=True, text=True, timeout=60 + 10 * len(paths))
    out = {}
    for ln in r.stdout.splitlines():
        try:
            d = json.loads(ln)
            out[d["file"]] = d.get("lines") or []
        except Exception:
            continue
    return out


def _sec(category=""):
    import searchname
    return searchname._section(category)


def _norm(t):
    import searchname
    return searchname._norm(t)


def _caps(t):
    letters = [c for c in t if c.isalpha()]
    return len(letters) >= 3 and sum(c.isupper() for c in letters) >= 0.85 * len(letters)


def _pink(l):
    """The mission card's letters are pink (Kai 253,197,226; Jason 206,110,137); menus/subtitles are white.
    Lines without colour (old OCR output) pass."""
    c = l.get("rgb")
    if not c:
        return True
    r, g, b = c[:3]
    return r >= 150 and r - g >= 40 and b - g >= 12


def card(lines, category=""):
    """OCR lines of one frame -> ('start', name) | ('end', name or '') | None.
    A title card is a line that IS the mission name (generic names too: a line saying only 'Gear Up' is a card, not
    dialogue). A distinctive name may sit inside a slightly longer line ('Mission: Breakfast Run')."""
    sec = _sec(category)
    if not sec:
        return None
    gen = {_norm(x) for x in sec.get("generic", [])}
    names = [(n, _norm(n)) for n in sec.get("missions", [])]
    allok = [l for l in lines if float(l.get("conf", 1)) >= 0.4]
    whole = " ".join(_norm(l.get("text", "")).strip() for l in allok)   # MISSION PASSED / FAILED: any colour
    # 25 Nov: a white pause-menu hint 'PHOTO S(HOOT)' read as the mission 'Photo Shoot' -> names must be pink
    good = [l for l in allok if _pink(l)]
    texts = [_norm(l.get("text", "")) for l in good]
    found = ""
    caps = [_caps(l.get("text", "")) for l in good]   # the card is ALL CAPS; subtitles/chat are mixed case
    for n, k in sorted(names, key=lambda x: -len(x[1])):
        ks = k.strip()
        for t, up in zip(texts, caps):
            ts = t.strip()
            if (ts == ks and (up or k not in gen)) or (k not in gen and k in t and len(ts) <= len(ks) + 14):
                found = n
                break
        if found:
            break
    if not found:   # 25 Nov: the card sits bottom-right, where most facecams are: 'BREAKFAST RUN' reads as 'ST RUN'
        for l, t, up in zip(good, texts, caps):
            x, y = (l.get("box") or [0, 0])[:2]
            frag = t.strip()
            # caps + a word break: 'ST RUN' yes; a subtitle word 'Jason' (-> 'Take Care of Jason') no
            if y < 0.85 or x < 0.5 or not up or " " not in frag or len(frag.replace(" ", "")) < 5:
                continue
            # a cut-off piece of exactly one mission name (the cam hides the rest)
            hits = {n for n, k in names if k.strip().endswith(frag) or k.strip().startswith(frag)}
            if len(hits) == 1:
                found = hits.pop()
                break
    if END_RE.search(whole):
        return ("end", found)
    return ("start", found) if found else None


def _append(streamer, rec):
    os.makedirs(LOG, exist_ok=True)
    with open(os.path.join(LOG, f"{streamer.lower()}.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")


def _hit(term, category=""):
    sec = _sec(category) or {}
    return {"term": term, "kind": "mission", "source": "card", "game": sec.get("game", "GTA 6")}


def _resolve(events, at, max_age=MAX_AGE):
    """events: [(t, kind, name)] -> the mission in progress at `at`, or ''."""
    cur = ""
    for t, kind, name in sorted(events):
        if t > at:
            break
        if at - t > max_age:
            continue
        if kind == "start":
            cur = name
        elif kind == "end" and (not name or name == cur):
            cur = ""
    return cur


def lookup(streamer, at=None, category=""):
    """Mission card seen on this streamer's live stream before `at` (epoch). {} if none."""
    at = at or time.time()
    p = os.path.join(LOG, f"{(streamer or '').lower()}.jsonl")
    ev = []
    try:
        for ln in open(p, encoding="utf-8"):
            d = json.loads(ln)
            ev.append((d["t"], d["kind"], d.get("term", "")))
    except (OSError, ValueError):
        return {}
    term = _resolve(ev, at)
    return _hit(term, category) if term else {}


def clip_time(path):
    """output/live/2026-11-19/jasontheween/134159(.kit/cut).mp4 -> (streamer, epoch of the moment) or (None, None)."""
    m = re.search(r"[/\\]live[/\\](\d{4}-\d{2}-\d{2})[/\\]([^/\\]+)[/\\](\d{6})", path or "")
    if not m:
        return None, None
    return m.group(2), time.mktime(time.strptime(m.group(1) + m.group(3), "%Y-%m-%d%H%M%S"))


# ---------- VOD ----------

def _vod_id(url):
    m = re.search(r"videos/(\d+)|[?&]v=([\w-]{11})|youtu\.be/([\w-]{11})", url or "")
    return next((g for g in (m.groups() if m else []) if g), re.sub(r"\W+", "_", url or "")[-40:])


def _direct(url):
    import vod
    r = vod.yt_dlp(["-g", "-f", "b[height<=1080]/bv*[height<=1080]/b"], url, timeout=90)
    return (r.stdout.strip().splitlines() or [""])[0] if r and r.returncode == 0 else ""


BAND = 0.16     # the bottom 16% of the frame: mission card (bottom-right) + first objective (bottom-centre)
BAND_VF = f"crop=iw:ih*{BAND}:0:ih*{1 - BAND},scale=1920:-2"


def _band_lines(lines):
    """OCR boxes of a bottom-band crop -> full-frame coordinates (so card()/objective() can use one geometry)."""
    out = []
    for l in lines:
        x, y, w, h = l.get("box") or [0, 0, 0, 0]
        out.append(dict(l, box=[x, 1 - BAND + y * BAND, w, h * BAND]))
    return out


def ocr_band(paths):
    return {p: _band_lines(ls) for p, ls in ocr(paths).items()}


def _frame(src, t, out):
    try:
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(t, 0):.1f}", "-i", src, "-frames:v", "1",
                        "-vf", BAND_VF, out], capture_output=True, timeout=90)
    except subprocess.TimeoutExpired:   # one slow HLS seek must not sink the whole lookup
        return None
    return out if os.path.exists(out) else None


def _frames(video, fps, out_dir):
    """Every 1/fps s of a local file -> bottom-band PNGs, sorted."""
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", video, "-vf", f"fps={fps},{BAND_VF}",
                    os.path.join(out_dir, "%05d.png")], capture_output=True, timeout=600)
    return sorted(glob.glob(os.path.join(out_dir, "*.png")))


def objective(lines):
    """The mission objective line ('Go to Hank's Waffles'): bottom centre, below the subtitles, not chat."""
    for l in lines:
        x, y, w, h = l.get("box") or [0, 0, 0, 0]
        t = (l.get("text") or "").strip()
        if y > 0.92 and 0.3 < x + w / 2 < 0.7 and 6 <= len(t) <= 48 and ":" not in t and re.search(r"[a-z]{3}", t):
            return t
    return ""


def _dense(url, s0, s1, category, tmp):
    """Download [s0, s1] of the VOD, read it at 2 fps -> [(second, kind, name)] for every card in it."""
    import vod
    clip = vod.download_section(url, s0, s1, os.path.join(tmp, f"d{int(s0)}.mp4"))
    if not clip:
        return []
    d = os.path.join(tmp, f"d{int(s0)}")
    os.makedirs(d, exist_ok=True)
    fs = _frames(clip, 2, d)
    got = ocr_band(fs)
    ev = []
    for i, f in enumerate(fs):
        c = card(got.get(f, []), category)
        if c and (c[0] == "end" or c[1]):
            ev.append((s0 + i / 2, c[0], c[1]))
    return ev


def _save(cp, cache):
    """Merge into what is on disk (another lookup on the same VOD may have written meanwhile), then atomic replace."""
    try:
        disk = json.load(open(cp))
    except (OSError, ValueError):
        disk = {}
    for k in ("coarse", "dense"):
        disk.setdefault(k, {}).update(cache.get(k, {}))
        cache[k] = disk[k]
    tmp = f"{cp}.{os.getpid()}.tmp"
    json.dump(disk, open(tmp, "w"))
    os.replace(tmp, cp)


def vod_lookup(url, t, category="", back=MAX_AGE, step=10.0, max_dense=4):
    """Mission in progress at VOD second t.
    1. coarse: one bottom-band frame every 10 s over the last 25 min (cheap: single-frame HLS seeks);
    2. mission starts = where an objective line appears after a stretch without one (the card shows with it);
    3. dense: for the latest few starts, download ~18 s and read it at 2 fps (the card is on screen ~2 s).
    The latest card decides: start -> that mission, MISSION PASSED/FAILED -> none."""
    if not url or t is None:
        return {}
    os.makedirs(LOG, exist_ok=True)
    cp = os.path.join(LOG, f"vod_{_vod_id(url)}.json")
    try:
        cache = json.load(open(cp))
    except (OSError, ValueError):
        cache = {}
    coarse = cache.setdefault("coarse", {})     # "second" -> objective text ('' = none) / card
    dense = cache.setdefault("dense", {})       # "onset second" -> [[sec, kind, name], ...]
    src = None
    tmp = tempfile.mkdtemp(prefix="mw_")
    try:
        ts = [int(round(t - i * step)) for i in range(int(back // step) + 1) if t - i * step >= 0][::-1]
        need = [s for s in ts if str(s) not in coarse]
        if need:
            src = _direct(url)
            if not src:
                return {}
            with ThreadPoolExecutor(10) as ex:
                imgs = dict(zip(need, ex.map(lambda s: _frame(src, s, os.path.join(tmp, f"c{s}.png")), need)))
            got = ocr_band([p for p in imgs.values() if p])
            for s, p in imgs.items():
                ls = got.get(p, []) if p else []
                c = card(ls, category)
                coarse[str(s)] = {"obj": objective(ls), "card": list(c) if c else None}
            _save(cp, cache)
            coarse = cache["coarse"]
        events, onsets, prev = [], [], ""
        for s in ts:
            c = coarse[str(s)]
            if c.get("card"):
                events.append((s, *c["card"]))
            if c.get("obj") and not prev:
                onsets.append(s)
            prev = c.get("obj") or ""
        for s in onsets[::-1][:max_dense]:          # newest mission starts first
            if str(s) not in dense:
                # HLS seeks land up to a segment (~10 s) early and objectives flicker: read the 2 steps before too
                dense[str(s)] = _dense(url, max(0, s - 2 * step - 12), s + 4, category, tmp)
                _save(cp, cache)
                dense = cache["dense"]
            events += [tuple(e) for e in dense[str(s)]]
            if any(e[1] == "start" for e in dense[str(s)]):
                break                                 # found the newest start; older ones can't override it
        events = [e for e in events if e[0] <= t and (e[1] == "end" or e[2])]
        if not events:
            return {}
        s, kind, name = max(events)
        return _hit(name, category) if kind == "start" else {}
    finally:
        subprocess.run(["rm", "-rf", tmp])


# ---------- LIVE watcher ----------

def _is_game_stream(streamer):
    try:
        import topic
        cat = topic.stream_category(streamer)
        return (not cat) or bool(_sec(cat))
    except Exception:
        return True


def watch(every=6.0, fps=1):
    """Every finished 6 s buffer segment of every GTA channel, read at 1 fps (bottom band only)."""
    seen, last = {}, {}
    tmp = tempfile.mkdtemp(prefix="mw_live_")
    log(f"missionwatch: {BUF} at {fps} fps -> {LOG}")
    while True:
        t0 = time.time()
        jobs = {}
        for d in glob.glob(os.path.join(BUF, "*")):
            if not os.path.isdir(d):
                continue
            segs = sorted(glob.glob(os.path.join(d, "*.ts")), key=lambda f: int(re.sub(r"\D", "", os.path.basename(f)) or 0))
            if len(segs) < 2:
                continue
            todo = [f for f in segs[:-1] if f not in seen.get(d, set()) and t0 - os.path.getmtime(f) < 60]
            seen[d] = set(segs[:-1])                         # all but the one still being written
            streamer = re.sub(r"^yt_", "", os.path.basename(d))
            if not todo or not _is_game_stream(streamer):
                continue
            for seg in todo[-3:]:
                od = os.path.join(tmp, f"{os.path.basename(d)}_{os.path.basename(seg)[:-3]}")
                os.makedirs(od, exist_ok=True)
                base = int(re.sub(r"\D", "", os.path.basename(seg)) or t0)
                for i, f in enumerate(_frames(seg, fps, od)):
                    jobs[f] = (streamer, base + i / fps)
        try:
            got = ocr_band(list(jobs))
        except Exception as e:
            log(f"ocr failed: {str(e)[:120]}")
            got = {}
        for img in sorted(jobs, key=lambda f: jobs[f][1]):
            streamer, ts = jobs[img]
            c = card(got.get(img, []), "")
            if c and (c[0] == "end" or c[1]) and last.get(streamer) != c:
                last[streamer] = c
                _append(streamer, {"t": ts, "kind": c[0], "term": c[1],
                                   "text": " | ".join(l["text"] for l in got.get(img, []))[:200]})
                log(f"{streamer}: {c[0]} {c[1] or ''}")
        subprocess.run(["rm", "-rf", tmp]); os.makedirs(tmp, exist_ok=True)
        time.sleep(max(1.0, every - (time.time() - t0)))


def scan(video, fps=2.0, category=""):
    tmp = tempfile.mkdtemp(prefix="mw_scan_")
    fs = _frames(video, fps, tmp)
    got = ocr_band(fs)
    for i, p in enumerate(fs):
        ls = got.get(p, [])
        c, o = card(ls, category), objective(ls)
        if c or o:
            print(f"{i / fps:7.1f}s", c or "", o and f"objective: {o}")
    subprocess.run(["rm", "-rf", tmp])


if __name__ == "__main__":
    a = sys.argv[1:]
    cmd = a[0] if a else ""
    if cmd == "watch":
        watch()
    elif cmd == "ocr":
        for p, ls in ocr(a[1:]).items():
            print(p, [l["text"] for l in ls], card(ls))
    elif cmd == "scan":
        scan(a[1], float(a[a.index("--fps") + 1]) if "--fps" in a else 2.0)
    elif cmd == "vod":
        print(vod_lookup(a[1], float(a[2])) or "no mission card found")
    elif cmd == "current":
        print(lookup(a[1]) or "no mission card logged")
    else:
        print(__doc__)
