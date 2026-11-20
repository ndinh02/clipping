#!/usr/bin/env python3
"""Pass/fail check for pipeline/facecam.py on saved Jynxzi segments.

  .venv/bin/python research/facecam/check_facecam.py

For each clip: 12 independent 30 s windows -> find_cam(). A window passes when the returned box is >= 90 % inside
the true cam panel (read by eye from the frames) and covers >= 40 % of it. A clip passes with >= 10 of 12.
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "pipeline"))
from facecam import find_cam  # noqa: E402

CLIPS = {  # file: true cam panel x, y, w, h in 1920x1080
    "jynxzi_r6.mp4": (0, 640, 580, 440),       # Rainbow Six, bottom-left, eyes cropped off
    "jynxzi_vod.mp4": (1320, 610, 600, 470),   # chess, bottom-right
}
N, NEED, WIN = 12, 10, 30.0


def judge(box, panel):
    if not box:
        return False, "none"
    x, y, w, h = box
    px, py, pw, ph = panel
    iw = max(0, min(x + w, px + pw) - max(x, px))
    ih = max(0, min(y + h, py + ph) - max(y, py))
    inside, cover = iw * ih / (w * h), iw * ih / (pw * ph)
    return inside >= 0.9 and cover >= 0.4, f"inside {inside:.0%} cover {cover:.0%}"


ok_all = True
for name, panel in CLIPS.items():
    good = 0
    for i in range(N):
        t0 = i * (60 - WIN) / (N - 1)
        box = find_cam(os.path.join(HERE, name), t0, t0 + WIN)
        ok, why = judge(box, panel)
        good += ok
        print(f"  {name} window {i+1:2d} [{t0:4.1f}-{t0+WIN:4.1f}s] {'PASS' if ok else 'FAIL'} {box} {why}", flush=True)
    passed = good >= NEED
    ok_all &= passed
    print(f"{name}: {good}/{N} → {'PASS' if passed else 'FAIL'}\n", flush=True)
print("OVERALL:", "PASS" if ok_all else "FAIL")
sys.exit(0 if ok_all else 1)
