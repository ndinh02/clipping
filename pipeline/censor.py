#!/usr/bin/env python3
"""Black-box nudity in a rendered clip so it can go back through the review gate.

  .venv/bin/python pipeline/censor.py CLIP.mp4            # censor in place (the uncensored original is deleted)
  .venv/bin/python pipeline/censor.py CLIP.mp4 --scan     # only list what the detector finds

Owner (18 Nov): clips denied for nudity may be posted once ALL nudity is blurred or black-boxed.
How: NudeNet scans every frame at 10 fps (top and bottom half separately: the v7 stack is two 1080x960 pictures,
so body parts are big enough for the 320 px model). Every exposed breast / butt / genital box gets 30 % padding and is
held 0.4 s before and after each hit, so nothing flickers through between samples. Solid black boxes are burned in
with ffmpeg (audio copied). Then the detector re-scans the OUTPUT: any exposed hit left = boxes grow and it runs
again (max 3 rounds), still dirty = FAIL (the clip stays skipped). The same boxes go on CLIP.de.mp4 (same
picture, other captions) and the thumbnail is rebuilt from the censored video and checked too.
Fail-closed: no detector installed, nothing detected, or not clean after 3 rounds -> returns False, nothing changes.
Needs: uv pip install --python .venv/bin/python onnxruntime && uv pip install --python .venv/bin/python --no-deps nudenet
"""
import argparse, json, os, shutil, subprocess, sys

import cv2

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY = os.path.join(ROOT, ".venv", "bin", "python")
EXPOSED = {"FEMALE_BREAST_EXPOSED", "FEMALE_GENITALIA_EXPOSED", "MALE_GENITALIA_EXPOSED", "BUTTOCKS_EXPOSED",
           "ANUS_EXPOSED"}
FPS = 10
_det = None


def available():
    try:
        import nudenet  # noqa: F401
        import onnxruntime  # noqa: F401
        return True
    except Exception:
        return False


def detector():
    global _det
    if _det is None:
        from nudenet import NudeDetector
        _det = NudeDetector()
    return _det


def log(*a):
    print("[censor]", *a, flush=True)


def detect_img(img, thr):
    """Exposed-body boxes (x, y, w, h, class, score) in a BGR image: whole frame + each half."""
    H, W = img.shape[:2]
    parts = [(0, img)] + ([(0, img[: H // 2]), (H // 2, img[H // 2:])] if H > W else [])
    out = []
    for y0, crop in parts:
        try:
            hits = detector().detect(crop)
        except Exception:  # older NudeNet wants a path
            p = os.path.join("/private/tmp", f"censor_{os.getpid()}.jpg")
            cv2.imwrite(p, crop)
            hits = detector().detect(p)
            os.remove(p)
        for h in hits:
            if h.get("class") in EXPOSED and h.get("score", 0) >= thr:
                x, y, w, hh = h["box"]
                out.append((int(x), int(y) + y0, int(w), int(hh), h["class"], round(float(h["score"]), 2)))
    return out


def scan(video, thr=0.25):
    """[(t, x, y, w, h, class, score)] for frames sampled at FPS."""
    cap = cv2.VideoCapture(video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    step = max(1, round(fps / FPS))
    hits, i = [], 0
    while True:
        ok = cap.grab()
        if not ok:
            break
        if i % step == 0:
            ok, img = cap.retrieve()
            if ok:
                hits += [(i / fps,) + d for d in detect_img(img, thr)]
        i += 1
    cap.release()
    return hits


def boxes(hits, W, H, pad=0.30, hold=0.4):
    """Padded, time-held boxes, merged when they overlap in space and time: [(t0, t1, x, y, w, h)]."""
    raw = []
    for t, x, y, w, h, *_ in hits:
        px, py = w * pad, h * pad
        x0, y0 = max(0, x - px), max(0, y - py)
        x1, y1 = min(W, x + w + px), min(H, y + h + py)
        raw.append([max(0, t - hold), t + 1 / FPS + hold, x0, y0, x1, y1])
    raw.sort()
    merged = []
    for b in raw:
        for m in merged:
            if b[0] <= m[1] and b[2] < m[4] and m[2] < b[4] and b[3] < m[5] and m[3] < b[5]:
                m[1] = max(m[1], b[1]); m[2] = min(m[2], b[2]); m[3] = min(m[3], b[3])
                m[4] = max(m[4], b[4]); m[5] = max(m[5], b[5])
                break
        else:
            merged.append(b)
    return [(t0, t1, int(x0) & ~1, int(y0) & ~1, int(x1 - x0 + 2) & ~1, int(y1 - y0 + 2) & ~1)
            for t0, t1, x0, y0, x1, y1 in merged]


def burn(src, out, bx):
    """Solid black boxes, each only while it is needed."""
    if not bx:
        shutil.copy(src, out)
        return True
    vf = ",".join(f"drawbox=x={x}:y={y}:w={w}:h={h}:color=black:t=fill:enable='between(t,{t0:.2f},{t1:.2f})'"
                  for t0, t1, x, y, w, h in bx)
    script = out + ".filter"
    open(script, "w").write(vf)
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-filter_script:v", script, "-c:v", "libx264",
                        "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "copy",
                        "-movflags", "+faststart", out], capture_output=True, text=True)
    os.remove(script)
    if r.returncode:
        log(f"ffmpeg failed: {r.stderr.strip()[-300:]}")
    return r.returncode == 0


def size(video):
    cap = cv2.VideoCapture(video)
    W, H = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    cap.release()
    return W, H


def censor(f, rounds=3, hits=None):
    """Censor CLIP.mp4 (+ .de variant, thumbnail) in place. Returns (ok, note)."""
    if hits is None and not available():
        return False, "nudity detector not installed (see censor.py docstring)"
    base = os.path.splitext(f)[0]
    W, H = size(f)
    hits = scan(f) if hits is None else hits
    if not hits:
        return False, "detector found no exposed body parts, cannot censor what it cannot see"
    found, tmp, pad = list(hits), base + ".censoring.mp4", 0.30
    for r in range(1, rounds + 1):
        bx = boxes(found, W, H, pad=pad)
        if not burn(f, tmp, bx):
            return False, "ffmpeg failed"
        left = scan(tmp, thr=0.30) if available() else []
        log(f"round {r}: {len(found)} hits → {len(bx)} boxes, still visible after: {len(left)}")
        if not left:
            break
        found += left
        pad += 0.15
    else:
        os.remove(tmp)
        return False, f"still {len(left)} exposed detections after {rounds} rounds"
    os.replace(tmp, f)  # owner: don't keep the uncensored original
    for lang in ("de",):  # same picture + timing, other captions
        v = f"{base}.{lang}.mp4"
        if os.path.exists(v):
            vt = f"{base}.{lang}.censoring.mp4"
            if burn(v, vt, bx):
                os.replace(vt, v)
            else:
                os.remove(v)  # never leave an uncensored translation next to a censored clip
    for th in [f"{base}.thumb.jpg", f"{base}.de.thumb.jpg"]:
        if os.path.exists(th):
            os.remove(th)
    for v in [f] + [f"{base}.{l}.mp4" for l in ("de",) if os.path.exists(f"{base}.{l}.mp4")]:
        subprocess.run([PY, os.path.join(HERE, "thumbs.py"), v], capture_output=True)
    for th in [f"{base}.thumb.jpg", f"{base}.de.thumb.jpg"]:
        if os.path.exists(th) and available():
            img = cv2.imread(th)
            d = detect_img(img, 0.25)
            for x, y, w, h, *_ in d:
                cv2.rectangle(img, (max(0, x - w // 3), max(0, y - h // 3)), (x + w + w // 3, y + h + h // 3), (0, 0, 0), -1)
            if d:
                cv2.imwrite(th, img, [cv2.IMWRITE_JPEG_QUALITY, 92])
                log(f"thumbnail {os.path.basename(th)}: boxed {len(d)} spot(s)")
    json.dump({"boxes": bx, "hits": len(found)}, open(base + ".censor.json", "w"))
    return True, f"{len(bx)} black boxes over {len(found)} detections"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("clip")
    ap.add_argument("--scan", action="store_true")
    a = ap.parse_args()
    if not available():
        sys.exit("nudity detector not installed:\n  uv pip install --python .venv/bin/python onnxruntime\n"
                 "  uv pip install --python .venv/bin/python --no-deps nudenet")
    if a.scan:
        for h in scan(a.clip):
            print(f"{h[0]:6.1f}s  {h[5]:<26} {h[6]:.2f}  box {h[1]},{h[2]} {h[3]}x{h[4]}")
        return
    ok, note = censor(os.path.abspath(a.clip))
    print(("✅ " if ok else "❌ ") + note)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
