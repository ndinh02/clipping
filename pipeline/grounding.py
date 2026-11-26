#!/usr/bin/env python3
"""METADATA GROUNDING: every claim in TITLE / BANNER / CAPTION / PIN (and the translated versions) must map to
timestamped evidence INSIDE THE FINAL CUT: a transcript word of the cut, or a frame line of the cut's video scan.

Deterministic (no model call), so it is cheap, testable and runs after the LLM writer + titlecheck as the last gate:
  wrong_subject        names another streamer who is neither this clip's streamer nor said in the cut
  wrong_game           names a different game than the clip's category, and the game is not said in the cut
  implied_outcome      teaser payoffs ('until...', 'then this happened', 'wait for it') or an outcome verb
                       (dies, arrested, crashes, wins, stole...) with no transcript/frame evidence in the cut
  quote_not_in_cut     quoted words that are not (near-)verbatim in the cut's transcript
  trimmed_footage      a claim word that only exists in the part of the source window that was cut away
  translation_mismatch translated text with different names / numbers than the English text
A field with a violation is replaced by a simple, accurate fallback (titler.write). The claim->evidence map goes
into the clip's decision record.

  .venv/bin/python pipeline/grounding.py CLIP.mp4     # check a finished clip's sidecar against its review.json
"""
import difflib, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

FIELDS = ("title", "banner", "caption", "pin")
_W = re.compile(r"[a-z0-9']+")
STOP = set("""the a an and or but so to of in on at it is i you he she we they this that was be are for with my me your
just like oh yeah okay his her him them their its it's he's she's they're i'm im what why how when who where not no
yes do does did done got get gets getting has have had will would can could should into out up down over off from by
about than then there here these those all any some one two very really too more most only own same as if while
bro bruh lol lmao fr ngl wild insane crazy literally actually genuinely lowkey highkey real realest nah yall y'all
chat stream streamer live clip moment reaction reacts reacted react thoughts rate would what's who's thing things
whole even still again ever never always every much many way ways time times day today tonight now new old first
last next big small little good bad best worst funny hilarious unhinged diabolical cooked lost mind words speechless
ready expect expected see seen saw look looks looking watch watching comment comments below 1-10 10 guys man dude
went go goes going gone come comes came coming make makes made let lets let's ain't isn't wasn't don't didn't
doesn't can't won't couldn't wouldn't shouldn't""".split())
OUTCOME = re.compile(r"\b(dies|died|dead|death|killed|kills|murder\w*|arrest\w*|busted|wasted|crash(?:es|ed)?|"
                     r"explod\w*|blew up|wins?|won|victory|lose|loses|lost the|fails?|failed|stole|steals|stolen|"
                     r"rob(?:s|bed|bery)?|escap\w*|caught|banned|punch\w*|shot|shoots|ran over|runs over|falls?|fell|"
                     r"quit|quits|rage.?quit\w*|breaks?|broke|flips?|flipped|sinks?|sank|drown\w*|chased?|chases)\b", re.I)
TEASER = re.compile(r"\b(until (this|that|he|she|it)|then this happen\w*|wait for it|wait till|watch (till|until) the end|"
                    r"what happens next|you won'?t believe|ends? (with|in)|the ending)\b", re.I)
# outcome claim -> words a frame scan / transcript may use for the same event (stem prefixes)
SYNONYMS = {  # verbs only: an object being present (police car, pole) is not the outcome itself
    "crash": ["crash", "hit", "collid", "smash", "wreck", "slam", "rams", "flip", "thrown", "crumpl"],
    "arrest": ["arrest", "cuff", "handcuff", "busted", "detain", "jail"], "busted": ["busted", "arrest", "cuff"],
    "die": ["die", "dead", "death", "kill", "wasted"], "dead": ["dead", "die", "kill", "wasted"],
    "kill": ["kill", "dead", "die", "wasted"], "wasted": ["wasted", "dead", "kill"],
    "fall": ["fall", "fell", "tumbl", "thrown"], "fell": ["fell", "fall", "tumbl", "thrown"],
    "stole": ["stole", "steal", "stolen", "rob"], "steal": ["steal", "stole", "stolen", "rob"],
    "rob": ["rob", "heist", "holdup", "hold up", "stick up"], "escap": ["escap", "got away", "flee", "outran"],
    "chase": ["chase", "pursu"], "explod": ["explod", "explos", "blew up"], "punch": ["punch", "knock"],
    "shot": ["shot", "shoot", "fires"], "win": ["win", "won", "victory"], "lose": ["lose", "lost", "defeat"],
    "quit": ["quit"], "flip": ["flip", "roll", "upside"], "sink": ["sink", "sank"], "drown": ["drown"]}
GAMES = ["GTA 6", "GTA VI", "GTA 5", "GTA V", "Minecraft", "Fortnite", "Valorant", "CS2", "Counter-Strike", "Warzone",
         "Call of Duty", "Elden Ring", "Roblox", "Apex", "League of Legends", "Rocket League", "Rust", "Tarkov",
         "Overwatch", "Red Dead", "Cyberpunk", "Hollow Knight", "Pokemon", "Pokémon", "Mario", "Zelda", "FIFA",
         "EA FC", "NBA 2K", "Dark Souls", "Lethal Company", "Peak", "Schedule I", "R.E.P.O"]
GAME_ALIAS = {"gta vi": "gta 6", "grand theft auto vi": "gta 6", "gta v": "gta 5", "grand theft auto v": "gta 5",
              "counter-strike": "cs2", "pokémon": "pokemon"}


def norm(t):
    return _W.findall((t or "").lower().replace("’", "'"))


def stem(w):
    w = w.lower().strip("'")
    for suf in ("ing", "ed", "es", "s", "'s"):
        if len(w) > len(suf) + 3 and w.endswith(suf):
            return w[: -len(suf)]
    return w


def _same(a, b):
    """Two words count as the same claim word: equal stems, or one stem is a >= 4 letter prefix of the other."""
    sa, sb = stem(a), stem(b)
    return sa == sb or (min(len(sa), len(sb)) >= 4 and (sa.startswith(sb) or sb.startswith(sa)))


def scan_lines(scan):
    """[(t, text)] from the titler scan's TIMELINE ('0s: ... | 3s: ...') plus untimed summary parts (t=None)."""
    out = []
    tl = re.search(r"TIMELINE:\s*(.*)$", scan or "", re.S)
    for m in re.finditer(r"(\d+(?:\.\d+)?)\s*s\s*:\s*([^|]+)", tl.group(1) if tl else ""):
        out.append((float(m.group(1)), m.group(2).strip()))
    head = (scan or "")[: tl.start()] if tl else (scan or "")
    if head.strip():
        out.append((None, head.strip()))
    return out


class Evidence:
    def __init__(self, cut_words, scan="", trimmed_words=None):
        self.words = [w for w in cut_words or [] if w.get("w")]
        self.lines = scan_lines(scan)
        self.trimmed = [w for w in trimmed_words or [] if w.get("w")]
        self.cut_text = " ".join(w["w"] for w in self.words)

    def find(self, token):
        ev = self._find(token)
        if ev or not OUTCOME.search(token):
            return ev
        st = stem(token)
        syn = next((v for k, v in SYNONYMS.items() if st.startswith(k) or k.startswith(st)), [])
        for alt in syn:
            for t, line in self.lines:
                if alt in line.lower():
                    return [{"t": t, "src": "frame" if t is not None else "scan", "text": line[:90], "via": alt}]
            for w in self.words:
                if alt in w["w"].lower():
                    return [{"t": round(float(w["s"]), 1), "src": "transcript", "text": w["w"], "via": alt}]
        return []

    def _find(self, token):
        ev = []
        for w in self.words:
            if any(_same(token, x) for x in norm(w["w"])):
                ev.append({"t": round(float(w["s"]), 1), "src": "transcript", "text": w["w"]})
                if len(ev) >= 2:
                    break
        for t, line in self.lines:
            if any(_same(token, x) for x in norm(line)):
                ev.append({"t": t, "src": "frame" if t is not None else "scan", "text": line[:90]})
                break
        return ev

    def in_trimmed(self, token):
        return next(({"t": round(float(w["s"]), 1), "text": w["w"]} for w in self.trimmed
                     if any(_same(token, x) for x in norm(w["w"]))), None)


def quotes(text, field="title"):
    t = re.sub(r"\s+-\s+[^-]+$", "", text or "")
    qs = re.findall(r"[\"“‘]([^\"”’]{4,})[\"”’]", t)
    if not qs and "..." in t and field == "title":  # the 'his half-sentence... - Name' title shape is a quote
        head = t.split("...")[0]
        if len(norm(head)) >= 3:
            qs = [head]
    return qs


def quote_match(q, words):
    qw, tr = norm(q), norm(" ".join(w["w"] for w in words))
    if len(qw) < 2 or not tr:
        return 0.0
    n, best = len(qw), 0.0
    for i in range(max(1, len(tr) - n + 1)):
        best = max(best, difflib.SequenceMatcher(None, qw, tr[i:i + n]).ratio())
    return best


def _names(streamer):
    try:
        import titler
        names = {k.lower(): v for k, v in titler.DISPLAY.items()}
    except Exception:
        names = {}
    me = (streamer or "").lower().removeprefix("yt:")
    mine = {me, names.get(me, "").lower()} | {p for p in names.get(me, "").lower().split() if len(p) > 3}
    if me in ("kaicenat",):
        mine |= {"kai", "cenat"}
    if me in ("ishowspeed",):
        mine |= {"speed"}
    others = {}
    for k, v in names.items():
        if k == me or v.lower() in mine:
            continue
        others[v] = [v.lower()] + ([k] if len(k) > 3 else [])
    return mine, others


def _game_key(s):
    s = s.lower().strip()
    return GAME_ALIAS.get(s, s)


def claim_tokens(text, streamer, category):
    """Content words that make a claim (not slang, stopwords, emoji, the streamer's own name or the game label)."""
    mine, _ = _names(streamer)
    lb = ""
    try:
        import topic
        lb = (topic.label(category) or "").lower()
    except Exception:
        pass
    skip = STOP | {x for x in mine if x} | set(norm(lb)) | {"gta", "shorts"}
    body = re.sub(r"\s+-\s+[^-]+$", "", text or "")  # ' - Streamer' credit
    body = re.sub(r"#\w+", " ", body)
    return [w for w in norm(body) if w not in skip and len(w) > 2 and not w.isdigit()]


def check(fields, cut_words, streamer="", category="", scan="", trimmed_words=None, translations=None):
    """fields: {title, banner, caption, pin}. cut_words: transcript of the FINAL cut (cut clock).
    scan: titler scan text of the final cut's frames. trimmed_words: source-window words that were cut away.
    translations: {lang: {title, caption, ...}}. -> report dict (never raises)."""
    ev = Evidence(cut_words, scan, trimmed_words)
    mine, others = _names(streamer)
    cat_key = ""
    try:
        import topic
        cat_key = _game_key(topic.label(category) or category or "")
    except Exception:
        cat_key = _game_key(category or "")
    viol, claims = [], []
    said = " ".join(norm(ev.cut_text))
    for f in FIELDS:
        text = str((fields or {}).get(f) or "")
        if not text.strip():
            continue
        low = text.lower()
        body = re.sub(r"\s+-\s+[^-]+$", "", text)
        # wrong subject
        for disp, keys in others.items():
            if any(re.search(rf"\b{re.escape(k)}\b", body.lower()) for k in keys) and not any(
                    re.search(rf"\b{re.escape(k)}\b", said) for k in keys):
                viol.append({"field": f, "kind": "wrong_subject", "claim": disp,
                             "detail": f"names {disp}, but the clip is {streamer or '?'} and {disp} is not said in it"})
        credit = re.search(r"\s+-\s+([^-]+)$", text)
        if f == "title" and credit and mine and not any(x and x in credit.group(1).lower() for x in mine):
            viol.append({"field": f, "kind": "wrong_subject", "claim": credit.group(1).strip(),
                         "detail": f"credits '{credit.group(1).strip()}' but the clip is from {streamer}"})
        # wrong game
        for g in GAMES:
            if re.search(rf"(?<![\w]){re.escape(g.lower())}(?![\w])", low):
                gk = _game_key(g)
                if cat_key and gk != cat_key and gk not in said:
                    viol.append({"field": f, "kind": "wrong_game", "claim": g,
                                 "detail": f"names {g}, but the stream category is {category or '?'}"})
        # teasers = implied outcome that the text does not show
        for m in TEASER.finditer(text):
            viol.append({"field": f, "kind": "implied_outcome", "claim": m.group(0),
                         "detail": "teases an outcome instead of stating what the clip shows"})
        # quotes
        for q in quotes(text, f):
            r = quote_match(q, ev.words)
            if r < 0.85:
                rt = quote_match(q, ev.trimmed) if ev.trimmed else 0.0
                viol.append({"field": f, "kind": "trimmed_footage" if rt >= 0.85 else "quote_not_in_cut", "claim": q,
                             "detail": (f"quote only exists in footage that was cut away (match {rt:.2f})" if rt >= 0.85
                                        else f"quote is not in the final cut's transcript (best match {r:.2f})")})
            else:
                claims.append({"field": f, "claim": q, "ok": True, "kind": "quote",
                               "evidence": [{"src": "transcript", "match": round(r, 2)}]})
        # outcome verbs + other claim words. Questions ('who wins?', 'would you escape?') ask, they don't claim.
        quoted = " ".join(quotes(text, f)).lower()
        asserted = re.sub(r"[^.!?\n]*\?", " ", text)
        for tok in dict.fromkeys(claim_tokens(asserted, streamer, category)):
            if tok in norm(quoted):
                continue  # covered by the quote check
            found = ev.find(tok)
            outcome = bool(OUTCOME.search(tok))
            c = {"field": f, "claim": tok, "ok": bool(found), "kind": "outcome" if outcome else "word",
                 "evidence": found}
            claims.append(c)
            if found:
                continue
            tr = ev.in_trimmed(tok)
            if tr and (outcome or len(tok) >= 5):
                viol.append({"field": f, "kind": "trimmed_footage", "claim": tok,
                             "detail": f"'{tok}' is only in the cut-away part of the source (at {tr['t']}s)"})
            elif outcome and ev.lines:
                viol.append({"field": f, "kind": "implied_outcome", "claim": tok,
                             "detail": f"outcome '{tok}' has no transcript or frame evidence in the final cut"})
            elif outcome:  # no frame scan of the cut: a visual event can't be checked here (reviewers see frames)
                c["kind"] = "unverified_visual"
    # translations: same names and numbers as the English text
    for lang, tf in (translations or {}).items():
        for f in ("title", "caption"):
            en, xx = str((fields or {}).get(f) or ""), str((tf or {}).get(f) or "")
            if not en or not xx:
                continue
            nums_en, nums_xx = set(re.findall(r"\d+", en)), set(re.findall(r"\d+", xx))
            names_en = {n for n in re.findall(r"\b[A-Z][a-zA-Z0-9]{2,}\b", en) if n.lower() not in STOP}
            missing = [n for n in names_en if n.lower() not in xx.lower()
                       and n.lower() not in {"he", "his", "bro", "this", "that", "when", "the"}]
            if nums_en != nums_xx or (missing and len(missing) >= max(1, len(names_en) // 2 + 1)):
                viol.append({"field": f"{lang}.{f}", "kind": "translation_mismatch", "claim": xx[:80],
                             "detail": f"numbers {sorted(nums_en)} vs {sorted(nums_xx)}; names missing {missing[:3]}"})
    words = [c for c in claims if c["kind"] != "quote"]
    cov = (sum(c["ok"] for c in words) / len(words)) if words else 1.0
    bad_fields = sorted({v["field"] for v in viol})
    return {"ok": not viol, "violations": viol, "claims": claims, "coverage": round(cov, 3),
            "bad_fields": bad_fields}


def fallback(field, streamer="", category="", cut_words=None, main_event=""):
    """A simple, accurate line for a field that failed grounding."""
    try:
        import titler
        name = titler.DISPLAY.get((streamer or "").lower(), streamer or "the streamer")
        big = any(b in (streamer or "").lower() for b in titler.BIG)
    except Exception:
        titler, name, big = None, streamer or "the streamer", False
    lb = ""
    try:
        import topic
        lb = topic.title_label(category)
    except Exception:
        pass
    if field == "title":
        tr = " ".join(w["w"] for w in cut_words or [])
        try:
            import titlecheck
            q = titlecheck.quote_title(tr, main_event, name)
        except Exception:
            q = ""
        if q:
            return q
        return titler.fallback_title(name, big, category) if titler else f"{name} live 😭"
    if field == "banner":
        return "his reaction 😭"
    if field == "caption":
        return (f"{name} live in {lb} 😭 what would you do?" if lb else f"{name} live 😭 what would you do?")
    if field == "pin":
        return "rate this 1-10 👇"
    return ""


def main():
    f = sys.argv[1]
    base = os.path.splitext(f)[0]
    txt = open(base + ".txt", encoding="utf-8").read()
    fields = {k: (re.search(rf"^{k.upper()}:\s*(.+)$", txt, re.M) or [None, ""])[1].strip() for k in FIELDS}
    streamer = (re.search(r"^🎥 @(.+)$", txt, re.M) or [None, ""])[1].strip()
    rj = json.load(open(base + ".review.json")) if os.path.exists(base + ".review.json") else {}
    scan = ((rj.get("meta") or {}).get("titler") or {}).get("scan", "")
    import topic
    rep = check(fields, rj.get("words") or [], streamer, topic.clip_category(f, streamer), scan)
    print(json.dumps({"fields": fields, **rep}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
