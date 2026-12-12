#!/usr/bin/env python3
"""Casual GTA 6 Shorts: music reactions plus funny/janky gameplay, capped at 35 seconds.

This lane reuses the gameplay lane's source discovery, viewer-clip clustering,
ranking and VOD renderer. It only adds a music-title signal and post-render
music routing: music-confirmed clips receive a ``.tiktok_only`` marker and
skip YouTube, while every other approved clip remains available to both apps.

  .venv/bin/python lanes/casual-shorts/casual.py sources --dry
  .venv/bin/python lanes/casual-shorts/casual.py plan [VOD_ID]
  .venv/bin/python lanes/casual-shorts/casual.py cut [VOD_ID] [--top N]
  .venv/bin/python lanes/casual-shorts/casual.py status
"""
import argparse
import importlib.util
import json
import os
import re
import sys
import tempfile

LANE_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(LANE_DIR))
PIPELINE = os.path.join(ROOT, "pipeline")
sys.path.insert(0, PIPELINE)
os.environ["CLIP_LANE"] = "casual-shorts"

import clipcfg  # noqa: E402

LANE = "casual-shorts"
OUT = os.path.join(ROOT, "output", "casual")
LOG = os.path.join(OUT, "clips.jsonl")
MUSIC_TITLE = re.compile(r"\b(song|radio|music|vib(?:e|ing|es)?|danc(?:e|ing)|came on|soundtrack|playlist|"
                         r"drake|gorillaz|depeche mode)\b", re.I)


def _gameplay():
    path = os.path.join(ROOT, "lanes", "gta6-gameplay", "gameplay.py")
    spec = importlib.util.spec_from_file_location("casual_gameplay", path)
    if not spec or not spec.loader:
        raise RuntimeError("could not load gameplay lane helpers")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


G = _gameplay()


def cfg():
    return clipcfg.get("casual")


def _configure_helpers():
    """Point the shared gameplay implementation at this lane without copying it."""
    G.LANE, G.OUT = LANE, OUT
    G.SOURCES, G.LOG = os.path.join(OUT, "sources.jsonl"), LOG
    G.BUCKET_RX = {"music": MUSIC_TITLE, "funny": G.BUCKET_RX["funny"]}
    G.cfg = cfg
    G.inputs = lambda: __import__("lanes").lane(LANE).get("inputs", {})


_configure_helpers()


def _read_jsonl(path):
    return G.read_jsonl(path)


def _replace_sidecar(path, values):
    """Update title metadata while retaining GAME/LINK/credit lines written by the renderer."""
    try:
        lines = open(path, encoding="utf-8").read().splitlines()
    except OSError:
        lines = []
    seen, out = set(), []
    for line in lines:
        key, sep, _ = line.partition(":")
        if sep and key in values:
            out.append(f"{key}: {values[key]}")
            seen.add(key)
        else:
            out.append(line)
    for key, value in values.items():
        if key not in seen:
            out.append(f"{key}: {value}")
    fd, tmp = tempfile.mkstemp(prefix="casual_", dir=os.path.dirname(path), text=True)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write("\n".join(out).rstrip() + "\n")
    os.replace(tmp, path)


def _read_sidecar(path):
    """Read KEY: VALUE fields from an existing .txt sidecar."""
    out = {}
    try:
        for line in open(path, encoding="utf-8"):
            k, sep, v = line.partition(":")
            if sep and k.isupper() and k.isalpha():
                out[k.strip()] = v.strip()
    except OSError:
        pass
    return out


def casual_text(row, sidecar=None):
    """A clip-specific short lowercase viewer-voice line (never duplicate-spamming the same 2 static lines).
    Reuses the clip's own burned-in BANNER or CAPTION first so video text and upload text stay in sync."""
    sc = sidecar if sidecar is not None else _read_sidecar(os.path.splitext(row.get("file") or "")[0] + ".txt")
    bucket = row.get("bucket")
    streamer = (row.get("channel") or row.get("streamer") or "").removeprefix("yt:").rstrip("_")
    cand = (sc.get("BANNER") or row.get("hook") or "").strip()
    if not cand:
        cap = (sc.get("CAPTION") or "").split(" · ")[0].strip()
        cap = re.split(r"[?]", cap)[0].strip()
        if 4 <= len(cap) <= 95:
            cand = cap
    if not cand and sc.get("TITLE"):
        cand = re.sub(r"\s*#shorts?\b", "", sc["TITLE"], flags=re.I).strip()
    if cand:
        line = cand[0].lower() + cand[1:] if len(cand) > 1 and cand[0].isupper() and not cand[:2].isupper() else cand
    else:
        try:
            she = {s.lower() for s in (clipcfg.get("streamer_pronouns") or {}).get("she") or []}
            pron = "her" if streamer.lower() in she else "him"
        except Exception:
            pron = "them"
        if bucket == "music":
            line = "this radio track dropped at the wildest moment 😭"
        else:
            line = f"gta 6 really caught {pron} off guard 😭"
    tag_list = [f"#{streamer}"] if streamer else []
    tag_list.append("#gta6")
    if bucket == "music":
        tag_list.append("#gta6music")
    tags = " ".join(tag_list)
    return line[:110].strip(), tags


def mark_tiktok_only(path, music):
    marker = os.path.splitext(path)[0] + ".tiktok_only"
    fd, tmp = tempfile.mkstemp(prefix="casual_music_", dir=os.path.dirname(marker), text=True)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        json.dump({"music_ratio": music["ratio"], "music_s": music["music_s"], "spans": music["spans"]}, fh)
        fh.write("\n")
    os.replace(tmp, marker)


def mark_log_row(path, music, tiktok_only):
    """Persist every completed routing decision in the lane log.

    ``casual_routed`` is deliberately written for both paths.  If the process is
    interrupted after vod.py has appended the render row, the next watch pass can
    identify and finish that one row rather than letting it reach a publisher
    unclassified.
    """
    try:
        lines = open(LOG, encoding="utf-8").readlines()
    except OSError:
        return
    out = []
    for line in lines:
        try:
            row = json.loads(line)
        except ValueError:
            out.append(line)
            continue
        if row.get("file") == path:
            row.update(casual_routed=True, tiktok_only=tiktok_only, music_ratio=music["ratio"],
                       music_s=music["music_s"], music_spans=music["spans"])
            line = json.dumps(row, ensure_ascii=False) + "\n"
        out.append(line)
    fd, tmp = tempfile.mkstemp(prefix="casual_log_", dir=os.path.dirname(LOG), text=True)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.writelines(out)
    os.replace(tmp, LOG)


def finish_rows(before=None):
    """Finish and persist routing for each unclassified rendered row.

    ``vod.py`` owns the render log and appends a row before this lane can inspect
    the finished file.  Keeping this idempotent makes a service restart recover
    any row left behind between those two operations.
    """
    try:
        import musicdetect
    except Exception as exc:
        G.log(f"music detector unavailable: {exc}")
        return 0
    threshold, marked = float(cfg().get("music_ratio", 0.3)), 0
    known = set(before or ())
    for row in _read_jsonl(LOG):
        path = row.get("file") or ""
        if not path or path in known or row.get("casual_routed") or not os.path.exists(path):
            continue
        base = os.path.splitext(path)[0]
        sc = _read_sidecar(base + ".txt")
        line, tags = casual_text(row, sc)
        # Preserve already-burned BANNER so .txt never desyncs from the rendered video
        upd = {"TITLE": line, "CAPTION": line, "TAGS": tags}
        if not sc.get("BANNER"):
            upd["BANNER"] = line
        _replace_sidecar(base + ".txt", upd)
        streamer = (row.get("channel") or row.get("streamer") or "").removeprefix("yt:")
        cred = f"🎥 @{streamer}\n" if streamer else ""
        with open(base + ".tiktok.txt", "w", encoding="utf-8") as fh:
            fh.write(f"{line}\n{cred}{tags}\n")
        try:
            music = musicdetect.scan(path)
        except Exception as exc:
            G.log(f"music scan failed for {os.path.basename(path)}: {exc}")
            continue
        is_tiktok_only = music["ratio"] >= threshold
        if is_tiktok_only:
            mark_tiktok_only(path, music)
            marked += 1
            G.log(f"TikTok-only music: {os.path.basename(path)} ({music['music_s']:.1f}s, {music['ratio']:.0%})")
        mark_log_row(path, music, is_tiktok_only)
    return marked


def cut(src, top=None):
    # Also recover rows left by a manually interrupted `cut`, not just the watch service.
    try:
        recovered = finish_rows()
        if recovered:
            G.log(f"casual recovery: {recovered} earlier clip(s) marked TikTok-only")
    except Exception as exc:
        G.log(f"casual routing recovery failed: {exc}")
    before = {r.get("file") for r in _read_jsonl(LOG) if r.get("file")}
    made = G.cut(src, top)
    if made:
        marked = finish_rows(before)
        G.log(f"casual routing: {marked}/{made} new clip(s) TikTok-only")
    return made


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["sources", "plan", "cut", "status", "watch"])
    ap.add_argument("vod", nargs="?", help="plan/cut: queued VOD id (default: most-viewed queued VOD)")
    ap.add_argument("--dry", action="store_true", help="sources: list, do not queue")
    ap.add_argument("--top", type=int, help="cut: max clips to render")
    a = ap.parse_args()
    if a.cmd == "sources":
        G.cmd_sources(a.dry)
    elif a.cmd == "plan":
        G.cmd_plan(a.vod)
    elif a.cmd == "cut":
        src = G.queued().get(a.vod) if a.vod else G.next_queued()
        if not src:
            raise SystemExit("nothing queued (run: casual.py sources)")
        cut(src, a.top)
    elif a.cmd == "status":
        G.cmd_status()
    else:
        G.cmd_watch = lambda: None  # avoid using gameplay's cut() in its watch loop
        G.log(f"{LANE} lane on: sources every {cfg().get('every_h', 6)} h; run cut after queueing")
        # Reuse the existing service loop, swapping in this lane's post-render routing.
        import time
        last = 0.0
        while True:
            try:
                recovered = finish_rows()
                if recovered:
                    G.log(f"casual recovery: {recovered} clip(s) marked TikTok-only")
            except Exception as exc:
                G.log(f"casual routing recovery failed: {exc}")
            if time.time() - last >= float(cfg().get("every_h", 6)) * 3600:
                try:
                    G.cmd_sources()
                except Exception as exc:
                    G.log(f"sources failed: {exc}")
                last = time.time()
            src = G.next_queued() if G.buffer_count() < int(cfg().get("buffer", 8)) else None
            if src:
                try:
                    cut(src)
                except Exception as exc:
                    G.set_state(src["id"], state="failed", why=str(exc)[:200])
                    G.log(f"cut failed: {exc}")
                continue
            time.sleep(20 * 60)


if __name__ == "__main__":
    main()
