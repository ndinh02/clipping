#!/usr/bin/env python3
"""Launch-day checklist in 20 seconds:  .venv/bin/python pipeline/preflight.py
Checks tools, Twitch API keys, Claude CLI (Haiku hooks), Whisper model, fonts, disk, power and network."""
import os, re, shutil, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
bad = 0


def check(name, ok, detail=""):
    global bad
    bad += not ok
    print(f"{'✅' if ok else '❌'} {name}{(' - ' + detail) if detail else ''}", flush=True)


def run(cmd, t=30):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=t)
        return r.returncode, (r.stdout + r.stderr).strip()
    except Exception as e:
        return 1, str(e)


for tool in ["ffmpeg", "ffprobe", "yt-dlp", "node"]:
    check(tool, bool(shutil.which(tool)))
check("streamlink", os.path.exists(os.path.join(ROOT, ".venv", "bin", "streamlink")))
check("claude CLI", bool(shutil.which("claude")))

try:
    from twitch_api import Helix
    n = len(Helix().live(["xqc", "kaicenat"]))
    check("Twitch API (.env keys)", True, f"{n} of 2 test channels live")
except Exception as e:
    check("Twitch API (.env keys)", False, f"{e} → slot picker falls back to watchlist order")

from llm import _zai
t = time.time()
try:  # z.ai ping is free; the paid Claude "Reply OK" ping was removed (cost cut, 18 Nov)
    out = _zai("Reply with exactly: OK", 45)
    check("z.ai GLM API (banners, main)", "OK" in out, f"{time.time() - t:.0f}s")
except Exception as e:
    check("z.ai GLM API (banners, main)", False, str(e)[-120:])
code, out = run(["claude", "--version"], 20)  # free: proves the CLI starts; login problems show up in review logs
check("Claude CLI starts (backup + visual reviewer)", code == 0, out.strip()[:40])

hub = os.path.expanduser("~/.cache/huggingface/hub/models--mlx-community--whisper-large-v3-turbo")
check("Whisper small model cached", os.path.isdir(hub))
fonts = os.listdir(os.path.join(HERE, "fonts")) if os.path.isdir(os.path.join(HERE, "fonts")) else []
check("fonts", len(fonts) >= 2, ", ".join(fonts))

free = shutil.disk_usage(ROOT).free / 1e9
check("disk free", free > 20, f"{free:.0f} GB")
_, batt = run(["pmset", "-g", "batt"])
check("plugged in", "AC Power" in batt, batt.splitlines()[0] if batt else "")

code, out = run(["curl", "-s", "-o", "/dev/null", "-w", "%{speed_download}",
                 "https://speed.cloudflare.com/__down?bytes=25000000"], 60)
mbps = float(out or 0) * 8 / 1e6 if code == 0 else 0
check("download speed", mbps > 25, f"{mbps:.0f} Mbps (4 streams at 1080p60 need ~30)")

# YouTube: a sign-in that silently expired (Google "Testing" apps: refresh tokens die after 7 days) = no uploads at peak
try:
    import json as _j, publish as _p
    _only = os.environ.get("POST_ACCOUNTS", "").split()   # 27 Nov: only the accounts this launch posts with
    for acct in _p.load_accounts():
        if _only and acct not in _only:
            continue
        _p.use_account(acct)
        if not os.path.exists(_p.TOKEN):
            check(f"YouTube sign-in [{acct}]", acct != "en", "not signed in" + (" (optional)" if acct != "en" else ""))
            continue
        try:
            cid, handle, _t = _p.my_channel(_p.service())
            check(f"YouTube sign-in [{acct}]", True, handle or cid)
        except BaseException as e:
            check(f"YouTube sign-in [{acct}]", False, f"{str(e)[-90:]} → publish.py auth --account {acct}")
    _j.load(open(_p.SCHEDULE))
    check("schedule.json valid", True)
except Exception as e:
    check("YouTube / schedule.json", False, str(e)[-120:])

_, therm = run(["pmset", "-g", "therm"])
lim = re.search(r"CPU_Speed_Limit\s*=\s*(\d+)", therm or "")
check("Mac not throttling", not lim or int(lim.group(1)) >= 90,
      f"CPU speed limit {lim.group(1)}%" if lim else "no thermal warning")

print("\nREADY ✅" if not bad else f"\n{bad} problem(s) ❌ - fix before going live")
