#!/usr/bin/env python3
"""SEARCH DESK (30 Nov): clips chosen from what people SEARCH, not from stream hype.

Owner, 30 Nov: "all the clips until now are still random, not focused on user search terms". Studio: Breakfast Run is
32% of all YouTube views and still half of the last 48 h at 11 days old; feed Shorts flatline after ~3 days; titles
naming missions nobody searches got 0-9 views. The farm picks moments by chat/audio hype and only nudges searched
missions (+5..+15 when a moment JUST missed the floor). The desk inverts that:

  1. targets = config/search_terms.json gta6.search_desk.targets, in rank order (Breakfast Run first)
  2. footage: mission -> the OCR mission span (pipeline/missionscan.py locate/probe reads where the mission must be)
              and the most-clipped moment inside it;  topic -> viewer-clip titles matching 'match' (crash, glitch);
              egg -> viewer clips naming the Easter egg (searchname egg rules)
  3. render through pipeline/produce.py (vod.py -> render_seam: context gate, 3 reviewers, rights + owner gates all
     still apply) with the target attached: the titler leads with the exact phrase when the frames / card ground it
  4. publish.py posts desk clips first (slots_per_day per quota day); perf.py judges them on judge_days-old views

Caps: renders_per_day for the desk, max_per_day / max_total per target, one streamer per target (different
streamers fill more of the search shelf), one desk render per streamer per day, at most ACTIVE desk jobs waiting so
the owner's own Produce picks still get through.

  .venv/bin/python lanes/search/searchdesk.py status             targets, footage found, caps, jobs
  .venv/bin/python lanes/search/searchdesk.py plan               what the next pass would queue (changes nothing)
  .venv/bin/python lanes/search/searchdesk.py run [--locate N]   one pass: read N chunks for missions, then queue
  .venv/bin/python lanes/search/searchdesk.py watch              service (lane 'search')
State: output/search/desk.json
"""
import argparse, datetime as dt, json, os, re, sys, time
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "pipeline"))
import produce  # noqa: E402
import searchname  # noqa: E402
import missionscan  # noqa: E402

CATEGORY = "Grand Theft Auto VI"
STATE_DIR = os.path.join(ROOT, "output", "search")
STATE = os.path.join(STATE_DIR, "desk.json")
FARM = os.path.join(ROOT, "output", "vod", "stories", "farm.json")
BERLIN = ZoneInfo("Europe/Berlin")
ACTIVE = 2            # desk jobs queued/running at once (produce.MAX_ACTIVE is shared with the owner's picks)
DEAD = ("failed", "skipped", "cancelled")
LOCATE_CHUNKS = 12    # mission chunks read per pass (~70 s each, nice 15)


def log(*a):
    print(time.strftime("%H:%M:%S"), "[searchdesk]", *a, flush=True)


def _load(p, default):
    try:
        return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _save(st):
    os.makedirs(STATE_DIR, exist_ok=True)
    tmp = STATE + ".tmp"
    json.dump(st, open(tmp, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    os.replace(tmp, STATE)


def today():
    return dt.datetime.now(BERLIN).strftime("%Y-%m-%d")


def cfg():
    return searchname.desk(CATEGORY)


def compact(t):
    """What travels with the render (event -> trigger -> titler -> decision.json)."""
    return {k: t[k] for k in ("id", "kind", "term", "lead", "ground") if t.get(k)}


def state():
    """desk.json with each job's status refreshed from produce's jobs.json."""
    st = _load(STATE, {"jobs": []})
    pj = {j["id"]: j for j in produce.jobs()}
    for j in st["jobs"]:
        p = pj.get(j.get("job_id"))
        if p:
            j["status"] = p.get("status")
            if p.get("file"):
                j["file"] = p["file"]
            if p.get("error"):
                j["error"] = p["error"][:200]
    return st


def lead_ok(f):
    """Did the titler ground the target and lead with it? (decision.json metadata.search_lead.ok)"""
    try:
        d = json.load(open(os.path.splitext(f)[0] + ".decision.json"))
        return bool(((d.get("metadata") or {}).get("search_lead") or {}).get("ok"))
    except Exception:
        return None


def streamer_order():
    """Streamers with a YouTube rights record, best first (farm weights), plus the rest of the cached ones."""
    w = _load(FARM, {}).get("weights", {})
    names = {v["streamer"] for v in missionscan.all_vods()}
    # Rights records marked lane small-streamers (lane removed 28 Dec) allow game-only clips, never the facecam
    # render the desk makes, so those streamers stay out
    recs = _load(os.path.join(ROOT, "config", "rights.json"), {}).get("records", [])
    small = {r.get("streamer", "").lower() for r in recs if r.get("lane") == "small-streamers"} - \
            {r.get("streamer", "").lower() for r in recs if r.get("lane") != "small-streamers"}
    skip = small | set((cfg() or {}).get("skip_streamers", []))  # 28 Dec: streamers whose clips never earn views
    ok = [s for s in names if s not in skip and produce.rights_ok(s)[0]]
    return sorted(ok, key=lambda s: (-float(w.get(s, 1.0)), s))


def posted_streamers(term):
    """Streamers already on the channel with this phrase in a title (perf stats: Jason's Breakfast Run)."""
    stats = _load(os.path.join(ROOT, "output", "perf", "stats.json"), {})
    k = searchname._norm(term)
    return {(r.get("streamer") or "").lower() for r in stats.values()
            if r.get("platform") == "youtube" and k in searchname._norm(r.get("title") or "")}


def own_titles(m, repeated):
    """The viewer clips' OWN titles for a moment. Twitch gives a clip the stream title unless the clipper types one, so
    a long title, or a longer one that many clips of the same VOD share, is the stream title: it says nothing about
    the moment (23 Dec: 'BEATING GTA VI ... BEST ENDING' queued 18 unrelated moments as 'ending reactions')."""
    out = []
    for x in (m.get("titles") or [m.get("title", "")]):
        x = (x or "").strip()
        if not x or len(x) > 70 or (len(x) >= 25 and repeated.get((m["vod"], x), 0) >= 2):
            continue
        out.append(x)
    return out


def candidates(t, idx=None, made=None):
    """Moments for one target, best first: [{vod, t, streamer, views, title, why}]."""
    idx = idx or produce.index()
    made = made if made is not None else produce.made_offsets()
    gid = idx.get("gta6")
    out = []

    def fresh(vod, at):
        return not any(abs(x - at) < 120 for x, _ in made.get(vod, []))

    viewer = [m for m in idx["moments"] if m.get("kind", "viewer") == "viewer" and not m.get("nsfw")
              and (not gid or m.get("game_id") == gid)]
    if t["kind"] == "mission":
        rows = _load(missionscan.OUT, {}).get("spans", [])
        spans = [s for s in rows if s["mission"] == t["term"]]
        for s in spans:
            end = s["end"]
            if s.get("end_kind") == "unread":
                # 1 Dec: Kai's and CaseOh's Breakfast Run stopped at the first unread chunk (~3 min), hiding every
                # viewer clip of the mission. Here only, assume it runs like an open card (OPEN_MAX), up to the next
                # card read in that VOD. The titler still leads with the phrase only when frames/card ground it.
                nxt = [r["start"] for r in rows if r["vod_id"] == s["vod_id"] and r["start"] > s["start"]]
                end = min([s["start"] + missionscan.OPEN_MAX] + nxt)
            inside = [m for m in viewer if m["vod"] == str(s["vod_id"]) and s["start"] - 30 <= m["t"] <= end + 60
                      and fresh(m["vod"], m["t"])]
            for m in sorted(inside, key=lambda m: -m["views"])[:3]:
                out.append({"vod": m["vod"], "t": m["t"], "streamer": m["streamer"], "views": m["views"],
                            "title": m.get("title", ""), "why": f"inside {t['term']} ({s['start'] // 60}-{end // 60} min)"})
    elif t["kind"] == "topic":
        rx, ex = re.compile(t["match"], re.I), re.compile(t["exclude"], re.I) if t.get("exclude") else None
        repeated = {}
        for m in viewer:
            for x in set(m.get("titles") or [m.get("title", "")]):
                repeated[(m["vod"], (x or "").strip())] = repeated.get((m["vod"], (x or "").strip()), 0) + 1
        for m in viewer:
            txt = " | ".join(own_titles(m, repeated))
            if m.get("views", 0) < t.get("min_views", 0):
                continue  # one viewer clip nobody watched is not a moment people care about
            if rx.search(txt) and not (ex and ex.search(txt)) and fresh(m["vod"], m["t"]):
                out.append({"vod": m["vod"], "t": m["t"], "streamer": m["streamer"], "views": m["views"],
                            "title": m.get("title", ""), "why": f"viewer clip: {txt[:60]}"})
    elif t["kind"] == "egg":
        for m in viewer:
            if searchname._norm(m.get("egg") or "") == searchname._norm(t["term"]) and fresh(m["vod"], m["t"]):
                out.append({"vod": m["vod"], "t": m["t"], "streamer": m["streamer"], "views": m["views"],
                            "title": m.get("title", ""), "why": f"viewer clips name {t['term']}"})
    return sorted(out, key=lambda c: -c["views"])


def plan(st=None, verbose=False):
    """-> [(target, candidate)] the next pass would queue, in order, and per-target notes."""
    c = cfg()
    if not c:
        return [], {"_": "search_desk disabled"}
    st = st or state()
    day = today()
    live = [j for j in st["jobs"] if j.get("status") not in DEAD]
    jobs_today = [j for j in live if j.get("day") == day]
    active = sum(1 for j in live if j.get("status") in ("queued", "running"))
    room = min(int(c.get("renders_per_day", 5)) - len(jobs_today), ACTIVE - active)
    busy_today = {j["streamer"] for j in jobs_today}
    # 1 Dec: the same ohnepixel / cohhcarnage moments were re-queued 3-4 times after failing; a moment that failed or
    # was skipped once is spent, the desk moves on to the next one.
    spent = [(str(j["vod"]), float(j["t"])) for j in st["jobs"] if j.get("status") in DEAD]
    # Dead/expired Twitch VODs: after a 'does not exist'/404 error (or 2+ download failures on the same VOD),
    # skip the entire VOD instead of burning more jobs on its remaining moments.
    dl_fails = {}
    dead_vods = set()
    for j in st["jobs"]:
        if j.get("status") not in DEAD:
            continue
        vid_s = str(j.get("vod") or "")
        err_s = str(j.get("error") or j.get("why") or "").lower()
        if any(k in err_s for k in ("does not exist", "404", "unavailable", "no longer available")):
            dead_vods.add(vid_s)
        elif "download" in err_s or j.get("status") == "failed":
            dl_fails[vid_s] = dl_fails.get(vid_s, 0) + 1
            if dl_fails[vid_s] >= 2:
                dead_vods.add(vid_s)

    def tried(x):
        if str(x["vod"]) in dead_vods:
            return True
        return any(v == str(x["vod"]) and abs(t - float(x["t"])) < 120 for v, t in spent)

    rights = set(streamer_order())
    idx, made = produce.index(), produce.made_offsets()
    picks, notes = [], {}
    for t in c.get("targets", []):
        mine = [j for j in live if j["target"] == t["id"]]
        used = {j["streamer"] for j in mine} | posted_streamers(t["term"])
        n_today = sum(1 for j in mine if j.get("day") == day)
        cands = candidates(t, idx, made)
        ok = [x for x in cands if x["streamer"] in rights and x["streamer"] not in used and x["streamer"] not in busy_today
              and not tried(x)]
        why = f"{len(cands)} moments, {len(ok)} usable (rights, new streamer, not tried)"
        tries = sum(1 for j in st["jobs"] if j["target"] == t["id"] and j.get("day") == day)
        if t.get("max_tries_per_day") and tries >= t["max_tries_per_day"] and n_today < t.get("max_per_day", 1):
            notes[t["id"]] = f"tried {tries} moments today, none made a clip: waiting for tomorrow ({why})"
            continue
        if t.get("max_total") and len(mine) >= t["max_total"]:
            notes[t["id"]] = f"max_total {t['max_total']} reached: judge these first ({why})"
            continue
        if n_today >= t.get("max_per_day", 1):
            notes[t["id"]] = f"done for today ({why})"
            continue
        if not ok:
            notes[t["id"]] = f"no footage yet ({why})"
            continue
        if len(picks) >= max(0, room):
            notes[t["id"]] = f"waiting for room ({why})"
            continue
        picks.append((t, ok[0]))
        busy_today.add(ok[0]["streamer"])
        notes[t["id"]] = f"queue {ok[0]['streamer']} {produce.hms(ok[0]['t'])} ({ok[0]['views']} views, {ok[0]['why']})"
    return picks, notes


def locate_pass(budget=LOCATE_CHUNKS):
    """Spend the chunk budget on the first mission target that still needs footage: bracket-read where it must be,
    else probe streamers whose story position is unknown."""
    c = cfg()
    order = streamer_order()
    st = state()
    n = 0
    for t in c.get("targets", []):
        if t["kind"] != "mission" or n >= budget:
            continue
        mine = [j for j in st["jobs"] if j["target"] == t["id"] and j.get("status") not in DEAD]
        if t.get("max_total") and len(mine) >= t["max_total"]:
            continue
        used = {j["streamer"] for j in mine} | posted_streamers(t["term"])
        want = [s for s in order if s not in used]
        got, found = missionscan.locate(t["term"], budget - n, want)
        n += got
        if n < budget:
            n += missionscan.probe(t["term"], budget - n, want)
        if found:
            log(f"{t['term']}: found in {', '.join(f['streamer'] for f in found)}")
    return n


def run(locate_budget=LOCATE_CHUNKS, dry=False):
    if not cfg():
        log("search_desk disabled in config/search_terms.json")
        return 0
    if locate_budget and not dry:
        try:
            locate_pass(locate_budget)
        except Exception as e:
            log(f"locate pass failed: {e}")
    st = state()
    picks, notes = plan(st)
    for k, v in notes.items():
        log(f"  {k:15} {v}")
    if dry:
        return len(picks)
    n = 0
    for t, x in picks:
        try:
            job = produce.submit(x["vod"], x["t"], x["streamer"], title=x["title"],
                                 note=f"search desk: {t['lead']} ({x['why']})"[:300], fmt=t.get("format", ""),
                                 search_target=compact(t), source="search_desk")
        except ValueError as e:
            log(f"  {t['id']}: not queued ({e})")
            continue
        st["jobs"].append({"target": t["id"], "term": t["term"], "vod": x["vod"], "t": x["t"], "streamer": x["streamer"],
                           "views": x["views"], "job_id": job["id"], "status": "queued", "day": today(),
                           "created": time.time()})
        n += 1
        log(f"🔎 queued {t['lead']}: {x['streamer']} {produce.hms(x['t'])} ({x['views']} views)")
    _save(st)
    return n


def status():
    c = cfg()
    st = state()
    print(f"search desk {'ON' if c else 'OFF'}: {c.get('slots_per_day')} YouTube slots/day, "
          f"{c.get('renders_per_day')} renders/day, judged at {c.get('judge_days')} days")
    picks, notes = plan(st)
    for t in c.get("targets", []):
        mine = [j for j in st["jobs"] if j["target"] == t["id"]]
        ws = missionscan.windows(t["term"]) if t["kind"] == "mission" else []
        print(f"\n{t['lead']}  [{t['kind']}, {t.get('demand', '')}]")
        print(f"  next: {notes.get(t['id'], '-')}")
        if t["kind"] == "mission":
            print(f"  locator: {len(ws)} unread windows")
        for j in mine[-6:]:
            lo = lead_ok(j["file"]) if j.get("file") else None
            print(f"  {j['day']} {j['streamer']:14} {produce.hms(j['t']):>9} {j.get('status', '?'):9}"
                  f"{'' if lo is None else ' lead ok' if lo else ' lead NOT grounded'} {j.get('error', '')[:60]}")


def watch():
    log("search desk up")
    while True:
        try:
            n = run()
        except Exception as e:
            log(f"pass failed: {e}")
            n = 0
        time.sleep(15 * 60 if n else 20 * 60)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["status", "plan", "run", "watch"])
    ap.add_argument("--locate", type=int, default=LOCATE_CHUNKS, help="run: mission chunks to read first (0 = none)")
    a = ap.parse_args()
    if a.cmd == "status":
        status()
    elif a.cmd == "plan":
        run(0, dry=True)
    elif a.cmd == "run":
        print(f"queued {run(a.locate)}")
    else:
        watch()


if __name__ == "__main__":
    main()
