"""Title verifier: every claim in TITLE / BANNER / PIN must be backed by the transcript or by what was SEEN.

Post-mortem 18 Nov 23:31 (research/POSTMORTEM-LOG.md): the text reviewer kept rejecting titles that promised events
nobody could see or hear (a 4-star wanted level and a heli that never showed up, IShowSpeed failing the same text check
three times through retitle). The writer only gets transcript + chat; this second pass lists each claim, checks it
against the evidence and rewrites the ones it can't back up, before the review gate ever sees the clip.

Evidence: the streamer's transcript + the context gate's brief (meta["brief"]: setup / beat / why, from the frames)
when rendering, or the visual reviewer's "what happens" when review.py retitles. Chat is NOT evidence (it guesses).

  titler.py:      titlecheck.verify(fields, cut-only transcript, seen=what_happens)  (render_seam + review retitle)
  (check_meta, the old pre-cut hook, is no longer called: it checked against the whole source window)
  .venv/bin/python pipeline/titlecheck.py CLIP.mp4                            (dry run on a finished clip)
"""
import json, os, re, sys

FIELDS = ("TITLE", "BANNER", "PIN")


def evidence(transcript="", brief=None, seen="", notes=""):
    ev = []
    if brief:
        b = {k: v for k, v in brief.items() if k in ("setup", "beat", "why", "chat_about") and v}
        if b:
            ev.append("WHAT THE FRAMES SHOW (editor's brief from the frames around this moment; an event here backs a "
                      "claim even if he never says it): "
                      + " | ".join(f"{k.upper()}: {v}" for k, v in b.items()))
    if seen:
        ev.append(f"WHAT IS SEEN IN THE FINISHED CLIP (visual reviewer, ground truth): {seen}")
    if notes:  # 19 Nov: the title writer's own frame notes are NOT ground truth (it invented "the NPC walks off")
        ev.append("WRITER'S FRAME NOTES (unverified, may contain guesses): enough for broad facts like where he is or "
                  "what vehicle/place, NOT alone for specific actions (who walked off, crashed, stole, died, fell); a "
                  "specific action is backed when the editor's brief or what is SEEN shows the same thing: " + notes)
    ev.append(f'WHAT THE STREAMER SAYS (transcript): "{(transcript or "").strip()[:2600] or "(nothing)"}"')
    return "\n".join(ev)


def prompt(fields, ev, streamer="", category=""):
    import topic
    lb = topic.label(category)
    old = "\n".join(f"{k}: {fields.get(k, '')}" for k in FIELDS)
    return (
        f"You fact-check the upload text of a Short from {topic.what(category)} before it is posted. Viewers and reviewers reject "
        "any text that promises something the clip does not show or say.\n\n" + ev + "\n\nTEXT TO CHECK:\n" + old +
        "\n\nStep 1: list every factual claim in TITLE, BANNER and PIN (events, actions, outcomes, numbers, who did "
        "what, wanted stars, police, crashes, deaths, what an NPC did, 'until...' / 'then this happened' payoffs). "
        "Mark each OK only if the evidence above plainly backs it, else NO. VISUALS FIRST (owner, 20 Nov): an event "
        "(crash, chase, fall, glitch, police) is backed by the frame evidence (editor's brief / what is SEEN); the "
        "transcript does NOT have to mention it, because streamers rarely narrate the game and often talk about "
        "something else (reminiscing, chatting) while it happens. Never mark an event NO just because he doesn't say "
        "it; mark it NO only when no frame evidence shows it, or his words contradict it. Opinions and reactions ('insane', 'bro "
        "was not ready', '😭') are not claims. Chat guesses are not evidence.\n"
        "Step 2: rewrite ONLY what holds a NO claim, keeping the same voice and format: dry gamer-to-gamer voice, lowercase banner, pin a two-sided question, "
        "TITLE max 70 characters, keep the title's own shape (name first + a verb; never add a ' - name' ending), "
        "max 2 "
        "emoji, BANNER max 9 words, PIN max 12 words. If unsure what happened, describe the streamer's reaction "
        "or what he says instead. Lines with only OK claims are copied unchanged.\n"
        "HARD RULES for rewrites (19 Nov, a rewrite invented 'then walks off' and killed the clip):\n"
        "- A line the streamer SAYS is always safe AS HIS QUOTE. If a claim is only spoken (he says 'he just stole "
        "your burger'), keep it as his words: 'He just stole your burger... 😭 - name'. Never swap it for a different "
        "event.\n"
        "- A rewrite may only REMOVE a claim, turn it into his quote, or describe his reaction. It must NOT add any "
        "new action, event or outcome that was not in the old text (no 'walks off', 'runs away', 'then...').\n"
        "- Quotes must be his exact words from the transcript, not paraphrased.\n"
        "Reply in exactly this format:\nCLAIM: <claim> | OK or NO | <evidence or why not>\n(one CLAIM line each, "
        "or 'CLAIM: none')\nTITLE: ...\nBANNER: ...\nPIN: ...")


def parse(out, fields):
    claims = [m.groups() for m in re.finditer(r"^CLAIM:\s*(.+?)\s*\|\s*(OK|NO)\b\s*\|?\s*(.*)$", out or "", re.M | re.I)]
    new = dict(fields)
    for k in FIELDS:
        m = re.search(rf"^{k}:\s*(.+)$", out or "", re.M)
        v = m.group(1).strip().strip('"') if m else ""
        if not v or (k == "TITLE" and len(v) > 80) or (k == "BANNER" and len(v.split()) > 14):
            continue  # unusable rewrite: keep the writer's line
        new[k] = v
    return new, [{"claim": c, "ok": ok.upper() == "OK", "why": w.strip()} for c, ok, w in claims]


def verify(fields, transcript="", brief=None, seen="", streamer="", notes="", category=""):
    """fields: {"TITLE":..., "BANNER":..., "PIN":...}. -> (new fields, report dict). Fails open (old text back)."""
    rep = {"checked": False, "claims": [], "changed": []}
    if not any(fields.get(k) for k in FIELDS):
        return fields, rep
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from llm import ask
        out, backend = ask(prompt(fields, evidence(transcript, brief, seen, notes), streamer, category), 90,
                           ok=lambda o: "TITLE:" in (o or "") and "CLAIM" in (o or ""))
    except Exception as e:
        rep["error"] = str(e)[:200]
        return fields, rep
    new, claims = parse(out, fields)
    # a line whose claims were all OK stays verbatim even if the model "polished" it
    if claims and all(c["ok"] for c in claims):
        new = dict(fields)
    rep.update(checked=True, backend=backend, claims=claims,
               changed=[k for k in FIELDS if new.get(k) != fields.get(k)])
    return new, rep


_W = re.compile(r"[a-z0-9']+")


def _norm(t):
    return _W.findall((t or "").lower().replace("’", "'"))


def quote_ok(title, transcript):
    """A quote-title ('Just give me a little time... - Ludwig' or text in quotes) must be his words, near-verbatim.
    -> True when there is no quote or it matches a transcript span (>= 85% word overlap, in order)."""
    import difflib
    t = re.sub(r"\s+-\s+[^-]+$", "", title or "")  # drop ' - streamer'
    q_rx = r'"([^"]{6,})"|“([^”]{6,})”|(?<!\w)\'((?:[^\']|(?<=\w)\'(?=\w)){6,})\'(?!\w)|(?<!\w)‘((?:[^’]|(?<=\w)’(?=\w)){6,})’(?!\w)'
    qs = [next(g for g in m.groups() if g is not None) for m in re.finditer(q_rx, t)]
    if not qs and "..." in t:
        qs = [t.split("...")[0]]
    tr = _norm(transcript)
    for q in qs:
        qw = _norm(q)
        if len(qw) < 2:
            continue
        n, best = len(qw), 0.0
        for i in range(max(1, len(tr) - n + 1)):
            best = max(best, difflib.SequenceMatcher(None, qw, tr[i:i + n]).ratio())
        if best < 0.85:
            return False
    return True


def quote_title(transcript, hint="", streamer="", game=""):
    """Safe fallback: his own sentence that best matches the main event, as 'His words... 😭 - name'. '' if none fits."""
    sents = [x.strip() for x in re.split(r"(?<=[.!?])\s+", transcript or "") if 4 <= len(_norm(x)) <= 9]
    if not sents:
        return ""
    stop = {"the", "a", "he", "his", "him", "and", "to", "it", "is", "of", "i", "you", "your", "that", "this", "says"}
    h = set(_norm(hint)) - stop
    best = max(sents, key=lambda x: (len(h & set(_norm(x))), -abs(len(_norm(x)) - 5)))
    if h and not (h & set(_norm(best))):
        return ""
    line = best.rstrip(".!?")
    # name first, no ' - name' tail (titlestyle.py, 24 Nov); the '...' keeps grounding.py reading it as a quote
    where = f" in {game}" if game and game.lower() not in line.lower() else ""
    t = f'{streamer}: "{line}..."{where} 😭' if streamer else f'"{line}..."{where} 😭'
    return t if len(t) <= 80 else ""


def check_meta(meta, words, streamer=""):
    """render_seam hook: verify meta['title'/'banner'/'pin'] against the transcript + meta['brief']; stores the report
    in meta['verify']. Returns meta (changed in place)."""
    tr = " ".join(w["w"] for w in words)
    fields = {"TITLE": meta.get("title", ""), "BANNER": meta.get("banner", ""), "PIN": meta.get("pin", "")}
    new, rep = verify(fields, tr, meta.get("brief"), "", streamer)
    for k in FIELDS:
        meta[k.lower()] = new[k]
    meta["verify"] = rep
    return meta


def main():
    """Dry run: python titlecheck.py CLIP.mp4 -> prints the check, changes nothing."""
    f = sys.argv[1]
    base = os.path.splitext(f)[0]
    txt = open(base + ".txt", encoding="utf-8").read()
    fields = {k: (re.search(rf"^{k}:[ \t]*(.+)$", txt, re.M) or [None, ""])[1].strip() for k in FIELDS}
    rj = json.load(open(base + ".review.json")) if os.path.exists(base + ".review.json") else {}
    tr = " ".join(w["w"] for w in rj.get("words", []))
    new, rep = verify(fields, tr, (rj.get("meta") or {}).get("brief"))
    print(json.dumps({"old": fields, "new": new, "report": rep}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
