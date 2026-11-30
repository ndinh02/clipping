#!/usr/bin/env python3
"""INSIGHTS for the panel (29 Nov, phase 2): real numbers only, from files the pipeline already writes.

  output/perf/stats.json        latest views / likes / comments per post (perf.py collect, every perf.every_h)
  output/perf/snapshots.jsonl   views over time per post -> 7-day gains, views series, velocity
  output/perf/report.json       the learner's alerts + lesson proposals
  research/yt-studio-*/02-traffic-geo-search.txt   YouTube Studio export: traffic sources, countries, search terms
  analytics.collect()           pipeline cost (passed in by panel.py, which caches it)

Nothing here calls an API; a platform without data says so instead of showing a number.

  .venv/bin/python pipeline/insights.py        # print the payload summary
"""
import bisect, glob, json, os, re, sys, time
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PERF = os.path.join(ROOT, "output", "perf")
PLATS = ("youtube", "instagram", "tiktok")
DAY = 86400


def _jload(p, default):
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def _plat(key):
    return {"yt": "youtube", "ig": "instagram", "tt": "tiktok"}.get(key.split(":", 1)[0], "other")


def history():
    """{post key: sorted [(t, views)]} from snapshots.jsonl."""
    h = defaultdict(list)
    try:
        with open(os.path.join(PERF, "snapshots.jsonl"), encoding="utf-8") as fh:
            for ln in fh:
                try:
                    s = json.loads(ln)
                    h[s["k"]].append((float(s["t"]), int(s.get("views") or 0)))
                except (ValueError, KeyError, TypeError):
                    continue
    except OSError:
        pass
    for k in h:
        h[k].sort()
    return h


def views_at(pts, t):
    """Views of one post at time t: last snapshot at or before t (0 before its first snapshot)."""
    i = bisect.bisect_right([p[0] for p in pts], t)
    return pts[i - 1][1] if i else 0


def baseline(pts, t, posted):
    """Views at t. Before a post's first snapshot: 0 if it was posted after t, else the first snapshot (unknown
    earlier history: the gain is undercounted, never invented)."""
    if pts and t < pts[0][0]:
        return 0 if posted and posted >= t else pts[0][1]
    return views_at(pts, t)


def gains(h, stats, start, end, keep=None):
    """Views gained per platform between start and end (latest stats count as 'now')."""
    out = dict.fromkeys(PLATS, 0)
    for k, pts in h.items():
        p = _plat(k)
        if p not in out or (keep and not keep(k)):
            continue
        r = stats.get(k) or {}
        v_end = r.get("views", pts[-1][1]) if end >= time.time() - 60 else baseline(pts, end, r.get("posted"))
        out[p] += max(0, v_end - baseline(pts, start, r.get("posted")))
    return out


def series(h, since, buckets=48, keep=None):
    """Total views per platform at evenly spaced points since `since` (step function of the snapshots)."""
    now = time.time()
    step = max(3600.0, (now - since) / buckets)
    ts = [since + i * step for i in range(int((now - since) / step) + 1)] + [now]
    by = {p: [] for p in PLATS}
    for t in ts:
        tot = dict.fromkeys(PLATS, 0)
        for k, pts in h.items():
            p = _plat(k)
            if p in tot and (not keep or keep(k)):
                tot[p] += views_at(pts, t)
        for p in PLATS:
            by[p].append(tot[p])
    return {"t": ts, "views": by}


def platform_summary(stats):
    out = {}
    for p in PLATS:
        rows = [r for r in stats.values() if r.get("platform") == p and r.get("privacy") != "gone"]
        if not rows:
            out[p] = {"connected": False, "posts": 0}
            continue
        v = sum(r.get("views") or 0 for r in rows)
        likes = sum(r.get("likes") or 0 for r in rows)
        com = sum(r.get("comments") or 0 for r in rows)
        sh = sum(r.get("shares") or 0 for r in rows) if p != "youtube" else None   # YouTube API has no share count
        pct = lambda x: round(100 * x / v, 2) if v and x is not None else None
        watch = [r["avg_watch_s"] for r in rows if r.get("avg_watch_s")]
        reach = [r["reach"] for r in rows if r.get("reach")]
        sv = sorted(r.get("views") or 0 for r in rows)
        out[p] = {"connected": True, "posts": len(rows), "views": v, "likes": likes, "comments": com, "shares": sh,
                  "likes_pct": pct(likes), "comments_pct": pct(com), "shares_pct": pct(sh),
                  "engagement_pct": pct(likes + com + (sh or 0)), "median_views": sv[len(sv) // 2],
                  "avg_watch_s": round(sum(watch) / len(watch), 1) if watch else None,
                  "reach": sum(reach) if reach else None,
                  "blocked": sum(1 for r in rows if r.get("blocked")),
                  "age_restricted": sum(1 for r in rows if r.get("age_restricted")),
                  "updated": max((r.get("at") or 0) for r in rows)}
    return out


def _retention():
    """{YouTube video id: averageViewPercentage} from audience.py's top_retention report (top 25 by views, 28 days)."""
    try:
        import audience
        return {r["video"]: r.get("averageViewPercentage") for r in (audience.load() or {}).get("top_retention") or []
                if r.get("video")}
    except Exception:
        return {}


def top_videos(stats, h, n=15):
    now = time.time()
    rows = []
    ret = _retention()
    for k, r in stats.items():
        if r.get("privacy") == "gone" or not r.get("views"):
            continue
        pts = h.get(k) or []
        day_gain = (r["views"] - views_at(pts, now - DAY)) if pts else None
        rows.append({"platform": r.get("platform"), "streamer": r.get("streamer"), "title": r.get("title") or "",
                     "url": r.get("url"), "secs": r.get("secs"), "views": r.get("views"), "likes": r.get("likes"),
                     "comments": r.get("comments"), "shares": r.get("shares"), "avg_watch_s": r.get("avg_watch_s"),
                     "posted": r.get("posted"), "views_24h": day_gain, "file": r.get("file"),
                     "avg_view_pct": ret.get(r.get("id")) if r.get("platform") == "youtube" else None})
    rows.sort(key=lambda x: x["views"] or 0, reverse=True)
    return rows[:n]


def studio_export():
    """Newest YouTube Studio export in research/ (traffic sources, countries, search terms)."""
    files = sorted(glob.glob(os.path.join(ROOT, "research", "yt-studio-*", "02-traffic-geo-search.txt")))
    if not files:
        return None
    p = files[-1]
    txt = open(p, encoding="utf-8").read()
    date = re.search(r"yt-studio-(\d{4}-\d\d-\d\d)", p).group(1)

    def pairs(line):
        out = []
        for part in line.split("|"):
            m = re.match(r"\s*(.+)\s+([\d,]+)(?:\s*\(([\d.]+)%(?:,\s*AVD\s*([\d:]+))?\))?\s*$", part)
            if m:
                out.append({"name": m.group(1).strip(), "views": int(m.group(2).replace(",", "")),
                            "pct": float(m.group(3)) if m.group(3) else None, "avd": m.group(4)})
        return out

    traffic = geo = []
    terms = []
    lines = txt.splitlines()
    for i, ln in enumerate(lines):
        if ln.startswith("TRAFFIC SOURCE"):
            traffic = pairs(ln.split(":", 1)[1])
        elif ln.startswith("GEO"):
            geo = [g for g in pairs(ln.split(":", 1)[1]) if not g["name"].startswith("...")]
        elif ln.startswith("SEARCH TERMS"):
            for t in lines[i + 1:]:
                if t.startswith(("...", "=>")) or not t.strip():
                    break
                terms += [x for x in pairs(t.rstrip("| ")) if re.search(r"[a-z]", x["name"])]
    tot_geo = sum(g["views"] for g in geo) or 1
    for g in geo:
        g["pct"] = g["pct"] or round(100 * g["views"] / tot_geo, 1)
    return {"date": date, "source": os.path.relpath(p, ROOT), "traffic": traffic, "geo": geo,
            "search_terms": sorted(terms, key=lambda x: -x["views"])[:15]}


def cost(an):
    if not an:
        return None
    t = an.get("totals") or {}
    posted = t.get("posted") or 0
    return {"total_usd": t.get("total_usd"), "build_usd": t.get("build_usd"), "run_usd": t.get("run_usd"),
            "usd_per_clip": t.get("usd_per_clip"),
            "run_usd_per_post": round(t["run_usd"] / posted, 3) if posted and t.get("run_usd") is not None else None,
            "clips": t.get("clips"), "rendered": t.get("rendered"), "reviewed": t.get("reviewed"),
            "passed": t.get("passed"), "posted": posted, "views": t.get("views"),
            "rec_hours": t.get("rec_hours"), "since": t.get("first"),
            "models": sorted(({"model": k, **v} for k, v in (an.get("models") or {}).items()),
                             key=lambda x: -(x.get("usd") or 0)),
            "kinds": sorted(({"kind": k, "usd": v.get("usd"), "calls": v.get("calls")}
                             for k, v in (an.get("kinds") or {}).items()), key=lambda x: -(x["usd"] or 0)),
            "agents": [{"agent": a.get("agent"), "kind": a.get("kind"), "usd": a.get("usd"), "calls": a.get("calls")}
                       for a in sorted(an.get("agents") or [], key=lambda a: -(a.get("usd") or 0))[:12]],
            "reviewers": [{"agent": r.get("agent"), "n": r.get("n"), "fails": r.get("fails"), "solo": r.get("solo")}
                          for r in an.get("reviewers") or []],
            "zai": {k: (an.get("zai") or {}).get(k) for k in ("calls", "fails")},
            "generated": an.get("generated")}


def build(analytics=None, accounts=("en",)):
    """accounts: the YouTube accounts the panel shows (PANEL_ACCOUNTS); Instagram / TikTok are single accounts."""
    stats = _jload(os.path.join(PERF, "stats.json"), {})
    stats = {k: r for k, r in stats.items() if r.get("platform") != "youtube" or r.get("acc") in accounts}
    rep = _jload(os.path.join(PERF, "report.json"), {})
    h = {k: v for k, v in history().items() if k in stats}
    now = time.time()
    tracked = min((pts[0][0] for pts in h.values()), default=now)   # first views snapshot (perf.py started)
    week, day = gains(h, stats, now - 7 * DAY, now), gains(h, stats, now - DAY, now)
    prev = gains(h, stats, now - 14 * DAY, now - 7 * DAY) if now - 14 * DAY >= tracked else None
    plats = platform_summary(stats)
    if not plats["tiktok"]["connected"]:
        plats["tiktok"]["note"] = ("No TikTok numbers: posts go out as inbox drafts and the app has no video.list "
                                   "permission yet, so perf.py cannot read views.")
    return {
        "now": now,
        "platforms": plats,
        "week": week, "prev_week": prev, "day": day, "tracked_since": tracked,
        "series": series(h, max(tracked, now - 7 * DAY)),
        "top": top_videos(stats, h),
        "studio": studio_export(),
        "alerts": rep.get("alerts") or [],
        "lessons": [{k: l.get(k) for k in ("id", "kind", "title", "why", "status", "strength")}
                    for l in rep.get("lessons") or []],
        "perf_at": rep.get("at"),
        "cost": cost(analytics),
        "audience": _audience(),
    }


def _audience():
    """YouTube Analytics (audience.py): last 28 days, or how to connect it."""
    try:
        import audience
        return {"connected": audience.connected(), "data": audience.load(),
                "connect_cmd": ".venv/bin/python pipeline/audience.py auth"}
    except Exception as ex:
        return {"connected": False, "data": None, "error": str(ex)[:200]}


if __name__ == "__main__":
    d = build()
    print(json.dumps({k: d[k] for k in ("platforms", "week", "prev_week", "day")}, indent=1))
    print("series points:", len(d["series"]["t"]), "| top:", [(t["platform"], t["views"]) for t in d["top"][:5]])
    s = d["studio"] or {}
    print("studio", s.get("date"), "terms", [(t["name"], t["views"]) for t in s.get("search_terms", [])[:5]])
    print("geo", s.get("geo", [])[:4], "\ntraffic", s.get("traffic", [])[:3])
    print("lessons", len(d["lessons"]), "alerts", len(d["alerts"]))
    sys.exit(0)
