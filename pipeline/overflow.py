#!/usr/bin/env python3
"""Overflow: clip the watchlist streamers live.py has NO recording slot for, from their viewers' Twitch clips.

  .venv/bin/python pipeline/overflow.py watch            # every 15 min (run overnight; launch.sh starts it)
  .venv/bin/python pipeline/overflow.py once [--dry-run] # one pass, show what it would render

live.py records only --max 4 streams (MacBook Air + bandwidth). On a busy night 10-15 watchlist streamers are live
at once (any game or category; with a focus-only config/topic.json, only focus streams). Their own viewers clip the best moments on Twitch, so the most-viewed clips of the last 3 h ARE the
chat-picked moments: download (yt-dlp, ~10 s), find the facecam, render with render_seam.py exactly like a live
clip (nice 15, one at a time, so live renders always win), and log to output/vod/clips.jsonl so publish.py and
the 3-agent review gate (review.py) treat them like any other clip. Nothing posts without 3/3 approval.
State: output/overflow/done.txt (Twitch clip ids). Clips: output/overflow/<day>/<streamer>/<id>.mp4.
"""
import argparse, glob, json, math, os, re, subprocess, sys, time
import datetime as dt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from twitch_api import Helix  # noqa: E402
from facecam import find_cam  # noqa: E402
import facecam  # noqa: E402
import topic  # noqa: E402

PY = os.path.join(ROOT, ".venv", "bin", "python")
OUT = os.path.join(ROOT, "output", "overflow")
DONE = os.path.join(OUT, "done.txt")
LOG = os.path.join(ROOT, "output", "vod", "clips.jsonl")  # publish.py + review.py already read this log
LIVE_LOGS = os.path.join(ROOT, "output", "live", "logs")
# user, 18 Nov: skip anything NSFW. Clip titles are the viewers' words, so this catches most before downloading;
# the review gate's NSFW rule catches the rest on the frames.
SEX = re.compile(r"dick|cock|penis|pussy|sex|porn|nsfw|onlyfans|hooker|prostitut|brothel|gooner|goon", re.I)
# nudity-only titles: rendered and black-boxed by censor.py when the detector is installed (owner, 18 Nov)
NUDE = re.compile(r"strip|pole ?danc|lap ?danc|private dance|horny|nude|naked|topless|tits|titties|boob|thicc|booty|"
                  r"\bass\b|twerk|freaky|freak|rizz.*(girl|lady)", re.I)


def watchlist():
    """Twitch logins live.py watches: launch.sh's saved watchlist args, else start-live.sh's default list.
    (start-live.sh renamed WATCH → CHANNELS on 18 Nov because WATCH is reserved in zsh; this used to read WATCH.)"""
    names = []
    try:
        names = open(os.path.join(ROOT, "output", "live", "loops", "live-args")).read().split()
    except OSError:
        pass
    if not names:
        src = open(os.path.join(ROOT, "start-live.sh")).read()
        m = re.search(r"\|\|\s*CHANNELS=\(([^)]*)\)", src)
        names = m.group(1).split() if m else []
    return [c.lower() for c in names if not c.startswith("yt:")]


WATCH = watchlist()


def nsfw_title(t):
    return bool(SEX.search(t) or NUDE.search(t))  # owner (18 Nov, final): skip all NSFW


def log(*a):
    print(time.strftime("%H:%M:%S"), "[overflow]", *a, flush=True)


def recorded():
    """Channels live.py is recording right now (its last 'status:' line)."""
    logs = sorted(glob.glob(os.path.join(LIVE_LOGS, "live-*.log")), key=os.path.getmtime)
    for p in reversed(logs[-2:]):
        try:
            lines = [ln for ln in open(p, encoding="utf-8", errors="replace") if " status: " in ln]
        except OSError:
            continue
        if lines and time.time() - os.path.getmtime(p) < 900:
            return {m.lower() for m in re.findall(r"([\w:.-]+)=REC", lines[-1])}
    return set()


def done_ids():
    return {ln.strip() for ln in open(DONE)} if os.path.exists(DONE) else set()


def mark(cid):
    with open(DONE, "a") as fh:
        fh.write(cid + "\n")


def score_of(views, viewers):
    """Pipeline-style 0-100 score: 100 views ≈ 50, 1k ≈ 62, 10k ≈ 74; small boost if many views per viewer."""
    rel = views / max(viewers, 1000)
    return int(max(0, min(95, 26 + 12 * math.log10(max(views, 1)) + min(8, 400 * rel))))


def candidates(a):
    h = Helix()
    live = h.live(WATCH)
    rec = recorded()
    missed = [c for c in WATCH if c in live and c not in rec
              and (not topic.ONLY or topic.is_focus(live[c].get("game_name"), live[c].get("title")))]
    log(f"{len(live)} watchlist streams live, recording {len(rec)}: {', '.join(sorted(rec)) or '-'}; "
        f"overflow candidates: {', '.join(missed) or 'none'}")
    if not missed:
        return []
    ids = h.user_ids(missed)
    now = dt.datetime.now(dt.timezone.utc)
    start = (now - dt.timedelta(hours=a.hours)).strftime("%Y-%m-%dT%H:%M:%SZ")
    done, out = done_ids(), []
    for c in missed:
        try:
            clips = h.get("clips", broadcaster_id=ids[c], first=20, started_at=start,
                          ended_at=now.strftime("%Y-%m-%dT%H:%M:%SZ"))["data"]
        except Exception as e:
            log(f"[{c}] clips lookup failed: {e}")
            continue
        clips = [x for x in clips if x["id"] not in done and x["view_count"] >= a.min_views and not nsfw_title(x["title"])
                 and 12 <= x["duration"] <= 62 and x.get("game_id") == live[c]["game_id"]]
        clips.sort(key=lambda x: -x["view_count"])
        for x in clips[: a.per_streamer]:
            x["_category"] = live[c].get("game_name") or ""
            out.append((c, x, live[c]["viewer_count"]))
    out.sort(key=lambda t: -score_of(t[1]["view_count"], t[2]))
    return out[: a.per_pass]


def render(c, x, viewers):
    cid = x["id"]
    day = dt.datetime.now().strftime("%Y-%m-%d")
    odir = os.path.join(OUT, day, c)
    os.makedirs(odir, exist_ok=True)
    safe = re.sub(r"[^\w-]", "", cid)[:60]
    src = os.path.join(odir, f"{safe}_src.mp4")
    r = subprocess.run(["yt-dlp", "-q", "--no-warnings", "-f", "best[height<=1080]", "-o", src, x["url"]],
                       capture_output=True, text=True, timeout=300)
    if r.returncode or not os.path.exists(src):
        log(f"[{c}] download failed: {(r.stderr or r.stdout).strip()[-200:]}")
        return None
    cam = find_cam(src, near=facecam.home(c))  # 24 Nov: owner cam over a co-streamer PIP
    dur = float(x["duration"])
    sc = score_of(x["view_count"], viewers)
    out = os.path.join(odir, f"{safe}.mp4")
    t0 = time.time()
    # viewers hit "clip" just after the moment: the spike sits late in the clip
    r = subprocess.run(["nice", "-n", "15", PY, os.path.join(HERE, "render_seam.py"), src,
                        "--cam", ",".join(map(str, cam)) if cam else "none", "--start", "0", "--len", f"{dur:.1f}",
                        "--type", "auto", "--hint", "game", "--spike", f"{dur * 0.65:.1f}", "--streamer", c,
                        "--category", x.get("_category", ""),
                        "--link", f"twitch.tv/{c}", "--out", out, "--kit", os.path.splitext(out)[0] + ".kit",
                        "--context", f"viewers clipped this and titled it: {x.get('title', '')!r} ({x['view_count']} views)"],
                       capture_output=True, text=True)
    for d in glob.glob(os.path.join(odir, "seam_*")):
        subprocess.run(["rm", "-rf", d])
    os.remove(src)
    if r.returncode == 3:  # context gate: no clear joke / menus / nudity -> not rendered
        subprocess.run(["rm", "-rf", os.path.splitext(out)[0] + ".kit"])
        log(f"[{c}] ⏭ context gate skipped {cid}: {(r.stderr.strip().splitlines() or ['?'])[-1][:200]}")
        return None
    if r.returncode or not os.path.exists(out):
        log(f"[{c}] render failed: {(r.stderr.strip().splitlines() or ['?'])[-1][:200]}")
        return None
    subprocess.run([PY, os.path.join(HERE, "thumbs.py"), out], capture_output=True)
    kind = next((ln[6:] for ln in r.stdout.splitlines() if ln.startswith("type: ")), "game")
    hook = next((ln[8:] for ln in r.stdout.splitlines() if ln.startswith("banner: ")), "")
    rec = {"channel": c, "file": out, "type": kind, "hook": hook, "score": sc, "source": "twitch_clip",
           "clip_id": cid, "views": x["view_count"], "clip_title": x["title"], "moment": time.time(), "ready": time.time()}
    with open(LOG, "a") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    log(f"[{c}] ✅ {os.path.relpath(out, ROOT)} score {sc} ({x['view_count']:,} views, render {time.time() - t0:.0f}s) "
        f"hook: {hook}")
    return out


def once(a):
    os.makedirs(OUT, exist_ok=True)
    try:
        todo = candidates(a)
    except Exception as e:
        log(f"Twitch API failed: {e}")
        return
    try:
        from postmortem import paused
    except Exception:
        paused = lambda s: False
    for c, x, viewers in todo:
        if paused(c):
            log(f"[{c}] ⏸ paused by the post-mortem (output/live/tuning.json), skipped")
            continue
        log(f"[{c}] {x['view_count']:,} views {x['duration']:.0f}s \"{x['title'][:60]}\" score {score_of(x['view_count'], viewers)}")
        if a.dry_run:
            continue
        mark(x["id"])  # before rendering: a clip that crashes the renderer is never retried in a loop
        try:
            render(c, x, viewers)
        except Exception as e:
            log(f"[{c}] failed: {e}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["watch", "once"])
    ap.add_argument("--every", type=float, default=15, help="minutes between passes")
    ap.add_argument("--hours", type=float, default=3, help="look at clips made in the last N hours")
    ap.add_argument("--min-views", type=int, default=150)
    ap.add_argument("--per-streamer", type=int, default=2, help="max new clips per streamer per pass")
    ap.add_argument("--per-pass", type=int, default=6, help="max renders per pass (CPU stays with live.py)")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    if a.cmd == "once":
        return once(a)
    log(f"watching every {a.every:g} min (clips ≥ {a.min_views} views, last {a.hours:g} h)")
    while True:
        once(a)
        time.sleep(a.every * 60)


if __name__ == "__main__":
    main()
