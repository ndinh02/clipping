#!/usr/bin/env python3
"""VOD catch-up: find the best moments of a finished stream from its chat, download ONLY those minutes,
score them (chat + audio) and render the winners with render_seam.py, exactly like live.py.

  .venv/bin/python pipeline/vod.py https://www.twitch.tv/videos/123456789 [--top 8] [--min-score 35]
  .venv/bin/python pipeline/vod.py https://www.youtube.com/watch?v=XXXX --streamer IShowSpeed
  options: --from 3600 --to 14400 (only part of the VOD, seconds) | --no-render (just cut + score)

Twitch VOD chat needs tools/twitchdl/TwitchDownloaderCLI (Twitch blocks anonymous GQL for VOD chat).
YouTube uses yt-dlp's live_chat replay. Section download idea from Clippy/clipfarm.
"""
import argparse, bisect, glob, json, os, re, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from chat import SpikeDetector, YT_COLORS  # noqa: E402
from facecam import find_cam  # noqa: E402
from score import chat_points, moment_score, MIN_SCORE  # noqa: E402
from yt_chat_analyze import load as load_yt_chat  # noqa: E402

PY = os.path.join(ROOT, ".venv", "bin", "python")
TDL = os.path.join(ROOT, "tools", "twitchdl", "TwitchDownloaderCLI")
import clipcfg  # noqa: E402
_cap = clipcfg.get("capture")
PRE, POST = float(_cap.get("pre", 70)), float(_cap.get("post", 125))  # same anchor window as live.py (20 Nov audit)


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


class OfflineChat:
    """Same interface as chat.Chat, but over a finished chat log (times = seconds into the VOD)."""

    def __init__(self, msgs):
        self.msgs = sorted(msgs)  # (t, text, user, color)
        self.ts = [m[0] for m in self.msgs]
        self.started = 0.0

    def window_full(self, a, b):
        return self.msgs[bisect.bisect_left(self.ts, a): bisect.bisect_left(self.ts, b)]

    def window(self, a, b):
        return [m[1] for m in self.window_full(a, b)]


def twitch_chat(vid, work):
    path = os.path.join(work, "chat.json")
    if not os.path.exists(path):
        if not os.path.exists(TDL):
            sys.exit(f"TwitchDownloaderCLI missing at {TDL} (see WORKFLOW.md → VOD catch-up)")
        log("downloading Twitch chat…")
        subprocess.run([TDL, "chatdownload", "--id", vid, "-o", path, "--collision", "Overwrite"],
                       check=True, stdout=subprocess.DEVNULL)
    d = json.load(open(path, encoding="utf-8"))
    msgs = [(c["content_offset_seconds"], (c.get("message") or {}).get("body", ""),
             (c.get("commenter") or {}).get("display_name", "?"), (c.get("message") or {}).get("user_color") or "")
            for c in d.get("comments", [])]
    streamer = ((d.get("streamer") or {}).get("name") or "").lower()
    return msgs, streamer


def youtube_chat(url, work):
    base = os.path.join(work, "chat")
    path = base + ".live_chat.json"
    if not os.path.exists(path):
        log("downloading YouTube chat replay…")
        subprocess.run(["yt-dlp", "--no-warnings", "-q", "--js-runtimes", "node", "--skip-download", "--write-subs",
                        "--sub-langs", "live_chat", "-o", base, url], check=True)
    msgs = [(m["t"], m["text"], m["user"], YT_COLORS[sum(map(ord, m["user"])) % len(YT_COLORS)])
            for m in load_yt_chat(path)]
    return msgs


def detect(chat, t_from, t_to):
    det = SpikeDetector(chat, cooldown=75, warmup=60)
    end = min(t_to, chat.ts[-1]) if chat.ts else 0
    evs, t = [], max(t_from, 200)  # detector needs ~3 min of history for its baseline
    while t <= end:
        ev = det.check(now=t)
        if ev:
            ev["chat_pts"] = chat_points(ev["ratio"], ev["msgs"], ev["react"])
            evs.append(ev)
        t += 1
    return evs


def download_section(url, t0, t1, out):
    r = subprocess.run(["yt-dlp", "--no-warnings", "-q", "--js-runtimes", "node",
                        "-f", "bv*[height<=1080]+ba/b[height<=1080]/b", "--merge-output-format", "mp4",
                        "--download-sections", f"*{t0:.0f}-{t1:.0f}", "-o", out, "--force-overwrites", url],
                       capture_output=True, text=True)
    if r.returncode:
        log("yt-dlp: " + (r.stderr.strip().splitlines() or ["?"])[-1])
    return out if os.path.exists(out) else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--streamer", default="")
    ap.add_argument("--top", type=int, default=8, help="max clips to render")
    ap.add_argument("--min-score", type=int, default=MIN_SCORE)
    ap.add_argument("--from", dest="t_from", type=float, default=0)
    ap.add_argument("--to", dest="t_to", type=float, default=float("inf"))
    ap.add_argument("--no-render", action="store_true")
    ap.add_argument("--ad", action="store_true", help="paid campaign source (e.g. Rivet): label clips #ad #Werbung")
    ap.add_argument("--langs", default="", help="also render translated versions for the DE channel, e.g. de")
    ap.add_argument("--out", default=os.path.join(ROOT, "output", "vod"))
    a = ap.parse_args()

    m = re.search(r"twitch\.tv/videos/(\d+)", a.url)
    vid = m.group(1) if m else re.sub(r"\W", "", a.url.split("v=")[-1].split("/")[-1])[:20]
    work = os.path.join(a.out, vid)
    os.makedirs(work, exist_ok=True)
    if m:
        msgs, streamer = twitch_chat(vid, work)
    else:
        msgs, streamer = youtube_chat(a.url, work), ""
    streamer = a.streamer or streamer or "streamer"
    link = f"twitch.tv/{streamer}" if m else f"youtube.com/@{streamer}"
    log(f"{len(msgs)} chat messages; scanning for spikes…")

    evs = detect(OfflineChat(msgs), a.t_from, a.t_to)
    evs.sort(key=lambda e: -e["chat_pts"])
    log(f"{len(evs)} spikes; checking the best {min(len(evs), a.top * 2)} with audio")

    done, cam = 0, None
    logf = os.path.join(a.out, "clips.jsonl")
    for ev in evs[: a.top * 2]:
        if done >= a.top:
            break
        t0 = max(0.0, ev["t"] - PRE)
        tag = f"{int(ev['t'] // 3600):d}h{int(ev['t'] % 3600 // 60):02d}m{int(ev['t'] % 60):02d}s"
        src = download_section(a.url, t0, ev["t"] + POST, os.path.join(work, f"{tag}_src.mp4"))
        if not src:
            log(f"[{tag}] download failed, skipped")
            continue
        sc = moment_score(ev, src, 0, None, spike=ev["t"] - t0)
        rec = {"vod": a.url, "channel": streamer if m else f"yt:{streamer}", "at": tag, **sc, "z": ev["z"], "ratio": ev["ratio"], "type": ev["type"]}
        if sc["score"] < a.min_score:
            os.makedirs(os.path.join(work, "low"), exist_ok=True)
            os.replace(src, os.path.join(work, "low", f"{tag}_s{sc['score']:02d}.mp4"))
            log(f"[{tag}] ⏭  score {sc['score']} (chat {sc['chat']} + audio {sc['audio']}) → low/")
            continue
        done += 1
        if a.no_render:
            keep = os.path.join(work, f"{tag}_s{sc['score']:02d}.mp4")
            os.replace(src, keep)
            log(f"[{tag}] ✂️  score {sc['score']} → {keep}")
            rec["file"] = keep
        else:
            cam = cam or find_cam(src)
            if not cam:
                w, h = map(int, subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                                "stream=width,height", "-of", "csv=p=0", src],
                                               capture_output=True, text=True).stdout.strip().split(","))
                cam = (w // 4, h // 4, w // 2, h // 2)
            cj = os.path.join(work, f"{tag}_chat.json")
            json.dump([[mm[0] - t0, mm[2], mm[3], mm[1]] for mm in OfflineChat(msgs).window_full(t0 - 30, ev["t"] + POST)],
                      open(cj, "w"))
            out = os.path.join(work, f"{tag}_s{sc['score']:02d}.mp4")
            log(f"[{tag}] score {sc['score']} (chat {sc['chat']} + audio {sc['audio']}) → rendering")
            r = subprocess.run([PY, os.path.join(HERE, "render_seam.py"), src, "--cam", ",".join(map(str, cam)),
                                "--start", "0", "--len", f"{ev['t'] + POST - t0:.1f}", "--type", "auto", "--hint", ev["type"],
                                "--trigger", json.dumps({"t_vod": ev["t"], "source": "vod", "type": ev.get("type"),
                                                         "score": sc.get("score"), "z": ev.get("z"),
                                                         "ratio": ev.get("ratio"), "jump_db": sc.get("jump_db")}),
                                "--chat", cj, "--spike", f"{ev['t'] - t0:.1f}", "--streamer", streamer,
                                "--link", link, "--out", out, "--kit", os.path.splitext(out)[0] + ".kit"] + (["--ad"] if a.ad else [])
                               + (["--langs", a.langs] if a.langs else []), capture_output=True, text=True)
            os.remove(cj)
            for d in glob.glob(os.path.join(work, "seam_*")):
                subprocess.run(["rm", "-rf", d])
            if r.returncode:
                why = (r.stderr.strip().splitlines() or ['?'])[-1]
                log(f"[{tag}] {'⏭ context gate skipped it' if r.returncode == 3 else 'render failed'}: {why}")
                continue
            if os.path.exists(src):
                os.remove(src)
            rec["file"] = out
            for l in [l for l in a.langs.split(",") if l and l != "en"]:
                lo = f"{os.path.splitext(out)[0]}.{l}.mp4"
                if os.path.exists(lo):
                    subprocess.run([PY, os.path.join(HERE, "thumbs.py"), lo], capture_output=True)
            rec["hook"] = next((ln[8:] for ln in r.stdout.splitlines() if ln.startswith("banner: ")), "")
            log(f"[{tag}] ✅ {out}  hook: {rec['hook']}")
        with open(logf, "a") as f:
            f.write(json.dumps(rec) + "\n")
    log(f"done: {done} clips in {work}")


if __name__ == "__main__":
    main()
