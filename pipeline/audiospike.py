"""Audio trigger: catch the streamer's own big reactions (scream, laughing fit, yelling at the game) when chat
does NOT spike. Chat stays the main trigger in live.py; this is the second one (user, 18 Nov 23:15).

Works on the recorder's finished 6 s .ts segments (no extra stream download, no model call): loudness per 0.5 s,
compared with the same stream's own last 2 minutes (75th percentile = its normal loud-talking level).

  burst  = the quieter of two neighbouring 0.5 s windows minus that level  -> loud for a full second
  streak = mean of the last 3 s minus that level                          -> loud for a while (laughing, yelling)
  trigger: burst >= 10 dB or streak >= 7 dB, then 120 s cooldown and max 6 audio clips per channel per hour.

Calibrated 18 Nov on ~50 min of Kai, Speed, xQc, CaseOh and Trymacs audio: chat-picked moments only reached
+2..+5 dB, normal talking stays under +8 dB (p99), so >= 10 dB is rare and loud: about 0-15 triggers/h before the
cooldown and hourly cap.

  .venv/bin/python pipeline/audiospike.py VIDEO_OR_BUFFER_DIR   # offline: list the moments it would trigger on
"""
import glob, os, sys, time
from collections import deque

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from score import loudness, WIN  # noqa: E402

BURST_DB, STREAK_DB = 10.0, 7.0
BASE_S, STREAK_S = 120, 3.0


class AudioSpike:
    def __init__(self, seg_dir, cooldown=120, per_hour=6, warmup=60):
        self.dir, self.cooldown, self.per_hour, self.warmup = seg_dir, cooldown, per_hour, warmup
        self.hist = deque()   # (wall time, dB) per 0.5 s window
        self.done = 0         # newest segment start already read
        self.last = 0.0
        self.fired = deque()  # trigger times in the last hour
        self.since = time.time() - 15  # old buffer audio sets the baseline, but never triggers (restart = no repeats)

    def _new_segments(self):
        out = []
        for f in glob.glob(os.path.join(self.dir, "*.ts")):
            try:
                st = int(os.path.basename(f)[:-3])
                if st > self.done and time.time() - os.path.getmtime(f) > 1.5:  # finished segment only
                    out.append((st, f))
            except (ValueError, FileNotFoundError):
                continue
        return sorted(out)

    def check(self):
        """Read new segments; return a live.py event dict for the strongest new trigger, or None."""
        best = None
        for st, f in self._new_segments():
            self.done = st
            try:
                db = loudness(f)
            except Exception:
                continue
            if self.hist and st - self.hist[-1][0] > 30:
                self.hist.clear()  # stream restarted or slot was off: old level means nothing
            for i, d in enumerate(db):
                ev = self.feed(st + i * WIN, float(d))
                if ev and (not best or ev["jump_db"] > best["jump_db"]):
                    best = ev
        if best:
            self.last = best["t"]
            self.fired.append(best["t"])
        return best

    def feed(self, t, d):
        self.hist.append((t, d))
        while self.hist and t - self.hist[0][0] > BASE_S + STREAK_S:
            self.hist.popleft()
        while self.fired and t - self.fired[0] > 3600:
            self.fired.popleft()
        if (t < self.since or t - self.hist[0][0] < self.warmup or t - self.last < self.cooldown
                or len(self.fired) >= self.per_hour):
            return None
        vals = np.array([x for _, x in self.hist])
        n = int(STREAK_S / WIN)
        base = np.percentile(vals[:-n], 75)
        burst = min(vals[-1], vals[-2]) - base
        streak = vals[-n:].mean() - base
        if burst >= BURST_DB or streak >= STREAK_DB:
            return {"t": t, "z": 0, "ratio": 0, "msgs": 0, "react": 0, "clip_calls": 0, "type": "game", "chat": [],
                    "source": "audio", "jump_db": round(float(burst), 1), "streak_db": round(float(streak), 1)}
        return None


def scan(path):
    """Offline: trigger times (s from start) for a video file or a buffer folder."""
    det = AudioSpike("", cooldown=120, per_hour=99, warmup=60)
    det.since = 0
    files = sorted(glob.glob(os.path.join(path, "*.ts"))) if os.path.isdir(path) else [path]
    t0, out = None, []
    for f in files:
        st = int(os.path.basename(f)[:-3]) if os.path.isdir(path) else 0
        t0 = st if t0 is None else t0
        for i, d in enumerate(loudness(f)):
            ev = det.feed(st + i * WIN, float(d))
            if ev:
                det.last = ev["t"]
                out.append((ev["t"] - t0, ev["jump_db"], ev["streak_db"]))
    return out


if __name__ == "__main__":
    for p in sys.argv[1:]:
        for t, b, s in scan(p):
            print(f"{p}: {t:7.1f}s  burst +{b} dB  streak +{s} dB")
