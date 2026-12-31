#!/usr/bin/env python3
"""Disk cleanup for below-bar raw windows (borrowed from Clippy's cleanup.py, 23 Nov 2026).

live.py / vod.py keep every moment that scored under the render bar as a raw 1080p window in .../low/<hhmmss>_sNN.mp4
(NN = moment score). They are never posted, but replay_eval.py and boundary.py use the ones scoring 30+ as a labelled
backtest set (audio + timing + 384 px frames). On 23 Nov they were 150 GB of 160 GB in output/.

Rules (config/clipping.json "cleanup", re-read every run):
  - score < delete_below_score and older than delete_after_days -> DELETE (no tool reads them)
  - otherwise older than shrink_after_h and wider than shrink_width -> SHRINK in place to shrink_width px
    (~10x smaller; the judge and the replay eval only look at small frames and the audio)
  - keep_days > 0: delete every low/ window older than that, whatever its score (0 = keep forever)
Never touched: rendered clips, kits, sidecars, anything outside a low/ folder.

  .venv/bin/python pipeline/cleanup.py                 # dry run: what would go, and how much
  .venv/bin/python pipeline/cleanup.py --apply         # do it (optionally --limit N shrinks)
  .venv/bin/python pipeline/cleanup.py watch           # every hour, at most --limit shrinks per run (launch.sh)
"""
import argparse, glob, json, os, re, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LOG = os.path.join(ROOT, "output", "analytics", "cleanup.jsonl")
SCORE = re.compile(r"_s(\d+)\.mp4$")


def cfg():
    sys.path.insert(0, HERE)
    import clipcfg
    return clipcfg.get("cleanup")


def width(p):
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width",
                              "-of", "csv=p=0", p], capture_output=True, text=True, timeout=30).stdout
        return int(out.strip().splitlines()[0])
    except (ValueError, IndexError, subprocess.SubprocessError):
        return 0


def files():
    return sorted(glob.glob(os.path.join(ROOT, "output", "*", "**", "low", "*.mp4"), recursive=True))


def kit_media():
    """Giant raw cut.mp4 / cut.orig.mp4 files inside old .kit/ folders (keeps kit.json metadata)."""
    return sorted(glob.glob(os.path.join(ROOT, "output", "*", "**", "*.kit", "*.mp4"), recursive=True))


def plan(c=None, now=None, probe=width):
    """[(action, path, bytes, why)], oldest first. action: delete | shrink."""
    c, now = c or cfg(), now or time.time()
    out = []
    for p in files():
        if p.endswith(".small.mp4"):
            continue
        try:
            st = os.stat(p)
        except OSError:
            continue
        age_h = (now - st.st_mtime) / 3600
        m = SCORE.search(os.path.basename(p))
        score = int(m.group(1)) if m else None
        keep = float(c.get("keep_days", 0) or 0)
        if keep and age_h > keep * 24:
            out.append(("delete", p, st.st_size, f"older than {keep:g} d"))
        elif score is not None and score < c.get("delete_below_score", 30) and age_h > c.get("delete_after_days", 3) * 24:
            out.append(("delete", p, st.st_size, f"score {score} < {c.get('delete_below_score', 30)}, "
                                                  f"{age_h / 24:.1f} d old"))
        elif age_h > c.get("shrink_after_h", 24) and st.st_size > 40e6 and probe(p) > c.get("shrink_width", 640):
            out.append(("shrink", p, st.st_size, f"{age_h / 24:.1f} d old, score {score}"))
    kit_days = float(c.get("kit_keep_days", 0) or 0)
    if kit_days > 0:
        for p in kit_media():
            try:
                st = os.stat(p)
            except OSError:
                continue
            age_h = (now - st.st_mtime) / 3600
            if age_h > kit_days * 24:
                out.append(("delete", p, st.st_size, f"kit media older than {kit_days:g} d"))
    return sorted(out, key=lambda x: os.path.getmtime(x[1]))


def shrink(p, w):
    tmp = p[:-4] + ".small.mp4"
    r = subprocess.run(["nice", "-n", "15", "ffmpeg", "-v", "error", "-y", "-hwaccel", "videotoolbox", "-i", p, "-vf", f"scale={w}:-2",
                        "-c:v", "h264_videotoolbox", "-b:v", "900k", "-c:a", "aac", "-b:a", "96k",
                        "-movflags", "+faststart", tmp], capture_output=True, text=True)
    if r.returncode or not os.path.exists(tmp) or os.path.getsize(tmp) < 10_000:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise RuntimeError(r.stderr.strip()[-160:] or "ffmpeg failed")
    mt = os.path.getmtime(p)
    os.replace(tmp, p)
    os.utime(p, (mt, mt))  # keep the age: day folders and replay_eval sort by it
    return os.path.getsize(p)


def apply(acts, limit=None, w=640):
    freed, n_shrunk, done = 0, 0, []
    for kind, p, size, why in sorted(acts, key=lambda x: x[0] != "delete"):  # cheap deletes first, then shrinks
        if not os.path.exists(p):
            continue
        try:
            if kind == "delete":
                os.remove(p)
                freed += size
            else:
                if limit is not None and n_shrunk >= limit:
                    continue
                freed += size - shrink(p, w)
                n_shrunk += 1
            done.append((kind, p))
        except Exception as e:
            print(f"  ! {kind} failed {os.path.relpath(p, ROOT)}: {e}", flush=True)
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a") as fh:
        fh.write(json.dumps({"t": time.time(), "deleted": sum(k == "delete" for k, _ in done),
                             "shrunk": n_shrunk, "freed": freed}) + "\n")
    return done, freed


def summary(acts):
    d = [a for a in acts if a[0] == "delete"]
    s = [a for a in acts if a[0] == "shrink"]
    return (f"{len(d)} to delete ({sum(a[2] for a in d) / 1e9:.1f} GB), {len(s)} to shrink "
            f"({sum(a[2] for a in s) / 1e9:.1f} GB now, ~{sum(a[2] for a in s) * 0.9 / 1e9:.1f} GB freed)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", nargs="?", default="plan", choices=["plan", "watch"])
    ap.add_argument("--apply", action="store_true", help="really delete / shrink (default: dry run)")
    ap.add_argument("--limit", type=int, default=None, help="max shrinks per run (watch default 40)")
    ap.add_argument("--every", type=int, default=3600, help="watch: seconds between runs")
    ap.add_argument("-v", "--verbose", action="store_true")
    a = ap.parse_args()
    if a.cmd == "watch":
        while True:
            try:
                c = cfg()
                acts = plan(c)
                if acts:
                    done, freed = apply(acts, a.limit or 40, c.get("shrink_width", 640))
                    print(f"{time.strftime('%H:%M')} cleanup: {len(done)} files, freed {freed / 1e9:.2f} GB", flush=True)
            except Exception as e:  # never die; try again next hour
                print(f"{time.strftime('%H:%M')} cleanup error: {e}", flush=True)
            try:   # 28 Dec: owner reminders used to be sent by the repost service, which is off
                import clipcfg
                clipcfg.notify_due()
            except Exception as e:
                print(f"{time.strftime('%H:%M')} reminder error: {e}", flush=True)
            time.sleep(a.every)
    c = cfg()
    acts = plan(c)
    if a.verbose or not a.apply:
        for kind, p, size, why in acts[:None if a.verbose else 12]:
            print(f"{kind:6} {size / 1e6:7.1f} MB  {why:28} {os.path.relpath(p, ROOT)}")
        if not a.verbose and len(acts) > 12:
            print(f"... {len(acts) - 12} more (-v lists all)")
    print(summary(acts))
    if a.apply:
        done, freed = apply(acts, a.limit, c.get("shrink_width", 640))
        print(f"done: {len(done)} files, freed {freed / 1e9:.2f} GB")
    else:
        print("dry run: add --apply")


if __name__ == "__main__":
    main()
