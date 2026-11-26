"""Music detector: where in a clip does a SONG play? (24 Nov 2026, after YouTube Content ID blocked 3 Shorts.)

YouTube blocked Shorts that carried 37-99 s of a copyrighted song (GTA 6 in-game radio / the streamer's music).
The reviewers only see frames + transcript, so this gives them (and the renderer) an ear.

Model: PANNs MobileNetV1 AudioSet tagger (Kong et al. 2020, mAP 0.389, 23.6 MB, MIT), weights from
https://zenodo.org/record/3987831 in pipeline/models/panns/. The checkpoint carries its own STFT kernels and mel
filterbank, so no librosa/torchlibrosa is needed. We read the AudioSet "Music" class (+ singing/song classes) over
short windows -> per-second music probability -> spans.

  .venv/bin/python pipeline/musicdetect.py CLIP.mp4 [...]      # spans + music seconds
  musicdetect.scan(path) -> {"music_s", "ratio", "spans": [[a, b], ...], "dur", "per_s": [...]}
"""
import json, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
WEIGHTS = os.path.join(HERE, "models", "panns", "MobileNetV1_mAP0.389.pth")
SR = 32000
# AudioSet class indices (class_labels_indices.csv): 137 Music, 27 Singing, 28 Choir, 31 Child singing,
# 32 Synthetic singing, 33 Rapping, 251 Pop music .. are music genres; we take Music + the vocal-music classes.
MUSIC = 137
VOCAL = (27, 28, 31, 32, 33)
WIN, HOP = 2.0, 1.0          # seconds
THRESH = 0.30                # per-second music probability counted as "song playing" (calibrated 24 Nov)
MIN_SPAN = 4.0               # shorter music bits (stings, jingles) are ignored

_model = None


def _build():
    import torch
    import torch.nn as nn
    import torch.nn.functional as F

    def conv_bn(i, o, s):
        return nn.Sequential(nn.Conv2d(i, o, 3, 1, 1, bias=False), nn.AvgPool2d(s), nn.BatchNorm2d(o), nn.ReLU(True))

    def conv_dw(i, o, s):
        return nn.Sequential(nn.Conv2d(i, i, 3, 1, 1, groups=i, bias=False), nn.AvgPool2d(s), nn.BatchNorm2d(i),
                             nn.ReLU(True), nn.Conv2d(i, o, 1, 1, 0, bias=False), nn.BatchNorm2d(o), nn.ReLU(True))

    class Net(nn.Module):
        def __init__(self):
            super().__init__()
            self.stft_real = nn.Parameter(torch.zeros(513, 1, 1024), requires_grad=False)
            self.stft_imag = nn.Parameter(torch.zeros(513, 1, 1024), requires_grad=False)
            self.melW = nn.Parameter(torch.zeros(513, 64), requires_grad=False)
            self.bn0 = nn.BatchNorm2d(64)
            self.features = nn.Sequential(
                conv_bn(1, 32, 2), conv_dw(32, 64, 1), conv_dw(64, 128, 2), conv_dw(128, 128, 1),
                conv_dw(128, 256, 2), conv_dw(256, 256, 1), conv_dw(256, 512, 2), conv_dw(512, 512, 1),
                conv_dw(512, 512, 1), conv_dw(512, 512, 1), conv_dw(512, 512, 1), conv_dw(512, 512, 1),
                conv_dw(512, 1024, 2), conv_dw(1024, 1024, 1))
            self.fc1 = nn.Linear(1024, 1024)
            self.fc_audioset = nn.Linear(1024, 527)

        def forward(self, wav):  # (B, samples) at 32 kHz
            x = F.pad(wav[:, None, :], (512, 512), mode="reflect")
            re = F.conv1d(x, self.stft_real, stride=320)
            im = F.conv1d(x, self.stft_imag, stride=320)
            power = (re ** 2 + im ** 2).transpose(1, 2)                 # (B, T, 513)
            mel = torch.matmul(power, self.melW)                        # (B, T, 64)
            x = 10.0 * torch.log10(torch.clamp(mel, min=1e-10))[:, None]  # (B, 1, T, 64), ref 1.0, no top_db
            x = self.bn0(x.transpose(1, 3)).transpose(1, 3)
            x = self.features(x)
            x = torch.mean(x, dim=3)
            x = torch.max(x, dim=2)[0] + torch.mean(x, dim=2)
            x = F.relu(self.fc1(x))
            return torch.sigmoid(self.fc_audioset(x))

    sd = torch.load(WEIGHTS, map_location="cpu", weights_only=True)["model"]
    sd = {k.replace("spectrogram_extractor.stft.conv_real.weight", "stft_real")
          .replace("spectrogram_extractor.stft.conv_imag.weight", "stft_imag")
          .replace("logmel_extractor.melW", "melW"): v for k, v in sd.items()}
    net = Net()
    net.load_state_dict(sd, strict=True)
    net.eval()
    torch.set_num_threads(2)  # never starve the live recorders / renders
    return net


def model():
    global _model
    if _model is None:
        _model = _build()
    return _model


def available():
    return os.path.exists(WEIGHTS)


def load_audio(path, start=0.0, length=None):
    import numpy as np
    cmd = ["ffmpeg", "-v", "error", "-ss", f"{start:.3f}", "-i", path]
    if length:
        cmd += ["-t", f"{length:.3f}"]
    cmd += ["-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    r = subprocess.run(cmd, capture_output=True, timeout=300)
    return np.frombuffer(r.stdout, np.float32).copy()


def probs(wav):
    """-> list of (t_center, music_p, vocal_p) for WIN-s windows every HOP s."""
    import numpy as np
    import torch
    n, h = int(WIN * SR), int(HOP * SR)
    if len(wav) < n:
        wav = np.pad(wav, (0, n - len(wav)))
    starts = list(range(0, len(wav) - n + 1, h)) or [0]
    out = []
    with torch.no_grad():
        for i in range(0, len(starts), 32):
            b = torch.from_numpy(np.stack([wav[s:s + n] for s in starts[i:i + 32]]))
            p = model()(b).numpy()
            for s, row in zip(starts[i:i + 32], p):
                out.append((s / SR + WIN / 2, float(row[MUSIC]), float(max(row[j] for j in VOCAL))))
    return out


def spans_of(per_s, thresh=THRESH, min_span=MIN_SPAN, gap=2.0):
    sp = []
    for t, p in per_s:
        if p < thresh:
            continue
        if sp and t - sp[-1][1] <= gap:
            sp[-1][1] = t + HOP / 2
        else:
            sp.append([max(0.0, t - HOP / 2), t + HOP / 2])
    return [[round(a, 1), round(b, 1)] for a, b in sp if b - a >= min_span]


def scan(path, start=0.0, length=None):
    """Music spans of a clip (or a part of a source). Times are relative to `start`."""
    wav = load_audio(path, start, length)
    dur = len(wav) / SR
    pr = probs(wav)
    per_s = [(round(t, 1), round(m, 3)) for t, m, _ in pr]
    sp = spans_of(per_s)
    music_s = round(sum(b - a for a, b in sp), 1)
    return {"dur": round(dur, 1), "music_s": music_s, "ratio": round(music_s / dur, 2) if dur else 0.0,
            "spans": sp, "vocal_max": round(max((v for _, _, v in pr), default=0.0), 3), "per_s": per_s}


def summary(r):
    if not r:
        return ""
    if not r["spans"]:
        return f"MUSIC detector: no song detected ({r['dur']:.0f} s clip)."
    return (f"MUSIC detector (AudioSet tagger; fires on songs AND on instrumental game score): song-like music for "
            f"{r['music_s']:.0f} of {r['dur']:.0f} s at " + ", ".join(f"{a:.0f}-{b:.0f}s" for a, b in r["spans"]) + ".")


if __name__ == "__main__":
    for f in sys.argv[1:]:
        r = scan(f)
        r.pop("per_s")
        print(f, json.dumps(r))
