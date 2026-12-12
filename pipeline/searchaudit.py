#!/usr/bin/env python3
"""Search audit (30 Nov): is the channel living off search or off feed luck? Local files only, no API calls.

The 30 Nov analysis that started the search desk (lanes/search), as a script you can rerun:
  - concentration: how much of all YouTube views the top posts hold (Breakfast Run was 32%)
  - growth: views gained in the last 48 h and 5 days per post (search hits keep growing; feed Shorts stop at ~3 days)
  - coverage: how many titles carry a searched phrase (config/search_terms.json) and what those posts earned
  - desk: search-desk posts vs feed posts (perf.py desk_report: views at judge_days)

Reads output/perf/stats.json + snapshots.jsonl (perf.py collects them). YouTube EN only unless --acc.

  .venv/bin/python pipeline/searchaudit.py              all sections
  .venv/bin/python pipeline/searchaudit.py growth --top 20
  .venv/bin/python pipeline/searchaudit.py coverage --json
"""
import argparse, json, os, re, statistics, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import searchname  # noqa: E402

PERF = os.path.join(ROOT, "output", "perf")
STATS, SNAPS = os.path.join(PERF, "stats.json"), os.path.join(PERF, "snapshots.jsonl")
CATEGORY = "Grand Theft Auto VI"


def _load(p, default):
    try:
        return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError):
        return default


def posts(acc="en"):
    """YouTube posts of one account, newest numbers per post."""
    return [r for r in _load(STATS, {}).values() if r.get("platform") == "youtube" and r.get("acc") == acc]


def snapshots():
    """{'yt:<id>': [(t, views), ...]} oldest first."""
    out = {}
    if os.path.exists(SNAPS):
        for ln in open(SNAPS, encoding="utf-8"):
            try:
                d = json.loads(ln)
            except ValueError:
                continue
            out.setdefault(d.get("k"), []).append((d.get("t", 0), d.get("views") or 0))
    for v in out.values():
        v.sort()
    return out


def gained(r, snaps, days, now=None):
    """Views gained in the last `days` (current views minus the last snapshot before that)."""
    now = now or time.time()
    s = [v for t, v in snaps.get(f"yt:{r.get('id')}", []) if t <= now - days * 86400]
    return (r.get("views") or 0) - (s[-1] if s else 0)


def terms():
    """Every searched phrase in config (missions, places, characters, side quests, endings), lowercase."""
    sec = searchname._section(CATEGORY) or {}
    out = set()
    for k in ("missions", "places", "characters", "sidequests", "endings"):
        for e in sec.get(k, []):
            n = e.get("term", "") if isinstance(e, dict) else e
            if n and n not in sec.get("places_too_common", []):
                out.add(n.lower())
    return out


def title_of(r):
    return re.sub(r"\s*#shorts?\b", "", r.get("title") or "", flags=re.I).strip()


def concentration(ps, top=5):
    total = sum(r.get("views") or 0 for r in ps) or 1
    rows = sorted(ps, key=lambda r: -(r.get("views") or 0))[:top]
    return {"posts": len(ps), "views": total,
            "top": [{"views": r.get("views") or 0, "share": round((r.get("views") or 0) / total, 3),
                     "title": title_of(r)} for r in rows]}


def growth(ps, snaps, top=15):
    now = time.time()
    rows = [{"g48h": gained(r, snaps, 2, now), "g5d": gained(r, snaps, 5, now), "views": r.get("views") or 0,
             "age_d": round((now - (r.get("posted") or now)) / 86400, 1), "title": title_of(r)} for r in ps]
    rows.sort(key=lambda x: -x["g48h"])
    tot = sum(x["g48h"] for x in rows) or 1
    old = [x for x in rows if x["age_d"] >= 4]
    return {"channel_48h": sum(x["g48h"] for x in rows),
            "still_growing_after_4d": sum(1 for x in old if x["g48h"] >= 20), "older_than_4d": len(old),
            "top": [{**x, "share_48h": round(x["g48h"] / tot, 3)} for x in rows[:top]]}


def coverage(ps):
    ts = sorted(terms(), key=len, reverse=True)
    hit, miss = [], []
    for r in ps:
        t = title_of(r).lower()
        found = next((x for x in ts if re.search(rf"\b{re.escape(x)}\b", t)), None)
        (hit if found else miss).append({"views": r.get("views") or 0, "term": found, "title": title_of(r)})
    by = {}
    for x in hit:
        by.setdefault(x["term"], []).append(x["views"])

    def summ(v):
        return {"n": len(v), "median": statistics.median(v) if v else 0, "total": sum(v)}
    return {"with_term": summ([x["views"] for x in hit]), "without_term": summ([x["views"] for x in miss]),
            "by_term": {k: {"n": len(v), "total": sum(v), "max": max(v)} for k, v in
                        sorted(by.items(), key=lambda kv: -sum(kv[1]))}}


def desk(acc="en"):
    try:
        import perf
        rs = [r for r in perf.rows(_load(STATS, {})) if r["acc"] == acc]
        return perf.desk_report(rs)
    except Exception as e:
        return {"error": str(e)[:200]}


def show(sec, d):
    if sec == "concentration":
        print(f"── concentration: {d['posts']} posts, {d['views']:,} views")
        for x in d["top"]:
            print(f"  {x['views']:>7,}  {x['share']:>5.0%}  {x['title'][:80]}")
    elif sec == "growth":
        print(f"── growth: {d['channel_48h']:,} views in the last 48 h; {d['still_growing_after_4d']} of "
              f"{d['older_than_4d']} posts older than 4 days still gained 20+")
        print("   48h    5d   total   age  share  title")
        for x in d["top"]:
            print(f"  {x['g48h']:>5} {x['g5d']:>5} {x['views']:>7} {x['age_d']:>4}d {x['share_48h']:>5.0%}  {x['title'][:70]}")
    elif sec == "coverage":
        w, wo = d["with_term"], d["without_term"]
        print(f"── coverage: {w['n']} titles name a searched phrase (median {w['median']:g}, total {w['total']:,}), "
              f"{wo['n']} don't (median {wo['median']:g}, total {wo['total']:,})")
        for k, v in d["by_term"].items():
            print(f"  {v['total']:>7,}  n={v['n']:<3} best {v['max']:>6,}  {k}")
    elif sec == "desk":
        if "error" in d:
            print(f"── desk: {d['error']}")
            return
        print(f"── search desk vs feed (views at {d['judge_days']} days)")
        for k, v in d.get("judged", {}).items():
            print(f"  judged     {k:15} n={v['n']:<3} median {v['median']:>7g}  avg {v['avg']:>6}  total {v['total']:,}")
        for k, v in d.get("too_young", {}).items():
            print(f"  too young  {k:15} n={v['n']:<3} views so far {v['views_now']:,}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("section", nargs="?", default="all", choices=["all", "concentration", "growth", "coverage", "desk"])
    ap.add_argument("--acc", default="en", help="YouTube account (en / de)")
    ap.add_argument("--top", type=int, default=15)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    ps = posts(a.acc)
    if not ps:
        sys.exit(f"no YouTube posts for account {a.acc!r} in {STATS} (perf.py collects them)")
    secs = ["concentration", "growth", "coverage", "desk"] if a.section == "all" else [a.section]
    snaps = snapshots() if "growth" in secs else {}
    out = {}
    for s in secs:
        out[s] = (concentration(ps, min(a.top, 10)) if s == "concentration" else growth(ps, snaps, a.top)
                  if s == "growth" else coverage(ps) if s == "coverage" else desk(a.acc))
    if a.json:
        print(json.dumps(out, indent=1, ensure_ascii=False))
        return
    for s in secs:
        show(s, out[s])
        print()


if __name__ == "__main__":
    main()
