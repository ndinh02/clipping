#!/usr/bin/env python3
"""Search names: the mission / place a clip is in, when people type it into YouTube search.

25 Nov (YouTube Studio): 'GTA 6 breakfast run turns into a diner robbery' got 3.3K views, 98.3% of them from YouTube
search ('gta 6 breakfast run', 'breakfast run gta 6 reaction': Breakfast Run is a story mission). Search is 31% of all
channel views while the Shorts feed starves new uploads. So when a clip is grounded in a searched name, the title must
carry it next to the game name, and the caption repeats it as plain search words.

Grounding (a wrong mission name is a title mismatch, our #1 rejection):
  - any mission name read ON SCREEN (scan 'on_screen': mission title card, objective, minimap label) counts;
  - a distinctive mission name (not in 'generic') also counts from the scan text or his words;
  - a place counts from on-screen text, the scan or his words (except 'places_too_common').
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
    for kind, names in (("mission", sec.get("missions", [])), ("place", sec.get("places", []))):
        for n in names:
            k = _norm(n)
            if len(k.strip()) < 4 or k in common:
                continue
            for src, txt in srcs.items():
                if k not in txt:
                    continue
                if kind == "mission" and k in gen and src != "on_screen":
                    continue
                # on-screen mission > other mission > place; longer names first (Cartel Heist beats Heist Planning)
                rank = (0 if kind == "mission" and src == "on_screen" else 1 if kind == "mission" else 2, -len(k))
                cands.append((rank, {"term": n, "kind": kind, "source": src, "game": sec["game"]}))
                break
    return min(cands, key=lambda c: c[0])[1] if cands else {}


def prompt_block(hit):
    if not hit:
        return ""
    t, g = hit["term"], hit["game"]
    where = {"on_screen": "it is on screen", "scan": "the video scan shows it", "said": "he says it",
             "card": "the game showed this mission's title card when he started it, before this clip"}[hit["source"]]
    what = "the story mission" if hit["kind"] == "mission" else "the place"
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
    g = hit["game"]
    body, emo = EMO_TAIL.match(title).groups()
    body = body.rstrip()
    if re.search(rf"\b{re.escape(g)}\b", body, re.I):
        t2 = re.sub(rf"\b{re.escape(g)}\b", f"{g}'s {hit['term']}", body, count=1, flags=re.I) + emo
    else:
        t2 = f"{body} in {g}'s {hit['term']}{emo}"
    return t2 if len(t2) <= maxlen else ""


def caption_tail(hit):
    """Plain search words for the description (YouTube indexes the description too)."""
    if not hit:
        return ""
    g, t = hit["game"].lower(), hit["term"].lower()
    return f"{g} {t}" + (" mission" if hit["kind"] == "mission" else "")


if __name__ == "__main__":
    a = sys.argv[1:] + ["", ""]
    print(find(a[0], "", a[1]) or "nothing grounded")
