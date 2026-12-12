#!/usr/bin/env python3
"""Search hunt for the small-streamer lane (owner, 2 Dec: "focus on more search terms, then find those moments in the
small streamers' VODs").

The small lane picked moments the way the gameplay lane does: by viewer-clip views. On 2 Dec the 15 queued small
VODs had 0 viewer clips naming anything people search ('dont drive slow', 'what the truck', 'lemon helps'), so
search clips have to come from the VOD itself. This module finds them in three ways, then small.py cuts them FIRST,
with the searched phrase attached (titler leads with it only when the frames / mission card ground it):

  mission  the game's own mission card (pipeline/missionscan.py, Apple Vision OCR, same chunk cache every reader
           shares): probe() reads one 5-min chunk per 30 VOD minutes until a story card says where the streamer is,
           locate() then reads between the story neighbours of each searched mission. A span of a searched mission
           -> its most-clipped viewer clip, or the seconds just before MISSION PASSED when nobody clipped it.
  topic    viewer clips whose title matches a search-desk topic ('Crash Physics', 'Cop AI', ...): regex first, then one
           text-model call per VOD maps the vague titles ('share the road', 'Do a barrel roll!') to a topic. A guess
           only picks the moment; desk_grounded() still needs the video scan to show it before the phrase leads.
  egg      viewer clips naming an Easter egg / side quest with a search_boost (searchname egg rules).

Targets = config/search_terms.json gta6.search_desk.targets (the shared, ranked list) + every story mission with a
search_boost. Endings / cutscenes stay blocked (RULES.md section 6). Lead phrases drop 'Reaction': these clips are
game-only, there is no face to react.

  .venv/bin/python lanes/small-streamers/smallsearch.py status            what is found / still to read per VOD
  .venv/bin/python lanes/small-streamers/smallsearch.py hunt [--chunks N]  one reading pass (mission cards)
  .venv/bin/python lanes/small-streamers/smallsearch.py moments VOD_ID     search moments of one queued VOD
"""
import argparse, json, os, re, sys, time

LANE_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(LANE_DIR))
sys.path.insert(0, os.path.join(ROOT, "pipeline"))
sys.path.insert(0, LANE_DIR)
sys.path.insert(0, os.path.join(ROOT, "lanes", "gta6-gameplay"))
os.environ["CLIP_LANE"] = os.environ.get("CLIP_LANE") or "small-streamers"   # lane config merge (clipcfg)
import missionscan as ms  # noqa: E402
import missionwatch as mw  # noqa: E402
import searchname  # noqa: E402

CATEGORY = "Grand Theft Auto VI"
PASSED_LEAD = 15      # no viewer clip inside the mission: the payoff sits just before the MISSION PASSED card
CLIP_PAD = (30, 60)   # a viewer clip this far before the card / after the span still belongs to the mission


def log(*a):
    print(time.strftime("%H:%M:%S"), "[smallsearch]", *a, flush=True)


def cfg():
    import clipcfg
    try:
        return (clipcfg.get("small_streamers") or {}).get("search") or {}
    except KeyError:   # clipcfg was loaded for another lane (tests, other services): read this lane's file
        try:
            return json.load(open(os.path.join(LANE_DIR, "config.json")))["small_streamers"].get("search") or {}
        except (OSError, ValueError, KeyError):
            return {}


def _secs(d):
    m = re.fullmatch(r"(?:(\d+)h)?(?:(\d+)m)?(?:(\d+)s)?", d or "")
    return sum(int(x or 0) * k for x, k in zip(m.groups(), (3600, 60, 1))) if m else 0


def _small_lead(lead, term):
    lead = re.sub(r"\s+reactions?$", "", lead or "", flags=re.I).strip()
    return lead or f"GTA 6 {term}"


# ── targets ────────────────────────────────────────────────────────────────────────────────────────────────────

def targets():
    """Desk targets in rank order + searched story missions (search_boost) not on the desk yet. Small-lane leads."""
    sec = searchname._section(CATEGORY) or {}
    endings = {searchname._norm(x if isinstance(x, str) else x.get("term", "")) for x in sec.get("endings", [])}
    out, seen = [], set()
    for t in (searchname.desk(CATEGORY) or {}).get("targets", []):
        if searchname._norm(t["term"]) in endings:
            continue
        out.append({**t, "lead": _small_lead(t.get("lead"), t["term"])})
        seen.add(searchname._norm(t["term"]))
    # every searched story mission (missions not in story order, e.g. Pool Boy, can't be located, only found when
    # a probe / locate chunk happens to show their card) and every searched Easter egg / cameo (egg rules)
    missions = {searchname._norm(m if isinstance(m, str) else m.get("term", ""))
                for k in ("missions", "generic") for m in sec.get(k, [])}
    eggs = {searchname._norm(term) for _, term, _ in searchname.egg_rules(CATEGORY)}
    for name, pts in sorted((sec.get("search_boost") or {}).items(), key=lambda kv: -kv[1]):
        k = searchname._norm(name)
        if k in seen or k in endings or int(pts) < int(cfg().get("min_boost", 8)):   # 5-point missions: 0-9 views
            continue
        slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
        if k in missions:
            out.append({"id": slug, "kind": "mission", "term": name, "lead": f"GTA 6 {name}",
                        "demand": f"search_boost {pts}"})
        elif k in eggs:
            chars = {searchname._norm(c if isinstance(c, str) else c.get("term", "")) for c in sec.get("characters", [])}
            lead = f"GTA 6 {name}" if "easter egg" in k or k in chars else f"GTA 6 {name} Easter Egg"
            out.append({"id": slug, "kind": "egg", "term": name, "lead": lead, "demand": f"search_boost {pts}"})
        else:
            continue
        seen.add(k)
    return out


def compact(t):
    return {k: t[k] for k in ("id", "kind", "term", "lead", "ground") if t.get(k)}


# ── the lane's VODs as missionscan sees them ────────────────────────────────────────────────────────────────────

def small_vods(src_rows=None, approved=None):
    """Queued / cut small-lane VODs of approved streamers -> missionscan VOD rows (no viewer clips needed)."""
    import small
    rows = src_rows if src_rows is not None else small.gp.queued()
    ok = approved if approved is not None else {}
    out = []
    for vid, r in rows.items():
        who = (r.get("streamer") or "").lower()
        if r.get("state") == "failed" and "rights" in (r.get("why") or ""):
            continue
        if who not in ok:
            ok[who] = small.approved(who)
        if not ok[who]:
            continue
        clips = []
        p = os.path.join(small.OUT, vid, "viewer_clips.json")
        if os.path.exists(p):
            try:
                clips = [c for c in json.load(open(p)) if c.get("vod_offset") is not None]
            except ValueError:
                pass
        gid = ms._load(ms.OUT, {}).get("game_id")
        gta = [c for c in clips if not gid or c.get("game_id") == gid]
        end = _secs(r.get("duration")) or (max([c["vod_offset"] for c in clips] or [0]) + 600)
        # variety VODs ('MAYBE LATE NIGHT GTA'): probe from 30 min before the first GTA 6 viewer clip, not minute 0
        first = max(0, int(min(c["vod_offset"] for c in gta)) - 1800) if gta else 0
        clips = gta
        out.append({"id": vid, "streamer": who, "created": r.get("created_at", ""), "end": end, "first": first,
                    "clips": clips, "url": r.get("url") or f"https://www.twitch.tv/videos/{vid}",
                    "state": r.get("state", "")})
    return out


def _register(vs):
    """missionscan.json vods meta (streamer, created) so rebuilt spans carry the streamer name."""
    st = ms._load(ms.OUT, {})
    meta = st.setdefault("vods", {})
    changed = False
    for v in vs:
        m = meta.setdefault(v["id"], {})
        if m.get("streamer") != v["streamer"]:
            m.update(streamer=v["streamer"], created=v["created"], lane="small-streamers")
            changed = True
    if changed:
        ms._write(st)


def _spans(vid):
    return [s for s in ms._load(ms.OUT, {}).get("spans", []) if str(s["vod_id"]) == str(vid)]


def hunt(budget=None, vs=None):
    """One reading pass over the lane's VODs: probe streamers with no story card yet, then locate each searched
    mission between its story neighbours. -> chunks read."""
    c = cfg()
    budget = int(budget if budget is not None else c.get("chunks_per_pass", 12))
    vs = vs if vs is not None else small_vods()
    if not vs or budget <= 0:
        return 0
    _register(vs)
    who = sorted({v["streamer"] for v in vs})
    n = 0
    for t in [t for t in targets() if t["kind"] == "mission"]:
        if n >= budget:
            break
        got, found = ms.locate(t["term"], budget - n, who, CATEGORY, vs=vs)
        n += got
        if n < budget:
            n += ms.probe(t["term"], budget - n, who, CATEGORY, vs=vs)
        for f in found:
            log(f"📍 {t['term']}: {f['streamer']} {f['vod_id']} @{f['start'] // 60} min")
    log(f"read {n} chunks over {len(vs)} small VODs ({len(who)} streamers)")
    return n


def pending(v, vs=None, rows=None):
    """Chunks the hunt would still read in this VOD (0 = hunt done, cut it now)."""
    vs = vs if vs is not None else small_vods()
    rows = rows if rows is not None else ms._load(ms.OUT, {}).get("spans", [])
    order = ms.story_index(CATEGORY)
    read = set(ms._load(ms._cache(v["id"]), {}).get("chunks", {}))
    if ms._load(ms.OUT, {}).get("vods", {}).get(v["id"], {}).get("fails", 0) >= ms.MAX_FAILS:
        return 0
    todo = set()
    for t in [t for t in targets() if t["kind"] == "mission"]:
        for w, lo, hi, _ in ms.windows(t["term"], vs, rows, CATEGORY):
            if w["id"] == v["id"]:
                todo |= {k for k in range(int(lo // mw.CHUNK), int(hi // mw.CHUNK) + 1) if str(k) not in read}
    mine = {x["id"] for x in vs if x["streamer"] == v["streamer"]}
    if not any(str(s["vod_id"]) in mine and s["mission"] in order for s in rows):   # streamer's story position unknown
        step = ms.PROBE_STEP // mw.CHUNK
        todo |= {k for k in range(int(v.get("first", 0) // mw.CHUNK), int(v["end"] // mw.CHUNK) + 1, step)
                 if str(k) not in read}
    return len(todo)


# ── moments ─────────────────────────────────────────────────────────────────────────────────────────────────────

def _event(t, target, why, views=0, clip=None, boost=0):
    return {"t": round(float(t), 1), "type": "game", "lane": "small-streamers", "bucket": "search",
            # same shape as produce.py's desk jobs: ratio 6 = top moment, the score floor rarely bites; the context
            # gate, the 3 reviewers and the rights gate still judge it
            "ratio": 6.0, "msgs": 10, "react": 5, "z": 10, "chat_pts": 0, "views": views,
            "n_clips": 1 if clip else 0, "clip_id": (clip or {}).get("id", ""),
            "clip_title": (clip or {}).get("title", ""), "search_target": compact(target),
            "search_boost": boost or searchname.boost(target["term"], CATEGORY), "why": why,
            **({"mission": target["term"]} if target["kind"] == "mission" else {})}


def mission_moments(v, ts=None):
    ts = ts if ts is not None else targets()
    want = {searchname._norm(t["term"]): t for t in ts if t["kind"] == "mission"}
    out = []
    for s in _spans(v["id"]):
        t = want.get(searchname._norm(s["mission"]))
        if not t:
            continue
        inside = [c for c in v["clips"] if s["start"] - CLIP_PAD[0] <= c["vod_offset"] <= s["end"] + CLIP_PAD[1]]
        if inside:
            top = max(inside, key=lambda c: c.get("view_count", 0))
            at = top["vod_offset"] + top.get("duration", 0) - 3
            out.append(_event(at, t, f"viewer clip inside {s['mission']} ({s['start'] // 60}-{s['end'] // 60} min)",
                              top.get("view_count", 0), top))
        elif s.get("end_kind") == "passed":
            out.append(_event(max(s["start"], s["end"] - PASSED_LEAD), t,
                              f"{s['mission']} payoff before MISSION PASSED @{s['end'] // 60} min"))
    return out


def _title_ok(title):
    import gameplay as gp
    return not (gp.NSFW.search(title) or gp.SPOILER.search(title) or gp.CUTSCENE.search(title))


def topic_moments(v, ts=None, use_llm=True):
    """Viewer clips -> search topics / Easter eggs. Regex + egg rules first, one text-model call for the rest."""
    ts = ts if ts is not None else targets()
    topics = [t for t in ts if t["kind"] == "topic"]
    eggs = {searchname._norm(t["term"]): t for t in ts if t["kind"] == "egg"}
    rules = searchname.egg_rules(CATEGORY)
    # Twitch pre-fills a clip with the STREAM title: a title shared by 3+ clips says nothing about the moment
    cnt = {}
    for c in v["clips"]:
        k = " ".join((c.get("title") or "").lower().split())
        cnt[k] = cnt.get(k, 0) + 1
    clips = [c for c in v["clips"] if cnt[" ".join((c.get("title") or "").lower().split())] < 3
             and _title_ok(c.get("title") or "")]
    hits, rest = {}, []
    for c in clips:
        title = c.get("title") or ""
        tgt = next((t for t in topics if re.search(t["match"], title, re.I)
                    and not (t.get("exclude") and re.search(t["exclude"], title, re.I))), None)
        if not tgt:
            low = searchname._norm(title)
            egg = next((term for keys, term, _ in rules if any(k and k in low for k in keys)), None)
            tgt = eggs.get(searchname._norm(egg)) if egg else None
        if tgt:
            hits[c["id"]] = (tgt, "viewer title names it")
        else:
            rest.append(c)
    if rest and use_llm and (topics or eggs) and cfg().get("llm_topics", True):
        rest = sorted(rest, key=lambda c: -c.get("view_count", 0))[:60]
        menu = "\n".join(f"{t['id']} = {t['term']}" + (f" ({t['match'][:80]})" if t.get("match") else "")
                         for t in topics + list(eggs.values()))
        lines = "\n".join(f"{i}. {c['title'][:90]}" for i, c in enumerate(rest))
        prompt = ("Viewers clipped these moments from a GTA 6 livestream. For each clip TITLE, which searched topic "
                  "does the clip most likely SHOW on screen? Only answer when the title makes it likely (a car "
                  "crash title -> the crash topic; 'cops' / 'wanted' -> the police topic). Otherwise 'none'.\n"
                  f"Topics:\n{menu}\n\nAnswer ONLY a JSON object {{\"<number>\": \"<topic id or none>\", ...}}.\n\n"
                  + lines)
        try:
            import llm
            txt, _ = llm.ask(prompt, ok=lambda o: "{" in o)
            ans = json.loads(re.search(r"\{.*\}", txt, re.S).group(0))
            by_id = {t["id"]: t for t in topics + list(eggs.values())}
            for k, tid in ans.items():
                if k.strip().isdigit() and int(k) < len(rest) and tid in by_id:
                    hits[rest[int(k)]["id"]] = (by_id[tid], "text model guess from the viewer title")
        except Exception as e:
            log(f"topic classifier failed ({e}); regex hits only")
    out = []
    for c in v["clips"]:
        if c["id"] in hits:
            t, why = hits[c["id"]]
            out.append(_event(c["vod_offset"] + c.get("duration", 0) - 3, t, f"{why}: {c.get('title', '')[:50]}",
                              c.get("view_count", 0), c))
    return out


def moments(v, use_llm=True):
    """All search moments of one VOD, best first: mission cards beat titles, then rank order of the target list,
    then views. One per target per VOD, and none within 60 s of another."""
    ts = targets()
    rank = {t["id"]: i for i, t in enumerate(ts)}
    cand = mission_moments(v, ts) + topic_moments(v, ts, use_llm)
    cand.sort(key=lambda e: (e["search_target"]["kind"] != "mission", rank.get(e["search_target"]["id"], 99),
                             -e.get("views", 0)))
    out, used = [], set()
    for e in cand:
        if e["search_target"]["id"] in used or any(abs(e["t"] - o["t"]) < 60 for o in out):
            continue
        used.add(e["search_target"]["id"])
        out.append(e)
    return out


# ── cli ─────────────────────────────────────────────────────────────────────────────────────────────────────────

def cmd_status():
    vs = small_vods()
    rows = ms._load(ms.OUT, {}).get("spans", [])
    ts = targets()
    print(f"{len(ts)} search targets: " + ", ".join(t["lead"] for t in ts))
    for v in sorted(vs, key=lambda v: (v["streamer"], v["created"])):
        sp = [s for s in rows if str(s["vod_id"]) == v["id"]]
        read = len(ms._load(ms._cache(v["id"]), {}).get("chunks", {}))
        found = [e["search_target"]["term"] for e in mission_moments(v, ts)]
        print(f"  {v['streamer']:16} {v['id']} {v['state']:8} {v['end'] // 3600}h{v['end'] % 3600 // 60:02d} "
              f"read {read:3} chunks · cards {', '.join(sorted({s['mission'] for s in sp}))[:60] or '-'}"
              f" · searched {', '.join(found) or '-'} · {pending(v, vs, rows)} chunks to go")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["status", "hunt", "moments", "targets"])
    ap.add_argument("vod", nargs="?")
    ap.add_argument("--chunks", type=int)
    ap.add_argument("--no-llm", action="store_true")
    a = ap.parse_args()
    if a.cmd == "status":
        cmd_status()
    elif a.cmd == "targets":
        for t in targets():
            print(f"  {t['kind']:8} {t['lead']:40} {t.get('demand', '')}")
    elif a.cmd == "hunt":
        print(f"read {hunt(a.chunks)} chunks")
    else:
        v = next((x for x in small_vods() if x["id"] == a.vod), None)
        if not v:
            sys.exit(f"{a.vod} is not a small-lane VOD of an approved streamer")
        for e in moments(v, not a.no_llm):
            print(f"  {int(e['t']) // 3600}:{int(e['t']) % 3600 // 60:02d}:{int(e['t']) % 60:02d}  "
                  f"{e['search_target']['lead']:32} {e['views']:>5} views  {e['why'][:70]}")


if __name__ == "__main__":
    main()
