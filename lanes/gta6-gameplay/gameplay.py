#!/usr/bin/env python3
"""GTA 6 gameplay lane: clips about the GAME, from many players, now that everyone has it.

What it is for (owner, 26 Nov): how a scene/mission looked and how other players reacted to it, gameplay problems
(stuck points, bugs, mechanics people search for), funny and relatable moments. Buckets + weights live in
lanes/gta6-gameplay/config.json ("gameplay"). Footage: any English GTA 6 VOD on Twitch (not only the streamer
watchlist; that is the streamer lane), limited to streamers with a valid rights record unless rights_only is off.

How a VOD is cut (27 Nov):
  1. the VOD's VIEWER CLIPS (Helix, vod_offset) are the moment signal: viewers clip what was worth seeing, and their
     clip titles say what it was ("bro is stuck", "LMAOOO the physics", "Lucia cutscene reaction")
  2. each clip title -> bucket by regex; titles no regex knows go to the text model in one batch per VOD
  3. clips within cluster_s of each other = one moment; views decide its strength, the top clip its bucket + anchor
  4. per-bucket quotas (weights x per_vod), minus moments the streamer lane already used (overflow clip ids,
     story contexts of the same VOD)
  5. pipeline/vod.py --events renders them like any VOD moment (download only those minutes, audio score,
     render_seam, context gate) into output/gameplay/<vod>/; rows carry bucket + lane. Review, rights gate and
     posting pick them up from output/gameplay/clips.jsonl (lane.json clip_logs); publish.is_vod = backlog slots.
  Scene names in titles come from the shared titler (missionwatch reads the mission card back from the VOD).

  .venv/bin/python lanes/gta6-gameplay/gameplay.py sources [--dry]         find GTA 6 VODs -> output/gameplay/sources.jsonl
  .venv/bin/python lanes/gta6-gameplay/gameplay.py plan [VOD_ID]           moments + buckets of a VOD, nothing rendered
  .venv/bin/python lanes/gta6-gameplay/gameplay.py cut [VOD_ID] [--top N]  render the next queued VOD (or this one)
  .venv/bin/python lanes/gta6-gameplay/gameplay.py status                  queue, buffer, config
  .venv/bin/python lanes/gta6-gameplay/gameplay.py watch                   service: sources every every_h, cut while buffer < buffer
"""
import argparse, datetime as dt, json, math, os, re, subprocess, sys, time

LANE_DIR = os.path.dirname(os.path.abspath(__file__))
HERE = os.path.join(os.path.dirname(os.path.dirname(LANE_DIR)), "pipeline")   # shared engine
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
os.environ.setdefault("CLIP_LANE", "gta6-gameplay")   # also when run by hand: clipcfg/topic read this lane's overlays

import clipcfg, lanes  # noqa: E402

LANE = "gta6-gameplay"
PY = os.path.join(ROOT, ".venv", "bin", "python")
OUT = os.path.join(ROOT, "output", "gameplay")
SOURCES = os.path.join(OUT, "sources.jsonl")
LOG = os.path.join(OUT, "clips.jsonl")   # vod.py --out output/gameplay writes here; lane.json clip_logs
CATEGORY = "Grand Theft Auto VI"

# Viewer clip titles -> bucket. First match wins, in this order (a stuck-and-laughing clip is a problem clip).
BUCKET_RX = {
    "gameplay_problem": re.compile(
        r"\b(stuck|bug(ged|gy)?|glitch(ed|y)?|soft ?lock|broke(n)?|crash(ed)?|how (do|to|did)|where (do|is|are)|wrong "
        r"(way|car|turn)|lost\b|can'?t (find|get|beat)|skill issue|again|retr(y|ies)|restart|checkpoint|fail(ed|s)?|"
        r"mission failed|wasted|attempt|tries|hard(est)?|impossible|rage|tutorial|hint|missed)\b", re.I),
    # 27 Nov (owner): mission GAMEPLAY + his reaction only. Cutscene / story / ending words moved to SPOILER (skip);
    # 29 Nov: trailer-recognition titles come back via TRAILER/nostalgia_title (cutscene_reactions, manual hold).
    # Rockstar takes down endings, isolated cinematics and story reveals (RULES.md section 6), owner keeps them blocked.
    "scene_reaction": re.compile(
        r"\b(mission|heist|robbery|lucia|jason|cal\b|boobie|brian|raul|chills|goosebumps|emotional|shock(ed)?|"
        r"reaction|reacts?|no way|holy|first time|trailer)\b", re.I),
    "relatable": re.compile(
        r"\b(literally me|relatable|every(one|body)|we all|same|me too|real|every time|this is me|me fr|happened to "
        r"me|classic|always|typical|of course|why does|why do)\b", re.I),
    "funny": re.compile(
        r"lmf?ao+|lo+l+\b|kekw|omegalul|lulw?\b|icant|💀|😂|🤣|\bha(ha)+|\bdead\b|\bbro\b|physics|ragdoll|npc|"
        r"chaos|wtf|bruh|cooked|crazy|insane|funniest|hilarious|ridiculous|flew|flying|yeet", re.I),
}
NSFW = re.compile(r"\b(strip(per|club| club)?|nude|naked|boobs|tits|sex|porn|hooker|onlyfans|thirst)\b", re.I)
# Same idea as the streamer farm's SPOILER (lanes/streamer/vodstory.py): endings, deaths, reveals are never cut.
SPOILER = re.compile(r"\b(end(ing|ings|ed)?|final(e| mission| boss)|credits|last mission|beat(s|ing)? (the )?(game|gta)|"
                     r"dies|death of|betray(s|ed|al)?|plot|twist|reveal(ed|s)?|spoilers?)\b", re.I)
# Cutscene words: skipped, unless the viewer title says he recognized a trailer scene (nostalgia) and the owner's
# cutscene_reactions switch is on (29 Nov). Those land in scene_reaction; moment.py + rights.py keep them on hold.
CUTSCENE = re.compile(r"\b(cutscenes?|cinematics?|cinema|story)\b", re.I)
TRAILER = re.compile(r"\b(trailer( ?[12])?|nostalgi\w*|chills|goosebumps|been waiting|years for this|childhood|"
                     r"tommy vercetti|the og|recreat\w*)\b", re.I)


def cutscene_reactions_on():
    return bool((clipcfg.get("cutscene_reactions") or {}).get("enabled", False))


def nostalgia_title(t):
    return bool(t and TRAILER.search(t) and not SPOILER.search(t) and not NSFW.search(t) and cutscene_reactions_on())


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def cfg():
    return clipcfg.get("gameplay")


def inputs():
    return lanes.lane(LANE).get("inputs", {})


def read_jsonl(p):
    out = []
    try:
        for l in open(p, encoding="utf-8"):
            try:
                out.append(json.loads(l))
            except ValueError:
                pass
    except OSError:
        pass
    return out


def queued():
    """VOD id -> latest row (state: queued | cutting | done | failed | empty)."""
    out = {}
    for r in read_jsonl(SOURCES):
        out[r["id"]] = {**out.get(r["id"], {}), **r}
    return out


def set_state(vid, **kw):
    os.makedirs(OUT, exist_ok=True)
    with open(SOURCES, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"id": vid, **kw, "at": time.strftime("%Y-%m-%d %H:%M")}, ensure_ascii=False) + "\n")


_GID = {}


def game_id(h):
    if "id" not in _GID:
        g = h.get("games", name=inputs().get("twitch_category", CATEGORY))["data"]
        if not g:
            raise RuntimeError(f"Twitch has no category {inputs().get('twitch_category')!r}")
        _GID["id"] = g[0]["id"]
    return _GID["id"]


def postable(login, c):
    """Rights gate (default-deny) decides posting; rights_only skips streamers we could never post anyway."""
    if not c.get("rights_only", True):
        return True
    import rights
    return rights.check(login, "youtube", CATEGORY).get("ok", False)


# ── 1. sources ──────────────────────────────────────────────────────────────────────────────────────────────────

def find_sources(h, c, inp):
    """Most-viewed recent GTA 6 archives in the configured languages, minus blocked/unpostable streamers, tiny VODs."""
    blocked = {b.lower() for b in inp.get("blocked", [])}
    out = []
    for lang in inp.get("languages", ["en"]):
        r = h.get("videos", game_id=game_id(h), type="archive", sort="views", period=c.get("period", "week"),
                  language=lang, first=100)["data"]
        out += [v for v in r if v["user_login"].lower() not in blocked and v.get("view_count", 0) >= c.get("min_views", 0)]
    for login in inp.get("extra_logins", []):
        ids = h.user_ids([login])
        if ids:
            out += h.get("videos", user_id=ids[login.lower()], type="archive", first=5)["data"]
    ok = {}
    out = [v for v in out if ok.setdefault(v["user_login"], postable(v["user_login"], c))]
    return sorted(out, key=lambda v: -v.get("view_count", 0))


def cmd_sources(dry=False):
    from twitch_api import Helix
    c, have = cfg(), queued()
    new = [v for v in find_sources(Helix(), c, inputs()) if v["id"] not in have][: c.get("per_pass", 20)]
    for v in new:
        log(f"{'(dry) ' if dry else ''}+ {v['user_login']:<18} {v['view_count']:>9,} views  {v['duration']:>9}  {v['title'][:60]}")
    if not dry:
        for v in new:
            set_state(v["id"], url=v["url"], streamer=v["user_login"], user_id=v["user_id"], title=v["title"],
                      views=v["view_count"], duration=v["duration"], created_at=v["created_at"],
                      lang=v.get("language"), state="queued")
    log(f"{len(new)} new GTA 6 VODs {'found' if dry else 'queued'} ({len(have) + (0 if dry else len(new))} in queue)")
    return new


# ── 2. moments of one VOD ───────────────────────────────────────────────────────────────────────────────────────

def vod_clips(h, src):
    """Every viewer clip of this VOD made while GTA 6 was on (cached: Helix lists are flaky for fresh VODs)."""
    work = os.path.join(OUT, src["id"])
    cache = os.path.join(work, "viewer_clips.json")
    seen = {c["id"]: c for c in (json.load(open(cache)) if os.path.exists(cache) else [])}
    cur = None
    ended_at = None
    try:
        t0 = dt.datetime.fromisoformat(src["created_at"].replace("Z", "+00:00"))
        dur_s = sum(int(n) * {"h": 3600, "m": 60, "s": 1}[u] for n, u in re.findall(r"(\d+)([hms])", str(src.get("duration") or "")))
        ended_at = (t0 + dt.timedelta(seconds=dur_s + 48 * 3600)).strftime("%Y-%m-%dT%H:%M:%SZ")
    except Exception:
        pass
    for _ in range(10):   # <= 1000 clips
        q = dict(broadcaster_id=src["user_id"], started_at=src["created_at"], first=100)
        if ended_at:
            q["ended_at"] = ended_at
        if cur:
            q["after"] = cur
        try:
            r = h.get("clips", **q)
        except Exception as e:
            log(f"clip list failed ({e}); using {len(seen)} cached")
            break
        seen.update({c["id"]: c for c in r["data"] if c.get("video_id") == src["id"] and c.get("vod_offset") is not None})
        cur = (r.get("pagination") or {}).get("cursor")
        if not cur:
            break
    os.makedirs(work, exist_ok=True)
    json.dump(list(seen.values()), open(cache, "w"))
    gid = game_id(h)
    return [c for c in seen.values() if c.get("game_id") == gid]


def classify(clips, use_llm=True):
    """clip id -> bucket | 'skip'. Regex on the viewer's title first, the text model for the rest (one call)."""
    out, rest = {}, []
    # 27 Nov test on 66K cached clips: Twitch pre-fills a clip's title with the STREAM title ('[DROPS] GTA 6 IS FINALLY
    # HERE! MY FIRST TIME...', '...BEST ENDING 100%...'). A title shared by 3+ clips of one VOD says nothing about the
    # moment: skip it (no bucket, no spoiler guess), the viewer-titled clips of the moment still count.
    seen = {}
    for c in clips:
        k = (c.get("video_id"), " ".join((c.get("title") or "").lower().split()))
        seen[k] = seen.get(k, 0) + 1
    for c in clips:
        t = c.get("title") or ""
        if seen[(c.get("video_id"), " ".join(t.lower().split()))] >= 3:
            out[c["id"]] = "skip"
            continue
        if "scene_reaction" in BUCKET_RX and nostalgia_title(t):  # 29 Nov: trailer-scene recognition = scene_reaction, even inside a cutscene
            out[c["id"]] = "scene_reaction"
            continue
        if NSFW.search(t) or SPOILER.search(t) or CUTSCENE.search(t):
            out[c["id"]] = "skip"
            continue
        if "scene_reaction" in BUCKET_RX and mission_of(t):   # a searched GTA 6 mission named by the viewer (pipeline/missionhunt.py rules)
            out[c["id"]] = "scene_reaction"
            continue
        b = next((k for k, rx in BUCKET_RX.items() if rx.search(t)), None)
        if b:
            out[c["id"]] = b
        else:
            rest.append(c)
    if rest and use_llm:
        rest = sorted(rest, key=lambda c: -c["view_count"])[:80]
        lines = "\n".join(f"{i}. {c['title'][:90]}" for i, c in enumerate(rest))
        prompt = ("Viewers clipped these moments from a GTA 6 livestream. Sort each clip TITLE into one bucket:\n"
                  "scene_reaction = a mission he is PLAYING (robbery, heist, chase) and his reaction to it\n"
                  "gameplay_problem = stuck, bug, glitch, failing a mission, can't figure out a mechanic\n"
                  "funny = chaos, physics, NPCs, fails that are funny\n"
                  "relatable = something every player does or feels\n"
                  "skip = a cutscene, the story, the ending or a plot reveal (we never post those); not about the "
                  "game (chat talk, donations, IRL, sexual content); or no idea\n"
                  "Answer ONLY a JSON object {\"<number>\": \"<bucket>\", ...}.\n\n" + lines)
        try:
            import llm
            txt, _ = llm.ask(prompt, ok=lambda o: "{" in o)
            ans = json.loads(re.search(r"\{.*\}", txt, re.S).group(0))
            for k, v in ans.items():
                if k.strip().isdigit() and int(k) < len(rest) and v in (*BUCKET_RX, "skip"):
                    out[rest[int(k)]["id"]] = v
        except Exception as e:
            log(f"title classifier failed ({e}); unmatched titles skipped")
    return out


def mission_of(title):
    """The GTA 6 mission a viewer clip title names -> {'term', 'boost', ...} or {} (pipeline/missionhunt.py)."""
    try:
        import missionhunt, searchname
        hit = missionhunt.match(title or "", CATEGORY)
        return {**hit, "boost": searchname.boost(hit["term"], CATEGORY)} if hit else {}
    except Exception:
        return {}


def mission_at(vid, t):
    """The mission card the OCR hunter read before VOD second t (pipeline/missionscan.py) -> {'term','boost'} or {}."""
    try:
        import missionscan
        pts, term = missionscan.boost_at(vid, t)
        return {"term": term, "kind": "mission", "source": "card", "boost": pts} if term else {}
    except Exception:
        return {}


def radar_of(title):
    """Human-approved Topic Radar boost for a viewer clip title (pipeline/topicradar.py) -> {'ids','boost',...} or {}.
    Selection aid only: needs 2+ anchor words of an ACTIVE topic, never writes a title or claim."""
    try:
        import topicradar
        return topicradar.boost_for(title or "", CATEGORY)
    except Exception:
        return {}


def used_elsewhere(vid):
    """What the streamer lane already made of this VOD: overflow clip ids, story context offsets (seconds)."""
    ids, offs = set(), []
    for r in read_jsonl(os.path.join(ROOT, "output", "vod", "clips.jsonl")):
        if r.get("clip_id"):
            ids.add(r["clip_id"])
        if vid in (r.get("vod") or ""):
            m = re.search(r"(?:^|_)(\d+)h(\d+)m", r.get("at") or "")
            if m:
                offs.append(int(m.group(1)) * 3600 + int(m.group(2)) * 60)
    return ids, offs


def moments(clips, buckets, c, vid=""):
    """Cluster clips into moments; strength from views, bucket + anchor from the moment's most-viewed clip."""
    gap = float(c.get("cluster_s", 45))
    floor = int(c.get("min_clip_views", 20))
    clips = sorted([x for x in clips if buckets.get(x["id"], "skip") != "skip" and x["view_count"] >= floor],
                   key=lambda x: x["vod_offset"])
    groups = []
    for x in clips:
        a, b = x["vod_offset"], x["vod_offset"] + x["duration"]
        if groups and a - groups[-1]["b"] <= gap:
            groups[-1]["clips"].append(x)
            groups[-1]["b"] = max(groups[-1]["b"], b)
        else:
            groups.append({"a": a, "b": b, "clips": [x]})
    ids, offs = used_elsewhere(vid)
    top_views = max([max(y["view_count"] for y in g["clips"]) for g in groups] or [1])
    out = []
    for g in groups:
        top = max(g["clips"], key=lambda y: y["view_count"])
        if any(y["id"] in ids for y in g["clips"]):
            continue
        t = top["vod_offset"] + top["duration"] - 3   # a viewer clips right AFTER the moment: payoff ~ clip end
        if any(abs(t - o) < 300 for o in offs):
            continue
        views = sum(y["view_count"] for y in g["clips"])
        # log scale (27 Nov test: sqrt of views/top gave a 114-view clip 12 points next to a 6.7k-view top clip,
        # so only the VOD's single biggest moment could ever clear min_score)
        rel = math.log1p(top["view_count"]) / math.log1p(top_views)
        rx_b = BUCKET_RX.get(buckets[top["id"]])
        regex_hit = bool(rx_b and rx_b.search(top["title"] or ""))
        # 27 Nov: a searched mission named by any viewer clip of the moment -> its search_boost (Breakfast Run +15):
        # ratio +0.1 per point (~+1 score point each, vod.py), and it ranks ahead of equal-view moments
        ms = max((mission_of(y["title"]) for y in g["clips"]), key=lambda h: h.get("boost", 0) if h else -1, default={})
        # 27 Nov: the OCR mission hunter (pipeline/missionscan.py) read the mission card on screen. The card is the
        # stronger evidence: it wins ties and any lower-boost title match (same rule as vodstory.search_boost)
        card = mission_at(vid, t)
        if card and (not ms or card.get("boost", 0) >= ms.get("boost", 0)):
            ms = card
        boost = (ms or {}).get("boost", 0)
        # 27 Nov: Topic Radar (pipeline/topicradar.py): an owner-approved demand topic named by a viewer clip of the
        # moment adds its bounded boost (max_boost, default 10 -> ratio +1) on top; ranking only, gates unchanged
        tr = max((radar_of(y["title"]) for y in g["clips"]), key=lambda h: h.get("boost", 0) if h else -1, default={})
        boost += (tr or {}).get("boost", 0)
        # 29 Nov (owner): a viewer said he recognized a trailer scene (nostalgia reaction) -> cutscene_reactions.boost
        nost = any(nostalgia_title(y["title"]) for y in g["clips"])
        if nost:
            boost += float((clipcfg.get("cutscene_reactions") or {}).get("boost", 10))
        m = {"t": round(t, 1), "type": "game", "bucket": buckets[top["id"]], "lane": LANE,
             # vod.py's score = chat points (from these) + audio. ratio 1.5 -> 0 pts, 6 -> 45 (top clip of the VOD)
             "ratio": round(1.5 + 4.5 * rel + boost / 10, 2), "msgs": 10, "react": 5 if regex_hit or ms or tr or nost else 2,
             "z": round(rel * 10, 1), "chat_pts": 0, "views": views, "n_clips": len(g["clips"]),
             "clip_id": top["id"], "clip_title": top["title"]}
        if ms or tr or nost:
            m.update(search_boost=boost)
        if nost:
            m.update(nostalgia=True)
        if ms:
            m.update(mission=ms["term"])
        if tr:
            m.update(topic_radar={k: tr[k] for k in ("ids", "boost", "theme", "matched")})
        out.append(m)
    return sorted(out, key=lambda m: -(m["views"] * (1 + m.get("search_boost", 0) / 10)))


def pick(ms, c, n):
    """Per-bucket quota (weight x n, at least 1 for weighted buckets), interleaved so every bucket gets a turn;
    2x candidates each, because the context gate / score floor drop some."""
    w = {k: v.get("weight", 0) for k, v in c.get("buckets", {}).items() if not k.startswith("_")}
    per = {k: max(1, round(v * n)) * 2 for k, v in w.items() if v > 0}
    lists = {k: [m for m in ms if m["bucket"] == k][: per.get(k, 0)] for k in w}
    order = sorted(lists, key=lambda k: -w[k])
    out = []
    while any(lists.values()):
        for k in order:
            if lists[k]:
                out.append(lists[k].pop(0))
    return out


def plan(src, c=None, h=None):
    from twitch_api import Helix
    c, h = c or cfg(), h or Helix()
    clips = vod_clips(h, src)
    b = classify(clips, c.get("llm_classify", True))
    ms = moments(clips, b, c, src["id"])
    return clips, b, ms, pick(ms, c, int(c.get("per_vod", 6)))


def hms(t):
    return f"{int(t // 3600)}h{int(t % 3600 // 60):02d}m{int(t % 60):02d}s"


def cmd_plan(vid=None):
    q = queued()
    src = q.get(vid) if vid else next((r for r in q.values() if r.get("state") == "queued"), None)
    if not src:
        sys.exit("nothing queued (run: gameplay.py sources)" if not vid else f"{vid} is not in the queue")
    clips, b, ms, picked = plan(src)
    n = {k: sum(1 for v in b.values() if v == k) for k in (*BUCKET_RX, "skip")}
    print(f"{src['streamer']} · {src['title'][:70]}\n{len(clips)} viewer clips · " + " · ".join(f"{k} {v}" for k, v in n.items()))
    print(f"{len(ms)} moments, {len(picked)} picked:")
    for m in picked:
        print(f"  {hms(m['t'])}  {m['bucket']:<17} {m['views']:>6} views {m['n_clips']:>2} clips  {m['clip_title'][:60]}")


# ── 3. cut ──────────────────────────────────────────────────────────────────────────────────────────────────────

def cut(src, top=None):
    c = cfg()
    top = top or int(c.get("per_vod", 6))
    set_state(src["id"], state="cutting")
    try:
        clips, _, ms, picked = plan(src, c)
    except Exception as e:
        set_state(src["id"], state="failed", why=f"plan: {e}")
        log(f"[{src['streamer']}] plan failed: {e}")
        return 0
    if not picked:
        set_state(src["id"], state="empty", why=f"{len(clips)} viewer clips, no usable moment")
        log(f"[{src['streamer']}] {src['id']}: {len(clips)} viewer clips, nothing to cut")
        return 0
    work = os.path.join(OUT, src["id"])
    ev = os.path.join(work, "events.json")
    json.dump(picked, open(ev, "w"), indent=1, ensure_ascii=False)
    log(f"[{src['streamer']}] {src['id']}: {len(picked)} moments ({', '.join(sorted({m['bucket'] for m in picked}))}) → rendering up to {top}")
    before = len(read_jsonl(LOG))
    r = subprocess.run(["nice", "-n", "15", PY, os.path.join(HERE, "vod.py"), src["url"], "--events", ev,
                        "--streamer", src["streamer"], "--top", str(top), "--min-score", str(c.get("min_score", 35)),
                        "--category", CATEGORY, "--out", OUT], env={**os.environ, "CLIP_LANE": LANE})
    made = len(read_jsonl(LOG)) - before
    set_state(src["id"], state="done" if r.returncode == 0 else "failed", clips=made,
              **({} if r.returncode == 0 else {"why": f"vod.py exit {r.returncode}"}))
    log(f"[{src['streamer']}] {src['id']}: {made} clips{'' if r.returncode == 0 else f' (vod.py exit {r.returncode})'}")
    return made


def buffer_count():
    """Gameplay clips waiting to be posted: rendered < 60 h ago, not posted on EN, not failed in review."""
    try:
        import publish
        done, failed = set(publish.posted()), publish.review_failed()
    except Exception:
        done, failed = set(), set()
    return sum(1 for r in read_jsonl(LOG) if (f := r.get("file")) and os.path.exists(f) and f not in done
               and f not in failed and time.time() - os.path.getmtime(f) < 60 * 3600)


def next_queued():
    q = [r for r in queued().values() if r.get("state") == "queued"]
    return max(q, key=lambda r: r.get("views", 0)) if q else None


def cmd_cut(vid=None, top=None):
    src = queued().get(vid) if vid else next_queued()
    if not src:
        sys.exit("nothing queued (run: gameplay.py sources)" if not vid else f"{vid} is not in the queue")
    cut(src, top)


def cmd_status():
    c, q = cfg(), queued()
    st = {}
    for r in q.values():
        st[r.get("state", "?")] = st.get(r.get("state", "?"), 0) + 1
    clips = read_jsonl(LOG)
    print(f"lane      {LANE}  (CLIP_LANE={os.environ.get('CLIP_LANE')})")
    print(f"sources   {len(q)} VODs  " + " · ".join(f"{k} {v}" for k, v in sorted(st.items())))
    print(f"clips     {len(clips)} rendered · buffer {buffer_count()}/{c.get('buffer', 12)} waiting to post")
    by = {}
    for r in clips:
        by[r.get("bucket", "?")] = by.get(r.get("bucket", "?"), 0) + 1
    if by:
        print("          " + " · ".join(f"{k} {v}" for k, v in sorted(by.items())))
    print(f"discovery period={c.get('period')} min_views={c.get('min_views')} per_pass={c.get('per_pass')} "
          f"every {c.get('every_h')} h · rights_only={c.get('rights_only', True)}")
    for k, b in c.get("buckets", {}).items():
        if not k.startswith("_"):
            print(f"bucket    {k:<17} {b.get('weight', 0):.0%}  {b.get('what', '')}")


def cmd_watch():
    c = cfg()
    log(f"{LANE} lane on: sources every {c.get('every_h', 6)} h, cutting while buffer < {c.get('buffer', 12)}")
    last_src = 0.0
    while True:
        c = cfg()
        if time.time() - last_src >= float(c.get("every_h", 6)) * 3600:
            try:
                cmd_sources()
            except Exception as e:   # network / Twitch hiccups must not kill the service
                log(f"sources failed: {e}")
            last_src = time.time()
        src = next_queued() if buffer_count() < int(c.get("buffer", 12)) else None
        if src:
            try:
                cut(src)
            except Exception as e:
                set_state(src["id"], state="failed", why=str(e)[:200])
                log(f"cut failed: {e}")
            continue
        time.sleep(20 * 60)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["sources", "plan", "cut", "status", "watch"])
    ap.add_argument("vod", nargs="?", help="plan/cut: a queued VOD id (default: the most-viewed queued one)")
    ap.add_argument("--dry", action="store_true", help="sources: list, do not queue")
    ap.add_argument("--top", type=int, help="cut: max clips to render (default gameplay.per_vod)")
    a = ap.parse_args()
    {"sources": lambda: cmd_sources(a.dry), "plan": lambda: cmd_plan(a.vod), "cut": lambda: cmd_cut(a.vod, a.top),
     "status": cmd_status, "watch": cmd_watch}[a.cmd]()


if __name__ == "__main__":
    main()
