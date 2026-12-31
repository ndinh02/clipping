"""Moment score 0-100, computed BEFORE rendering so weak spikes never cost a render or a Haiku call.

  chat  (max 60): how far chat jumped over its own normal (ratio) + share of reacting messages
  audio (max 40): loudest half-second around the moment vs the clip's loud-talking level (75th pct)
                  (screams, explosions, crashes) - confirms what chat alone can't.

Idea borrowed from Clippy/clipfarm (github.com/ancuong1610/Clippy), re-implemented here.
"""
import subprocess

import numpy as np

SR = 8000      # mono 8 kHz is plenty for loudness
WIN = 0.5      # seconds per loudness window
MIN_SCORE = 35


def loudness(src, start=0.0, length=None):
    """dBFS per 0.5 s window of [start, start+length] in src. Empty array if no audio."""
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{start:.2f}", "-i", src]
    if length:
        cmd += ["-t", f"{length:.2f}"]
    pcm = subprocess.run(cmd + ["-vn", "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"], capture_output=True).stdout
    x = np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0
    n = int(SR * WIN)
    if len(x) < n * 4:
        return np.array([])
    fr = x[: len(x) // n * n].reshape(-1, n)
    return 20 * np.log10(np.sqrt((fr ** 2).mean(axis=1)) + 1e-9)


def audio_jump(db, lo_s, hi_s):
    """Peak inside [lo_s, hi_s] minus the clip's 75th-percentile loudness, in dB.
    (The median gets dragged down by quiet game stretches and made every spike look like a scream.)"""
    if db.size == 0:
        return None
    lo = max(0, int(lo_s / WIN))
    hi = min(db.size, max(lo + 1, int(hi_s / WIN)))
    if lo >= db.size:
        return None
    return float(db[lo:hi].max() - np.percentile(db, 75))


def chat_points(ratio, msgs, react):
    ratio_pts = min(max(ratio - 1.5, 0) / 4.5, 1.0) * 45   # 1.5x -> 0, 6x+ -> 45
    hype_pts = min((react / msgs if msgs else 0) / 0.5, 1.0) * 15  # half the window reacting -> 15
    return ratio_pts + hype_pts


def audio_points(jump_db):
    # Recalibrated for OBS-compressed/limited stream audio: +1.5 dB -> 0, +7.5 dB -> 40
    # (old +3..+12 dB gave 37.5% of live spikes 0.0 pts and median 3.8/40).
    return 0.0 if jump_db is None else min(max(jump_db - 1.5, 0) / 6.0, 1.0) * 40


def moment_score(ev, src=None, start=0.0, length=None, spike=None):
    """ev: detector event (ratio, msgs, react). spike: seconds into [start, start+length] where chat exploded.
    The moment itself is searched 16 s before to 2 s after the spike (chat reacts late)."""
    c = chat_points(ev.get("ratio", 0), ev.get("msgs", 0), ev.get("react", 0))
    jump = None
    if src:
        db = loudness(src, start, length)
        sp = spike if spike is not None else (db.size * WIN) / 2
        jump = audio_jump(db, sp - 16, sp + 2)
    a = audio_points(jump)
    return {"score": round(c + a), "chat": round(c, 1), "audio": round(a, 1),
            "jump_db": None if jump is None else round(jump, 1)}
