#!/usr/bin/env python3
"""Offline checks for topicradar.py (no network, no LLM):  .venv/bin/python pipeline/test_topicradar.py"""
import json, os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import topicradar as R

CFG = {"max_candidates": 80, "max_boost": 10, "min_evidence_sources": 2,
       "performance": {"min_posts": 2, "settle_h": 24, "winner_lift": 1.5, "weak_lift": 0.65, "step": 2}}


def sandbox():
    """Point every output path at a temp dir and freeze config."""
    d = tempfile.mkdtemp(prefix="radar_")
    for name in ("OUT", "SNAPSHOTS", "CANDIDATES", "DECISIONS", "QUEUE", "PROPOSALS", "REPORT", "LATEST"):
        setattr(R, name, os.path.join(d, os.path.basename(getattr(R, name))))
    R.cfg = lambda: CFG
    R.mission_term = lambda q: "Breakfast Run" if "breakfast run" in q else ""
    return d


def row(q, src, demand=100):
    return {"query": q, "source": src, "demand": demand, "phrase": q, "ref": "x", "freshness": 50}


def test_word_order_merges_and_duplicates_count_once():
    sandbox()
    rows = [row("gta 6 npc aggression", "autocomplete")] * 50 + [row("npc aggression gta 6", "outlier")]
    c = R.build_candidates(rows, {}, CFG)
    assert len(c) == 1 and c[0]["sources"] == ["autocomplete", "outlier"]
    assert c[0]["score"] < 100                       # 50 copies of one suggestion do not saturate the score


def test_unclippable_and_not_gta6_dropped():
    sandbox()
    rows = [row("gta 6 leak map", "autocomplete"), row("gta 6 price 70 dollars", "autocomplete"),
            row("gta 5 mission 6 in urdu", "autocomplete"), row("gta 6 train crash", "autocomplete")]
    assert [x["query"] for x in R.build_candidates(rows, {}, CFG)] == ["gta 6 train crash"]


def test_spoiler_blocked_mission_covered():
    sandbox()
    c = {x["query"]: x for x in R.build_candidates(
        [row("gta 6 ending scene", "outlier"), row("gta 6 breakfast run", "studio_search")], {}, CFG)}
    assert c["gta 6 ending scene"]["status"] == "blocked" and c["gta 6 ending scene"]["boost"] == 0
    assert c["gta 6 breakfast run"]["status"] == "covered" and c["gta 6 breakfast run"]["boost"] == 0


def test_corroboration_by_anchor_subset():
    sandbox()
    rows = [row("gta 6 train crash", "autocomplete"), row("gta 6 bro caused a train crash lmao", "viewer_clip")]
    c = {x["query"]: x for x in R.build_candidates(rows, {}, CFG)}
    assert c["gta 6 train crash"]["sources"] == ["autocomplete", "viewer_clip"]


def _activate(rows, ident_query, force=False):
    snap = {"candidates": R.build_candidates(rows, {}, CFG)}
    path = os.path.join(R.OUT, "snap.json")
    R.jsave(path, snap)
    R.jsave(R.LATEST, {"snapshot": path})
    ident = next(x["id"] for x in snap["candidates"] if x["query"] == ident_query)
    R.decide(ident, "active", force)
    return ident


def test_approval_needs_two_sources_unless_forced():
    sandbox()
    try:
        _activate([row("gta 6 swim too far", "outlier")], "gta 6 swim too far")
        assert False, "single-source topic was activated"
    except SystemExit:
        pass
    ident = _activate([row("gta 6 swim too far", "outlier")], "gta 6 swim too far", force=True)
    assert [t["id"] for t in R.jload(R.QUEUE, {})["topics"]] == [ident]


def test_covered_and_blocked_cannot_activate():
    sandbox()
    for q in ("gta 6 breakfast run", "gta 6 ending scene"):
        try:
            _activate([row(q, "outlier"), row(q, "autocomplete")], q, force=True)
            assert False, q
        except SystemExit:
            pass


def test_boost_needs_category_two_anchors_and_is_capped():
    sandbox()
    R.jsave(R.QUEUE, {"topics": [{"id": "tr_a", "query": "gta 6 train crash", "theme": "bug", "boost": 25}]})
    cat = "Grand Theft Auto VI"
    assert R.boost_for("bro caused a TRAIN CRASH 💀", cat)["boost"] == 10     # capped at max_boost
    assert R.boost_for("bro caused a train crash", "Just Chatting") == {}     # other games/categories: nothing
    assert R.boost_for("the train is late", cat) == {}                        # one anchor is not enough
    assert R.boost_for("crashing out", cat) == {}                             # whole words only


def test_performance_proposes_never_applies():
    d = sandbox()
    now = time.time()
    stats, base = {}, os.path.join(d, "clip")
    for i, v in enumerate([3000, 2500, 100, 120, 110, 90]):
        f = f"{base}{i}.mp4"
        stats[str(i)] = {"platform": "youtube", "acc": "en", "privacy": "public", "posted": now - 2 * 86400,
                         "views": v, "file": f}
        if i < 2:
            R.jsave(f"{base}{i}.decision.json", {"trigger": {"topic_radar": {"ids": ["tr_win"]}}})
    R.jsave(R.DECISIONS, {"tr_win": {"status": "active", "boost": 4}})
    r = R.observe_performance(stats)
    assert [(p["topic_id"], p["action"]) for p in r["proposals"]] == [("tr_win", "raise")]
    assert R.jload(R.DECISIONS, {})["tr_win"]["boost"] == 4           # unchanged until `apply`


def test_gameplay_moment_carries_topic_radar():
    sandbox()
    R.jsave(R.QUEUE, {"topics": [{"id": "tr_a", "query": "gta 6 train crash", "theme": "bug", "boost": 6}]})
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lanes", "gta6-gameplay"))
    import gameplay as G
    G.mission_of = lambda t: {}
    G.mission_at = lambda v, t: {}
    G.used_elsewhere = lambda v: (set(), [])
    clips = [{"id": "a", "title": "he caused a train crash LMAO", "view_count": 500, "vod_offset": 100, "duration": 30},
             {"id": "b", "title": "LMAOOO the physics", "view_count": 500, "vod_offset": 900, "duration": 30}]
    ms = G.moments(clips, {"a": "funny", "b": "funny"}, {"min_clip_views": 1})
    hit = next(m for m in ms if m["clip_id"] == "a")
    plain = next(m for m in ms if m["clip_id"] == "b")
    assert hit["topic_radar"]["ids"] == ["tr_a"] and hit["search_boost"] == 6
    assert hit["ratio"] > plain["ratio"] and ms[0]["clip_id"] == "a" and "topic_radar" not in plain


def test_live_audience_search_terms_replace_frozen_export():
    d = sandbox()
    aud = os.path.join(d, "audience.json")
    studio = os.path.join(d, "studio.txt")
    R.jsave(aud, {"search_terms": [{"insightTrafficSourceDetail": "gta 6 bigfoot", "views": 40},
                                   {"insightTrafficSourceDetail": "minecraft", "views": 9}]})
    open(studio, "w").write("SEARCH TERMS\ngta 6 breakfast run 1311 | breakfast run gta 6 1022\n")
    rows = R.collect_rows({"sources": {"audience": aud, "studio_search": studio}})
    assert [(r["query"], r["source"], r["demand"]) for r in rows] == [("gta 6 bigfoot", "studio_search", 40)]
    os.remove(aud)   # no audience.json yet -> the Studio export is still read
    rows = R.collect_rows({"sources": {"audience": aud, "studio_search": studio}})
    assert {r["query"] for r in rows} == {"gta 6 breakfast run", "breakfast run gta 6"}


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("ok  ", name)
            except Exception as e:
                fails += 1
                print("FAIL", name, type(e).__name__, e)
    sys.exit(1 if fails else 0)
