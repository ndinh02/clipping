#!/usr/bin/env python3
"""Instagram opener: the caption's first line, written so a stranger who has never heard of the streamer gets the joke.

27 Nov (IG research, 8 GTA 6 accounts, ~110 reels): the breakouts (5M-13.8M on 600-3,000-follower accounts) open on one
line about what the GAME did ("Rockstar what in the loony tunes shi is this 💀", "GTA 6 has snitching teslas 😭").
Our Instagram captions opened on the streamer's name ("Ludwig Blames The GPS ...") and sat at ~127 views: the ~130
strangers Instagram tests each reel on mostly don't know who Ludwig is. So line 1 is now streamer-free; the
streamer stays credited lower down (🎥 line), which the rights gate needs anyway.

Grounding: the line is a REWRITE of the clip's own title / banner / caption, which are already frame-grounded
(titler.py + grounding.py). The prompt forbids new facts; the check below also rejects the streamer's name.
Cached beside the clip as CLIP.igline.json. Fallback: the burned-in banner, then the title minus a ' - Name' tail.

  python pipeline/igline.py CLIP.mp4        # what Instagram line 1 would be (uses / fills the cache)
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MAXLEN = 80


def _sidecar(base):
    try:
        txt = open(base + ".txt", encoding="utf-8").read()
    except OSError:
        return {}
    return {k.lower(): v.strip() for k, v in re.findall(r"^(TITLE|BANNER|CAPTION|TYPE|GAME):\s*(.+)$", txt, re.M)}


def _names(streamer):
    s = (streamer or "").lower().lstrip("@").rstrip("_")
    out = {s, s.replace("_", ""), re.sub(r"\d+$", "", s)} if s else set()
    return {x for x in out if len(x) >= 3}


def mentions(text, streamer):
    """The handle anywhere (spaces/punctuation ignored), or a nickname: a word of 4+ letters the handle starts with
    ('cohh' for cohhcarnage, 'ludwig' for ludwigahgren), or a 3-letter exact first-name token ('kai' for kaicenat)."""
    low = (text or "").lower()
    t = re.sub(r"[^a-z0-9]", "", low)
    names = _names(streamer)
    try:
        import titler
        disp = titler.DISPLAY.get((streamer or "").lower().lstrip("@"), "")
        for part in re.findall(r"[a-z0-9]{3,}", disp.lower()):
            names.add(part)
    except Exception:
        pass
    if any(re.sub(r"[^a-z0-9]", "", n) in t for n in names):
        return True
    return any(len(w) >= 4 and any(re.sub(r"[^a-z0-9]", "", n).startswith(w) for n in names)
               for w in re.findall(r"[a-z0-9]+", low))


def ok_line(line, streamer):
    line = (line or "").strip()
    return bool(line) and len(line) <= MAXLEN and not mentions(line, streamer) and "#" not in line and "@" not in line


SLANG = {"bro", "really", "just", "this", "that", "then", "when", "with", "into", "what", "like", "thought", "game",
         "gta", "rockstar", "nobody", "somebody", "someone", "actually", "literally", "straight", "deadass", "lowkey",
         "cooked", "crazy", "insane", "wild", "real", "type", "moment", "himself", "there", "here", "these", "those",
         "from", "about", "over", "still", "even", "only", "every", "never", "always", "came", "went", "said", "made",
         "after", "before", "while", "had", "have", "they", "them", "their", "your", "being", "been", "were", "does",
         "doing", "done", "dude", "this man", "physics", "chose", "violence", "peak", "fr", "rn", "absolutely"}


def _stem(w):
    return re.sub(r"(ing|ed|es|s|ly)$", "", w)


def grounded(line, meta):
    """Every number and every content word (>= 4 letters) of `line` must come from the clip's own text, except slang
    and nothing else. 27 Nov test: the model added 'kept driving' / '5 times' that were not in the clip."""
    src = " ".join(meta.get(k, "") for k in ("title", "banner", "caption")).lower()
    if any(n not in src for n in re.findall(r"\d+", line)):
        return False
    have = {_stem(w) for w in re.findall(r"[a-z']+", src)}
    words = re.findall(r"[a-z']{4,}", re.sub(r"'s\b", "", line.lower()))
    free = [w for w in words if w not in SLANG and _stem(w) not in have]
    return not free


def fallback(meta, streamer):
    """No LLM: the banner (short, already on screen), else the title without a ' - Name' tail."""
    b = meta.get("banner", "")
    if ok_line(b, streamer):
        return b
    t = re.sub(r"\s+-\s+[^-]+$", "", meta.get("title", "")).strip()
    return t if ok_line(t, streamer) else ""


PROMPT = """Rewrite the opening line of an Instagram Reel caption for a GTA 6 clip.

What is known about the clip (ground truth, already checked against the video):
TITLE: {title}
ON-SCREEN TEXT: {banner}
CAPTION: {caption}

Write ONE line (max {maxlen} characters) that a stranger scrolling Instagram gets instantly WITHOUT knowing who the
streamer is. Make the game or the absurd moment the joke, like a viewer reacting: "GTA 6 has snitching teslas 😭",
"Rockstar what in the loony tunes is this 💀", "bro really thought the bike would make it 😭".
Rules:
- never the streamer's name or handle ({who}); {pronoun_hint}
- only facts from the text above, same objects and colours; never add an event that is not there
- no question, no hashtags, no "wait for it", no call to action
- lowercase is fine, 1 emoji at most
Reply with ONLY this JSON: {{"line": "..."}}"""


def opener(video, streamer, write=True):
    """(line, source) for Instagram caption line 1, or ('', why) to keep the old caption untouched."""
    base = re.sub(r"\.[a-z]{2}$", "", os.path.splitext(video)[0])
    cache = base + ".igline.json"
    if os.path.exists(cache):
        try:
            c = json.load(open(cache, encoding="utf-8"))
            if ok_line(c.get("line"), streamer):
                return c["line"], c.get("src", "cache")
        except (OSError, ValueError):
            pass
    meta = _sidecar(base)
    if not meta.get("title") and not meta.get("caption"):
        return "", "no sidecar"
    line, src = "", ""
    try:
        sys.path.insert(0, HERE)
        import llm
        pronoun_hint = '"bro" / "he" / "this man" is fine'
        try:
            import clipcfg
            she = {s.lower() for s in (clipcfg.get("streamer_pronouns") or {}).get("she") or []}
            if (streamer or "").lower().lstrip("@") in she:
                pronoun_hint = 'the streamer is a woman: use "she" / "her" (never "he", "him", "this man", or "bro")'
        except Exception:
            pass
        out, how = llm.ask(PROMPT.format(title=meta.get("title", ""), banner=meta.get("banner", ""),
                                         caption=meta.get("caption", ""), maxlen=MAXLEN, who=streamer or "?",
                                         pronoun_hint=pronoun_hint),
                           60, ok=lambda o: '"line"' in (o or ""))
        m = re.search(r"\{.*\}", out or "", re.S)
        cand = (json.loads(m.group(0)).get("line") or "").strip() if m else ""
        if ok_line(cand, streamer) and grounded(cand, meta):
            line, src = cand, f"llm:{how}"
        elif cand:
            src = f"llm line rejected: {cand[:60]}"
    except Exception as ex:
        src = f"llm failed: {str(ex)[:80]}"
    if not line:
        line, src = fallback(meta, streamer), "fallback" + (f" ({src})" if src else "")
    if line and write:
        with open(cache, "w", encoding="utf-8") as fh:
            json.dump({"line": line, "src": src, "title": meta.get("title", "")}, fh, ensure_ascii=False)
    return line, src


def _words(t):
    return {w for w in re.findall(r"[a-z]{3,}", (t or "").lower())}


def apply(caption, line, streamer):
    """Instagram caption with `line` on top. Instagram shows ~125 characters before '... more', so the next line must
    not undo the opener: a description line that names the streamer or repeats the opener (>= 50% shared words) is
    dropped, keeping only its search tail (' · gta 6 <mission> ...'). Credit (🎥) and tags stay as they were."""
    if not line:
        return caption
    lines = caption.split("\n")
    if lines and (mentions(lines[0], streamer) or not lines[0].strip()):
        lines = lines[1:]
    if lines and lines[0].strip() and not lines[0].startswith(("🎥", "#")):
        main, _, tail = lines[0].partition(" · ")
        ow, mw = _words(line), _words(main)
        if mentions(main, streamer) or (mw and len(ow & mw) / len(mw) >= 0.5):
            lines[0] = tail.strip()
    return re.sub(r"\n{3,}", "\n\n", "\n".join([line] + lines)).strip()


if __name__ == "__main__":
    v = os.path.abspath(sys.argv[1])
    who = sys.argv[2] if len(sys.argv) > 2 else os.path.basename(os.path.dirname(v))
    print(opener(v, who, write="--dry" not in sys.argv))
