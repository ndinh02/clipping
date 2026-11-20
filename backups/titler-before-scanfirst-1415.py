#!/usr/bin/env python3
"""TITLER: writes TITLE / BANNER / CAPTION / PIN LAST, from the FINAL CUT (owner 19 Nov 01:40: "title keep mismatching,
clean out old workflow, fix the title with more effort, adding context").

Why the old flow kept mismatching (title_mismatch = 43 of 114 rejections, the #1 class):
  1. claude_meta wrote the title BEFORE the cut was chosen, from the whole 60-120 s source window. Setup lines and chat
     guesses from outside the final cut ended up in the title ("first mission", "chasing a helicopter", "4 stars").
  2. The writer is blind (transcript + chat only). Chat guesses ("SHARK", "LOOK UP") became title facts.
  3. titlecheck verified against the same whole-window transcript, so it passed those claims.
  4. review.py retitle was a separate prompt with different rules: two title writers that disagree.

Now ONE writer, used by render_seam (after cut.mp4 exists, before captions are burned) and by review.py's retitle:
  evidence = 12 frames of the FINAL cut (what the viewer sees) + transcript of the final cut only (same clock)
  context  = the editor's brief (setup/beat/why), Twitch viewer-clip title / VOD story, the writer's draft,
             chat inside the cut (slang only, never facts), reviewer rejection reasons (retitle)
  step 1   = the model writes WHAT_HAPPENS frame by frame + the ONE main event + on-screen text it can read
  step 2   = TITLE/BANNER/CAPTION/PIN anchored on that main event
  step 3   = titlecheck.verify against the same cut-only evidence (seen = step 1)
Fails open to the draft (still verified on cut-only evidence). Off switch: TITLER=0 (falls back to the draft).

  .venv/bin/python pipeline/titler.py CLIP.mp4      # dry run on a finished clip (uses CLIP.kit/cut.mp4 if present)
"""
import json, os, re, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
MODEL = os.environ.get("TITLER_MODEL", "haiku")
FIELDS = ("title", "banner", "caption", "pin")
BIG = ("kai", "cenat", "speed", "ishowspeed", "caseoh")  # fan bases big enough to lead with the name
DISPLAY = {"kaicenat": "Kai Cenat", "ishowspeed": "IShowSpeed", "caseoh": "CaseOh", "caseoh_": "CaseOh"}  # folder name -> how a title writes it


def duration(f):
    try:
        return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f],
                                    capture_output=True, text=True).stdout.strip())
    except ValueError:
        return 0.0


def sheet(cut, dur, tmp, n=12):
    """12 frames evenly over the final cut, tiled 4x3, + their times. (None, ts) when ffmpeg fails."""
    ts = [dur * (i + 0.5) / n for i in range(n)]
    pics = []
    for i, t in enumerate(ts):
        p = os.path.join(tmp, f"tf{i:02d}.jpg")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", cut, "-frames:v", "1", "-vf",
                        "scale=480:270:force_original_aspect_ratio=decrease,pad=480:270:-1:-1", "-q:v", "4", p],
                       capture_output=True)
        if os.path.exists(p):
            pics.append(p)
    if len(pics) < 8:
        return None, ts
    while len(pics) < n:
        pics.append(pics[-1])
    out = os.path.join(tmp, "titler_sheet.jpg")
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(tmp, "tf%02d.jpg"), "-vf", "tile=4x3",
                        "-frames:v", "1", "-q:v", "4", out], capture_output=True)
    for p in pics:
        try:
            os.remove(p)
        except OSError:
            pass
    return (out, ts) if r.returncode == 0 and os.path.exists(out) else (None, ts)


def _transcript(words, dur):
    return " ".join(f"[{w['s']:.0f}s] {w['w']}" if i % 5 == 0 else w["w"]
                    for i, w in enumerate(words) if -0.5 <= float(w["s"]) <= dur + 0.5)[:3000]


def _chat(chat, dur):
    return " | ".join(str(m[3]) for m in chat if 0 <= float(m[0]) <= dur + 3)[-900:]


def _rules():
    try:
        import render_seam
        return render_seam.learned()[:2200]
    except Exception:
        return ""


def build_prompt(look, tr, ch, streamer, brief, context, draft, rejected):
    name = streamer or "streamer"
    big = any(b in name.lower() for b in BIG)
    name = DISPLAY.get(name.lower(), name)   # 'kaicenat' -> 'Kai Cenat' (the folder name is lowercase)
    b = ""
    if brief and brief.get("why"):
        b = ("EDITOR'S BRIEF (written from the wider source window BEFORE the cut; use it to understand the joke, but "
             "only claim what is ALSO in the frames or the transcript below; a VISIBLE event in the frames is enough, "
             "he does not have to say it):\n"
             f"  SETUP: {brief.get('setup', '')}\n  BEAT: {brief.get('beat', '')}\n  WHY IT WORKS: {brief.get('why', '')}\n")
    return (
        "You write the upload text for a GTA 6 livestream Short. Our #1 rejection (43 of 114) is TITLE MISMATCH: "
        "titles that promise something the clip never shows or says (a 'first mission', a helicopter chase, 4 wanted "
        "stars, a shark, an NPC quitting his job). Reviewers watch the clip and read the transcript, then compare. "
        "Your text must survive that check AND make a stranger want to watch.\n\n"
        f"Streamer: {name}.\n" + look +
        f"TRANSCRIPT OF THE FINAL CLIP (same clock as the frames; speech-to-text, rough):\n\"{tr or '(no speech)'}\"\n\n"
        + b
        + (f"EXTRA CONTEXT (what viewers/editors called this moment; a hint, not proof): {context[:600]}\n" if context else "")
        + (f"CHAT DURING THE CLIP (guesses and spam, NEVER evidence; only borrow a funny nickname/phrase): \"{ch}\"\n" if ch else "")
        + (f"DRAFT TEXT from the blind writer (keep any line whose claims you can confirm, rewrite the rest):\n{draft}\n" if draft else "")
        + (f"WHY THE LAST VERSION WAS REJECTED (fix exactly this):\n{rejected}\n" if rejected else "")
        + ("\n" + _rules() + "\n" if _rules() else "") +
        "\nSTEP 1, look before you write:\n"
        "- what_happens: 2-4 plain sentences, chronological, of what the frames SHOW (where he is, what he does, what "
        "the game does) + what he SAYS. No guessing between frames beyond what his words confirm.\n"
        "- on_screen: readable HUD/mission/subtitle text in the frames, or 'none'.\n"
        "- main_event: the ONE thing a stranger remembers (a visible event or a line he says). The title is about this.\n"
        "STEP 2, write (every noun and action must come from what_happens / on_screen / the transcript; never from "
        "chat, never from the brief alone; never 'until this happened' / 'wait for it' payoffs):\n"
        "- title: max 70 chars, max 1 emoji, and it MUST contain the exact phrase 'GTA 6'. It has to be about "
        + name + " himself: what HE says, does or gets wrong (his own line, his reaction, his mistake, his claim). "
        "A generic game event that could sit on any streamer's clip ('GTA 6 car crashes off the highway') is WRONG: "
        "it hides who this is and why it is funny (owner 20 Nov: 'not Kai related, too generic, focus on what Kai did "
        "or said'). Name the person and the human beat, then the game thing only if it fits. NEVER put profanity, "
        "slurs or insults in the title (a quoted f-word is still on the cover): pick a clean line he said, or describe "
        "what he did instead of quoting him. Only claims that are in "
        "what_happens / the transcript. "
        + (f"{name} has a big fan base, so the title STARTS with the name and has NO ' - {name}' ending: "
           f"'{name} swears he is a good driver in GTA 6 😭', '{name} blames GTA 6 for his own driving 💀', "
           f"'{name}: \"no matter what I'm always bad at this\" GTA 6 😭' (examples of the SHAPE, never copy their facts). "
           f"If he says a line: put it in quotes, verbatim, with the name and GTA 6 around it. "
           if big else
           f"Shape: 'GTA 6' + what he did/said + a short Gen Z punch, then ' - {name}', e.g. "
           "'GTA 6 had him begging the police for mercy... - xQc' (shape only). If the main_event is a line he says: a "
           f"half-sentence he really says ending in '...', but 'GTA 6' must still appear, then ' - {name}'. ")
        + "If you are not sure WHAT the event is, title his reaction ('"
        + (f"{name} has no words for GTA 6 😭" if big else f"GTA 6 had him speechless 😭 - {name}")
        + "') - a vague true title beats a specific false one.\n"
        "- banner: max 9 words, lowercase, curiosity about what he is trying to do, never the result, max 1 emoji at end.\n"
        "- caption: one lowercase line + one question to farm comments, 1-2 emoji.\n"
        "- pin: max 12 words, a side to take / rate it / the question from the caption.\n"
        "- confidence: 0-10 how sure you are that every claim in title+banner is visible or said.\n"
        "Reply with ONLY this JSON:\n"
        '{"what_happens": "...", "on_screen": "...", "main_event": "...", "title": "...", "banner": "...", '
        '"caption": "...", "pin": "...", "confidence": 0}')


def _parse(out):
    m = re.search(r"\{.*\}", out or "", re.S)
    if not m:
        raise ValueError(f"no JSON in {(out or '')[:120]!r}")
    return json.loads(m.group(0))


def _usable(d, streamer):
    t = str(d.get("title") or "").strip()
    return bool(t) and len(t) <= 80


def write(cut, words, chat, streamer, tmp, brief=None, context="", draft=None, rejected="", seen=""):
    """-> (fields {title, banner, caption, pin}, report). words/chat must be on the CUT's clock (remapped).
    draft: the old fields (dict), kept on failure. seen: what the visual reviewer saw (retitle). Never raises."""
    draft = {k: (draft or {}).get(k, "") for k in FIELDS}
    rep = {"model": None, "secs": 0}
    t0 = time.time()
    dur = duration(cut) if cut and os.path.exists(cut) else (max((float(w["e"]) for w in words), default=0) if words else 0)
    tr, ch = _transcript(words, dur), _chat(chat, dur)
    dtxt = "\n".join(f"{k.upper()}: {v}" for k, v in draft.items() if v)
    out = dict(draft)
    if os.environ.get("TITLER", "1") != "0":
        pic, ts = sheet(cut, dur, tmp) if cut and dur else (None, [])
        seen_txt = f"WHAT THE REVIEWER SAW IN THIS CLIP (ground truth): {seen}\n" if seen else ""
        look = (f"Use the Read tool to look at {pic}: 12 frames of the FINAL clip, left->right, top row first, at "
                f"seconds {', '.join(f'{t:.0f}' for t in ts)} of {dur:.0f}s (gameplay with the streamer's facecam). "
                "This is exactly what the viewer will see.\n" + seen_txt) if pic else (
                "(no frames: work from the transcript" + (" and what the reviewer saw" if seen else "") +
                " only; if the event isn't said plainly, title the reaction)\n" + seen_txt)
        prompt = build_prompt(look, tr, ch, streamer, brief, context, dtxt, rejected)
        try:
            if not pic:
                raise RuntimeError("no frames")
            import llm
            d, rep["model"] = _parse(llm.claude_lean(prompt, MODEL, cwd=tmp, timeout=150)), MODEL
        except Exception as e:  # Claude quota/outage: text-only on GLM (llm.ask), still cut-only evidence
            try:
                import llm
                o, how = llm.ask(prompt.replace(look, "(no frames: work from the transcript only; if the event isn't "
                                                      "said plainly, title the reaction)\n" + seen_txt), 90,
                                 ok=lambda o: '"title"' in (o or ""))
                d, rep["model"] = _parse(o), f"{how} (text-only: {str(e)[:60]})"
            except Exception as e2:
                d, rep["error"] = {}, str(e2)[:200]
        if _usable(d, streamer):
            for k in FIELDS:
                v = str(d.get(k) or "").strip().strip('"')
                if v:
                    out[k] = v
            rep.update({k: d.get(k) for k in ("what_happens", "on_screen", "main_event", "confidence")})
    # STEP 3: claim check on the SAME cut-only evidence (no whole-window transcript, no chat).
    # 19 Nov 11:14 (IShowSpeed 111446): the writer's own what_happens used to go in as "ground truth", so its guess
    # "the NPC walks off" verified itself and the checker's rewrite put it in the TITLE, unchecked. Now: reviewer
    # `seen` = ground truth, writer notes = unverified, a rewrite is re-checked once, quotes must be verbatim,
    # and anything still failing falls back to his own line from the transcript.
    tr_cut = " ".join(w["w"] for w in words if float(w["s"]) <= dur + 0.5)
    notes = " ".join(str(rep.get(k) or "") for k in ("what_happens", "on_screen") if rep.get(k))
    try:
        import titlecheck
        f0 = {"TITLE": out["title"], "BANNER": out["banner"], "PIN": out["pin"]}
        # 20 Nov (visuals first): the editor's frame brief is evidence too, so a visible crash he never names survives
        f1, vr = titlecheck.verify(f0, tr_cut, brief, seen, streamer, notes=notes)
        if vr.get("changed"):  # the rewrite is new text: check it once more before trusting it
            f2, vr2 = titlecheck.verify(f1, tr_cut, brief, seen, streamer, notes=notes)
            vr["recheck"] = {"claims": vr2.get("claims"), "changed": vr2.get("changed")}
            bad = [c for c in vr2.get("claims") or [] if not c["ok"]]
            if bad:
                vr["recheck"]["unbacked"] = [c["claim"] for c in bad]
                f1 = f2
                fb = titlecheck.quote_title(tr_cut, str(rep.get("main_event") or ""), streamer)
                if fb:
                    f1["TITLE"], vr["fallback"] = fb, "quote"
        for k in titlecheck.FIELDS:
            out[k.lower()] = f1[k]
        if not titlecheck.quote_ok(out["title"], tr_cut):  # misquote ('always gotta push it' was never said)
            fb = titlecheck.quote_title(tr_cut, str(rep.get("main_event") or ""), streamer)
            vr["misquote"] = out["title"]
            out["title"] = fb or f"GTA 6 had {streamer or 'him'} speechless 😭 - {streamer or 'streamer'}"
        rep["verify"] = vr
    except Exception as e:
        rep["verify"] = {"error": str(e)[:200]}
    # never ship an empty title
    who = streamer or "streamer"
    out["title"] = out["title"] or f"GTA 6 got {who} like 😭 - {who}"
    rep["secs"] = round(time.time() - t0, 1)
    return out, rep


def main():
    """Dry run on a finished clip: prints old vs new, changes nothing."""
    import tempfile
    f = sys.argv[1]
    base = os.path.splitext(f)[0]
    txt = open(base + ".txt", encoding="utf-8").read()
    old = {k: (re.search(rf"^{k.upper()}:\s*(.+)$", txt, re.M) or [None, ""])[1].strip() for k in FIELDS}
    streamer = (re.search(r"^🎥 @(.+)$", txt, re.M) or [None, ""])[1].strip()
    rj = json.load(open(base + ".review.json")) if os.path.exists(base + ".review.json") else {}
    kit = base + ".kit"
    cut = os.path.join(kit, "cut.mp4") if os.path.exists(os.path.join(kit, "cut.mp4")) else f
    tmp = tempfile.mkdtemp(prefix="titler_")
    new, rep = write(cut, rj.get("words", []), rj.get("chat", []), streamer or (rj.get("meta") or {}).get("streamer", ""),
                     tmp, (rj.get("meta") or {}).get("brief"), draft=old)
    print(json.dumps({"cut": cut, "old": old, "new": new, "report": rep}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
