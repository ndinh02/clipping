#!/usr/bin/env python3
"""5-to-1 daily ranking compilation (29 Nov).

Takes the top 5 review-passed GTA 6 `game` / jank clips of the last 24 h (48 h when 24 h has fewer than 5), trims each
to its 8-10 s payoff window (centred on CLIP.decision.json final.moment_in_clip), and stitches them in countdown order
#5 -> #1 into one Short (48-56 s target, never over 58 s). A persistent top-left list (1. .. 5.) fills in as each clip
plays, and a one-line hook sits on top.

Excluded: clips not passed by the 3-agent review, owner-blocked clips, TikTok-only (music) clips, clips with a
copyright_music finding or music under half of the chosen window, clips without a valid YouTube rights record or with
an open content hold, clips without a known payoff second, clips shorter than 8 s.

Output: output/ranking/<YYYY-MM-DD>.mp4 + .txt (all 5 streamers credited) + .ig.txt + .tiktok.txt + .thumb.jpg +
.decision.json (compilation.streamers, so rights.check_clip checks every credited streamer), and a row in
output/ranking/clips.jsonl, which publish.py reads, so review.py and the publishers pick it up like any clip.

Usage:
  .venv/bin/python pipeline/ranking.py plan            # dry run: the 5 picks, their windows, total length
  .venv/bin/python pipeline/ranking.py build [--force] # render today's compilation
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
OUT_DIR = os.path.join(ROOT, "output", "ranking")
LOG = os.path.join(OUT_DIR, "clips.jsonl")
FONTS = os.path.join(HERE, "fonts")
HOOK = "Ranking GTA 6's Craziest Moments 😭"
N = 5
SEG_MIN, SEG_MAX = 8.0, 10.0
TOTAL_MIN, TOTAL_MAX = 48.0, 58.0
W, H = 1080, 1920
GTA = re.compile(r"gta ?(6|vi)|grand theft auto vi", re.I)
JANK = re.compile(r"_jk(\.[a-z]{2})?\.mp4$")


def log(msg):
    print(msg, flush=True)


def probe(f):
    """(duration s, has audio)."""
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type", "-of", "json", f],
                       capture_output=True, text=True)
    d = json.loads(r.stdout or "{}")
    dur = float((d.get("format") or {}).get("duration") or 0)
    return dur, any(s.get("codec_type") == "audio" for s in d.get("streams") or [])


def _focus_gta():
    try:
        import topic
        return bool(topic.ONLY) and bool(GTA.search(str(getattr(topic, "FOCUS", ""))))
    except Exception:
        return False


def _overlap(spans, a, b):
    return sum(max(0.0, min(b, float(y)) - max(a, float(x))) for x, y in spans or [])


def candidates(hours, now=None):
    """Every usable clip of the last `hours` with its payoff window, plus a count of why the others were dropped."""
    import publish as P, review, decision, rights, ownergate
    now = now or time.time()
    revs = review.reviews()
    out, why = [], {}

    def drop(k):
        why[k] = why.get(k, 0) + 1

    for c in P.clips():
        f = c["file"]
        if f.startswith(OUT_DIR):
            continue
        t = c.get("ready") or os.path.getmtime(f)
        if now - float(t) > hours * 3600:
            continue
        jank = bool(JANK.search(os.path.basename(f))) or c.get("lane") == "jank"
        # the clip's own type is the render's TYPE line (the log's "type" is the lane for VOD stories)
        if not (jank or (P.sidecar(f).get("TYPE") or c.get("type")) == "game"):
            drop("not game/jank")
            continue
        r = revs.get(f)
        if not (r and r.get("passed")):
            drop("review not passed")
            continue
        try:
            if ownergate.blocked(f, "youtube"):
                drop("owner blocked")
                continue
        except Exception:
            pass
        game = rights.clip_game(f)
        # VOD stories have no GAME line; vodstory.py only farms GTA VODs while topic focus mode is GTA 6
        story_gta = not game and c.get("source") == "vod_story" and _focus_gta()
        if not (jank or story_gta or GTA.search(game)):
            drop("not GTA 6")
            continue
        if P.tiktok_only(c) or any(x.get("category") == "copyright_music" and x.get("severity") == "BLOCKER"
                                   and x.get("valid", True) for x in r.get("findings") or []):
            drop("music block")
            continue
        who = P.streamer_of(c)
        if not rights.check(who, "youtube", game or "Grand Theft Auto VI").get("ok"):
            drop("no rights record")
            continue
        if rights.content_holds(f) and not rights.content_cleared(f):
            drop("content hold")
            continue
        fin = decision.read(f).get("final") or {}
        if fin.get("moment_in_clip") is None:
            drop("no payoff second")
            continue
        dur, has_audio = probe(f)
        if dur < SEG_MIN:
            drop("shorter than 8 s")
            continue
        pay = float(fin["moment_in_clip"]) + float((fin.get("tease") or {}).get("len") or 0)  # tease sits in front
        seg = min(SEG_MAX, dur)
        start = min(max(0.0, pay - seg / 2), dur - seg)
        if _overlap((r.get("tech") or {}).get("music_spans"), start, start + seg) >= seg / 2:
            drop("music under the payoff window")
            continue
        sc = P.sidecar(f)
        gate = decision.read(f).get("gate") or {}
        out.append({"file": f, "streamer": who, "jank": jank, "q": float((r.get("policy") or {}).get("score") or 0),
                    "gate": float(gate.get("score") or 0), "score": c.get("score"), "start": round(start, 2),
                    "len": round(seg, 2), "payoff": round(pay, 2), "dur": round(dur, 2), "audio": has_audio,
                    "title": sc.get("TITLE", ""), "link": sc.get("LINK") or P.streamer_link(c.get("channel") or who),
                    "game": game or "Grand Theft Auto VI"})
    return out, why


def pick(cands):
    """Best 5 (review quality, then gate score), different streamers first, keeping the total within 48-58 s.
    Returned best-first: [0] is #1."""
    ranked = sorted(cands, key=lambda x: (x["q"], x["gate"]), reverse=True)
    chosen = []

    def fits(x):
        total = sum(y["len"] for y in chosen) + x["len"]
        left = N - len(chosen) - 1
        return total + left * SEG_MAX >= TOTAL_MIN and total + left * SEG_MIN <= TOTAL_MAX

    for distinct in (True, False):
        for x in ranked:
            if len(chosen) == N:
                break
            if x in chosen or (distinct and x["streamer"] in {y["streamer"] for y in chosen}) or not fits(x):
                continue
            chosen.append(x)
    return sorted(chosen, key=lambda x: (x["q"], x["gate"]), reverse=True)


def make_plan(now=None):
    for hours in (24, 48):
        cands, why = candidates(hours, now)
        top = pick(cands)
        if len(top) == N:
            break
    order = list(reversed(top))  # play order: #5 first, #1 last
    t, segs = 0.0, []
    for i, x in enumerate(order):
        segs.append({**x, "rank": N - i, "at": round(t, 2)})
        t += x["len"]
    return {"hours": hours, "candidates": len(cands), "dropped": why, "segments": segs, "total": round(t, 2),
            "ok": len(segs) == N and TOTAL_MIN <= t <= TOTAL_MAX}


def print_plan(p):
    log(f"window: last {p['hours']} h, {p['candidates']} usable clip(s); dropped: "
        + (", ".join(f"{k} {v}" for k, v in sorted(p["dropped"].items(), key=lambda kv: -kv[1])) or "none"))
    for s in p["segments"]:
        log(f"  #{s['rank']}  @{s['streamer']:<14} q {s['q']:.1f} gate {s['gate']:.0f}  "
            f"{s['start']:.1f}-{s['start'] + s['len']:.1f}s of {s['dur']:.1f}s (payoff {s['payoff']:.1f}s) "
            f"-> plays {s['at']:.1f}-{s['at'] + s['len']:.1f}s  {'[jank] ' if s['jank'] else ''}"
            f"{os.path.relpath(s['file'], ROOT)}")
    log(f"total: {p['total']:.1f} s (target {TOTAL_MIN:.0f}-56, max {TOTAL_MAX:.0f})  -> {'OK' if p['ok'] else 'NOT BUILDABLE'}")


# ---------- render ----------

def _t(s):
    return f"{int(s // 3600)}:{int(s % 3600 // 60):02d}:{s % 60:05.2f}"


def _esc(s):
    return s.replace("\\", "").replace("{", "(").replace("}", ")")


def build_ass(segs, total):
    """Hook line on top + the 1..5 list top-left; a rank's name fills in when its clip starts (yellow while playing).
    The hook is drawn without the emoji (libass has no colour emoji; the title keeps it)."""
    hook = _esc(re.sub(r"[^\x00-⿿]+", "", HOOK).strip())
    hdr = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Hook,Helvetica Neue,60,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,3,16,0,8,40,40,40,1
Style: List,Helvetica Neue,50,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,5,2,7,40,40,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = [f"Dialogue: 5,{_t(0)},{_t(total)},Hook,,0,0,0,,{hook}"]
    for s in segs:
        y = 170 + (s["rank"] - 1) * 74  # 1. on top, 5. at the bottom; fills from 5 up
        pos = f"{{\\an7\\pos(40,{y})}}"
        name = _esc(s["streamer"])
        end = s["at"] + s["len"]
        if s["at"] > 0:
            ev.append(f"Dialogue: 4,{_t(0)},{_t(s['at'])},List,,0,0,0,,{pos}{s['rank']}.")
        ev.append(f"Dialogue: 4,{_t(s['at'])},{_t(end)},List,,0,0,0,,"
                  f"{pos}{{\\c&H00E6FF&\\fscx80\\fscy80\\t(0,180,\\fscx100\\fscy100)}}{s['rank']}. {name}")
        if end < total:
            ev.append(f"Dialogue: 4,{_t(end)},{_t(total)},List,,0,0,0,,{pos}{s['rank']}. {name}")
    return hdr + "\n".join(ev) + "\n"


def render(p, out):
    segs, total = p["segments"], p["total"]
    tmp = tempfile.mkdtemp(prefix="ranking_", dir=OUT_DIR)
    try:
        ass = os.path.join(tmp, "list.ass")
        open(ass, "w", encoding="utf-8").write(build_ass(segs, total))
        cmd, fc = ["ffmpeg", "-v", "error", "-y"], []
        for s in segs:
            cmd += ["-ss", f"{s['start']:.3f}", "-t", f"{s['len']:.3f}", "-i", s["file"]]
        for i, s in enumerate(segs):
            L = s["len"]
            fc.append(f"[{i}:v]scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2,"
                      f"setsar=1,fps=30,format=yuv420p,trim=duration={L:.3f},setpts=PTS-STARTPTS[v{i}]")
            src = f"[{i}:a]" if s["audio"] else f"aevalsrc=0:c=stereo:s=48000:d={L:.3f},"
            fc.append(f"{src}aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,atrim=duration={L:.3f},"
                      f"asetpts=PTS-STARTPTS,afade=t=in:d=0.06,afade=t=out:st={max(0.0, L - 0.08):.3f}:d=0.08[a{i}]")
        fc.append("".join(f"[v{i}][a{i}]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=1:a=1[cv][ca]")
        fc.append(f"[cv]ass={ass.replace(':', chr(92) + ':')}:fontsdir={FONTS.replace(':', chr(92) + ':')}[vout]")
        tmp_out = os.path.join(tmp, "out.mp4")
        cmd += ["-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "[ca]",
                "-c:v", "h264_videotoolbox", "-b:v", "10M", "-profile:v", "high", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "192k", "-t", f"{min(total, TOTAL_MAX):.3f}", "-movflags", "+faststart", tmp_out]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode or not os.path.exists(tmp_out):
            raise RuntimeError(f"ffmpeg failed: {r.stderr.strip()[-400:]}")
        shutil.move(tmp_out, out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    one = segs[-1]  # cover: #1's payoff frame, list + hook already burned in
    at = one["at"] + min(one["len"] - 0.2, max(0.0, one["payoff"] - one["start"]))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{at:.2f}", "-i", out, "-frames:v", "1", "-q:v", "2",
                    os.path.splitext(out)[0] + ".thumb.jpg"], capture_output=True)


def write_texts(p, out):
    base = os.path.splitext(out)[0]
    best_first = list(reversed(p["segments"]))
    countdown = "  ".join(f"#{s['rank']} @{s['streamer']}" for s in p["segments"])
    tags = "#gta6 #gta #gtavi #ranking #shorts"
    credits = [f"🎥 #{s['rank']} @{s['streamer']}" + (f" {s['link']}" if s["link"] else "") for s in best_first]
    with open(base + ".txt", "w", encoding="utf-8") as fh:
        fh.write(f"TITLE: {HOOK}\nPIN: Which one should have been #1? 👇\nTYPE: game\nBANNER: \n"
                 f"CAPTION: Countdown: {countdown}\nTAGS: {tags}\nGAME: Grand Theft Auto VI\n" + "\n".join(credits) + "\n")
    names = " ".join(f"@{s['streamer']}" for s in best_first)
    with open(base + ".tiktok.txt", "w", encoding="utf-8") as fh:
        fh.write(f"{HOOK} {tags}"[:150] + f"\n🎥 {names}\n")
    with open(base + ".ig.txt", "w", encoding="utf-8") as fh:
        fh.write(f"{HOOK}\nCountdown: {countdown}\n\n" + "\n".join(credits) + f"\n{tags}\n")


def build(force=False):
    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, time.strftime("%Y-%m-%d") + ".mp4")
    if os.path.exists(out) and not force:
        sys.exit(f"{os.path.relpath(out, ROOT)} already exists (use --force to rebuild)")
    p = make_plan()
    print_plan(p)
    if not p["ok"]:
        sys.exit("not building: need 5 usable clips and a 48-58 s total")
    render(p, out)
    dur, _ = probe(out)
    if dur > TOTAL_MAX + 0.1:
        os.remove(out)
        sys.exit(f"render came out {dur:.1f} s (> {TOTAL_MAX:.0f} s); removed")
    write_texts(p, out)
    import decision
    streamers = [s["streamer"] for s in reversed(p["segments"])]
    decision.update(out, {
        "format": "ranking",
        "compilation": {"kind": "ranking", "streamers": streamers,
                        "clips": [{k: s[k] for k in ("rank", "file", "streamer", "start", "len", "payoff", "at", "q")}
                                  for s in p["segments"]]},
        "final": {"duration": round(dur, 1), "moment_in_clip": round(p["segments"][-1]["at"], 1)},
    })
    row = {"channel": streamers[0], "streamers": streamers, "file": out, "type": "game", "source": "ranking",
           "lane": "ranking", "hook": HOOK, "score": max((s.get("score") or 0) for s in p["segments"]) or None,
           "ready": time.time()}
    rows = [json.loads(ln) for ln in open(LOG, encoding="utf-8")] if os.path.exists(LOG) else []
    if not any(r.get("file") == out for r in rows):
        with open(LOG, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    log(f"done: {os.path.relpath(out, ROOT)} ({dur:.1f} s) + .txt/.ig.txt/.tiktok.txt/.thumb.jpg, queued for review")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan", help="dry run: picks, windows, total length")
    b = sub.add_parser("build", help="render today's compilation")
    b.add_argument("--force", action="store_true", help="rebuild today's file")
    a = ap.parse_args()
    if a.cmd == "plan":
        p = make_plan()
        print_plan(p)
        sys.exit(0 if p["ok"] else 1)
    build(a.force)


if __name__ == "__main__":
    main()
