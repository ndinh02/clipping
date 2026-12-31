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
  .venv/bin/python pipeline/ranking.py watch           # launch.sh service "ranking" (gta6-gameplay lane): daily at
                                                       # clipping.json ranking.run_at; clips used before are skipped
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


def used_clips():
    """Clip files already used in an earlier ranking (each output/ranking/*.decision.json compilation.clips)."""
    import decision
    out = set()
    for n in os.listdir(OUT_DIR) if os.path.isdir(OUT_DIR) else []:
        if n.endswith(".mp4"):
            for x in (decision.read(os.path.join(OUT_DIR, n)).get("compilation") or {}).get("clips") or []:
                out.add(x.get("file"))
    return out


def _display_name(login):
    """'caseoh_' -> 'CaseOh', 'jasontheween' -> 'JasonTheWeen' via titler.DISPLAY."""
    try:
        import titler
        return titler.DISPLAY.get((login or "").lower(), login or "")
    except Exception:
        return login or ""


_FALLBACK_STOP = {"the", "a", "an", "in", "on", "at", "to", "of", "for", "with", "after", "before", "while", "when",
                  "as", "by", "from", "his", "her", "their", "its", "this", "that", "is", "was", "are", "says",
                  "asks", "calls", "tells", "gets", "goes", "sees", "gta", "vi", "6", "shorts", "really", "actually",
                  "completely", "just", "over", "into", "out", "off", "down", "up"}


def _fallback_label(c):
    """Short 2-3 word concrete moment label from the clip's title/banner (offline, deterministic, no LLM call)."""
    src = c.get("title") or c.get("banner") or ""
    disp = (c.get("display") or _display_name(c.get("streamer") or "")).lower()
    login = (c.get("streamer") or "").lower().rstrip("_")
    skip = _FALLBACK_STOP | {w for w in re.findall(r"[a-z0-9]+", f"{disp} {login}") if len(w) >= 3}
    # Prefer a short quoted phrase if present (skipping internal contraction apostrophes)
    q_rx = r'"([^"]{3,22})"|“([^”]{3,22})”|(?<!\w)\'((?:[^\']|(?<=\w)\'(?=\w)){3,22})\'(?!\w)'
    for m_q in re.finditer(q_rx, src):
        q = next(g for g in m_q.groups() if g is not None).strip()
        ws = re.findall(r"[A-Za-z0-9']+", q)
        if 1 <= len(ws) <= 3:
            return q.title()[:22]
    clean = re.sub(r"\b(in )?gta ?(6|vi)\b", "", src, flags=re.I)
    words = [w for w in re.findall(r"[A-Za-z0-9']+", clean) if w.lower().rstrip("'s") not in skip and len(w) >= 3]
    return " ".join(words[:3]).title()[:22] or "Wild Moment"


def _intensity_score(c):
    """Deterministic entertainment/craziness pre-score (0-100) from context-gate subscores, moment kind, and chat/audio hype.
    Replaces sorting blindly by review QA score (AUC 0.51)."""
    kind_bonus = {"crash_fail": 14, "stunt": 14, "story": 10, "action": 5, "weird_world": 4}.get(c.get("kind") or "", 0)
    sur = float(c.get("surprise") if c.get("surprise") is not None else c.get("gate") or 5.0)
    pay = float(c.get("payoff_pts") if c.get("payoff_pts") is not None else c.get("gate") or 5.0)
    stk = float(c.get("stakes") if c.get("stakes") is not None else c.get("gate") or 5.0)
    leg = float(c.get("legible") if c.get("legible") is not None else 6.0)
    gate = float(c.get("gate") or 5.0)
    sig = min(100.0, float(c.get("score") or 55.0))
    return round(2.5 * sur + 2.5 * pay + 1.5 * stk + 1.0 * leg + 1.5 * gate + 0.15 * sig + kind_bonus, 2)


def candidates(hours, now=None):
    """Every usable clip of the last `hours` with its payoff window + rich story metadata for AI craziness ranking."""
    import publish as P, review, decision, rights, ownergate
    now = now or time.time()
    revs = review.reviews()
    gate_on = P.review_passed() is not None
    out, why = [], {}

    def drop(k):
        why[k] = why.get(k, 0) + 1

    used = used_clips()
    for c in P.clips():
        f = c["file"]
        if f.startswith(OUT_DIR):
            continue
        if f in used:
            continue  # already in an earlier day's ranking: never the same moment twice
        t = c.get("ready") or os.path.getmtime(f)
        if now - float(t) > hours * 3600:
            continue
        jank = bool(JANK.search(os.path.basename(f))) or c.get("lane") == "jank"
        # the clip's own type is the render's TYPE line (the log's "type" is the lane for VOD stories)
        if not (jank or (P.sidecar(f).get("TYPE") or c.get("type")) == "game"):
            drop("not game/jank")
            continue
        r = revs.get(f) or {}
        if gate_on and not r.get("passed"):
            drop("review not passed")
            continue
        if not gate_on and r and r.get("passed") is False and r.get("disposition") != "hold":
            drop("review rejected")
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
        dec = decision.read(f)
        fin = dec.get("final") or {}
        if fin.get("moment_in_clip") is None:
            drop("no payoff second")
            continue
        # Prefer raw 16:9 kit/cut.mp4 when present so countdown clips don't double-burn old banners/captions
        kit_cut = os.path.join(os.path.splitext(f)[0] + ".kit", "cut.mp4")
        use_kit = os.path.exists(kit_cut)
        src_file = kit_cut if use_kit else f
        dur, has_audio = probe(src_file)
        if dur < SEG_MIN:
            if use_kit:
                use_kit, src_file = False, f
                dur, has_audio = probe(src_file)
            if dur < SEG_MIN:
                drop("shorter than 8 s")
                continue
        tease_off = 0.0 if use_kit else float((fin.get("tease") or {}).get("len") or 0)
        pay = float(fin["moment_in_clip"]) + tease_off
        seg = min(SEG_MAX, dur)
        start = min(max(0.0, pay - seg / 2), dur - seg)
        if _overlap((r.get("tech") or {}).get("music_spans"), start, start + seg) >= seg / 2:
            drop("music under the payoff window")
            continue
        sc = P.sidecar(f)
        gate = dec.get("gate") or {}
        md = dec.get("metadata") or {}
        row = {
            "file": f, "src_file": src_file, "use_kit": use_kit,
            "streamer": who, "display": _display_name(who), "jank": jank,
            "q": float((r.get("policy") or {}).get("score") or (dec.get("review") or {}).get("score") or 0),
            "gate": float(gate.get("score") or 0), "score": c.get("score"),
            "kind": gate.get("kind"), "surprise": gate.get("surprise"),
            "stakes": gate.get("stakes"), "payoff_pts": gate.get("payoff_pts"),
            "legible": gate.get("legible"),
            "why": str(gate.get("why") or ""), "beat": str(gate.get("beat") or ""),
            "story": str(md.get("what_happens") or md.get("main_event") or ""),
            "start": round(start, 2), "len": round(seg, 2), "payoff": round(pay, 2),
            "dur": round(dur, 2), "audio": has_audio,
            "title": sc.get("TITLE", ""), "banner": sc.get("BANNER", ""),
            "link": sc.get("LINK") or P.streamer_link(c.get("channel") or who),
            "game": game or "Grand Theft Auto VI",
        }
        row["intensity"] = _intensity_score(row)
        out.append(row)
    return out, why


def rank_with_ai(pool, use_ai=True):
    """Compare candidate clips head-to-head on genuine craziness, shock value, and comedic escalation.
    Returns best-first list of N chosen dicts, each annotated with `label` (2-4 word moment label) and `why_rank`."""
    # Pre-select up to 12 diverse top-intensity candidates that can fit the 48-58s total
    ranked = sorted(pool, key=lambda x: (x.get("intensity", 0), x.get("gate", 0), x.get("q", 0)), reverse=True)
    shortlist = []
    seen_s = set()
    for distinct in (True, False):
        for x in ranked:
            if len(shortlist) >= 12:
                break
            if x in shortlist or (distinct and x["streamer"] in seen_s):
                continue
            shortlist.append(x)
            seen_s.add(x["streamer"])

    def _fit_pick(ordered):
        chosen = []
        def fits(x):
            total = sum(y["len"] for y in chosen) + x["len"]
            left = N - len(chosen) - 1
            return total + left * SEG_MAX >= TOTAL_MIN and total + left * SEG_MIN <= TOTAL_MAX
        for distinct in (True, False):
            for x in ordered:
                if len(chosen) == N:
                    break
                if x in chosen or (distinct and x["streamer"] in {y["streamer"] for y in chosen}) or not fits(x):
                    continue
                chosen.append(x)
        return chosen

    if use_ai and len(shortlist) >= N:
        try:
            import llm
            lines = []
            for i, x in enumerate(shortlist):
                cid = chr(ord("A") + i)
                desc = " | ".join(p for p in (
                    f"TITLE: {x['title']}" if x.get("title") else "",
                    f"STORY: {x['story'][:180]}" if x.get("story") else "",
                    f"BEAT: {x['beat'][:100]}" if x.get("beat") else "",
                    f"WHY: {x['why'][:100]}" if x.get("why") else "",
                    f"kind={x.get('kind') or '?'}, surprise={x.get('surprise')}, payoff={x.get('payoff_pts')}, stakes={x.get('stakes')}",
                ) if p)
                lines.append(f"{cid}. [{x['display']}] ({x['len']:.1f}s) {desc}")
            prompt = (
                "You are editing a viral 5-to-1 TikTok/Shorts countdown: \"Ranking GTA 6's Craziest Moments\".\n"
                "Compare the candidate clips below HEAD-TO-HEAD and pick the 5 genuinely CRAZIEST, funniest, most shocking, "
                "or highest-stakes moments. Order them from #1 (the undisputed wildest climax that makes viewers stay to the end "
                "and argue in the comments) down to #5 (a fun, punchy opener that hooks viewers at second 1).\n"
                "Rules:\n"
                "- Prefer 5 DIFFERENT streamers whenever possible.\n"
                "- Judge by ACTUAL craziness/shock/comedy/escalation in the story & beat, NOT by streamer fame.\n"
                "- For each pick, write a super crisp 2-3 word concrete moment label (max 20 chars, Title Case, NO streamer name, "
                "NO 'GTA 6', NO emoji — e.g. 'Car Flips Mid-Air', 'Parachute Fail', 'Cop Ambush', 'Instant Karma', 'NPC Betrayal') "
                "grounded strictly in that clip's facts.\n\n"
                + "\n".join(lines)
                + '\n\nReply with ONLY JSON: {"picks": [{"id": "A", "label": "2-3 Word Label", "why": "short reason why this rank"}, ...]} '
                  '(exact 5 items ordered #1 best first down to #5).'
            )
            out, _how = llm.ask(prompt, timeout=90, ok=lambda o: '"picks"' in (o or ""))
            m = re.search(r"\{.*\}", out or "", re.S)
            data = json.loads(m.group(0)) if m else {}
            by_id = {chr(ord("A") + i): x for i, x in enumerate(shortlist)}
            ordered = []
            for item in data.get("picks") or []:
                cid = str(item.get("id") or "").strip().upper()[:1]
                if cid in by_id and by_id[cid] not in ordered:
                    cand = dict(by_id[cid])
                    lab = re.sub(r"[^A-Za-z0-9'!?& -]", "", str(item.get("label") or "")).strip()[:22]
                    cand["label"] = lab or _fallback_label(cand)
                    cand["why_rank"] = str(item.get("why") or "").strip()[:120]
                    ordered.append(cand)
            # Append remaining shortlist items in intensity order in case length fitting needs a swap
            for x in shortlist:
                if not any(o["file"] == x["file"] for o in ordered):
                    ordered.append({**x, "label": _fallback_label(x), "why_rank": "intensity fallback"})
            chosen = _fit_pick(ordered)
            if len(chosen) == N:
                return chosen
        except Exception as e:
            log(f"AI head-to-head ranker failed ({e}); using deterministic intensity ranking")

    fallback_ordered = [{**x, "label": _fallback_label(x), "why_rank": f"intensity {x.get('intensity', 0):.1f}"} for x in shortlist]
    return _fit_pick(fallback_ordered)


def pick(cands, use_ai=True):
    """Best 5 ordered #1 (craziest) down to #5 via head-to-head AI craziness ranking (deterministic fallback)."""
    return rank_with_ai(cands, use_ai=use_ai)


def make_plan(now=None, use_ai=True):
    for hours in (24, 48):
        cands, why = candidates(hours, now)
        top = pick(cands, use_ai=use_ai)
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
        disp = s.get("display") or _display_name(s["streamer"])
        lab = s.get("label") or ""
        why_r = f"  ({s['why_rank']})" if s.get("why_rank") else ""
        log(f"  #{s['rank']}  {disp:<14} — {lab:<22} int {s.get('intensity', 0):.1f} gate {s['gate']:.0f}  "
            f"{s['start']:.1f}-{s['start'] + s['len']:.1f}s -> plays {s['at']:.1f}-{s['at'] + s['len']:.1f}s  "
            f"{os.path.relpath(s['file'], ROOT)}{why_r}")
    log(f"total: {p['total']:.1f} s (target {TOTAL_MIN:.0f}-56, max {TOTAL_MAX:.0f})  -> {'OK' if p['ok'] else 'NOT BUILDABLE'}")


# ---------- render ----------

def _t(s):
    return f"{int(s // 3600)}:{int(s % 3600 // 60):02d}:{s % 60:05.2f}"


def _esc(s):
    return s.replace("\\", "").replace("{", "(").replace("}", ")")


def build_ass(segs, total):
    """TikTok/Reels/Shorts safe-zone countdown layout (1080x1920):
      y = 0..250    : empty black (TikTok top HUD safe zone)
      y = 265       : centered Hook headline
      y = 330..555  : 1..5 list (Display Name — Moment Label), 100% above the 16:9 video at y=580
      y = 580..1188 : crisp uncropped 16:9 gameplay + facecam
      y = 1188..1192: subtle 4px overall countdown progress bar
      y = 1265      : active rank callout (#5 -> #1) + comment prompt during #1 (above y=1480 bottom UI)
    """
    hook = _esc(re.sub(r"[^\x00-⿿]+", "", HOOK).strip())
    hdr = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Hook,Helvetica Neue,50,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,3,1,8,80,80,265,1
Style: List,Helvetica Neue,38,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,3,1,7,64,80,0,1
Style: Badge,Helvetica Neue,44,&H0000E6FF,&H0000E6FF,&H00000000,&H78000000,-1,0,0,0,100,100,0,0,1,4,2,5,60,180,0,1
Style: Prompt,Helvetica Neue,38,&H00D8D8D8,&H00D8D8D8,&H00000000,&H78000000,-1,0,0,0,100,100,0,0,1,3,1,5,60,180,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = [f"Dialogue: 5,{_t(0)},{_t(total)},Hook,,0,0,0,,{hook}"]
    # Subtle 4px overall progress bar along the bottom edge of the 16:9 frame (y=1188..1192)
    dur_ms = max(200, int(round(total * 1000)))
    ev.append(f"Dialogue: 5,{_t(0)},{_t(total)},Prompt,,0,0,0,,"
              f"{{\\an7\\pos(0,1188)\\bord0\\shad0\\1c&HFFFFFF&\\1a&HC8&\\p1}}m 0 0 l {W} 0 {W} 4 0 4{{\\p0}}")
    ev.append(f"Dialogue: 6,{_t(0)},{_t(total)},Prompt,,0,0,0,,"
              f"{{\\an7\\pos(0,1188)\\bord0\\shad0\\1c&H00E6FF&\\1a&H20&\\fscx0\\t(0,{dur_ms},\\fscx100)\\p1}}"
              f"m 0 0 l {W} 0 {W} 4 0 4{{\\p0}}")
    for s in segs:
        y = 330 + (s["rank"] - 1) * 46  # 1. at y=330 .. 5. at y=514 (100% clear of top HUD 0..250 & video 580)
        pos = f"{{\\an7\\pos(64,{y})}}"
        disp = _esc(s.get("display") or _display_name(s["streamer"]))
        lab = _esc(s.get("label") or "")
        entry = f"{s['rank']}. {disp}" + (f" — {lab}" if lab else "")
        end = s["at"] + s["len"]
        if s["at"] > 0:
            ev.append(f"Dialogue: 4,{_t(0)},{_t(s['at'])},List,,0,0,0,,{pos}{{\\c&H888888&}}{s['rank']}.")
        ev.append(f"Dialogue: 4,{_t(s['at'])},{_t(end)},List,,0,0,0,,"
                  f"{pos}{{\\c&H00E6FF&\\fscx90\\fscy90\\t(0,160,\\fscx100\\fscy100)}}{entry}")
        if end < total:
            ev.append(f"Dialogue: 4,{_t(end)},{_t(total)},List,,0,0,0,,{pos}{entry}")
        # Bottom black-bar active rank callout (x=475, y=1275: clear of video y<=1188, right icons x>920, bottom UI y>=1480)
        callout = f"#{s['rank']}  {disp}" + (f" · {lab}" if lab else "")
        ev.append(f"Dialogue: 5,{_t(s['at'])},{_t(end)},Badge,,0,0,0,,"
                  f"{{\\pos(475,1275)\\fs44\\fscx88\\fscy88\\t(0,160,\\fscx100\\fscy100)}}{callout}")
        if s["rank"] == 1:
            ev.append(f"Dialogue: 5,{_t(s['at'])},{_t(end)},Prompt,,0,0,0,,"
                      f"{{\\pos(475,1355)\\fad(250,0)}}Agree with #1? Drop your rank below")
    return hdr + "\n".join(ev) + "\n"


def render(p, out):
    segs, total = p["segments"], p["total"]
    tmp = tempfile.mkdtemp(prefix="ranking_", dir=OUT_DIR)
    try:
        ass = os.path.join(tmp, "list.ass")
        open(ass, "w", encoding="utf-8").write(build_ass(segs, total))
        cmd, fc = ["ffmpeg", "-v", "error", "-y"], []
        for s in segs:
            src_path = s.get("src_file") or s["file"]
            cmd += ["-ss", f"{s['start']:.3f}", "-t", f"{s['len']:.3f}", "-i", src_path]
        for i, s in enumerate(segs):
            L = s["len"]
            if s.get("use_kit"):
                # Raw 16:9 cut.mp4 -> crisp uncropped 1080x608 at y=580..1188 with pure black bars above & below
                v_scale = f"scale={W}:608:force_original_aspect_ratio=decrease:flags=lanczos,pad={W}:{H}:(ow-iw)/2:580:black"
            else:
                v_scale = f"scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:black"
            fc.append(f"[{i}:v]{v_scale},setsar=1,fps=60,format=yuv420p,trim=duration={L:.3f},setpts=PTS-STARTPTS[v{i}]")
            src = f"[{i}:a]" if s["audio"] else f"aevalsrc=0:c=stereo:s=48000:d={L:.3f},"
            fc.append(f"{src}aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,atrim=duration={L:.3f},"
                      f"asetpts=PTS-STARTPTS,afade=t=in:d=0.06,afade=t=out:st={max(0.0, L - 0.08):.3f}:d=0.08[a{i}]")
        fc.append("".join(f"[v{i}][a{i}]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=1:a=1[cv][ca]")
        fc.append(f"[cv]ass={ass.replace(':', chr(92) + ':')}:fontsdir={FONTS.replace(':', chr(92) + ':')}[vout]")
        fc.append("[ca]loudnorm=I=-14:TP=-1.5:LRA=7[aout]")
        tmp_out = os.path.join(tmp, "out.mp4")
        cmd += ["-filter_complex", ";".join(fc), "-map", "[vout]", "-map", "[aout]",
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
        fh.write(f"TITLE: {HOOK}\nPIN: Which one should have been #1? 👇\nTYPE: game\nBANNER: {HOOK}\n"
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
                        "clips": [{k: s.get(k) for k in ("rank", "file", "streamer", "display", "label", "why_rank",
                                                         "intensity", "start", "len", "payoff", "at", "q")}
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


def watch():
    """launch.sh service "ranking": once a day at clipping.json ranking.run_at (CET, the Mac's clock), build the day's
    compilation. Not enough usable clips -> try again every 30 min until midnight, then that day is skipped."""
    import clipcfg
    while True:
        try:
            c = clipcfg.get("ranking")
            h, m = map(int, str(c.get("run_at", "18:00")).split(":"))
            now = time.localtime()
            out = os.path.join(OUT_DIR, time.strftime("%Y-%m-%d") + ".mp4")
            if c.get("enabled", True) and (now.tm_hour, now.tm_min) >= (h, m) and not os.path.exists(out):
                log(time.strftime("%H:%M ") + "daily ranking build")
                try:
                    build()
                except SystemExit as e:  # build() exits with a reason when it can't build (too few clips, too long)
                    log(time.strftime("%H:%M ") + f"not built: {e} (retry in 30 min)")
        except Exception as ex:
            log(time.strftime("%H:%M ") + f"⚠️ {type(ex).__name__}: {str(ex)[:200]}")
        time.sleep(1800)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("plan", help="dry run: picks, windows, total length")
    b = sub.add_parser("build", help="render today's compilation")
    b.add_argument("--force", action="store_true", help="rebuild today's file")
    sub.add_parser("watch", help="service: build once a day at ranking.run_at")
    a = ap.parse_args()
    if a.cmd == "watch":
        watch()
    if a.cmd == "plan":
        p = make_plan()
        print_plan(p)
        sys.exit(0 if p["ok"] else 1)
    else:
        build(a.force)


if __name__ == "__main__":
    main()
