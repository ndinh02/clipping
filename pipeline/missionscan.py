#!/usr/bin/env python3
"""OCR mission hunter: read farm VODs for GTA 6 mission title cards BEFORE moments are chosen.

27 Nov (Studio): our top Short got 98% of its views from people searching the mission name ('gta 6 breakfast run').
Viewer clip titles almost never name the mission (pipeline/missionhunt.py: 3 of 66,242 cached clips), but the game
does: every story mission opens with a pink title card bottom-right (missionwatch.card(), Apple Vision OCR) and ends
with MISSION PASSED / FAILED. This hunter reads the GTA 6 stretches of each cached VOD (5-min chunks, 1 fps, 360p,
the same cache output/live/missions/vod_<id>.json that missionwatch.vod_lookup uses, so either side reuses the other's
work) and turns the cards into mission spans. The farm (lanes/streamer/vodstory.py) and the gameplay lane rank a
moment inside a searched mission (config/search_terms.json search_boost) up, like a viewer clip naming it.

Which VODs: every output/vod/stories/<vod>.clips.json of a farm.json streamer since farm.json 'since' (the farm
writes these lists). Which seconds: only where viewers clipped GTA 6 (the clips' game tag), chunks with the most
clip views first, so the stretches the farm would pick anyway are read first. Cost: ~70 s per 5 VOD minutes.
Endings / cutscenes stay blocked elsewhere (RULES.md §6): this only says WHICH mission is being played.

  python pipeline/missionscan.py scan [--chunks 12] [--vod ID]   # one pass, at most N new chunks
  python pipeline/missionscan.py spans                          # rebuild spans from the cache only (no downloads)
  python pipeline/missionscan.py watch                          # service: scan passes while work is left
Writes output/vod/stories/missionscan.json.
"""
import argparse, datetime as dt, glob, json, math, os, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import missionwatch as mw  # noqa: E402
import searchname  # noqa: E402

CATEGORY = "Grand Theft Auto VI"
STORIES = os.path.join(ROOT, "output", "vod", "stories")
FARM = os.path.join(STORIES, "farm.json")
OUT = os.path.join(STORIES, "missionscan.json")
SAME_GAP = 600      # the same card again within 10 min = a retry / checkpoint, still one span
OPEN_MAX = 40 * 60  # a start with no end card and no next card: assume the mission lasts at most this long
MAX_FAILS = 2       # download failures per VOD before it is skipped (expired / sub-only VODs)


def log(*a):
    print(time.strftime("%H:%M:%S"), "[missionscan]", *a, flush=True)


def _load(p, default):
    try:
        return json.load(open(p))
    except (OSError, ValueError):
        return default


def _farm():
    return _load(FARM, {})


def gta_id(clips):
    """GTA 6's Twitch game id: Helix if reachable, else the id the cached state remembers."""
    st = _load(OUT, {})
    if st.get("game_id"):
        return st["game_id"]
    try:
        from twitch_api import Helix
        return Helix().get("games", name=CATEGORY)["data"][0]["id"]
    except Exception:
        return None


def vods(since=None, logins=None, only=None):
    """Cached clip lists -> [{id, streamer, created, clips(GTA only)}] for farm streamers since `since`."""
    cfg = _farm()
    since = since or cfg.get("since", "")
    logins = set(logins or cfg.get("logins", [])) - set(cfg.get("exclude", []))
    out, gid = [], None
    for p in sorted(glob.glob(os.path.join(STORIES, "*.clips.json"))):
        vid = os.path.basename(p).split(".")[0]
        if only and vid != only:
            continue
        clips = [c for c in _load(p, []) if c.get("vod_offset") is not None]
        if not clips:
            continue
        who = (clips[0].get("broadcaster_name") or "").lower().replace(" ", "")
        created = min(c.get("created_at", "") for c in clips)
        if not only and (who not in logins or created[:10] < since):
            continue
        gid = gid or gta_id(clips)
        gta = [c for c in clips if c.get("game_id") == gid] if gid else clips
        if gta:
            out.append({"id": vid, "streamer": who, "created": created, "clips": gta})
    return out, gid


GAP, PAD_PRE, PAD_POST, WIN_MAX = 120, 75, 40, 420   # lanes/streamer/vodstory.py context rules
PER_VOD = 12        # contexts per VOD worth reading for (the farm round-robins, it never gets deep into one VOD)


def contexts(v, floor):
    """The farm's contexts of one VOD (viewer clips <= GAP apart, top clip >= floor views), best first."""
    groups = []
    for c in sorted(v["clips"], key=lambda c: c["vod_offset"]):
        a, b = c["vod_offset"], c["vod_offset"] + c.get("duration", 0)
        if groups and a - groups[-1]["b"] <= GAP:
            groups[-1]["b"] = max(groups[-1]["b"], b)
            groups[-1]["clips"].append(c)
        else:
            groups.append({"a": a, "b": b, "clips": [c]})
    out = []
    for g in groups:
        views = sorted((c.get("view_count", 0) for c in g["clips"]), reverse=True)
        if views[0] < floor:
            continue
        lo, hi = g["a"] - PAD_PRE, g["b"] + PAD_POST
        if hi - lo > WIN_MAX:   # too long: centre on the most-viewed clip, like the farm
            top = max(g["clips"], key=lambda c: c.get("view_count", 0))
            mid = top["vod_offset"] + top.get("duration", 0) / 2
            lo, hi = mid - WIN_MAX * 0.6, mid + WIN_MAX * 0.4
        out.append({"lo": max(0, int(lo)), "hi": int(hi), "score": views[0] + 0.5 * sum(views[1:]) + 3 * len(views)})
    return sorted(out, key=lambda g: -g["score"])[:PER_VOD]


def next_chunk(ctx, chunks):
    """The next unread chunk this context needs, or None once its mission is known: every chunk of [lo, hi], then
    backwards from lo until a card (start -> that mission, MISSION PASSED -> none) or MAX_AGE (missionwatch)."""
    k_lo, k_hi = int(ctx["lo"] // mw.CHUNK), int(ctx["hi"] // mw.CHUNK)
    for k in range(k_lo, k_hi + 1):
        if str(k) not in chunks:
            return k
    for k in range(k_lo, int(max(0, ctx["lo"] - mw.MAX_AGE) // mw.CHUNK) - 1, -1):
        if str(k) not in chunks:
            return k
        if any(e[0] <= ctx["lo"] for e in chunks[str(k)]):
            return None
    return None


def _cache(vid):
    return os.path.join(mw.LOG, f"vod_{vid}.json")


def spans(evs, read=None):
    """[(second, kind, name)] of one VOD -> [{mission, start, end, end_kind}].
    A start runs until MISSION PASSED/FAILED ('passed'), the next different card ('next'), the first chunk nobody
    read ('unread': we don't know what happened there) or OPEN_MAX ('open'); the same card again within SAME_GAP
    (retry, checkpoint) extends the span instead of opening a new one."""
    out = []
    for t, kind, name in sorted(evs):
        cur = out[-1] if out and out[-1]["end_kind"] == "open" else None
        if kind == "start" and name:
            if cur and cur["mission"] == name:
                continue
            if out and out[-1]["mission"] == name and t - out[-1]["end"] <= SAME_GAP:
                out[-1].update(end_kind="open")      # failed, then restarted: same span
                continue
            if cur:
                cur.update(end=int(t), end_kind="next")
            out.append({"mission": name, "start": int(t), "end": int(t), "end_kind": "open"})
        elif kind == "end" and cur and (not name or name == cur["mission"]):
            cur.update(end=int(t), end_kind="passed")
    for s in out:
        if s["end_kind"] == "open":
            s["end"] = s["start"] + OPEN_MAX
        if s["end_kind"] != "passed" and read is not None:
            k = s["start"] // mw.CHUNK + 1
            while str(k) in read:
                k += 1
            if k * mw.CHUNK < s["end"]:
                s.update(end=k * mw.CHUNK, end_kind="unread")
        if s["end"] - s["start"] > OPEN_MAX:
            s.update(end=s["start"] + OPEN_MAX, end_kind="open")
    return out


def rebuild(gid=None):
    """Every vod_<id>.json cache -> missionscan.json spans (with search_boost). No downloads."""
    st = _load(OUT, {})
    meta = st.get("vods", {})
    rows = []
    for p in sorted(glob.glob(os.path.join(mw.LOG, "vod_*.json"))):
        vid = os.path.basename(p)[4:-5]
        ch = _load(p, {}).get("chunks", {})
        evs = [tuple(e) for v in ch.values() for e in v]
        for s in spans(evs, set(ch)):
            rows.append({"vod_id": vid, "streamer": meta.get(vid, {}).get("streamer", ""), **s,
                         "boost": searchname.boost(s["mission"], CATEGORY)})
        meta.setdefault(vid, {})["chunks_read"] = len(ch)
    st.update(game_id=gid or st.get("game_id"), updated=dt.datetime.now().isoformat(timespec="seconds"),
              vods=meta, spans=rows)
    _write(st)
    return st


def _write(st):
    os.makedirs(STORIES, exist_ok=True)
    tmp = f"{OUT}.{os.getpid()}.tmp"
    json.dump(st, open(tmp, "w"), indent=1, ensure_ascii=False)
    os.replace(tmp, OUT)


def todo(vs):
    """[(priority, vod, ctx)] for contexts whose mission is not known yet. Priority = the farm's own: context score
    (log) x streamer weight, newer VODs first."""
    st = _load(OUT, {}).get("vods", {})
    cfg = _farm()
    w, floors, floor = cfg.get("weights", {}), cfg.get("floors", {}), cfg.get("min_views", 20)
    now = dt.datetime.now(dt.timezone.utc)
    jobs = []
    for v in vs:
        if st.get(v["id"], {}).get("fails", 0) >= MAX_FAILS:
            continue
        chunks = _load(_cache(v["id"]), {}).get("chunks", {})
        try:
            age = (now - dt.datetime.fromisoformat(v["created"].replace("Z", "+00:00"))).days
        except ValueError:
            age = 30
        for g in contexts(v, floors.get(v["streamer"], floor)):
            if next_chunk(g, chunks) is not None:
                jobs.append((math.log1p(g["score"]) * w.get(v["streamer"], 1.0) / (1 + age / 3), v, g))
    return sorted(jobs, key=lambda j: -j[0])


def _need(v, g, chunks):
    """Upper bound of chunks a context still needs (for the plan)."""
    k_lo, k_hi = int(g["lo"] // mw.CHUNK), int(g["hi"] // mw.CHUNK)
    k_back = int(max(0, g["lo"] - mw.MAX_AGE) // mw.CHUNK)
    return {k for k in range(k_back, k_hi + 1) if str(k) not in chunks}


def scan(budget=12, only=None):
    """Read at most `budget` new chunks, best contexts first. -> chunks read."""
    vs, gid = vods(only=only)
    st = _load(OUT, {})
    meta = st.setdefault("vods", {})
    for v in vs:
        meta.setdefault(v["id"], {}).update(streamer=v["streamer"], created=v["created"])
    st["game_id"] = gid or st.get("game_id")
    _write(st)
    jobs = todo(vs)
    log(f"{len(vs)} GTA 6 VODs cached, {len(jobs)} contexts with the mission unknown")
    n = 0
    for _, v, g in jobs:
        url = f"https://www.twitch.tv/videos/{v['id']}"
        cp = _cache(v["id"])
        cache = _load(cp, {})
        cache.setdefault("chunks", {})
        while n < budget and (k := next_chunk(g, cache["chunks"])) is not None:
            tmp = tempfile.mkdtemp(prefix="ms_")
            try:
                ev = mw._chunk(url, k, CATEGORY, tmp)
            except Exception as e:
                st = _load(OUT, {})
                m = st.setdefault("vods", {}).setdefault(v["id"], {})
                m["fails"] = m.get("fails", 0) + 1
                _write(st)
                log(f"{v['streamer']} {v['id']} chunk {k}: {str(e)[:120]} (fail {m['fails']}/{MAX_FAILS})")
                break
            finally:
                mw.rmrf(tmp)
            cache["chunks"][str(k)] = ev
            mw._save(cp, cache)
            n += 1
            if ev:
                log(f"{v['streamer']} {v['id']} {mw.CHUNK * k // 60}-{mw.CHUNK * (k + 1) // 60} min: "
                    + ", ".join(f"{kind} {name or '-'} @{int(t)}s" for t, kind, name in ev))
        if n >= budget:
            break
    rebuild(gid)
    return n


def boost_at(vid, lo, hi=None, category=CATEGORY, _memo={}):
    """The searched mission played in VOD `vid` during [lo, hi] -> (points, mission) or (0, ''). Spans come from
    missionscan.json (re-read when it changes); a mission without search_boost gives (0, name)."""
    try:
        m = os.path.getmtime(OUT)
    except OSError:
        return 0, ""
    if _memo.get("m") != m:
        by = {}
        for s in _load(OUT, {}).get("spans", []):
            by.setdefault(str(s["vod_id"]), []).append(s)
        _memo.update(m=m, by=by)
    hi = lo if hi is None else hi
    hits = [s for s in _memo["by"].get(str(vid), []) if s["start"] <= hi and lo <= s["end"]]
    if not hits:
        return 0, ""
    best = max(hits, key=lambda s: (searchname.boost(s["mission"], category), -abs(s["start"] - lo)))
    return searchname.boost(best["mission"], category), best["mission"]


def watch(budget=12):
    """launch.sh service: short passes (live renders and the farm keep priority via nice) while chunks are left."""
    while True:
        try:
            n = scan(budget)
        except Exception as e:
            log(f"pass failed: {e}")
            n = 0
        time.sleep(60 if n else 30 * 60)


def report(st):
    rows = st.get("spans", [])
    boosted = [s for s in rows if s["boost"]]
    print(f"{len(st.get('vods', {}))} VODs known, {sum(v.get('chunks_read', 0) for v in st.get('vods', {}).values())} "
          f"chunks read -> {len(rows)} mission spans, {len(boosted)} in searched missions")
    for s in sorted(rows, key=lambda s: (-s["boost"], s["vod_id"], s["start"])):
        print(f"  {s['streamer'] or '?':13} vod {s['vod_id']} {s['start'] // 60:>4}-{s['end'] // 60:<4} min "
              f"{s['mission']:26} end:{s['end_kind']:6}{' +' + str(s['boost']) if s['boost'] else ''}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["scan", "spans", "watch", "plan"])
    ap.add_argument("--chunks", type=int, default=12, help="new chunks per pass (~70 s each)")
    ap.add_argument("--vod", help="only this VOD id")
    a = ap.parse_args()
    if a.cmd == "watch":
        return watch(a.chunks)
    if a.cmd == "plan":
        vs, _ = vods(only=a.vod)
        jobs = todo(vs)
        need = {}
        for p, v, g in jobs:
            need.setdefault(v["id"], set()).update(_need(v, g, _load(_cache(v["id"]), {}).get("chunks", {})))
        for p, v, g in jobs[:15]:
            print(f"  {p:5.2f}  {v['streamer']:13} {v['id']}  {g['lo'] // 60}-{g['hi'] // 60} min  score {g['score']:.0f}")
        n = sum(len(x) for x in need.values())
        print(f"{len(jobs)} contexts in {len(need)} VODs need their mission; at most {n} chunks = "
              f"{n * mw.CHUNK / 3600:.1f} h of VOD, ~{n * 70 / 3600:.1f} h to read (less: reading stops at the first card)")
        return
    if a.cmd == "scan":
        scan(a.chunks, a.vod)
    report(rebuild() if a.cmd == "spans" else _load(OUT, {}))


if __name__ == "__main__":
    main()
