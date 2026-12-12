"""Every video pipeline in one list, for the panel's Produce tab (2 Dec).

The lanes (lanes/*/lane.json) write their clips to a handful of shared logs, and one log can hold several kinds of
video (output/vod/clips.jsonl = story Shorts, jank, overflow, VOD catch-up, search desk, panel produce). This module
says which pipeline made each clip, whether its service is running, what it made lately, and where it went.

  .venv/bin/python pipeline/pipelines.py        print the summary (what the panel shows)
Read-only: starting/stopping a service is `./launch.sh start|stop <service>` (the panel's buttons call that).
"""
import json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import lanes  # noqa: E402

OUT = os.path.join(ROOT, "output")
LOOPDIR = os.path.join(OUT, "live", "loops")
DECISIONS = os.path.join(OUT, "youtube", "decisions")   # review.py archive_decision(): records of deleted clips

# key, label, lane, services that make it, log (relative), what it makes. Order = order shown.
PIPELINES = [
    ("live", "Live reactions", "streamer", ["live"], "output/live/clips.jsonl",
     "Clips cut from streams while they are live (chat + audio spikes, facecam split)"),
    ("overflow", "Overflow (viewer clips)", "streamer", ["overflow"], "output/vod/clips.jsonl",
     "Moments viewers clipped that the live cutter missed"),
    ("stories", "Story Shorts", "streamer", ["stories", "farm"], "output/vod/clips.jsonl",
     "Multi-scene story Shorts built from a streamer's VOD (farm = all day backlog)"),
    ("jank", "GTA 6 jank", "streamer", ["stories", "farm"], "output/vod/clips.jsonl",
     "Physics / NPC / glitch meme clips, gameplay only (*_jk.mp4)"),
    ("vod", "VOD catch-up", "streamer", ["vod"], "output/vod/clips.jsonl",
     "Missed streams cut from the VOD queue (output/vod/queue.txt)"),
    ("gameplay", "GTA 6 gameplay", "gta6-gameplay", ["gameplay"], "output/gameplay/clips.jsonl",
     "Scene reactions, gameplay problems, funny moments from any English GTA 6 VOD"),
    ("search", "Search desk", "search", ["searchdesk"], "output/vod/clips.jsonl",
     "Clips picked from what people search (Breakfast Run, glitches...), title leads with the phrase"),
    ("produce", "Produced from the panel", "", [], "output/vod/clips.jsonl",
     "Moments you pressed Produce on in this tab"),
    ("small", "Small streamers", "small-streamers", ["small"], "output/gameplay/small/clips.jsonl",
     "Game-only clips from smaller GTA 6 streamers you approved, streamer tagged"),
    ("casual", "Casual Shorts", "casual-shorts", ["casual-shorts"], "output/casual/clips.jsonl",
     "≤35 s music reactions and funny gameplay; music clips go to TikTok only"),
    ("ranking", "Daily 5-to-1 Ranking", "gta6-gameplay", ["ranking"], "output/ranking/clips.jsonl",
     "AI-ranked 5-to-1 countdown compilation of the craziest GTA 6 moments"),
]
# services that make no video themselves but feed or follow the pipelines above
HELPERS = [("missions", "Mission names (OCR)"), ("missionscan", "Mission hunter"), ("radar", "Topic Radar"),
           ("crsubmit", "Content Rewards desk"), ("review", "3-agent review"), ("cleanup", "Cleanup"),
           ("perf", "Real-views learner"), ("repost", "Repost / rescue")]


def kind_of(row, log):
    """Pipeline key of one clip-log row."""
    log = os.path.relpath(log, ROOT) if os.path.isabs(log) else log
    if log == "output/live/clips.jsonl":
        return "live"
    if log == "output/gameplay/clips.jsonl":
        return "gameplay"
    if log == "output/gameplay/small/clips.jsonl":
        return "small"
    if log == "output/casual/clips.jsonl":
        return "casual"
    if log == "output/ranking/clips.jsonl":
        return "ranking"
    ln = row.get("lane")
    if ln == "produce":
        return "search" if row.get("search_target") else "produce"
    if ln == "jank" or str(row.get("file", "")).endswith("_jk.mp4"):
        return "jank"
    if ln == "story" or row.get("source") == "vod_story":
        return "stories"
    if row.get("source") == "twitch_clip" and not row.get("vod"):
        return "overflow"
    return "vod"


def _alive(svc):
    try:
        os.kill(int(open(os.path.join(LOOPDIR, f"{svc}.pid")).read().strip()), 0)
        return True
    except (OSError, ValueError):
        return False


def service_state():
    """{service: {running, listed}}; listed = in the running launch's service list (the supervisor keeps it up)."""
    try:
        listed = set(open(os.path.join(LOOPDIR, "services")).read().split())
    except OSError:
        listed = set()
    names = {s for p in PIPELINES for s in p[3]} | {h[0] for h in helpers_list()}
    return {s: {"running": _alive(s), "listed": s in listed} for s in names}


def helpers_list():
    """HELPERS + any service a lane declares that no pipeline above claims (a new lane service shows up by itself)."""
    known = {s for p in PIPELINES for s in p[3]} | {h[0] for h in HELPERS}
    extra = [(s, f"{s} ({m['name']})") for m in lanes.all_lanes().values() for s in m.get("services", {})
             if s not in known]
    return HELPERS + extra


def _read(log):
    p = os.path.join(ROOT, log)
    out = []
    try:
        for ln in open(p, encoding="utf-8"):
            try:
                out.append(json.loads(ln))
            except ValueError:
                pass
    except OSError:
        pass
    return out


def archived(f):
    """Decision record of a clip: beside it while it exists, else review.py's archive copy."""
    base = os.path.splitext(f)[0]
    for p in (base + ".decision.json",
              os.path.join(DECISIONS, os.path.relpath(base, ROOT).replace("/", "_") + ".json")):
        try:
            return json.load(open(p, encoding="utf-8"))
        except (OSError, ValueError):
            continue
    return {}


def _when(row, f, rec):
    for t in (row.get("ready"), rec.get("updated")):
        if isinstance(t, (int, float)) and t > 1e9:
            return t
    try:
        return os.path.getmtime(f)
    except OSError:
        return None


def collect():
    """Rows of every log, newest first, one per file: [(key, row, when, exists)]."""
    seen, rows = set(), []
    for log in sorted({p[4] for p in PIPELINES}):
        for r in _read(log):
            f = r.get("file")
            if not f or r.get("skipped") or f in seen:
                continue
            seen.add(f)
            rows.append((kind_of(r, log), r, f))
    return rows


def summary(posted=None, per_pipeline=8):
    """{pipelines: [...], helpers: [...], videos: [...]} for the panel. posted = {file: [{where, url}]}."""
    posted = posted or {}
    lanes_all = lanes.all_lanes()
    svc = service_state()
    now = time.time()
    stats = {p[0]: {"total": 0, "on_disk": 0, "d1": 0, "d7": 0, "posted": 0, "last": None} for p in PIPELINES}
    recent = {p[0]: [] for p in PIPELINES}
    for key, r, f in collect():
        exists = os.path.exists(f)
        st = stats[key]
        st["total"] += 1
        st["on_disk"] += exists
        st["posted"] += f in posted
        recent[key].append((r, f, exists))
    videos = []
    for key, lst in recent.items():
        dated = []
        for r, f, exists in lst:
            rec = archived(f) if exists or os.path.exists(os.path.join(DECISIONS, os.path.relpath(
                    os.path.splitext(f)[0], ROOT).replace("/", "_") + ".json")) else {}
            dated.append((_when(r, f, rec), r, f, exists, rec))
        dated.sort(key=lambda x: x[0] or 0, reverse=True)
        st = stats[key]
        for t, *_ in dated:
            if t:
                st["last"] = max(st["last"] or 0, t)
                st["d1"] += now - t < 86400
                st["d7"] += now - t < 7 * 86400
        for t, r, f, exists, rec in dated[:per_pipeline]:
            videos.append(video(key, r, f, exists, rec, t, posted))
    out = []
    for key, label, lane, services, log, what in PIPELINES:
        m = lanes_all.get(lane) or {}
        out.append({"key": key, "label": label, "lane": lane, "what": what, "log": log,
                    "lane_default": bool(m.get("default")) if lane else None,
                    "services": [{"name": s, **svc.get(s, {})} for s in services], **stats[key]})
    helpers = [{"name": s, "label": lbl, **svc.get(s, {})} for s, lbl in helpers_list()]
    videos.sort(key=lambda v: v["when"] or 0, reverse=True)
    return {"pipelines": out, "helpers": helpers, "videos": videos}


REVIEW_WORD = {"approve": "approved", "hold": "held for you", "reject": "rejected", "repair": "being repaired",
               "error": "reviewer error"}


def video(key, r, f, exists, rec, when, posted):
    meta, rv = rec.get("metadata") or {}, rec.get("review") or {}
    side = {}
    if exists:
        try:
            for ln in open(os.path.splitext(f)[0] + ".txt", encoding="utf-8"):
                k, _, v = ln.partition(":")
                if k.strip().isupper() and v:
                    side.setdefault(k.strip(), v.strip())
        except OSError:
            pass
    disp = rv.get("disposition")
    p = posted.get(f, [])
    out = {"pipeline": key, "file": f, "exists": exists, "when": when,
           "streamer": r.get("channel") or r.get("streamer") or "", "at": r.get("at") or "", "vod": r.get("vod") or "",
           "title": side.get("TITLE") or meta.get("title") or "", "banner": side.get("BANNER") or meta.get("banner")
           or r.get("hook") or "", "format": rec.get("format") or "",
           "duration": (rec.get("final") or {}).get("duration"),
           "review": {"status": disp or ("pending" if exists else "none"),
                      "label": REVIEW_WORD.get(disp, "running" if exists else "no record"),
                      "score": rv.get("score"), "reason": (rv.get("reason") or "")[:300]},
           "posted": p}
    if not exists:
        out["gone"] = ("posted, local file cleaned up" if p else "rejected, file deleted" if disp == "reject" else
                       "held and not approved in time, file deleted" if disp in ("hold", "error") else "file deleted")
    return out


if __name__ == "__main__":
    s = summary()
    for p in s["pipelines"]:
        run = ", ".join(f"{x['name']}:{'on' if x.get('running') else 'off'}" for x in p["services"]) or "manual"
        last = time.strftime("%d %b %H:%M", time.localtime(p["last"])) if p["last"] else "never"
        print(f"{p['label']:26} {run:28} made {p['total']:5}  7d {p['d7']:4}  on disk {p['on_disk']:4}  last {last}")
    print("helpers:", ", ".join(f"{h['name']}:{'on' if h.get('running') else 'off'}" for h in s["helpers"]))
