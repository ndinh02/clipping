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
  VOD   vod_lookup(url, t): the 25 min before VOD second t read at 1 fps in 360p, in 5-min chunks newest first,
        stopping at the first card; chunks cached in output/live/missions/vod_<id>.json.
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
from fsutil import rmrf  # noqa: E402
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
    """The mission card's letters are pink (1080p: Kai 253,197,226 / Jason 206,110,137; 360p VOD: 136,78,90 -
    duller); menus/subtitles are white or grey. Lines without colour (old OCR output) pass."""
    c = l.get("rgb")
    if not c:
        return True
    r, g, b = c[:3]
    return r >= 120 and r - g >= 35 and b - g >= 8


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
            flat = frag.replace(" ", "")
            if y < 0.85 or x < 0.5 or not up or len(flat) < 5:
                continue
            # a cut-off piece of exactly one mission name (the cam hides the rest); spaces ignored because low-res
            # OCR drops them ('STRUN' = '...ST RUN')
            hits = {n for n, k in names if k.replace(" ", "").endswith(flat) or k.replace(" ", "").startswith(flat)}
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


def _direct(url, tries=3):
    """The VOD's HLS address. Twitch rate-limits bursts of yt-dlp calls: retry with a pause, and RAISE when it never
    comes (25 Nov: a silent '' made vod_lookup answer 'no mission' for 30 clips it never looked at)."""
    import vod
    for i in range(tries):
        r = vod.yt_dlp(["-g", "-f", "b[height<=1080]/bv*[height<=1080]/b"], url, timeout=120)
        if r and r.returncode == 0 and r.stdout.strip():
            return r.stdout.strip().splitlines()[0]
        time.sleep(10 * (i + 1))
    raise RuntimeError(f"no stream address for {url} after {tries} tries")


BAND = 0.16     # the bottom 16% of the frame: mission card (bottom-right) + first objective (bottom-centre)
MID_Y, MID_H = 0.18, 0.36   # mid-upper band where MISSION PASSED / FAILED renders in GTA 6
BAND_TOTAL = MID_H + BAND
BAND_VF = (f"split[m][b];"
           f"[m]crop=iw:ih*{MID_H}:0:ih*{MID_Y}[mc];"
           f"[b]crop=iw:ih*{BAND}:0:ih*{1 - BAND}[bc];"
           f"[mc][bc]vstack=inputs=2,scale=1920:-2")


def _band_lines(lines):
    """OCR boxes of the stacked mid+bottom crop -> full-frame coordinates (so card()/objective() use one geometry)."""
    split_y = MID_H / BAND_TOTAL
    out = []
    for l in lines:
        x, y, w, h = l.get("box") or [0, 0, 0, 0]
        if y < split_y:
            fy = MID_Y + y * BAND_TOTAL
        else:
            fy = (1 - BAND) + (y - split_y) * BAND_TOTAL
        out.append(dict(l, box=[x, fy, w, h * BAND_TOTAL]))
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
    for k in ("coarse", "dense", "chunks"):
        if k in cache or k in disk:
            disk.setdefault(k, {}).update(cache.get(k, {}))
            cache[k] = disk[k]
    tmp = f"{cp}.{os.getpid()}.tmp"
    json.dump(disk, open(tmp, "w"))
    os.replace(tmp, cp)


CHUNK = 300     # VOD seconds per cached chunk


def _chunk(url, k, category, tmp):
    """Read VOD seconds [k*CHUNK, (k+1)*CHUNK) at 1 fps in 360p (the card is still readable there, ~6 MB/min)
    -> [[second, kind, name], ...] for every card frame (consecutive repeats collapsed)."""
    a0 = k * CHUNK
    out = os.path.join(tmp, f"k{k}.mp4")
    import vod
    vod.yt_dlp(["-q", "-f", "360p30/360p/b[height<=360]/worst", "--download-sections", f"*{a0}-{a0 + CHUNK}", *vod.STALL_ARGS,
                "-o", out, "--force-overwrites"], url, timeout=600)
    if not os.path.exists(out):
        raise RuntimeError(f"could not download {url} {a0}-{a0 + CHUNK}s")
    d = os.path.join(tmp, f"k{k}")
    os.makedirs(d, exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", out, "-vf",
                    f"fps=1,crop=iw:ih*{BAND}:0:ih*{1 - BAND},scale=1920:-2:flags=lanczos",
                    os.path.join(d, "%05d.png")], capture_output=True, timeout=600)
    fs = sorted(glob.glob(os.path.join(d, "*.png")))
    got = ocr_band(fs)
    ev, last = [], None
    for i, f in enumerate(fs):
        c = card(got.get(f, []), category)
        c = c if c and (c[0] == "end" or c[1]) else None
        if c and c != last:
            ev.append([a0 + i, c[0], c[1]])
        last = c
    rmrf(d, out)
    return ev


def vod_lookup(url, t, category="", back=MAX_AGE):
    """Mission in progress at VOD second t: read the VOD backwards in 5-min chunks (newest first) and stop at the
    first card before t: a start card -> that mission, MISSION PASSED / FAILED -> none.
    25 Nov: the earlier 'find objective onsets, then read around them' shortcut missed real cards (GTA shows the
    first objective only for a few seconds), so every second is read now; chunks are cached per VOD."""
    if not url or t is None:
        return {}
    os.makedirs(LOG, exist_ok=True)
    cp = os.path.join(LOG, f"vod_{_vod_id(url)}.json")
    try:
        cache = json.load(open(cp))
    except (OSError, ValueError):
        cache = {}
    cache.setdefault("chunks", {})     # "k" -> [[second, kind, name], ...]  (always read through cache[...])
    tmp = tempfile.mkdtemp(prefix="mw_")
    try:
        k_hi, k_lo = int(t // CHUNK), int(max(0, t - back) // CHUNK)
        for k in range(k_hi, k_lo - 1, -1):
            if str(k) not in cache["chunks"]:
                cache["chunks"][str(k)] = _chunk(url, k, category, tmp)
                _save(cp, cache)
            ev = [e for e in cache["chunks"][str(k)] if t - back <= e[0] <= t]
            if ev:
                s, kind, name = max(ev, key=lambda e: e[0])
                return _hit(name, category) if kind == "start" else {}
        return {}
    finally:
        rmrf(tmp)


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
        rmrf(tmp); os.makedirs(tmp, exist_ok=True)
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
    rmrf(tmp)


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
