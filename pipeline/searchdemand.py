#!/usr/bin/env python3
"""Search demand (30 Nov): what people type into YouTube about GTA 6 RIGHT NOW, ranked, themed and checked against
what we can actually clip. YouTube autocomplete only (public, cookieless, no sign-in, no Data API quota: one
YouTube search.list call costs 100 of the units uploads need).

Autocomplete is ordered by how often people search, so a phrase suggested early for many prefixes is searched more:
score = sum over prefixes of max(0, 10 - rank), the same score as the 27 Nov sweep
(research/yt-studio-2026-11-27/suggest/raw.json), so the two can be compared ('rising' / 'falling').

Each phrase gets a theme and a verdict for the search desk (config/search_terms.json gta6.search_desk):
  desk      already a desk target              clip  clippable search we don't target yet (mission / Easter egg /
  blocked   endings, cutscenes, leaks (RULES §6)     glitch / crash / funny / reaction / streamer)
  no-clip   songs, PC/price/size news, tutorials, GTA Online, other games: a stream clip can't answer it

  .venv/bin/python pipeline/searchdemand.py sweep [--seeds core|wide] [--delay 0.25]   fetch + report
  .venv/bin/python pipeline/searchdemand.py report [--dir research/yt-search-2026-11-30] [--top 40]
Writes research/yt-search-<date>/raw.json (same format as the 27 Nov sweep: {prefix: [suggestions]}),
ranked.json and REPORT.md.
"""
import argparse, glob, json, os, re, string, sys, time, urllib.parse, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import searchname  # noqa: E402

CATEGORY = "Grand Theft Auto VI"
URL = "https://suggestqueries.google.com/complete/search?client=firefox&ds=yt&hl=en&gl=US&q="
UA = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)"   # generic client, nothing about us
PREV = os.path.join(ROOT, "research", "yt-studio-2026-11-27", "suggest", "raw.json")

CORE = ["gta 6", "gta vi", "gta6", "gta 6 reaction", "gta 6 funny", "gta 6 mission", "gta 6 glitch", "gta 6 easter egg",
        "gta 6 crash", "gta 6 streamer", "gta 6 kai cenat", "gta 6 how to", "gta 6 best", "gta 6 secret",
        "gta 6 lucia", "gta 6 jason"]
WIDE = CORE + ["gta 6 ending", "gta 6 song", "gta 6 npc", "gta 6 cop", "gta 6 car", "gta 6 heist", "gta 6 jynxzi",
               "gta 6 caseoh", "gta 6 xqc", "gta 6 ludwig", "gta 6 speed", "gta 6 why", "gta 6 first", "gta 6 when"]

# theme -> pattern (first match wins, order matters)
THEMES = [
    ("blocked",   r"\b(ending|endings|cutscenes?|leak\w*|spoiler|final mission|last mission|credits)\b"),
    ("music",     r"\b(song|songs|soundtrack|music|album|radio|ost|weeknd|lyrics|my only vice|theme)\b"),
    ("news",      r"\b(pc|price|size|gb|fps|delay\w*|release|ps5|xbox|pre ?order|review|graphics|specs|trailer \d|"
                  r"trailer|map size|map comparison|vs rdr2|patch|update|sales)\b"),
    ("online",    r"\b(online|multiplayer|rp|roleplay)\b"),
    ("other",     r"\bgta (5|v|iv|4|san andreas)\b|\bcrash(ed|es|ing)? out\b"),   # other games / slang ('crash out')
    ("guide",     r"\b(how to|where (to|is)|guide|tutorial|walkthrough|tips?|money glitch|cheat\w*|best (car|gun|weapon|"
                  r"outfit|house|business)|unlock|location|collectibles?|100%)\b"),
    ("glitch",    r"\b(glitch\w*|bugs?|bugged|broken)\b"),
    ("crash",     r"\b(crash\w*|physics|ragdoll|wreck\w*|flip\w*)\b"),
    ("egg",       r"\b(easter eggs?|secret|hidden|ufo|alien|bigfoot|dexter|furr(y|ies)|ghost|cameo)\b"),
    ("npc_cop",   r"\b(npcs?|cops?|police|wanted|ai|pedestrians?|heist|robbery|rob\w*)\b"),
    ("reaction",  r"\b(reaction|reacts?|reacting|funny|moments|fails?|rage|scream\w*|compilation|mashup)\b"),
    ("gameplay",  r"\b(gameplay|playthrough|full game|walk ?through|chapter \d|mission)\b"),
]
STREAMERS = r"\b(kai|cenat|speed|ishowspeed|jynxzi|caseoh|xqc|ludwig|lacy|jason ?the ?ween|n3on|neon|agent 00|zerkaa|" \
            r"darkviper\w*|ohnepixel|quin|typical ?gamer|valkyrae|emiru|sketch|adin|duke)\b"


def fetch(q, delay=0.25, tries=3):
    for k in range(tries):
        try:
            req = urllib.request.Request(URL + urllib.parse.quote(q), headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=10) as r:
                d = json.loads(r.read().decode("utf-8", "replace"))
            time.sleep(delay)
            return [s for s in d[1] if isinstance(s, str)]
        except Exception as e:
            time.sleep(2 * (k + 1))
            err = e
    print(f"  ! {q!r}: {err}", file=sys.stderr)
    return []


def prefixes(seeds):
    return [s for seed in seeds for s in [seed] + [f"{seed} {c}" for c in string.ascii_lowercase]]


def sweep(seeds, delay):
    raw = {}
    ps = prefixes(seeds)
    for i, p in enumerate(ps, 1):
        raw[p] = fetch(p, delay)
        if i % 50 == 0:
            print(f"  {i}/{len(ps)} prefixes", flush=True)
    return raw


def score(raw, only=None):
    """{phrase: score} over the given prefixes (only = restrict to these prefixes, for a fair comparison)."""
    out = {}
    for p, sugg in raw.items():
        if only is not None and p not in only:
            continue
        for rank, s in enumerate(sugg if isinstance(sugg, list) else []):
            s = re.sub(r"\s+", " ", s.lower()).strip()
            if not re.search(r"\bgta ?(6|vi)\b|\bgta6\b", s):
                continue
            out[s] = out.get(s, 0) + max(0, 10 - rank)
    return out


def _names():
    sec = searchname._section(CATEGORY) or {}
    out = {}
    for kind in ("missions", "sidequests", "characters", "places"):
        for e in sec.get(kind, []):
            n = e.get("term", "") if isinstance(e, dict) else e
            for k in [n] + (e.get("also", []) if isinstance(e, dict) else []):
                if len(k) >= 4:
                    out[k.lower()] = (kind, n)
    return out, sec.get("generic", [])


def classify(phrase, names=None, desk=None):
    """-> (theme, verdict, matched name or '')."""
    names, generic = names or _names()
    desk = desk if desk is not None else (searchname.desk(CATEGORY) or {}).get("targets", [])
    p = phrase.lower()
    hit = next(((k, v) for k, v in sorted(names.items(), key=lambda kv: -len(kv[0]))
                if re.search(rf"\b{re.escape(k)}\b", p)), None)
    theme = next((t for t, rx in THEMES if re.search(rx, p)), "")
    if hit and hit[1][0] == "missions" and theme in ("", "gameplay", "reaction", "guide"):
        theme = "mission"
    elif hit and hit[1][0] == "sidequests" and theme in ("", "guide", "reaction"):
        theme = "egg"
    if not theme and re.search(STREAMERS, p):
        theme = "streamer"
    theme = theme or "other"
    if theme == "blocked":   # endings / cutscenes / leaks stay blocked even when a desk pattern matches
        return theme, "blocked", ""
    for t in desk:   # already a desk target?
        rx = t.get("match") or rf"\b{re.escape(t['term'].lower())}\b"
        if re.search(rx, p, re.I) and not (t.get("exclude") and re.search(t["exclude"], p, re.I)):
            return theme, "desk", t["id"]
    if theme in ("music", "news", "online", "guide", "other"):
        return theme, "no-clip", hit[1][1] if hit else ""
    return theme, "clip", hit[1][1] if hit else ""


def build(raw, prev=None):
    sc = score(raw)
    shared = set(raw) & set(prev or {})
    now_s, old_s = (score(raw, shared), score(prev, shared)) if shared else ({}, {})
    names, desk = _names(), (searchname.desk(CATEGORY) or {}).get("targets", [])
    rows = []
    for ph, s in sorted(sc.items(), key=lambda kv: -kv[1]):
        theme, verdict, name = classify(ph, names, desk)
        rows.append({"phrase": ph, "score": s, "theme": theme, "verdict": verdict, "name": name,
                     "was": old_s.get(ph) if shared else None, "now_shared": now_s.get(ph) if shared else None})
    themes = {}
    for r in rows:
        t = themes.setdefault(r["theme"], {"score": 0, "n": 0, "verdicts": {}})
        t["score"] += r["score"]
        t["n"] += 1
        t["verdicts"][r["verdict"]] = t["verdicts"].get(r["verdict"], 0) + r["score"]
    return {"phrases": rows, "themes": dict(sorted(themes.items(), key=lambda kv: -kv[1]["score"])),
            "compared_prefixes": len(shared)}


def report_md(res, top=40, when=""):
    L = [f"# YouTube search demand: GTA 6 ({when})", "",
         "YouTube autocomplete, US English, cookieless. Score = sum over prefixes of (10 - rank).", "",
         "## Themes", "", "| theme | score | phrases | clippable share |", "|---|---:|---:|---:|"]
    for t, v in res["themes"].items():
        cl = (v["verdicts"].get("clip", 0) + v["verdicts"].get("desk", 0)) / max(1, v["score"])
        L.append(f"| {t} | {v['score']} | {v['n']} | {cl:.0%} |")
    for title, keep in (("Top searches overall", None), ("Clippable, not a desk target yet", "clip"),
                        ("Already desk targets", "desk")):
        rows = [r for r in res["phrases"] if keep is None or r["verdict"] == keep][:top]
        L += ["", f"## {title}", "", "| score | phrase | theme | verdict | vs 27 Nov |", "|---:|---|---|---|---|"]
        for r in rows:
            d = "" if r["was"] is None else ("new" if not r["was"] and r["now_shared"] else
                                             f"{r['was']} → {r['now_shared']}")
            L.append(f"| {r['score']} | {r['phrase']} | {r['theme']} | {r['verdict']}"
                     f"{' (' + r['name'] + ')' if r['name'] else ''} | {d} |")
    if res["compared_prefixes"]:
        rising = sorted([r for r in res["phrases"] if r["now_shared"] and (r["now_shared"] or 0) - (r["was"] or 0) >= 8],
                        key=lambda r: -((r["now_shared"] or 0) - (r["was"] or 0)))[:25]
        L += ["", f"## Rising since 27 Nov ({res['compared_prefixes']} shared prefixes)", ""]
        L += [f"- **{r['phrase']}** {r['was'] or 0} → {r['now_shared']} ({r['theme']}, {r['verdict']})" for r in rising]
    return "\n".join(L) + "\n"


def show(res, top):
    print(f"{'theme':10} {'score':>6} {'phrases':>7}  clippable")
    for t, v in res["themes"].items():
        cl = (v["verdicts"].get("clip", 0) + v["verdicts"].get("desk", 0)) / max(1, v["score"])
        print(f"{t:10} {v['score']:>6} {v['n']:>7}  {cl:>4.0%}")
    for title, keep in (("TOP SEARCHES", None), ("CLIPPABLE, NOT TARGETED YET", "clip"), ("DESK TARGETS", "desk")):
        print(f"\n── {title}")
        for r in [r for r in res["phrases"] if keep is None or r["verdict"] == keep][:top]:
            d = "" if r["now_shared"] is None else (" NEW" if not r["was"] else
                                                    f" ({r['was']}→{r['now_shared']})" if r["was"] != r["now_shared"] else "")
            print(f"  {r['score']:>4}  {r['phrase'][:48]:48} {r['theme']:9} {r['verdict']}"
                  f"{' ' + r['name'] if r['name'] else ''}{d}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["sweep", "report"])
    ap.add_argument("--seeds", choices=["core", "wide"], default="core")
    ap.add_argument("--delay", type=float, default=0.25)
    ap.add_argument("--dir", default="")
    ap.add_argument("--top", type=int, default=25)
    a = ap.parse_args()
    day = time.strftime("%Y-%m-%d")
    d = a.dir or os.path.join(ROOT, "research", f"yt-search-{day}")
    if a.cmd == "report" and not a.dir:   # newest sweep
        ds = sorted(glob.glob(os.path.join(ROOT, "research", "yt-search-*", "raw.json")))
        if not ds:
            sys.exit("no sweep yet: run 'sweep' first")
        d = os.path.dirname(ds[-1])
    os.makedirs(d, exist_ok=True)
    rawp = os.path.join(d, "raw.json")
    if a.cmd == "sweep":
        seeds = WIDE if a.seeds == "wide" else CORE
        print(f"sweeping {len(prefixes(seeds))} prefixes ({len(seeds)} seeds x a-z)…", flush=True)
        raw = sweep(seeds, a.delay)
        json.dump(raw, open(rawp, "w"), indent=1, ensure_ascii=False)
    raw = json.load(open(rawp))
    prev = json.load(open(PREV)) if os.path.exists(PREV) and os.path.abspath(PREV) != os.path.abspath(rawp) else None
    res = build(raw, prev)
    json.dump(res, open(os.path.join(d, "ranked.json"), "w"), indent=1, ensure_ascii=False)
    open(os.path.join(d, "REPORT.md"), "w").write(report_md(res, 40, os.path.basename(d).replace("yt-search-", "")))
    show(res, a.top)
    print(f"\n{len(res['phrases'])} GTA 6 phrases from {len(raw)} prefixes → {os.path.relpath(d, ROOT)}/REPORT.md")


if __name__ == "__main__":
    main()
