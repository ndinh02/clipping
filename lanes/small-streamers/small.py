#!/usr/bin/env python3
"""Small-streamer lane (owner, 1 Dec): game-only clips from SMALLER streamers' GTA 6 VODs, streamer always tagged.

Why: the big names are done with live GTA 6 and their VODs are farmed by the streamer + gameplay lanes. Thousands of
small streamers play the same missions; their viewers clip the good bits, and gameplay is what wins on Shorts
(77% of winning GTA 6 Shorts name no streamer). So these clips are about the GAME:
  - every clip renders with format small_gameplay (config/clipping.json formats): no facecam, game-first title,
    speech captions on, and a small 'twitch.tv/<login>' line on screen for the whole clip
  - every caption/description carries '🎥 @login' (publish.py, render_seam.write_social): ALWAYS tagged

How it works (reuses lanes/gta6-gameplay/gameplay.py, nothing forked):
  1. sources: GTA 6 archives in a view band (min_views..max_views; the gameplay lane takes the big VODs), several
     pages deep, minus the streamer-lane watchlist, streamers with a non-small rights record, blocked logins
  2. rights gate is default-deny: a streamer with a valid record is queued; the rest go to candidates.jsonl.
     `small.py approve LOGIN --by NAME` writes the owner's accepted_risk record (same shape as the big streamers',
     lane: small-streamers) and queues that streamer's VODs. Nothing is cut for a streamer nobody approved.
  3. search hunt (2 Dec, smallsearch.py): mission cards read in the VOD + viewer titles mapped to the search-desk
     phrases -> search moments, rendered FIRST with --format small_search (the phrase leads the title when grounded).
     A VOD waits for its hunt up to search.max_wait_h after it was queued.
  4. cut: the gameplay lane's viewer-clip picker (classify -> moments -> per-bucket pick) with lower floors fills at
     most search.non_search_max more, pipeline/vod.py --events --format small_gameplay into output/gameplay/small/

  .venv/bin/python lanes/small-streamers/small.py sources [--dry]          find VODs (approved -> queue, else candidates)
  .venv/bin/python lanes/small-streamers/small.py candidates [--n 30]      streamers waiting for approval, best first
  .venv/bin/python lanes/small-streamers/small.py approve LOGIN.. --by NAME owner: accepted_risk record + queue VODs
  .venv/bin/python lanes/small-streamers/small.py plan [VOD_ID]            moments of a queued VOD, nothing rendered
  .venv/bin/python lanes/small-streamers/small.py cut [VOD_ID] [--top N]   render the next queued VOD (or this one)
  .venv/bin/python lanes/small-streamers/small.py status                   queue, candidates, buffer
  .venv/bin/python lanes/small-streamers/small.py watch                    service: sources every every_h, cut while buffer < buffer
"""
import argparse, json, os, subprocess, sys, time

LANE_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(LANE_DIR))
HERE = os.path.join(ROOT, "pipeline")   # shared engine
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "lanes", "gta6-gameplay"))
os.environ["CLIP_LANE"] = os.environ.get("CLIP_LANE") or "small-streamers"   # before gameplay sets its own default

import clipcfg, lanes  # noqa: E402
import gameplay as gp  # noqa: E402  (the gameplay lane's picker; its module paths are pointed at this lane below)

LANE = "small-streamers"
OUT = os.path.join(ROOT, "output", "gameplay", "small")   # under output/gameplay: publish.is_gameplay / is_vod apply
SOURCES = os.path.join(OUT, "sources.jsonl")
CANDIDATES = os.path.join(OUT, "candidates.jsonl")
LOG = os.path.join(OUT, "clips.jsonl")
RIGHTS = os.environ.get("RIGHTS_CONFIG") or os.path.join(ROOT, "config", "rights.json")   # same file rights.py reads
log = gp.log


def cfg():
    return clipcfg.get("small_streamers") or {}


def inputs():
    return lanes.lane(LANE).get("inputs", {})


# gameplay.py's helpers read these module globals: point them at this lane (output dir, config, log, lane tag)
gp.LANE, gp.OUT, gp.SOURCES, gp.LOG, gp.cfg, gp.inputs = LANE, OUT, SOURCES, LOG, cfg, inputs


# ── rights ──────────────────────────────────────────────────────────────────────────────────────────────────────

def rights_records():
    try:
        return json.load(open(RIGHTS, encoding="utf-8")).get("records") or []
    except (OSError, ValueError):
        return []


def big_names():
    """Streamers other lanes already cover: the live watchlist + anyone with a rights record not made by this lane."""
    out = {w.lower() for w in lanes.watchlist("streamer")}
    out |= {str(r.get("streamer", "")).lower() for r in rights_records() if r.get("lane") != LANE}
    return out


def approved(login):
    import rights
    return rights.check(login, "youtube", gp.CATEGORY).get("ok", False)


# ── 1. sources ──────────────────────────────────────────────────────────────────────────────────────────────────

def live_small(h, c, inp):
    """Live GTA 6 streams in the viewer band, deepest pages included (Helix /videos only reaches the top ~600 VODs of
    the week, all >17k views on 1 Dec, so small streamers are found while they are LIVE and their VODs fetched later)."""
    lo, hi = int(c.get("min_viewers", 15)), int(c.get("max_viewers", 1500))
    skip = big_names() | {b.lower() for b in inp.get("blocked", [])}
    out = {}
    for lang in inp.get("languages", ["en"]):
        cur = None
        for _ in range(int(c.get("stream_pages", 30))):
            q = dict(game_id=gp.game_id(h), language=lang, first=100)
            if cur:
                q["after"] = cur
            r = h.get("streams", **q)
            for st in r["data"]:
                who = st["user_login"].lower()
                if lo <= st.get("viewer_count", 0) <= hi and who not in skip:
                    out[who] = {"login": who, "user_id": st["user_id"], "viewers": st["viewer_count"],
                                "title": st.get("title", "")}
            cur = (r.get("pagination") or {}).get("cursor")
            if not cur or not r["data"] or r["data"][-1].get("viewer_count", 0) < lo:
                break
    return out


def archives(h, user_id, c):
    """A streamer's finished archives old enough for viewer clips to exist (min_age_h), newest first."""
    now = time.time()
    out = []
    for v in h.get("videos", user_id=user_id, type="archive", first=int(c.get("vods_per_streamer", 3)) + 2)["data"]:
        age_h = (now - time.mktime(time.strptime(v["created_at"], "%Y-%m-%dT%H:%M:%SZ")) + time.timezone) / 3600
        if v.get("view_count", 0) >= int(c.get("min_views", 30)) and age_h >= float(c.get("min_age_h", 8)):
            out.append(v)
    # GTA 6 in the title first (an IRL / variety VOD only yields clips if they switched to GTA 6 later on)
    out.sort(key=lambda v: not gta_title(v.get("title")))
    return out[: int(c.get("vods_per_streamer", 3))]


def gta_title(t):
    import re
    return bool(re.search(r"grand theft auto vi\b|\bgta ?(6|vi)\b", t or "", re.I))


def read_candidates():
    """login -> merged row (vods: {id: row}, best views, approved/dismissed flags)."""
    out = {}
    for r in gp.read_jsonl(CANDIDATES):
        k = r["login"].lower()
        cur = out.setdefault(k, {"login": k, "vods": {}})
        cur["vods"].update({v["id"]: v for v in r.get("vods", [])})
        cur.update({x: r[x] for x in ("state", "by", "at", "user_id", "title") if r.get(x)})
        cur["viewers"] = max(cur.get("viewers", 0), r.get("viewers") or 0)
    return out


def note_candidate(login, vods=(), **kw):
    os.makedirs(OUT, exist_ok=True)
    with open(CANDIDATES, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"login": login.lower(), "vods": list(vods), **kw,
                             "at": time.strftime("%Y-%m-%d %H:%M")}, ensure_ascii=False) + "\n")


def vod_row(v):
    return dict(id=v["id"], url=v["url"], streamer=v["user_login"], user_id=v["user_id"], title=v["title"],
                views=v["view_count"], duration=v["duration"], created_at=v["created_at"], lang=v.get("language"))


def queue(v):
    r = vod_row(v)
    gp.set_state(r.pop("id"), **r, state="queued", queued_at=time.strftime("%Y-%m-%d %H:%M"))


def cmd_sources(dry=False):
    """Live small GTA 6 streams -> candidates (new streamers wait for the owner) ; approved streamers' archives -> queue."""
    from twitch_api import Helix
    h, c, have, cands = Helix(), cfg(), gp.queued(), read_candidates()
    live = live_small(h, c, inputs())
    fresh = [who for who in live if who not in cands]
    if not dry:
        for who in fresh:
            note_candidate(who, [], state="new", viewers=live[who]["viewers"], user_id=live[who]["user_id"],
                           title=live[who]["title"][:120])
    ok = [who for who, r in read_candidates().items() if r.get("state") == "approved" and approved(who)]
    new = []
    for who in ok:
        uid = (cands.get(who) or {}).get("user_id") or (live.get(who) or {}).get("user_id") or h.user_ids([who]).get(who)
        if not uid:
            continue
        new += [v for v in archives(h, uid, c) if v["id"] not in have]
        if len(new) >= int(c.get("per_pass", 15)):
            break
    new = new[: int(c.get("per_pass", 15))]
    for v in new:
        log(f"{'(dry) ' if dry else ''}+ {v['user_login']:<18} {v['view_count']:>7,} views  {v['duration']:>9}  {v['title'][:60]}")
        if not dry:
            queue(v)
    log(f"{len(live)} small GTA 6 streams live ({len(fresh)} new candidates{' not saved' if dry else ''}); "
        f"{len(ok)} approved streamers, {len(new)} VODs {'found' if dry else 'queued'}")
    return new


def cmd_candidates(n=30):
    cands = [r for r in read_candidates().values() if r.get("state") not in ("approved", "dismissed")]
    cands.sort(key=lambda r: -(r.get("viewers") or 0))
    if not cands:
        print("no candidates (run: small.py sources while GTA 6 streams are live)")
    for r in cands[:n]:
        print(f"  {r['login']:<22} {r.get('viewers', 0):>5} viewers (peak seen)  twitch.tv/{r['login']}  "
              f"{(r.get('title') or '')[:50]}")
    print(f"{len(cands)} waiting · approve: small.py approve LOGIN [LOGIN ...] --by NAME · skip: small.py dismiss LOGIN")


def cmd_approve(logins, by):
    """Owner decision: post this small streamer's GTA 6 gameplay without permission and accept claim/takedown risk
    (same accepted_risk basis as the big streamers, RULES.md section 8), then queue their known VODs."""
    if not by:
        sys.exit("approve needs --by NAME (the owner who takes the decision; written into the rights record)")
    c, cands = cfg(), read_candidates()
    data = json.load(open(RIGHTS, encoding="utf-8"))
    recs = data.setdefault("records", [])
    today = time.strftime("%Y-%m-%d")
    for login in [x.lower().lstrip("@") for x in logins]:
        if login in big_names():
            print(f"  {login}: already covered by another lane's record, skipped")
            continue
        if not any(r.get("streamer") == login and r.get("lane") == LANE for r in recs):
            recs.append({
                "id": f"small-{login}-{time.strftime('%Y-%m')}", "streamer": login, "basis": "accepted_risk",
                "lane": LANE,
                "evidence": f"No permission or campaign. Small-streamer lane: owner approved posting game-only clips "
                            f"(no facecam, streamer tagged on screen + in every caption) on {today} and accepts "
                            f"claim/takedown risk (RULES.md section 8).",
                "valid_from": today, "valid_until": c.get("approve_until", "2026-12-31"),
                "platforms": ["youtube", "instagram", "tiktok"], "territories": ["*"], "commercial": False,
                "disclosure": {"ad": False}, "games_allowed": r"gta ?(6|vi)|grand theft auto vi",
                "approver": by, "reviewed_at": today})
        note_candidate(login, state="approved", by=by)
        print(f"  {login}: approved by {by}")
    tmp = RIGHTS + ".tmp"
    json.dump(data, open(tmp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    os.replace(tmp, RIGHTS)
    try:   # queue their finished archives right away (the service would on its next sources pass)
        cmd_sources()
    except Exception as e:
        print(f"  queueing VODs failed ({e}); the service retries on its next pass")
    return


def cmd_dismiss(logins):
    for login in logins:
        note_candidate(login.lstrip("@"), state="dismissed")
        print(f"  {login}: dismissed (never proposed again)")


# ── 2./3. plan + cut (gameplay lane picker, small-VOD floors) ────────────────────────────────────────────────────

def search_cfg(c=None):
    return (c or cfg()).get("search") or {}


def plan(src, c=None):
    """-> (viewer clips, buckets, moments, picked). Search moments (smallsearch.py: mission cards, viewer titles that
    name a searched topic) go first; the views picker fills the rest, at most search.non_search_max of them."""
    from twitch_api import Helix
    import smallsearch
    c = c or cfg()
    sc = search_cfg(c)
    n = int(c.get("per_vod", 4))
    h = Helix()
    clips = gp.vod_clips(h, src)
    search = []
    if sc.get("enabled", True):
        v = next((x for x in smallsearch.small_vods({src["id"]: src}) if x["id"] == src["id"]), None)
        search = smallsearch.moments(v, c.get("llm_classify", True))[:n] if v else []
    if len(clips) < int(c.get("min_viewer_clips", 2)):
        return clips, {}, [], search
    b = gp.classify(clips, c.get("llm_classify", True))
    ms = gp.moments(clips, b, c, src["id"])
    room = max(0, min(n - len(search), int(sc.get("non_search_max", n)) if sc.get("enabled", True) else n))
    rest = [m for m in gp.pick(ms, c, n) if not any(abs(m["t"] - s["t"]) < 60 for s in search)]
    return clips, b, ms, search + rest[: room * 2]   # 2x candidates: the context gate / score floor drop some


def render(src, events, top, fmt, c, fresh=False):
    """vod.py over these events in one format -> clips made."""
    if not events or top <= 0:
        return 0, 0
    work = os.path.join(OUT, src["id"])
    os.makedirs(work, exist_ok=True)
    ev = os.path.join(work, f"events_{fmt}.json")
    json.dump(events, open(ev, "w"), indent=1, ensure_ascii=False)
    before = len(gp.read_jsonl(LOG))
    cmd = ["nice", "-n", "15", gp.PY, os.path.join(HERE, "vod.py"), src["url"], "--events", ev,
           "--streamer", src["streamer"], "--top", str(top),
           "--min-score", str(0 if fmt == search_cfg(c).get("format") else c.get("min_score", 30)),
           "--category", gp.CATEGORY, "--format", fmt, "--out", OUT]
    if fresh:
        cmd.append("--fresh")
    r = subprocess.run(cmd, env={**os.environ, "CLIP_LANE": LANE})
    return len(gp.read_jsonl(LOG)) - before, r.returncode


def cut(src, top=None):
    c = cfg()
    top = top or int(c.get("per_vod", 4))
    if not approved(src["streamer"]):   # the record may have expired since it was queued
        gp.set_state(src["id"], state="failed", why="no valid rights record")
        log(f"[{src['streamer']}] no valid rights record any more, skipped")
        return 0
    gp.set_state(src["id"], state="cutting")
    try:
        clips, _, ms, picked = plan(src, c)
    except Exception as e:
        gp.set_state(src["id"], state="failed", why=f"plan: {e}")
        log(f"[{src['streamer']}] plan failed: {e}")
        return 0
    if not picked:
        gp.set_state(src["id"], state="empty", why=f"{len(clips)} viewer clips, no search or viewer moment")
        log(f"[{src['streamer']}] {src['id']}: {len(clips)} viewer clips, nothing to cut")
        return 0
    search = [m for m in picked if m.get("search_target")]
    rest = [m for m in picked if not m.get("search_target")]
    sfmt = search_cfg(c).get("format", "small_search")
    log(f"[{src['streamer']}] {src['id']}: {len(search)} search moments "
        f"({', '.join(m['search_target']['lead'] for m in search) or '-'}) + {len(rest)} viewer moments → "
        f"rendering up to {top} game-only")
    made, rc1 = render(src, search, min(top, len(search)), sfmt, c)
    more, rc2 = render(src, rest, top - made, c.get("format", "small_gameplay"), c, fresh=True)
    made += more
    ok = rc1 == 0 and rc2 == 0
    gp.set_state(src["id"], state="done" if ok else "failed", clips=made, search_clips=len(search),
                 **({} if ok else {"why": f"vod.py exit {rc1 or rc2}"}))
    log(f"[{src['streamer']}] {src['id']}: {made} clips{'' if ok else f' (vod.py exit {rc1 or rc2})'}")
    return made


def next_to_cut(c=None):
    """Next queued VOD: one whose search hunt is done (most views first), else one that waited search.max_wait_h."""
    import smallsearch
    c = c or cfg()
    sc = search_cfg(c)
    q = [r for r in gp.queued().values() if r.get("state") == "queued"]
    if not q or not sc.get("enabled", True):
        return max(q, key=lambda r: r.get("views", 0)) if q else None
    vs = smallsearch.small_vods(gp.queued())
    by = {v["id"]: v for v in vs}
    rows = smallsearch.ms._load(smallsearch.ms.OUT, {}).get("spans", [])
    wait = float(sc.get("max_wait_h", 24)) * 3600

    def waited(r):
        try:
            return time.time() - time.mktime(time.strptime(r.get("queued_at") or r.get("at", ""), "%Y-%m-%d %H:%M"))
        except ValueError:
            return wait

    ready = [r for r in q if r["id"] not in by or smallsearch.pending(by[r["id"]], vs, rows) == 0 or waited(r) >= wait]
    if not ready:
        return None
    found = {r["id"] for r in ready if r["id"] in by and smallsearch.mission_moments(by[r["id"]])}
    return max(ready, key=lambda r: (r["id"] in found, r.get("views", 0)))


def cmd_plan(vid=None):
    q = gp.queued()
    src = q.get(vid) if vid else gp.next_queued()
    if not src:
        sys.exit("nothing queued (approve a candidate: small.py candidates)" if not vid else f"{vid} is not queued")
    clips, b, ms, picked = plan(src)
    print(f"{src['streamer']} · {src['title'][:70]}\n{len(clips)} viewer clips, {len(ms)} moments, {len(picked)} picked:")
    for m in picked:
        what = m["search_target"]["lead"] if m.get("search_target") else m["clip_title"]
        print(f"  {gp.hms(m['t'])}  {m['bucket']:<17} {m['views']:>5} views {m['n_clips']:>2} clips  {what[:40]}"
              f"{'  · ' + m['why'][:60] if m.get('why') else ''}")


def cmd_cut(vid=None, top=None):
    src = gp.queued().get(vid) if vid else (next_to_cut() or gp.next_queued())
    if not src:
        sys.exit("nothing queued (approve a candidate: small.py candidates)" if not vid else f"{vid} is not queued")
    cut(src, top)


def cmd_status():
    c, q = cfg(), gp.queued()
    st = {}
    for r in q.values():
        st[r.get("state", "?")] = st.get(r.get("state", "?"), 0) + 1
    cands = read_candidates().values()
    ns = {}
    for r in cands:
        ns[r.get("state", "new")] = ns.get(r.get("state", "new"), 0) + 1
    print(f"lane       {LANE}  (CLIP_LANE={os.environ.get('CLIP_LANE')}) · format {c.get('format')}")
    print(f"streamers  " + (" · ".join(f"{k} {v}" for k, v in sorted(ns.items())) or "none yet"))
    print(f"sources    {len(q)} VODs  " + " · ".join(f"{k} {v}" for k, v in sorted(st.items())))
    print(f"clips      {len(gp.read_jsonl(LOG))} rendered · buffer {gp.buffer_count()}/{c.get('buffer', 10)} waiting to post")
    print(f"discovery  live {c.get('min_viewers')}..{c.get('max_viewers')} viewers · VODs >= {c.get('min_views')} views, "
          f">= {c.get('min_age_h')} h old, {c.get('vods_per_streamer')} per streamer · every {c.get('every_h')} h")


def cmd_watch():
    c = cfg()
    log(f"{LANE} lane on: sources every {c.get('every_h', 6)} h, cutting while buffer < {c.get('buffer', 10)}")
    last_src = 0.0
    while True:
        c = cfg()
        if time.time() - last_src >= float(c.get("every_h", 6)) * 3600:
            try:
                cmd_sources()
            except Exception as e:
                log(f"sources failed: {e}")
            last_src = time.time()
        if search_cfg(c).get("enabled", True):
            try:
                import smallsearch
                smallsearch.hunt()
            except Exception as e:
                log(f"search hunt failed: {e}")
        src = next_to_cut(c) if gp.buffer_count() < int(c.get("buffer", 10)) else None
        if src:
            try:
                cut(src)
            except Exception as e:
                gp.set_state(src["id"], state="failed", why=str(e)[:200])
                log(f"cut failed: {e}")
            continue
        time.sleep(5 * 60 if any(r.get("state") == "queued" for r in gp.queued().values()) else 20 * 60)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["sources", "candidates", "approve", "dismiss", "plan", "cut", "status", "watch"])
    ap.add_argument("args", nargs="*", help="approve/dismiss: logins · plan/cut: a VOD id")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--top", type=int)
    ap.add_argument("--n", type=int, default=30)
    ap.add_argument("--by", default="")
    a = ap.parse_args()
    one = a.args[0] if a.args else None
    {"sources": lambda: cmd_sources(a.dry), "candidates": lambda: cmd_candidates(a.n),
     "approve": lambda: cmd_approve(a.args, a.by), "dismiss": lambda: cmd_dismiss(a.args),
     "plan": lambda: cmd_plan(one), "cut": lambda: cmd_cut(one, a.top), "status": cmd_status,
     "watch": cmd_watch}[a.cmd]()


if __name__ == "__main__":
    main()
