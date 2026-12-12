#!/usr/bin/env python3
"""SEARCH & PRODUCE (29 Nov, panel phase 3): find a moment in the VODs we already know, render it on demand.

Search index (local files only, no API calls):
  output/vod/stories/*.clips.json            Twitch viewer clips per VOD (title, views, vod_offset) - vodstory.py
  output/gameplay/<vod>/viewer_clips.json     the same for gameplay-lane VODs                      - gameplay.py
  output/vod/stories/missionscan.json         GTA 6 mission cards read on screen (OCR)             - missionscan.py
Viewer clips are clustered into moments (clips <= 45 s apart = one moment), like the gameplay lane does. A moment's
anchor is its most-viewed clip's END: viewers clip right after the payoff.

Produce = one job per picked moment: pipeline/vod.py <vod> --events <that moment> --top 1. vod.py downloads only those
minutes and renders with render_seam.py exactly like every other clip, so the context gate, the 3 reviewers
(review.py), the rights gate and the owner gate all still apply. The finished clip lands in Review.
Jobs run one at a time in a detached worker (`produce.py worker`), state in output/produce/jobs.json.

  .venv/bin/python pipeline/produce.py search "breakfast run" [--streamer ludwig]
  .venv/bin/python pipeline/produce.py jobs
"""
import argparse, glob, json, os, re, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
PY = os.path.join(ROOT, ".venv", "bin", "python")
STORIES = os.path.join(ROOT, "output", "vod", "stories")
GAMEPLAY = os.path.join(ROOT, "output", "gameplay")
STATE = os.path.join(ROOT, "output", "produce")
JOBS = os.path.join(STATE, "jobs.json")
CLUSTER_S = 45
MAX_ACTIVE = 6            # queued + running jobs at once (each render costs reviewer calls)

_IDX = {"sig": None, "moments": [], "vods": {}}
# titles a reviewer would reject on sight (NSFW): never offered by default, flagged when a search asks for them
NSFW = re.compile(r"\b(nude|naked|nsfw|strip ?club|stripper|boob|tits?|ass|thong|sex|porn|onlyfans|horny|lap ?dance|"
                  r"twerk|gyatt?)\b", re.I)


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def _jload(p, default):
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def _sources():
    return sorted(glob.glob(os.path.join(STORIES, "*.clips.json"))) + \
        sorted(glob.glob(os.path.join(GAMEPLAY, "*", "viewer_clips.json")))


def _norm(s):
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", (s or "").lower())).strip()


def made_offsets():
    """{vod id: [seconds]} of moments already rendered or tried (vod.py tried.json + clip logs)."""
    out = {}
    for tried in glob.glob(os.path.join(ROOT, "output", "vod", "*", "tried.json")) + \
            glob.glob(os.path.join(GAMEPLAY, "*", "tried.json")):
        vid = os.path.basename(os.path.dirname(tried))
        for tag, st in (_jload(tried, {}) or {}).items():
            m = re.match(r"(\d+)h(\d+)m(\d+)s", tag)
            if m:
                out.setdefault(vid, []).append((int(m[1]) * 3600 + int(m[2]) * 60 + int(m[3]), st))
    return out


def index():
    """All moments, built from the viewer-clip files (rebuilt when any file changes)."""
    files = _sources()
    sig = tuple((p, os.path.getmtime(p)) for p in files)
    msp = os.path.join(STORIES, "missionscan.json")
    if os.path.exists(msp):  # new OCR mission spans show up in Produce search right away
        sig += ((msp, os.path.getmtime(msp)),)
    if _IDX["sig"] == sig:
        return _IDX
    by_vod, vods = {}, {}
    try:   # 30 Nov: searched Easter eggs / side quests / cameos (config search_boost) named by a moment's viewer clips
        import searchname
        eggs = searchname.egg_rules("Grand Theft Auto VI")
    except Exception:
        eggs = []
    for p in files:
        for c in _jload(p, []) or []:
            if c.get("vod_offset") is None or not c.get("video_id"):
                continue
            by_vod.setdefault(c["video_id"], {})[c["id"]] = c   # same clip in both folders counts once
    for vid, clips in by_vod.items():
        cs = sorted(clips.values(), key=lambda x: x["vod_offset"])
        groups = []
        for x in cs:
            a, b = x["vod_offset"], x["vod_offset"] + (x.get("duration") or 30)
            if groups and a - groups[-1]["b"] <= CLUSTER_S:
                groups[-1]["clips"].append(x)
                groups[-1]["b"] = max(groups[-1]["b"], b)
            else:
                groups.append({"a": a, "b": b, "clips": [x]})
        first = cs[0]
        vods[vid] = {"streamer": (first.get("broadcaster_name") or "").lower(), "created": first.get("created_at")}
        for g in groups:
            top = max(g["clips"], key=lambda y: y.get("view_count") or 0)
            titles = sorted({(y.get("title") or "").strip() for y in g["clips"]} - {""},
                            key=lambda t: -max(y.get("view_count") or 0 for y in g["clips"] if (y.get("title") or "").strip() == t))
            # 'finding skunk ape' -> Bigfoot +8: ranks the moment up and makes 'bigfoot' find it (selection only)
            boost, egg = max((searchname.text_boost(t, rules=eggs) for t in titles), default=(0, "")) if eggs else (0, "")
            g.update(vod=vid, streamer=vods[vid]["streamer"], t=round(top["vod_offset"] + (top.get("duration") or 30) - 3, 1),
                     views=sum(y.get("view_count") or 0 for y in g["clips"]), top_views=top.get("view_count") or 0,
                     n_clips=len(g["clips"]), title=top.get("title") or "", titles=titles[:6],
                     clip_id=top["id"], clip_url=top.get("url"), thumb=top.get("thumbnail_url"),
                     game_id=top.get("game_id"), nsfw=any(NSFW.search(t) for t in titles),
                     created=top.get("created_at"), text=_norm(" ".join(titles + [egg])),
                     **({"egg": egg, "search_boost": boost} if egg else {}))
            del g["clips"]
        by_vod[vid] = groups
    moments = [m for gs in by_vod.values() for m in gs]
    ms = _jload(os.path.join(STORIES, "missionscan.json"), {})
    for s in ms.get("spans") or []:   # a mission card read on screen: a moment at the mission's start
        vid = s.get("vod_id")
        if not vid:
            continue
        vods.setdefault(vid, {"streamer": s.get("streamer", ""), "created": None})
        moments.append({"vod": vid, "streamer": (s.get("streamer") or "").lower(), "t": float(s["start"]) + 20,
                        "game_id": ms.get("game_id"), "nsfw": False,
                        "a": s["start"], "b": s.get("end") or s["start"] + 120, "views": 0, "top_views": 0, "n_clips": 0,
                        "title": f"Mission: {s.get('mission')}", "titles": [], "mission": s.get("mission"),
                        "kind": "mission", "text": _norm(f"{s.get('mission')} mission"), "created": None})
    _IDX.update(sig=sig, moments=moments, vods=vods, gta6=ms.get("game_id"))
    return _IDX


_RIGHTS = {"key": None, "map": {}}


def rights_ok(streamer):
    """(ok, reason) for YouTube. Cached per streamer, but the cache resets when config/rights.json changes (or the
    day turns, records expire), so edits take effect without restarting panel.py."""
    try:
        import rights
        key = (os.path.getmtime(rights.CONFIG), time.strftime("%Y-%m-%d"))
    except Exception:
        key = None
    if key is None or _RIGHTS["key"] != key:
        _RIGHTS.update(key=key, map={})
    cache = _RIGHTS["map"]
    if streamer not in cache:
        try:
            import rights
            r = rights.check(streamer, "youtube", "Grand Theft Auto VI")
            cache[streamer] = (r["ok"], r["reason"])
        except Exception as e:
            cache[streamer] = (False, f"rights check failed: {e}")
    return cache[streamer]


def search(q="", streamer="", source="all", limit=40, include_unrighted=False, any_game=False):
    idx = index()
    words = _norm(q).split()
    made = made_offsets()
    rows = []
    for m in idx["moments"]:
        if streamer and m["streamer"] != streamer.lower():
            continue
        kind = m.get("kind", "viewer")
        if source != "all" and source != kind:
            continue
        if words and not all(w in m["text"] for w in words):
            continue
        if not any_game and idx.get("gta6") and m.get("game_id") != idx["gta6"]:
            continue   # VOD rollout (25 Nov): GTA 6 only unless asked
        if m.get("nsfw") and not words:
            continue
        ok, why = rights_ok(m["streamer"])
        if not ok and not include_unrighted:
            continue
        near = [st for t, st in made.get(m["vod"], []) if abs(t - m["t"]) < 120]
        rows.append({**{k: m.get(k) for k in ("vod", "streamer", "t", "views", "top_views", "n_clips", "title", "titles",
                                             "clip_url", "thumb", "created", "mission", "egg", "search_boost")},
                     "kind": kind, "rights_ok": ok, "rights": why, "made": near[0] if near else None,
                     "nsfw": bool(m.get("nsfw")),
                     "vod_url": f"https://www.twitch.tv/videos/{m['vod']}", "at": hms(m["t"])})
    # 30 Nov: a searched Easter egg / side quest named by the viewer clips ranks like gameplay.py: views x (1 + boost/10)
    # (no query: the biggest moments nobody has made yet)
    rows.sort(key=lambda r: (-(r["made"] is None), -(r["views"] or 0) * (1 + (r.get("search_boost") or 0) / 10)))
    return rows[:limit]


def suggestions(n=12):
    """Search ideas: missions with OCR spans + Studio/Topic Radar demand words that viewer clips also use."""
    idx = index()
    out = {}
    for m in idx["moments"]:
        for name in (m.get("mission"), m.get("egg")):   # 30 Nov: + boosted Easter eggs / side quests / cameos
            if name:
                out[name] = out.get(name, 0) + 1
    try:
        g6 = json.load(open(os.path.join(ROOT, "config", "search_terms.json")))["gta6"]
        weights, endings = g6.get("search_boost") or {}, set(g6.get("endings") or [])
    except Exception:
        weights, endings = {}, set()
    out = {k: v for k, v in out.items() if k not in endings}   # endings stay blocked (spoilers), never suggested
    ranked = sorted(out, key=lambda k: (-float(weights.get(k, 0)), -out[k]))
    return ranked[:n]


def hms(t):
    t = int(t)
    return f"{t // 3600}h{t % 3600 // 60:02d}m{t % 60:02d}s"


# ---------------------------------------------------------------- jobs

def jobs():
    return _jload(JOBS, [])


def _save(js):
    os.makedirs(STATE, exist_ok=True)
    tmp = JOBS + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(js, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, JOBS)


def _locked():
    import publish as P
    os.makedirs(STATE, exist_ok=True)
    return P.locked(JOBS)


FORMATS = ("", "feed_short", "easter_egg", "jank", "search_mission")  # "" = render_seam auto-routes (30 Nov)


def submit(vod, t, streamer, title="", note="", fmt="", search_target=None, source="panel"):
    """Queue one moment. Refused without a rights record (it could never be posted) or when already queued.
    fmt: render_seam.py --format preset for this job ('' = auto-route).
    search_target: a config search_desk target (lanes/search/searchdesk.py, 30 Nov): the titler leads with its phrase."""
    if fmt not in FORMATS:
        raise ValueError(f"unknown format {fmt!r} (one of {', '.join(f for f in FORMATS if f)})")
    ok, why = rights_ok(streamer)
    if not ok:
        raise ValueError(why)
    if not re.fullmatch(r"\d{6,12}", str(vod)):
        raise ValueError("bad VOD id")
    t = float(t)
    with _locked():
        js = jobs()
        if any(j["vod"] == vod and abs(j["t"] - t) < 60 and j["status"] in ("queued", "running") for j in js):
            raise ValueError("this moment is already queued")
        if sum(1 for j in js if j["status"] in ("queued", "running")) >= MAX_ACTIVE:
            raise ValueError(f"{MAX_ACTIVE} jobs already waiting: let them finish first")
        job = {"id": f"{vod}-{int(t)}-{int(time.time())}", "vod": vod, "t": t, "at": hms(t), "streamer": streamer.lower(),
               "title": title[:200], "note": note[:300], "format": fmt, "status": "queued", "created": time.time(),
               "stages": [], "source": source,
               **({"search_target": search_target} if search_target else {})}
        js.append(job)
        _save(js[-200:])
    start_worker()
    return job


def cancel(job_id):
    with _locked():
        js = jobs()
        for j in js:
            if j["id"] == job_id and j["status"] == "queued":
                j["status"], j["finished"] = "cancelled", time.time()
                _save(js)
                return True
    return False


def _update(job_id, **kw):
    with _locked():
        js = jobs()
        for j in js:
            if j["id"] == job_id:
                if "stage" in kw:
                    j.setdefault("stages", []).append({"t": time.time(), "text": kw.pop("stage")})
                j.update(kw)
        _save(js)


def worker_running():
    return subprocess.run(["pgrep", "-f", "pipeline/produce.py worker"], capture_output=True).returncode == 0


def start_worker():
    if worker_running():
        return False
    os.makedirs(STATE, exist_ok=True)
    lf = open(os.path.join(STATE, "worker.log"), "a")
    subprocess.Popen(["nice", "-n", "10", PY, os.path.join(HERE, "produce.py"), "worker"], cwd=ROOT, stdout=lf,
                     stderr=lf, start_new_session=True)
    return True


STAGE_RX = [   # vod.py log line -> stage shown in the panel
    (re.compile(r"category: (.*)"), "Looked up the stream: {0}"),
    (re.compile(r"\[\S+\] score (\d+) .*rendering"), "Downloaded the minutes, score {0}: rendering"),
    (re.compile(r"\[\S+\] ⏭  score (\d+)"), "Score {0}: below the floor"),
    (re.compile(r"context gate skipped it: (.*)"), "Context gate skipped it: {0}"),
    (re.compile(r"render failed: (.*)"), "Render failed: {0}"),
    (re.compile(r"download failed"), "Download failed"),
    (re.compile(r"✅ (\S+\.mp4)"), "Rendered: waiting for the 3 reviewers"),
]


def run_job(j):
    work = os.path.join(STATE, "events")
    os.makedirs(work, exist_ok=True)
    ev = os.path.join(work, f"{j['id']}.json")
    # same event shape as the gameplay lane: ratio 6 = "top moment" chat points, so the score floor rarely bites;
    # the owner picked it, the context gate + reviewers still judge it
    json.dump([{"t": j["t"], "type": "game", "lane": "produce", "ratio": 6.0, "msgs": 10, "react": 5, "z": 10,
                "chat_pts": 0, "bucket": "search_desk" if j.get("search_target") else "owner_pick",
                **({"search_target": j["search_target"]} if j.get("search_target") else {})}], open(ev, "w"))
    url = f"https://www.twitch.tv/videos/{j['vod']}"
    _update(j["id"], status="running", started=time.time(), stage="Started: downloading only these minutes")
    lf = os.path.join(STATE, f"{j['id']}.log")
    out = None
    with open(lf, "w") as fh:
        p = subprocess.Popen([PY, os.path.join(HERE, "vod.py"), url, "--events", ev, "--top", "1", "--min-score", "0", "--fresh",
                              "--streamer", j["streamer"]] + (["--format", j["format"]] if j.get("format") else [])
                             # 30 Nov: desk jobs are GTA 6 by construction; a VOD titled 'LOSING MY MIND' gave no category
                             + (["--category", "Grand Theft Auto VI"] if j.get("search_target") else []),
                             cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True)
        for ln in p.stdout:
            fh.write(ln)
            fh.flush()
            for rx, fmt in STAGE_RX:
                m = rx.search(ln)
                if m:
                    _update(j["id"], stage=fmt.format(*[g[:160] for g in m.groups()]))
                    if "✅" in ln:
                        out = m.group(1)
        rc = p.wait()
    if out and os.path.exists(out):
        _update(j["id"], status="done", file=out, finished=time.time())
    else:
        lines = open(lf, encoding="utf-8", errors="replace").read().strip().splitlines() or ["?"]
        # 30 Nov: a context-gate skip (talk / NSFW / cutscene / low score) is a verdict, not a crash: show it as
        # "skipped" with the gate's own reason instead of vod.py's last line ("done: 0 clips")
        gate = [m.group(1) for m in map(re.compile(r"context gate skipped it: (.*)").search, lines) if m]
        if rc == 0 and gate:
            why = re.sub(r"^skipped( by context gate)?:\s*", "", gate[-1])
            _update(j["id"], status="skipped", finished=time.time(), error=f"Context gate: {why[:200]}")
        else:
            _update(j["id"], status="failed", finished=time.time(), error=f"vod.py exit {rc}: {lines[-1][:200]}")
    try:
        os.remove(ev)
    except OSError:
        pass


def worker():
    log("produce worker up")
    while True:
        with _locked():
            js = jobs()
            nxt = next((j for j in js if j["status"] == "queued"), None)
        if not nxt:
            log("queue empty: worker exits")
            return
        log(f"job {nxt['id']}: {nxt['streamer']} {nxt['at']} {nxt['title'][:60]}")
        try:
            run_job(nxt)
        except Exception as e:
            _update(nxt["id"], status="failed", finished=time.time(), error=f"{type(e).__name__}: {e}")


def recover():
    """A job left 'running' by a worker that died (Mac slept, killed) goes back to the queue once."""
    if worker_running():
        return
    with _locked():
        js = jobs()
        for j in js:
            if j["status"] == "running":
                j["status"] = "queued" if not j.get("retried") else "failed"
                j["retried"] = True
        _save(js)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd")
    s = sub.add_parser("search")
    s.add_argument("q", nargs="?", default="")
    s.add_argument("--streamer", default="")
    s.add_argument("--all", action="store_true", help="include streamers without a rights record")
    sub.add_parser("jobs")
    sub.add_parser("worker")
    a = ap.parse_args()
    if a.cmd == "search":
        t = time.time()
        rows = search(a.q, a.streamer, include_unrighted=a.all)
        for r in rows[:25]:
            print(f"{r['views']:>7} {r['streamer']:<14} {r['vod']} {r['at']:>9} {'MADE ' + r['made'] if r['made'] else '':<10} {r['title'][:70]}")
        print(f"{len(rows)} results in {time.time() - t:.2f}s ({len(index()['moments'])} moments indexed)")
    elif a.cmd == "jobs":
        for j in jobs()[-20:]:
            print(j["status"], j["streamer"], j["at"], j.get("file") or j.get("error") or "", j["title"][:50])
    elif a.cmd == "worker":
        worker()
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
