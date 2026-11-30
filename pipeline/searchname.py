#!/usr/bin/env python3
"""Search names: the mission / place a clip is in, when people type it into YouTube search.

25 Nov (YouTube Studio): 'GTA 6 breakfast run turns into a diner robbery' got 3.3K views, 98.3% of them from YouTube
search ('gta 6 breakfast run', 'breakfast run gta 6 reaction': Breakfast Run is a story mission). Search is 31% of all
channel views while the Shorts feed starves new uploads. So when a clip is grounded in a searched name, the title must
carry it next to the game name, and the caption repeats it as plain search words.

Grounding (a wrong mission name is a title mismatch, our #1 rejection):
  - any mission name read ON SCREEN (scan 'on_screen': mission title card, objective, minimap label) counts;
  - a distinctive mission name (not in 'generic') also counts from the scan text or his words;
  - a place counts from on-screen text, the scan or his words (except 'places_too_common');
  - an ending, side character or side quest (26 Nov search research: 'gta 6 no surrender ending', 'gta 6 mandy
    reaction', 'gta 6 alien dream', 'gta 6 niko bellic reaction') counts ONLY from on-screen text or the video scan:
    these are visual claims (visuals-first titles), never taken from what he says. An entry is a name or
    {"term": name, "also": [other spellings]}.
Names live in config/search_terms.json.

  python pipeline/searchname.py "on-screen text" ["transcript"]     # what it would pick
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
CFG = os.path.join(os.path.dirname(HERE), "config", "search_terms.json")


def _norm(t):
    t = (t or "").lower().replace("’", "'").replace("‘", "'")
    t = re.sub(r"[^a-z0-9' ]+", " ", t).replace("'", "")
    return " " + re.sub(r"\s+", " ", t).strip() + " "


def _section(category):
    try:
        cfg = json.load(open(CFG, encoding="utf-8"))
    except Exception:
        return None
    try:
        import topic
        lb = (topic.title_label(category) or "") if category else ""
    except Exception:
        lb = ""
    for k, v in cfg.items():
        if isinstance(v, dict) and v.get("game") and (not lb or v["game"].lower() == lb.lower()):
            if lb or not category:   # no category -> first game section (GTA 6 is the project focus)
                return v
    return None


VISUAL = {"ending", "character", "sidequest"}   # grounded only by what is seen (on screen / video scan)
RANK = {"ending": 1, "mission": 2, "sidequest": 3, "character": 3, "place": 4}
WHAT = {"mission": "the story mission", "ending": "the story ending", "character": "the side character",
        "sidequest": "the side quest / secret", "place": "the place"}


def phrase(hit):
    """What people type after the game name: endings are searched as '<name> ending'."""
    return hit["term"] + (" Ending" if hit["kind"] == "ending" and "ending" not in hit["term"].lower() else "")


def _keys(e):
    """Normalised spellings that ground an entry. {"strict": true}: only the 'also' spellings, never the bare term
    (30 Nov: 'Neon' the streamer cameo is also neon lights / signs, which every Vice City night scan mentions)."""
    if not isinstance(e, dict):
        return [_norm(e)]
    return ([] if e.get("strict") else [_norm(e.get("term", ""))]) + [_norm(a) for a in e.get("also", [])]


def find(on_screen="", scan="", said="", category="", card=None):
    """-> {'term', 'kind', 'source', 'game'} or {} when nothing grounded.
    card: the mission card missionwatch.py read off the stream before this clip (wins: it is the game's own label)."""
    sec = _section(category)
    if not sec:
        return {}
    if card and card.get("term"):
        return dict(card)
    gen = {_norm(x) for x in sec.get("generic", [])}
    common = {_norm(x) for x in sec.get("places_too_common", [])}
    srcs = {"on_screen": _norm(on_screen), "scan": _norm(scan), "said": _norm(said)}
    cands = []
    for kind, names in (("mission", sec.get("missions", [])), ("ending", sec.get("endings", [])),
                        ("character", sec.get("characters", [])), ("sidequest", sec.get("sidequests", [])),
                        ("place", sec.get("places", []))):
        for e in names:
            n = e.get("term", "") if isinstance(e, dict) else e
            for k in _keys(e):
                if len(k.strip()) < 4 or k in common:
                    continue
                hit = None
                for src, txt in srcs.items():
                    if k not in txt:
                        continue
                    if kind == "mission" and k in gen and src != "on_screen":
                        continue
                    if kind in VISUAL and src not in ("on_screen", "scan"):
                        continue
                    hit = src
                    break
                if hit:
                    # on-screen mission > ending > other mission > side quest / character > place;
                    # longer names first (Cartel Heist beats Heist Planning)
                    rank = (0 if kind == "mission" and hit == "on_screen" else RANK[kind], -len(k))
                    cands.append((rank, {"term": n, "kind": kind, "source": hit, "game": sec["game"]}))
                    break
    return min(cands, key=lambda c: c[0])[1] if cands else {}


def prompt_block(hit):
    if not hit:
        return ""
    t, g = phrase(hit), hit["game"]
    where = {"on_screen": "it is on screen", "scan": "the video scan shows it", "said": "he says it",
             "card": "the game showed this mission's title card when he started it, before this clip"}[hit["source"]]
    what = WHAT.get(hit["kind"], "the place")
    if hit["kind"] == "character":
        return (f"- SEARCH NAME (rule, 26 Nov): {what} '{t}' is in this clip ({where}). People type "
                f"'{g.lower()} {t.lower()}' and '{g.lower()} {t.lower()} reaction' into YouTube search. Put '{t}' in "
                f"the title near '{g}' ('... Meets {t} in {g}', '{g} {t} ...'), still leading with the name + verb "
                "shape below.\n")
    return (f"- SEARCH NAME (rule, 25 Nov): this clip is {what} '{t}' ({where}). People type '{g.lower()} {t.lower()}' "
            f"into YouTube search; our top Short got 98% of its views that way. The title MUST contain '{t}' with "
            f"'{g}' right before it ('... the {g} {t} ...' / '... in {g} {t}'), early in the title, and still lead "
            "with the name + verb shape below.\n")


def has(title, hit):
    return bool(hit) and _norm(hit["term"]) in _norm(title)


EMO_TAIL = re.compile(r"^(.*?)(\s*[\U0001F300-\U0001FAFF☀-➿️]*)$", re.S)


def add_to_title(title, hit, maxlen=80):
    """'Jason Robs A Diner in GTA 6 😳' -> 'Jason Robs A Diner in GTA 6's Breakfast Run 😳'; '' if it won't fit."""
    if not hit or not title or has(title, hit):
        return ""
    if hit["kind"] == "character":   # 'GTA 6's Mandy' reads wrong; the writer places a character, we don't
        return ""
    g, term = hit["game"], phrase(hit)
    body, emo = EMO_TAIL.match(title).groups()
    body = body.rstrip()
    if re.search(rf"\b{re.escape(g)}\b", body, re.I):
        t2 = re.sub(rf"\b{re.escape(g)}\b", f"{g}'s {term}", body, count=1, flags=re.I) + emo
    else:
        t2 = f"{body} in {g}'s {term}{emo}"
    return t2 if len(t2) <= maxlen else ""


def caption_tail(hit):
    """Plain search words for the description (YouTube indexes the description too).
    27 Nov (Studio): 'gta 6 breakfast run reaction' + 'breakfast run gta 6 reaction' were 21% of our top Short's
    search views, so a mission also gets its '<name> reaction' phrase."""
    if not hit:
        return ""
    g, t = hit["game"].lower(), phrase(hit).lower()
    if hit["kind"] == "mission":
        return f"{g} {t} reaction · {g} {t} mission"
    tail = {"character": " reaction"}.get(hit["kind"], "")
    return f"{g} {t}{tail}"


def desk(category=""):
    """config search_desk (30 Nov search-first desk) of the game section, {} when off."""
    d = (_section(category) or {}).get("search_desk") or {}
    return d if d.get("enabled") else {}


def desk_grounded(target, hit, scan="", on_screen=""):
    """Is the clip really about this search-desk target? -> (ok, why). A mission / Easter egg needs the same name
    from searchname.find (game card / on screen / scan); a topic ('Crash Physics') needs its 'ground' pattern in the
    titler's video scan or on-screen text (visuals-first: what he says never proves a crash or a glitch)."""
    if not target:
        return False, "no target"
    kind, term = target.get("kind"), target.get("term", "")
    if kind in ("mission", "egg"):
        if hit and _norm(hit.get("term", "")) == _norm(term):
            return True, f"{hit.get('source')} names {term}"
        return False, f"{term} not grounded (found {hit.get('term') if hit else 'nothing'})"
    rx = target.get("ground")
    if rx and re.search(rx, f"{scan} {on_screen}", re.I):
        return True, f"scan shows '{re.search(rx, f'{scan} {on_screen}', re.I).group(0)}'"
    return False, f"scan does not show {term.lower()}"


def lead_title(title, lead, game="GTA 6", term="", maxlen=80):   # review.py retitle refuses > 80
    """'Ludwig Robs The Diner In GTA 6's Breakfast Run 😳' + 'GTA 6 Breakfast Run Reaction'
    -> 'GTA 6 Breakfast Run Reaction: Ludwig Robs The Diner 😳'. The searched phrase goes FIRST, exactly as people type
    it (owner 30 Nov: titles start with the search phrase, then 'reaction' and the streamer). '' if nothing is left."""
    if not title or not lead:
        return ""
    body, emo = EMO_TAIL.match(title).groups()
    body = body.strip()
    if _norm(body).startswith(_norm(lead)):
        return title
    g, t = re.escape(game), re.escape(term) if term else ""
    # another searched name glued to the game ('... Over in GTA 6 Doggie Bag'): drop it with its 'in GTA 6'
    sec = _section("") or {}
    names = sorted({(e.get("term", "") if isinstance(e, dict) else e) for k in ("missions", "places", "sidequests")
                    for e in sec.get(k, [])} - {""}, key=len, reverse=True)
    if names:
        alt = "|".join(re.escape(x) for x in names)
        body = re.sub(rf"\s*\b(?:in|during|on|at)\s+(?:the\s+)?{g}(?:'s)?\s+(?:the\s+)?(?:{alt})\b(?:\s+mission)?", " ",
                      body, flags=re.I)
    pats = ([rf"\s*\b(?:in|during|on|at)\s+(?:the\s+)?{g}(?:'s)?\s+{t}\b(?:\s+mission)?",
             rf"\s*\b(?:in|during|on|at)\s+(?:the\s+)?{t}\b(?:\s+mission)?(?:\s+in\s+{g})?",
             rf"\b{g}(?:'s)?\s+{t}\b:?"] if t else []) + \
        [rf"\s*\b(?:in|during|on|at)\s+{g}\b", rf"^\s*{g}\s*[:\-–]?\s*", rf"\b{g}\b"]
    for p in pats:
        body = re.sub(p, " ", body, flags=re.I)
    body = re.sub(r"\s+([,.!?])", r"\1", re.sub(r"\s{2,}", " ", body)).strip(" -–:,")
    if len(re.sub(r"\W", "", body)) < 6:
        return ""
    out = f"{lead}: {body[:1].upper()}{body[1:]}{emo}"
    if len(out) > maxlen:   # keep the phrase; shorten the story at a word boundary
        room = maxlen - len(lead) - 2 - len(emo)
        body = body[:room].rsplit(" ", 1)[0].rstrip(" ,.-–:")
        out = f"{lead}: {body[:1].upper()}{body[1:]}{emo}"
    return out


def desk_caption(target, game="GTA 6"):
    """Plain search phrases for the description of a desk clip ('gta 6 breakfast run reaction · breakfast run gta 6')."""
    g, t = game.lower(), (target.get("term") or "").lower()
    out = [target.get("lead", "").lower(), f"{g} {t}", f"{t} {g}"]
    if target.get("kind") == "mission":
        out.append(f"{t} {g} reaction")
    seen, res = set(), []
    for x in out:
        if x and x not in seen:
            seen.add(x)
            res.append(x)
    return " · ".join(res)


def boost(term, category=""):
    """Points a VOD moment inside this mission gets toward --min-score (config search_boost; 0 = no boost)."""
    sec = _section(category) or {}
    if not term:
        return 0
    k = _norm(term)
    for name, pts in (sec.get("search_boost") or {}).items():
        if _norm(name) == k:
            return int(pts)
    return 0


def egg_rules(category="", sec=None, loose=False):
    """[(spellings, term, points)] for side quests / Easter eggs / cameos that have a search_boost (never endings).
    loose=True: the bare term counts even for 'strict' entries, and spellings[0] is the term (publish.py reads our own
    finished title, where 'Neon' is a deliberate claim)."""
    sec = sec if sec is not None else (_section(category) or {})
    w = {_norm(k): int(v) for k, v in (sec.get("search_boost") or {}).items()}
    endings = {_norm(x if isinstance(x, str) else x.get("term", "")) for x in sec.get("endings", [])}
    out = []
    for e in list(sec.get("sidequests", [])) + list(sec.get("characters", [])):
        n = e.get("term", "") if isinstance(e, dict) else e
        if w.get(_norm(n)) and _norm(n) not in endings:
            keys = _keys(e) if not loose else [_norm(n)] + [k for k in _keys(e) if k != _norm(n)]
            out.append(([k for k in keys if len(k.strip()) >= 4], n, w[_norm(n)]))
    return out


def text_boost(text, category="", rules=None):
    """30 Nov: a viewer-clip title naming a searched Easter egg / side quest / cameo ('finding skunk ape' -> Bigfoot)
    -> (points, term) or (0, ''). SELECTION ONLY (lifts a VOD moment toward --min-score, ranks Produce search): a
    title is text, so it never grounds the clip's title or caption; find() still needs on-screen / scan evidence."""
    t = _norm(text)
    best = (0, "")
    for keys, term, pts in (rules if rules is not None else egg_rules(category)):
        if pts > best[0] and any(k in t for k in keys):
            best = (pts, term)
    return best


def max_boost(category=""):
    return max([int(v) for v in ((_section(category) or {}).get("search_boost") or {}).values()] or [0])


if __name__ == "__main__":
    a = sys.argv[1:] + ["", ""]
    print(find(a[0], "", a[1]) or "nothing grounded")
