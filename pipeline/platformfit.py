#!/usr/bin/env python3
"""Which clip formats each platform gets (30 Nov).

YouTube takes every format (Search + Feed). Instagram Reels and TikTok are pure feed-scroll: they only get the formats
listed in config/clipping.json instagram/tiktok.allowed_formats (search_mission clips are long and context-heavy and
lose feed viewers at 0:02), a feed_short only when the context gate judged it legible to a stranger
(min_legible) and short enough (max_secs).

  import platformfit; platformfit.fits(clip, "instagram")   # -> (ok, why)
  .venv/bin/python pipeline/platformfit.py CLIP.mp4          # format, legible, verdict per platform
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
FORMATS = ("feed_short", "search_mission", "easter_egg", "jank", "ranking", "small_gameplay", "small_search")
LEGACY = {"default": "feed_short", "": "feed_short", None: "feed_short"}
JANK_RE = re.compile(r"_jk(\.[a-z]{2})?\.mp4$")
DEFAULTS = {
    "instagram": {"allowed_formats": ["jank", "easter_egg", "feed_short", "small_gameplay"], "max_secs": 35, "min_legible": 7},
    "tiktok": {"allowed_formats": ["jank", "easter_egg", "feed_short", "small_gameplay", "ranking"], "max_secs": 35, "min_legible": 7,
               "ranking_max_secs": 55, "direct_formats": ["jank", "easter_egg"]},
}


def _base(f):
    """CLIP.de.mp4 / CLIP.mp4 -> CLIP (records live next to the English render)."""
    return re.sub(r"\.[a-z]{2}$", "", os.path.splitext(f or "")[0])


def _jload(p):
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def norm(name):
    name = LEGACY.get(name, name)
    return name if name in FORMATS else "feed_short"


def clip_format(f):
    """The clip's format: CLIP.decision.json 'format' (render_seam / ranking.py), else CLIP.review.json, else the kit,
    else jank for a *_jk.mp4, ranking for output/ranking/, else feed_short (older clips: 'default')."""
    b = _base(f)
    for rec in (_jload(b + ".decision.json"), _jload(b + ".review.json"), _jload(os.path.join(b + ".kit", "kit.json"))):
        v = rec.get("format")
        if v and v != "default":
            return norm(v)
    if JANK_RE.search(os.path.basename(f or "")):
        return "jank"
    if f"{os.sep}output{os.sep}ranking{os.sep}" in os.path.abspath(f or ""):
        return "ranking"
    return "feed_short"


def legible(f):
    """The context gate's 'a stranger gets it' score (0-10) for the clip, or None."""
    d = _jload(_base(f) + ".decision.json")
    for v in (d.get("legible"), (d.get("gate") or {}).get("legible")):
        if isinstance(v, (int, float)):
            return float(v)
    return None


def cfg(platform):
    try:
        import clipcfg
        c = clipcfg.get(platform) or {}
    except Exception:
        c = {}
    return {**DEFAULTS.get(platform, {}), **{k: v for k, v in c.items() if k in DEFAULTS.get(platform, {})}}


def video_secs(path):
    import subprocess
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                         capture_output=True, text=True).stdout.strip()
    try:
        return float(out)
    except ValueError:
        return 0.0


def fits(f, platform, secs=None, c=None):
    """(ok, why) for one clip on instagram / tiktok. YouTube takes every format. secs: the video length if known.
    feed_short also needs a known legible >= min_legible (a clip the gate never scored stays off the feed apps)."""
    if platform not in DEFAULTS:
        return True, "all formats"
    c = c or cfg(platform)
    fmt = clip_format(f)
    if fmt not in c.get("allowed_formats", []):
        return False, f"format {fmt} not for {platform}"
    if secs is None:
        secs = video_secs(f) if os.path.exists(f) else 0.0
    cap = c.get("ranking_max_secs", c.get("max_secs")) if fmt == "ranking" else c.get("max_secs")
    if cap and secs > cap:
        return False, f"{fmt} {secs:.0f}s > {cap:g}s"
    if fmt in ("feed_short", "small_gameplay"):   # 1 Dec: small-streamer gameplay clips meet the same feed bar
        lg = legible(f)
        if lg is None or lg < float(c.get("min_legible", 0)):
            return False, f"{fmt} legible {lg if lg is not None else '?'} < {c.get('min_legible')}"
    return True, fmt


if __name__ == "__main__":
    for f in sys.argv[1:]:
        print(f"{f}: format {clip_format(f)}, legible {legible(f)}")
        for p in DEFAULTS:
            ok, why = fits(f, p)
            print(f"  {'✅' if ok else '⛔'} {p:10} {why}")
