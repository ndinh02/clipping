"""Pass/fail check for the reaction floor in render_seam.py (20 Nov: payoff reactions were cut off).

  .venv/bin/python pipeline/test_reaction_floor.py [RAW_CLIP ...] [--pre 70]

1) Synthetic: reaction_end/reaction_floor on made-up envelopes (short scream -> moment + 6, long laugh -> its end + 1.5).
2) Synthetic: ai_cut with a model END only 2 s after the moment is moved out to the floor, not rejected.
3) Real clips (raw ring-buffer windows from output/live/<day>/<ch>/low/, spike at --pre seconds): runs the real cut
   chain (ai_cut with a deliberately early END -> trim_silence -> drop_black -> clean_edges) and asserts the clip
   ends at or after moment + 6 s and after the reaction calms down. Prints the old end (no floor) for comparison.
Exit 0 = pass."""
import argparse
import glob
import os
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render_seam as rs  # noqa: E402

FAILS = []


def check(name, ok, detail=""):
    print(f"{'PASS' if ok else 'FAIL'}  {name}{('  ' + detail) if detail else ''}", flush=True)
    if not ok:
        FAILS.append(name)


def synthetic():
    env = np.full(900, 0.01, np.float32)  # 90 s at 10 Hz, quiet baseline
    env[400:430] = 0.3  # 3 s scream at 40 s
    f, r = rs.reaction_floor(env, 40.0, 90.0)
    check("short scream -> floor = moment + 6", abs(f - 46.0) < 0.15, f"floor {f:.1f}, calm {r:.1f}")
    env[400:520] = 0.3  # 12 s laughing fit
    f, r = rs.reaction_floor(env, 40.0, 90.0)
    check("long laugh -> floor after it calms + 1.5", 52.0 <= r <= 53.0 and abs(f - (r + 1.5)) < 0.05,
          f"floor {f:.1f}, calm {r:.1f}")
    env[400:] = 0.3  # never calms -> search cap
    f, r = rs.reaction_floor(env, 40.0, 90.0)
    check("never calms -> capped at moment + REACT_MAX", abs(r - 60.0) < 0.15, f"calm {r:.1f}")
    meta = {"start": "10", "end": "42"}  # model ends 2 s after the moment
    cut, why = rs.ai_cut(meta, [], 40.0, 90.0, "game", floor=52.0)
    check("ai_cut: early model END moved to the floor", bool(cut) and cut[1] >= 52.0, why)
    cut, why = rs.ai_cut({"start": "10", "end": "35"}, [], 40.0, 90.0, "game", floor=52.0)
    check("ai_cut: END before the moment still rejected", cut is None, why)


def real(src, pre):
    length = float(rs.sh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src]))
    env = rs.audio_rms(src, 0.0, length)
    moment = rs.find_moment(env, pre, length)
    floor, react = rs.reaction_floor(env, moment, length)
    tmp = tempfile.mkdtemp(prefix="rfloor_")
    try:
        words = rs.transcribe(src, 0.0, length, tmp)
    except Exception as e:
        print(f"  (no transcript: {e})")
        words = []
    meta = {"start": f"{max(0.0, moment - 30):.1f}", "end": f"{moment + 2:.1f}"}  # worst case: model ends early

    def chain(fl):
        cut, why = rs.ai_cut(meta, words, moment, length, "game", fl)
        lo, hi = cut if cut else (max(0.0, moment - 25), min(length, moment + 12 if fl is None else max(moment + 12, fl)))
        segs = rs.trim_silence(words, lo, hi, "game", moment, src, 0.0, floor=fl)
        segs = rs.drop_black(src, 0.0, length, segs, keep=None if fl is None else (moment, fl))
        trimmed, note = rs.clean_edges(src, 0.0, segs, words, moment, "none", floor=fl)
        segs = trimmed or segs
        return segs, f"{why}; edge: {note}"

    old, _ = chain(None)
    new, note = chain(floor)
    end = new[-1][1]
    name = os.path.relpath(src)
    print(f"\n{name}: moment {moment:.1f}s, reaction calms {react:.1f}s, floor {floor:.1f}s | "
          f"end old {old[-1][1]:.1f}s -> new {end:.1f}s, clip {sum(e - s for s, e in new):.1f}s\n  {note}")
    check(f"{name}: ends >= moment + 6 s", end >= moment + rs.REACT_MIN - 0.05, f"{end:.1f} >= {moment + 6:.1f}")
    check(f"{name}: ends after the full reaction", end >= min(length, react) - 0.05, f"{end:.1f} >= {react:.1f}")
    check(f"{name}: reaction span kept (no cut inside moment..floor)",
          any(s <= moment + 0.05 and e >= floor - 0.05 for s, e in new) or
          sum(min(e, floor) - max(s, moment) for s, e in new if e > moment and s < floor) >= floor - moment - 0.1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("clips", nargs="*")
    ap.add_argument("--pre", type=float, default=70.0, help="seconds before the chat spike in the raw clip")
    a = ap.parse_args()
    synthetic()
    clips = a.clips or sorted(glob.glob("output/live/*/*/low/*.mp4"))[-1:]
    for c in clips:
        real(c, a.pre)
    print(f"\n{'ALL PASS' if not FAILS else f'{len(FAILS)} FAILED: ' + ', '.join(FAILS)}")
    sys.exit(1 if FAILS else 0)
