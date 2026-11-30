#!/usr/bin/env python3
"""Topic Radar: offline, review-first discovery for GTA 6 clip opportunities.

It turns local, permitted inputs into immutable daily snapshots and a human-approved
production queue.  It never downloads competitor videos, invents a claim, or posts.

  .venv/bin/python pipeline/topicradar.py snapshot [--force]
  .venv/bin/python pipeline/topicradar.py status
  .venv/bin/python pipeline/topicradar.py approve <topic-id> [--force]   (--force: fewer than min_evidence_sources)
  .venv/bin/python pipeline/topicradar.py reject <topic-id>
  .venv/bin/python pipeline/topicradar.py queue
  .venv/bin/python pipeline/topicradar.py learn
  .venv/bin/python pipeline/topicradar.py apply <proposal-id>
  .venv/bin/python pipeline/topicradar.py watch

The gameplay lane calls boost_for() only for approved topics, and only when a
viewer-clip title has multiple matching anchor terms.  The boost affects selection
only; the context gate, grounding, review, and rights gate remain mandatory.
"""
import argparse, glob, hashlib, json, math, os, re, sys, time
from collections import defaultdict
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CFG = os.path.join(ROOT, "config", "topic_radar.json")
OUT = os.path.join(ROOT, "output", "topic-radar")
SNAPSHOTS = os.path.join(OUT, "snapshots")
CANDIDATES = os.path.join(OUT, "candidates.jsonl")
DECISIONS = os.path.join(OUT, "decisions.json")
QUEUE = os.path.join(OUT, "queue.json")
PROPOSALS = os.path.join(OUT, "proposals.json")
REPORT = os.path.join(OUT, "daily-report.md")
LATEST = os.path.join(OUT, "latest.json")
PERF_STATS = os.path.join(ROOT, "output", "perf", "stats.json")

THEMES = {
    "hidden_detail": r"\b(easter egg|secret|hidden|detail|realistic|realism|npc|callback|tribute)\b",
    "experiment": r"\b(what happens|can you|if you|test(?:ing)?|limit|too far|push|six stars|wanted level)\b",
    "tip": r"\b(tip|guide|how to|dont make|don't make|beginner|early game|mistake|where to|get)\b",
    "bug": r"\b(bug|glitch|broken|fix|stuck|soft ?lock|crash|not working)\b",
    "mission_reaction": r"\b(reaction|reacts?|mission|heist|robbery|trailer|scene)\b",
}
# Demand we cannot answer with a gameplay clip from a VOD (news, hardware, price, leaks, mods): never a candidate.
UNCLIPPABLE = re.compile(r"\b(leaks?|leaked|price|dollars?|cost|release date|delay(?:ed)?|exist|pc|ps5|ps4|xbox|switch|"
                         r"download|mods?|modded|trailer [0-9]|countdown|pre ?order|reddit|wiki|news|rumou?rs?|beta|"
                         r"system requirements|refund|map size|file size|gb)\b", re.I)
RISK = re.compile(r"\b(ending|final mission|final boss|cutscene|cinematic|spoiler|plot twist|dies|death of|betray)\b", re.I)
NOISE = {"gta", "vi", "the", "and", "with", "from", "this", "that", "into", "your", "game", "gameplay",
         "reaction", "react", "shorts", "video", "what", "when", "how", "for", "you", "can", "does"}


def log(*a):
    print(time.strftime("%H:%M:%S"), "[radar]", *a, flush=True)


def jload(path, default):
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def jsave(path, value):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(value, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def cfg():
    return jload(CFG, {})


def norm(text):
    text = (text or "").lower().replace("gta vi", "gta 6").replace("gta6", "gta 6")
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", text)).strip()


def topic_id(query):
    return "tr_" + hashlib.sha1(norm(query).encode()).hexdigest()[:12]


def theme_of(query):
    for name, pat in THEMES.items():
        if re.search(pat, query, re.I):
            return name
    return "other"


def risk_of(query):
    return "spoiler" if RISK.search(query or "") else ""


def anchors(query):
    return [w for w in norm(query).split() if len(w) >= 4 and w not in NOISE and not w.isdigit()]


def source_ref(path):
    return os.path.relpath(path, ROOT) if path.startswith(ROOT) else path


def file_meta(path):
    try:
        raw = open(path, "rb").read()
        return {"path": source_ref(path), "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw),
                "mtime": os.path.getmtime(path)}
    except OSError:
        return {"path": source_ref(path), "missing": True}


def studio_search(path):
    """Parse the Studio text export's `query views | query views` search-term row."""
    try:
        text = open(path, encoding="utf-8", errors="replace").read()
    except OSError:
        return []
    part = text.split("SEARCH TERMS", 1)[-1]
    out = []
    for phrase, count in re.findall(r"([^|\n]+?)\s+(\d+)\s*(?:\||$)", part):
        q = norm(phrase)
        if "gta" in q and len(q) >= 8:
            out.append({"query": q, "source": "studio_search", "demand": int(count), "phrase": phrase.strip(),
                        "ref": source_ref(path), "freshness": 100})
    return out


def audience_search(path):
    """30 Nov: live YouTube search terms from output/perf/audience.json (audience.py, YouTube Analytics API:
    [{'insightTrafficSourceDetail', 'views'}]). Same source kind as the Studio export it replaces once present."""
    raw = jload(path, {})
    out = []
    for r in (raw.get("search_terms") if isinstance(raw, dict) else None) or []:
        phrase = str(r.get("insightTrafficSourceDetail") or "")
        q = norm(phrase)
        if "gta" in q and len(q) >= 8:
            out.append({"query": q, "source": "studio_search", "demand": int(r.get("views") or 0), "phrase": phrase,
                        "ref": source_ref(path), "freshness": 100})
    return out


def outliers(path):
    try:
        lines = open(path, encoding="utf-8", errors="replace").read().splitlines()
    except OSError:
        return []
    out = []
    for line in lines:
        if "|" not in line:
            continue
        title, rest = line.split("|", 1)
        q = norm(title)
        if "gta" not in q:
            continue
        views = re.search(r"([\d.]+)M\b|([\d.]+)K\b", rest, re.I)
        n = 1
        if views:
            n = float(views.group(1) or views.group(2)) * (1_000_000 if views.group(1) else 1_000)
        out.append({"query": q, "source": "outlier", "demand": int(n), "phrase": title.strip(),
                    "ref": source_ref(path), "freshness": 85})
    return out


def autocomplete(path):
    raw = jload(path, {})
    out = []
    if not isinstance(raw, dict):
        return out
    for seed, suggestions in raw.items():
        for rank, suggestion in enumerate(suggestions if isinstance(suggestions, list) else []):
            q = norm(suggestion)
            if "gta" not in q or theme_of(q) == "other":
                continue
            out.append({"query": q, "source": "autocomplete", "demand": max(1, 15 - rank),
                        "phrase": suggestion, "ref": source_ref(path), "freshness": 75})
    return out


def viewer_clips(pattern):
    out = []
    for path in glob.glob(os.path.join(ROOT, pattern)):
        rows = jload(path, [])
        for row in rows if isinstance(rows, list) else []:
            title = row.get("title", "")
            q = norm(title)
            if len(q) < 8 or theme_of(q) == "other" or risk_of(q):
                continue
            q = q if re.search(r"\bgta 6\b", q) else "gta 6 " + q   # every viewer clip here is from a GTA 6 VOD
            out.append({"query": q, "source": "viewer_clip", "demand": int(row.get("view_count") or 1),
                        "phrase": title, "ref": source_ref(path), "freshness": 60,
                        "vod_id": row.get("video_id"), "clip_id": row.get("id")})
    return out


def chat_signals(pattern):
    """Saved local chat is supporting evidence only; it never creates a free-form claim."""
    out = []
    for path in glob.glob(os.path.join(ROOT, pattern)):
        rows = jload(path, [])
        for row in rows if isinstance(rows, list) else []:
            text = " ".join(str(x) for x in row if isinstance(x, str)) if isinstance(row, list) else str(row)
            q = norm(text)
            if theme_of(q) == "other" or risk_of(q):
                continue
            out.append({"query": q[:140], "source": "chat", "demand": 1, "phrase": text[:160],
                        "ref": source_ref(path), "freshness": 35})
    return out


def collect_rows(c=None):
    c, s = c or cfg(), (c or cfg()).get("sources", {})
    # 30 Nov: the live API search terms (refreshed by audience.py) win; the frozen Studio export is the fallback
    search = audience_search(os.path.join(ROOT, s["audience"])) if s.get("audience") else []
    return ((search or studio_search(os.path.join(ROOT, s.get("studio_search", "")))) +
            outliers(os.path.join(ROOT, s.get("outliers", ""))) +
            autocomplete(os.path.join(ROOT, s.get("autocomplete", ""))) +
            viewer_clips(s.get("viewer_clips_glob", "")) + chat_signals(s.get("chat_glob", "")))


SOURCE_WEIGHT = {"studio_search": 40, "outlier": 25, "autocomplete": 20, "viewer_clip": 15, "chat": 5}


def topic_key(query):
    """Word-order-free key so 'gta 6 breakfast run' and 'breakfast run gta 6' are one topic."""
    return " ".join(sorted(set(norm(query).split()) - {"gta", "6", "vi"}))


def mission_term(query):
    """Searched mission names are already boosted by missionhunt/searchname; the radar must not double it.
    30 Nov: same for Easter eggs / side quests / cameos with a search_boost (searchname.text_boost: vod.py, Produce)."""
    try:
        sys.path.insert(0, HERE)
        import missionhunt, searchname
        return (missionhunt.match(query) or {}).get("term", "") or searchname.text_boost(query, missionhunt.CATEGORY)[1]
    except Exception:
        return ""


def build_candidates(rows, decisions=None, c=None):
    """Normalize source signals.  Candidate creation is safe; activation stays manual.
    Score 0-100 = per source (best demand of that source, normalised to the source's top row) x SOURCE_WEIGHT,
    + up to 10 for freshness, + 10 per extra independent source.  Duplicate rows (autocomplete repeats a suggestion
    under many seeds) count once per source, so volume of one export can not saturate the score."""
    c, decisions = c or cfg(), decisions or {}
    groups, top = defaultdict(list), defaultdict(float)
    for row in rows:
        q = norm(row.get("query"))
        if len(q) < 8 or not re.search(r"\bgta 6\b", q) or UNCLIPPABLE.search(q):
            continue
        groups[topic_key(q)].append(dict(row, query=q))
        top[row["source"]] = max(top[row["source"]], math.log1p(max(0, row.get("demand", 0))))
    # Corroboration: a row of ANOTHER source that contains every anchor word of the topic (2+ anchors) supports it
    # at half weight ('npc aggression' outlier + a viewer clip 'the npc aggression is crazy').
    rows_by_src = defaultdict(list)
    for key, evidence in groups.items():
        for x in evidence:
            rows_by_src[x["source"]].append((set(anchors(x["query"])), x))
    out = []
    for key, evidence in groups.items():
        if not key:
            continue
        best = defaultdict(float)
        for x in evidence:
            best[x["source"]] = max(best[x["source"]], math.log1p(max(0, x.get("demand", 0))) / (top[x["source"]] or 1))
        need = set(anchors(key))
        support = []
        if len(need) >= 2:
            for src, items in rows_by_src.items():
                if src in best:
                    continue
                hits = [x for a, x in items if need <= a]
                if hits:
                    best[src] = 0.5 * max(math.log1p(max(0, x.get("demand", 0))) for x in hits) / (top[src] or 1)
                    support += [dict(x, corroborates=True) for x in hits[:3]]
        evidence = evidence + support
        sources = sorted(best)
        query = max(evidence, key=lambda x: (SOURCE_WEIGHT.get(x["source"], 1), x.get("demand", 0)))["query"]
        demand = min(100, sum(v * SOURCE_WEIGHT.get(k, 1) for k, v in best.items()))
        freshness = max(x.get("freshness", 0) for x in evidence)
        score = round(min(100, demand + freshness / 10 + 10 * (len(sources) - 1)), 1)
        ident, risk, mission = topic_id(key), risk_of(query), mission_term(query)
        decision = decisions.get(ident, {})
        if risk:
            status, why = "blocked", "blocked: spoiler/cutscene wording"
        elif mission:
            status, why = "covered", f"mission '{mission}': already boosted by missionhunt/searchname"
        else:
            status, why = decision.get("status", "proposed"), "proposal: needs human activation and visible in-clip evidence"
        seen, ev = set(), []
        for x in sorted(evidence, key=lambda x: -SOURCE_WEIGHT.get(x["source"], 1)):
            if (x["source"], x["query"]) not in seen:
                seen.add((x["source"], x["query"]))
                ev.append(x)
        out.append({"id": ident, "query": query, "theme": "mission" if mission else theme_of(query), "evidence": ev[:12],
                    "sources": sources, "freshness": round(freshness, 1), "demand": round(demand, 1),
                    "repeat": len(sources), "score": score, "risk": risk or "", "status": status,
                    "boost": 0 if status in ("blocked", "covered") else
                             int(decision.get("boost", min(6, max(2, round(score / 18))))),
                    "rationale": why})
    return sorted(out, key=lambda x: (-x["score"], x["query"]))[:int(c.get("max_candidates", 80))]


def write_report(snapshot):
    active = [x for x in snapshot["candidates"] if x["status"] == "active"]
    proposed = [x for x in snapshot["candidates"] if x["status"] == "proposed"]
    blocked = [x for x in snapshot["candidates"] if x["status"] == "blocked"]
    covered = [x for x in snapshot["candidates"] if x["status"] == "covered"]
    lines = ["# Topic Radar daily report", "", f"Generated {snapshot['at_human']} from {len(snapshot['signals'])} local signals.",
             "", "## Active production topics", ""]
    lines += [f"- `{x['id']}` **{x['theme']}** · {x['query']} · boost +{x['boost']} · {', '.join(x['sources'])}"
              for x in active] or ["- None. Review proposals with `topicradar.py approve <id>`."]
    lines += ["", "## Proposed", ""]
    lines += [f"- `{x['id']}` **{x['theme']}** · score {x['score']} · demand {x['demand']} · {', '.join(x['sources'])} · {x['query']}"
              for x in proposed[:30]] or ["- None."]
    if covered:
        lines += ["", "## Covered by the mission hunter", ""] + [f"- `{x['id']}` {x['query']} — {x['rationale']}" for x in covered]
    if blocked:
        lines += ["", "## Blocked", ""] + [f"- `{x['id']}` {x['query']} — {x['rationale']}" for x in blocked]
    lines += ["", "A topic boost only prioritizes a matching viewer signal. It cannot create metadata, bypass the context gate, or override rights/review."]
    os.makedirs(OUT, exist_ok=True)
    open(REPORT, "w", encoding="utf-8").write("\n".join(lines) + "\n")


def refresh(force=False):
    c = cfg()
    if not c.get("enabled", True):
        log("disabled in config/topic_radar.json")
        return None
    paths = [os.path.join(ROOT, v) for k, v in c.get("sources", {}).items()
             if k in ("studio_search", "audience", "outliers", "autocomplete")]
    metas = [file_meta(p) for p in paths]
    fingerprint = hashlib.sha256(json.dumps(metas, sort_keys=True).encode()).hexdigest()
    old = jload(LATEST, {})
    day = datetime.now().strftime("%Y-%m-%d")
    if not force and old.get("day") == day and old.get("fingerprint") == fingerprint:
        return old
    rows = collect_rows(c)
    decisions = jload(DECISIONS, {})
    snap = {"at": time.time(), "at_human": time.strftime("%Y-%m-%d %H:%M"), "day": day,
            "fingerprint": fingerprint, "sources": metas, "signals": rows,
            "candidates": build_candidates(rows, decisions, c)}
    os.makedirs(SNAPSHOTS, exist_ok=True)
    path = os.path.join(SNAPSHOTS, f"{day}-{int(snap['at'])}.json")
    jsave(path, snap)
    with open(CANDIDATES, "a", encoding="utf-8") as fh:
        for row in snap["candidates"]:
            fh.write(json.dumps({"snapshot": os.path.basename(path), "at": snap["at"], **row}, ensure_ascii=False) + "\n")
    write_queue(snap["candidates"])
    write_report(snap)
    jsave(LATEST, {"day": day, "fingerprint": fingerprint, "snapshot": path, "at": snap["at"],
                   "candidates": len(snap["candidates"])})
    log(f"snapshot: {len(rows)} signals → {len(snap['candidates'])} candidates → {source_ref(path)}")
    return snap


def latest_candidates():
    latest = jload(LATEST, {})
    snap = jload(latest.get("snapshot", ""), {})
    return snap.get("candidates", [])


def write_queue(candidates=None):
    candidates = latest_candidates() if candidates is None else candidates
    active = [x for x in candidates if x.get("status") == "active" and not x.get("risk")]
    jsave(QUEUE, {"at": time.time(), "topics": active, "_doc": "Human-approved boosts only; selection aid, never a publishing queue."})


def choose(identifier, candidates=None):
    rows = candidates or latest_candidates()
    hits = [x for x in rows if x["id"] == identifier or x["id"].startswith(identifier)]
    if len(hits) != 1:
        raise SystemExit(f"need one topic id (matches: {', '.join(x['id'] for x in hits) or 'none'})")
    return hits[0]


def decide(identifier, status, force=False):
    row = choose(identifier)
    if row.get("status") == "covered":
        raise SystemExit(f"{row['rationale']}; nothing to activate")
    if row.get("risk"):
        raise SystemExit("blocked spoiler/cutscene topics can never be activated")
    need = int(cfg().get("min_evidence_sources", 2))
    if status == "active" and len(row.get("sources", [])) < need and not force:
        raise SystemExit(f"only {len(row.get('sources', []))} evidence source(s) ({', '.join(row.get('sources', []))}), "
                         f"min_evidence_sources is {need}: re-run with --force if you checked it by hand")
    decisions = jload(DECISIONS, {})
    decisions[row["id"]] = {"status": status, "boost": row.get("boost", 0), "at": time.time()}
    jsave(DECISIONS, decisions)
    refreshed = [dict(x, status=status) if x["id"] == row["id"] else x for x in latest_candidates()]
    write_queue(refreshed)
    log(f"{status}: {row['id']} {row['query']}")
    return row


def boost_for(title, category=""):
    """Approved topic boost for a source title, never a title/metadata claim."""
    if "grand theft auto" not in (category or "").lower() and "gta" not in (category or "").lower():
        return {}
    text, hits = norm(title), []
    for topic in jload(QUEUE, {}).get("topics", []):
        words = anchors(topic.get("query", ""))
        matched = [w for w in words if re.search(rf"\b{re.escape(w)}\b", text)]
        if len(matched) >= 2:  # one vague word is never enough evidence to prioritize a claim
            hits.append({"id": topic["id"], "query": topic["query"], "theme": topic["theme"],
                         "boost": int(topic.get("boost", 0)), "matched": matched})
    if not hits:
        return {}
    hits.sort(key=lambda x: (-x["boost"], -len(x["matched"])))
    best = hits[0]
    return {"ids": [x["id"] for x in hits], "boost": min(int(cfg().get("max_boost", 10)), best["boost"]),
            "theme": best["theme"], "matched": best["matched"]}


def observe_performance(stats=None):
    """Attribute settled posts to their radar trigger and propose—not apply—boost changes."""
    stats = stats if stats is not None else jload(PERF_STATS, {})
    c, pc = cfg(), cfg().get("performance", {})
    now, grouped, baseline = time.time(), defaultdict(list), []
    for row in stats.values() if isinstance(stats, dict) else []:
        if row.get("platform") != "youtube" or row.get("acc") != "en" or row.get("privacy") != "public":
            continue
        if now - row.get("posted", now) < float(pc.get("settle_h", 24)) * 3600:
            continue
        baseline.append(row.get("views", 0))
        base = re.sub(r"\.de$", "", os.path.splitext(row.get("file") or "")[0])
        trig = (jload(base + ".decision.json", {}).get("trigger") or {}).get("topic_radar") or {}
        for ident in trig.get("ids", []):
            grouped[ident].append(row.get("views", 0))
    avg = sum(baseline) / len(baseline) if baseline else 0
    proposals = []
    for ident, views in grouped.items():
        if len(views) < int(pc.get("min_posts", 2)) or not avg:
            continue
        lift = sum(views) / len(views) / avg
        action = "raise" if lift >= pc.get("winner_lift", 1.5) else "lower" if lift <= pc.get("weak_lift", .65) else "keep"
        if action == "keep":
            continue
        proposals.append({"id": "rp_" + ident[3:], "topic_id": ident, "action": action, "step": int(pc.get("step", 2)),
                          "n": len(views), "avg_views": round(sum(views) / len(views)), "baseline": round(avg),
                          "lift": round(lift, 2), "status": "proposed", "at": time.time()})
    jsave(PROPOSALS, {"at": time.time(), "baseline": round(avg), "proposals": proposals,
                      "_doc": "Performance suggestions. Run topicradar.py apply <id> only after review."})
    return {"baseline": round(avg), "proposals": proposals}


def apply_proposal(identifier):
    proposal = choose(identifier, jload(PROPOSALS, {}).get("proposals", []))
    decisions = jload(DECISIONS, {})
    if proposal["topic_id"] not in decisions or decisions[proposal["topic_id"]].get("status") != "active":
        raise SystemExit("proposal's topic is not active")
    d = decisions[proposal["topic_id"]]
    d["boost"] = max(0, min(int(cfg().get("max_boost", 10)), d.get("boost", 0) +
                              (proposal["step"] if proposal["action"] == "raise" else -proposal["step"])))
    d["at"] = time.time()
    jsave(DECISIONS, decisions)
    write_queue([dict(x, boost=d["boost"]) if x["id"] == proposal["topic_id"] else x for x in latest_candidates()])
    log(f"applied {proposal['action']}: {proposal['topic_id']} → boost {d['boost']}")


def status():
    latest, queue, perf = jload(LATEST, {}), jload(QUEUE, {}), jload(PROPOSALS, {})
    print(f"snapshot  {source_ref(latest.get('snapshot', '')) or 'none'}")
    print(f"candidates {latest.get('candidates', 0)} · active {len(queue.get('topics', []))} · "
          f"learning proposals {len(perf.get('proposals', []))}")
    for x in queue.get("topics", []):
        print(f"  +{x.get('boost')} {x['id']} {x['theme']:<16} {x['query']}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["snapshot", "status", "queue", "approve", "reject", "learn", "apply", "watch"])
    ap.add_argument("id", nargs="?")
    ap.add_argument("--force", action="store_true")
    a = ap.parse_args()
    if a.cmd == "snapshot":
        refresh(a.force)
    elif a.cmd == "status":
        status()
    elif a.cmd == "queue":
        for x in jload(QUEUE, {}).get("topics", []):
            print(f"{x['id']} +{x['boost']} {x['theme']}  {x['query']}")
    elif a.cmd in ("approve", "reject"):
        if not a.id:
            ap.error(f"{a.cmd} needs a topic id")
        decide(a.id, "active" if a.cmd == "approve" else "rejected", a.force)
    elif a.cmd == "learn":
        r = observe_performance()
        print(f"baseline {r['baseline']} views · {len(r['proposals'])} proposal(s)")
    elif a.cmd == "apply":
        if not a.id:
            ap.error("apply needs a proposal id")
        apply_proposal(a.id)
    else:
        while True:
            try:
                refresh()
                observe_performance()
            except Exception as ex:
                log(f"⚠️ {type(ex).__name__}: {str(ex)[:180]}")
            time.sleep(float(cfg().get("every_h", 24)) * 3600)


if __name__ == "__main__":
    main()
