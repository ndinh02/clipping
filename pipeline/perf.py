#!/usr/bin/env python3
"""Performance learner (24 Nov): which posted clips actually earn views, why, and what the pipeline should change.

  .venv/bin/python pipeline/perf.py collect        # pull real numbers: YouTube (every account) + Instagram
  .venv/bin/python pipeline/perf.py analyze        # winners vs dead posts per feature -> lessons + research/PERFORMANCE.md
  .venv/bin/python pipeline/perf.py analyze --explain   # + the cheap LLM (llm.py) explains why winners won
  .venv/bin/python pipeline/perf.py lessons        # list lesson proposals and their evidence
  .venv/bin/python pipeline/perf.py enable ID      # apply a lesson (live: clipcfg re-reads it, no restart)
  .venv/bin/python pipeline/perf.py disable ID
  .venv/bin/python pipeline/perf.py watch          # launch.sh service "perf": collect + analyze every perf.every_h

The loop: real views (not pipeline scores) are the ground truth. Every post is joined with what the pipeline knew when
it made the clip (streamer, source, score, moment kind, length, posting hour, how crowded the upload slot was, title
shape, cold-open tease). Only SETTLED posts count (older than perf.settle_h): a Short's views mostly land in day 1-2.
  hit  = views >= perf.hit_views          dead = views <= perf.dead_views
For each feature bucket with enough posts: n, hit rate, median views, lift over the channel's own average.

SAFE LEARNING (same rule as learn.py): a lesson is a PROPOSAL with its evidence. Nothing changes until the owner
enables it (panel 📊 tab or `perf.py enable ID`), or perf.auto_enable is on and the evidence clears perf.auto_min_n.
Lessons that change behaviour map to real knobs only:
  - clip length cap          -> boundary.final_max_extended
  - per-streamer score bar   -> perf.streamer_adjust {streamer: +/- points}  (live.py adds it to --min-score)
  - posting window (CET)     -> posting.window  (publish.py)
  - title examples           -> perf.title_examples (titler.py shows the channel's own winning titles as shape examples)
Everything else (blocked / age-restricted videos, crowding, LLM ideas) is ADVICE: shown, never applied.
Enabled patches live in output/perf/applied.json; clipcfg.py merges it over config/clipping.json.
"""
import argparse, glob, hashlib, json, os, re, statistics, sys, time
from datetime import datetime, timezone, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)
STATE = os.path.join(ROOT, "output", "perf")
STATS = os.path.join(STATE, "stats.json")          # latest numbers per post
SNAPS = os.path.join(STATE, "snapshots.jsonl")     # time series (views at age), one line per post per collect
REPORT = os.path.join(STATE, "report.json")
LESSONS = os.path.join(STATE, "lessons.json")
APPLIED = os.path.join(STATE, "applied.json")
MD = os.path.join(ROOT, "research", "PERFORMANCE.md")
ET = timezone(timedelta(hours=-5))                 # US Eastern (no DST in late Nov): where the views come from
from zoneinfo import ZoneInfo  # noqa: E402
BERLIN = ZoneInfo("Europe/Berlin")
CET = timezone(timedelta(hours=1))


def log(*a):
    print(time.strftime("%H:%M:%S"), "[perf]", *a, flush=True)


def cfg():
    import clipcfg
    return clipcfg.get("perf")


def jload(p, default):
    try:
        return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError):
        return default


def jsave(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def iso_secs(d):
    m = re.match(r"P(?:T)?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?$", d or "")
    return sum(int(x or 0) * k for x, k in zip(m.groups(), (3600, 60, 1))) if m else None


# ---------------------------------------------------------------- collect

def collect():
    """Real numbers for every post: YouTube per account + Instagram Reels. Keeps the old value if an API fails."""
    import publish as P
    stats = jload(STATS, {})
    now = time.time()
    snaps = []
    for acc in P.load_accounts():
        P.use_account(acc)
        posts = {}
        for p in P.read_jsonl(P.POSTED):   # publish.py logs each upload twice; the last record wins
            if p.get("video_id"):
                posts[p["video_id"]] = p
        if not posts or not os.path.exists(P.TOKEN):
            continue
        try:
            yt = P.service()
        except BaseException as ex:   # service() sys.exit()s without a sign-in
            log(f"youtube [{acc}] skipped: {str(ex)[:120]}")
            continue
        ids = list(posts)
        for i in range(0, len(ids), 50):
            try:
                items = yt.videos().list(part="statistics,status,contentDetails,snippet",
                                         id=",".join(ids[i:i + 50])).execute().get("items", [])
            except Exception as ex:
                log(f"youtube [{acc}] stats failed: {str(ex)[:150]}")
                break
            found = set()
            for it in items:
                vid, st, cd = it["id"], it.get("statistics", {}), it.get("contentDetails", {})
                found.add(vid)
                p = posts[vid]
                pub = datetime.fromisoformat(it["snippet"]["publishedAt"].replace("Z", "+00:00")).timestamp()
                rr = cd.get("regionRestriction") or {}
                rec = {"platform": "youtube", "acc": acc, "id": vid, "file": p.get("file"),
                       "uploaded": p.get("uploaded"), "streamer": p.get("streamer"), "title": it["snippet"]["title"],
                       "url": p.get("url"), "posted": pub, "secs": iso_secs(cd.get("duration")),
                       "views": int(st.get("viewCount", 0)), "likes": int(st.get("likeCount", 0)),
                       "comments": int(st.get("commentCount", 0)), "privacy": it.get("status", {}).get("privacyStatus"),
                       "blocked": len(rr.get("blocked", [])) if rr.get("blocked") else 0,
                       "age_restricted": (cd.get("contentRating") or {}).get("ytRating") == "ytAgeRestricted",
                       "slot": p.get("slot"), "at": now}
                stats[f"yt:{vid}"] = rec
                snaps.append({"t": now, "k": f"yt:{vid}", "age_h": round((now - pub) / 3600, 1), "views": rec["views"],
                              "likes": rec["likes"]})
            for vid in set(ids[i:i + 50]) - found:   # deleted / removed on YouTube
                if f"yt:{vid}" in stats:
                    stats[f"yt:{vid}"]["privacy"] = "gone"
        log(f"youtube [{acc}]: {len(posts)} posts")
    try:
        import publish_ig as IG
        if os.path.exists(IG.SECRET):
            s = json.load(open(IG.SECRET))
            tok = s["token"]
            for f, r in IG.ig_posted().items():
                mid = r.get("media_id")
                if r.get("event") != "done" or not mid:
                    continue
                ins = {}
                for metric in ("views", "reach", "saved", "shares", "total_interactions", "ig_reels_avg_watch_time",
                               "reels_skip_rate"):   # 27 Nov: skip rate = % who swiped away in the first 3 s
                    try:
                        d = IG.api("GET", f"{mid}/insights", tok, metric=metric).get("data", [])
                        if d:
                            ins[metric] = d[0]["values"][0]["value"]
                    except Exception:
                        pass
                try:
                    m = IG.api("GET", mid, tok, fields="like_count,comments_count,timestamp,caption,permalink")
                except Exception as ex:
                    log(f"instagram {mid}: {str(ex)[:120]}")
                    continue
                pub = datetime.strptime(m["timestamp"], "%Y-%m-%dT%H:%M:%S%z").timestamp()
                rec = {"platform": "instagram", "acc": "ig", "id": mid, "file": f, "uploaded": r.get("video"),
                       "streamer": r.get("streamer"), "title": (m.get("caption") or "").split("\n")[0][:120],
                       "url": m.get("permalink") or r.get("url"), "posted": pub, "secs": None,
                       "views": int(ins.get("views", 0)), "likes": int(m.get("like_count", 0)),
                       "comments": int(m.get("comments_count", 0)), "reach": ins.get("reach"),
                       "saves": ins.get("saved"), "shares": ins.get("shares"),
                       "avg_watch_s": round((ins.get("ig_reels_avg_watch_time") or 0) / 1000, 1),
                       "skip_rate": ins.get("reels_skip_rate"),
                       "shares_per_1k_reach": round(1000 * (ins.get("shares") or 0) / ins["reach"], 2)
                       if ins.get("reach") else None, "at": now}
                stats[f"ig:{mid}"] = rec
                snaps.append({"t": now, "k": f"ig:{mid}", "age_h": round((now - pub) / 3600, 1), "views": rec["views"],
                              "likes": rec["likes"]})
            log(f"instagram: {sum(1 for k in stats if k.startswith('ig:'))} reels")
            ig_account(s, IG)
    except Exception as ex:
        log(f"instagram skipped: {str(ex)[:150]}")
    try:   # TikTok (24 Nov): needs the video.list scope; drafts are matched to their clip by caption
        import publish_tiktok as TT
        tt = TT.collect()
        for k, rec in tt.items():
            stats[k] = rec
            if rec.get("posted"):
                snaps.append({"t": now, "k": k, "age_h": round((now - rec["posted"]) / 3600, 1),
                              "views": rec["views"], "likes": rec["likes"]})
        if tt:
            log(f"tiktok: {len(tt)} videos ({sum(1 for r in tt.values() if r['file'])} matched to clips)")
    except Exception as ex:
        log(f"tiktok skipped: {str(ex)[:150]}")
    jsave(STATS, stats)
    os.makedirs(STATE, exist_ok=True)
    with open(SNAPS, "a") as fh:
        fh.writelines(json.dumps(s) + "\n" for s in snaps)
    return stats


# ---------------------------------------------------------------- features

def clip_index():
    """What the pipeline knew about each clip file: clips.jsonl rows (also for files cleanup deleted)."""
    import publish as P
    idx = {}
    for p in P.LOGS:
        for c in P.read_jsonl(p):
            if c.get("file") and not c.get("skipped"):
                idx.setdefault(c["file"], c)
    return idx


def sidecar(f):
    meta = {}
    try:
        for ln in open(os.path.splitext(f)[0] + ".txt", encoding="utf-8"):
            k, _, v = ln.partition(":")
            if k.isupper() and v:
                meta[k] = v.strip()
    except OSError:
        pass
    return meta


EMOJI = re.compile(r"[\U0001F300-\U0001FAFF☀-➿]")


IG_ACCOUNT = os.path.join(ROOT, "output", "perf", "ig_account.jsonl")


def ig_account(s, IG):
    """27 Nov (IG audit): Instagram only splits follower vs non-follower at ACCOUNT level (per-Reel it is not in the
    API). One line per day: reach + views split by follow_type, follower count. Non-follower share = whether clips
    travel past the people who already follow; follows per reach = whether the profile converts them."""
    day = datetime.now(ET).strftime("%Y-%m-%d")
    seen = {json.loads(ln).get("day") for ln in open(IG_ACCOUNT)} if os.path.exists(IG_ACCOUNT) else set()
    if day in seen:
        return
    rec = {"day": day, "t": time.time()}
    try:
        rec["followers"] = IG.api("GET", s["ig_user_id"], s["token"], fields="followers_count").get("followers_count")
    except Exception:
        pass
    for metric in ("reach", "views"):
        try:
            d = IG.api("GET", f"{s['ig_user_id']}/insights", s["token"], metric=metric, period="day",
                       metric_type="total_value", breakdown="follow_type")["data"][0]["total_value"]
            split = {x["dimension_values"][0].lower(): x["value"]
                     for b in d.get("breakdowns", []) for x in b.get("results", [])}
            rec[metric] = d.get("value")
            rec[f"{metric}_non_follower"] = split.get("non_follower", 0)
            rec[f"{metric}_non_follower_pct"] = round(100 * split.get("non_follower", 0) / d["value"], 1) if d.get("value") else None
        except Exception as ex:
            rec[f"{metric}_error"] = str(ex)[:120]
    os.makedirs(os.path.dirname(IG_ACCOUNT), exist_ok=True)
    with open(IG_ACCOUNT, "a") as fh:
        fh.write(json.dumps(rec) + "\n")
    log(f"instagram account: reach {rec.get('reach')} ({rec.get('reach_non_follower_pct')}% non-follower), "
        f"followers {rec.get('followers')}")


def features(r, clip, crowd):
    f = r.get("file") or ""
    base = re.sub(r"\.de$", "", os.path.splitext(f)[0])
    dec = jload(base + ".decision.json", {})
    rv = jload(base + ".review.json", {})
    title = re.sub(r"\s*#shorts?\b", "", r.get("title") or "", flags=re.I).strip()
    name = (r.get("streamer") or "").lower()
    h_et = datetime.fromtimestamp(r["posted"], ET).hour
    h_b = datetime.fromtimestamp(r["posted"], BERLIN).hour  # 24 Nov: the posting clock (publish.py) is in Berlin time
    secs = r.get("secs")
    src = ("vod-story" if "/vod/stories/" in f else "vod" if "/vod/" in f else "overflow" if "/overflow/" in f
           else "live")
    score = clip.get("score")
    pol = (rv.get("policy") or {}).get("score") if isinstance(rv, dict) else None
    kind = dec.get("kind") or (dec.get("moment") or {}).get("kind") if isinstance(dec, dict) else None
    return {
        "streamer": name or "?",
        "source": src,
        "type": clip.get("type") or sidecar(f).get("TYPE") or "?",
        "trigger": clip.get("source") or ("story" if src == "vod-story" else "?"),
        "kind": kind or "?",
        "score": None if score is None else ("70+" if score >= 70 else "50-69" if score >= 50 else "<50"),
        "review_q": None if pol is None else ("8+" if pol >= 8 else "6-7.9" if pol >= 6 else "<6"),
        "length": None if not secs else ("<30s" if secs < 30 else "30-45s" if secs < 45 else "45-60s" if secs <= 60
                                         else ">60s"),
        "post_et": ("night 0-6 ET" if h_et < 6 else "morning 6-12 ET" if h_et < 12 else "afternoon 12-18 ET"
                    if h_et < 18 else "evening 18-24 ET"),
        "post_berlin": f"{h_b // 3 * 3:02d}-{h_b // 3 * 3 + 3:02d} Berlin",
        "format": "jank" if re.search(r"_jk(\.de)?$", base) else "game-only" if re.search(r"_go(\.de)?$", base) else "facecam",
        "streamer_src": f"{name or '?'} / {'vod' if src.startswith('vod') else 'live'}",
        "crowd_2h": "0 others" if crowd == 0 else "1 other" if crowd == 1 else "2+ others",
        "late_stream": "late" if clip.get("late") else "early/mid",
        "tease": None if dec.get("tease") is None and dec.get("teased") is None else
                 ("tease" if (dec.get("tease") or dec.get("teased")) else "no tease"),
        "title_question": "question" if "?" in title else "statement",
        "title_name": "name in title" if name and (name in title.lower() or name.rstrip("_") in title.lower())
                      else "no name",
        "title_len": "short <45" if len(title) < 45 else "long 45+",
        "title_emoji": "emoji" if EMOJI.search(title) else "no emoji",
        # 30 Nov search desk (lanes/search): the searched phrase this clip was rendered for and led with, else feed
        "search_desk": (((dec.get("metadata") or {}).get("search_lead") or {}).get("id") or "?"
                        if (((dec.get("metadata") or {}).get("search_lead") or {}).get("ok")) else "feed")
                       if isinstance(dec, dict) else "feed",
    }


def rows(stats):
    c = cfg()
    idx = clip_index()
    now = time.time()
    out = []
    by_acc = {}
    for r in stats.values():
        by_acc.setdefault(r["acc"], []).append(r["posted"])
    for k, r in stats.items():
        if r.get("privacy") not in (None, "public"):
            continue
        clip = idx.get(r.get("file")) or idx.get(re.sub(r"\.de\.mp4$", ".mp4", r.get("file") or "")) or {}
        crowd = sum(1 for t in by_acc[r["acc"]] if 0 < r["posted"] - t <= 7200)
        age_h = (now - r["posted"]) / 3600
        out.append({**r, "key": k, "age_h": round(age_h, 1), "settled": age_h >= c["settle_h"],
                    "hit": r["views"] >= c["hit_views"], "dead": r["views"] <= c["dead_views"],
                    "f": features(r, clip, crowd), "banner": sidecar(r.get("file") or "").get("BANNER", ""),
                    "hook": clip.get("hook", ""), "pipeline_score": clip.get("score")})
    return out


# ---------------------------------------------------------------- analyze

def buckets(rs, feat, min_n):
    groups = {}
    for r in rs:
        v = r["f"].get(feat)
        if v is not None and v != "?":
            groups.setdefault(v, []).append(r)
    base_rate = sum(r["hit"] for r in rs) / len(rs) if rs else 0
    base_avg = statistics.mean(r["views"] for r in rs) if rs else 0
    out = []
    for v, g in groups.items():
        views = [r["views"] for r in g]
        hr = sum(r["hit"] for r in g) / len(g)
        out.append({"feature": feat, "value": v, "n": len(g), "hits": sum(r["hit"] for r in g),
                    "dead": sum(r["dead"] for r in g), "hit_rate": round(hr, 2), "median": statistics.median(views),
                    "avg": round(statistics.mean(views)), "total": sum(views),
                    "lift": round(statistics.mean(views) / base_avg, 2) if base_avg else None,
                    "enough": len(g) >= min_n, "base_rate": round(base_rate, 2)})
    return sorted(out, key=lambda b: -b["avg"])


def lesson_id(kind, target):
    return kind + "-" + hashlib.sha1(json.dumps(target, sort_keys=True).encode()).hexdigest()[:6]


def propose(rs, tables, c):
    """Rule-based lesson proposals: each one needs enough settled posts on both sides of the comparison."""
    import clipcfg
    eff = clipcfg.load()
    min_n = c["min_n"]
    L = []

    def add(kind, title, why, patch=None, evidence=None, strength=0):
        L.append({"id": lesson_id(kind, patch or title), "kind": kind, "title": title, "why": why, "patch": patch,
                  "evidence": evidence or [], "strength": strength})

    # length: long Shorts vs <= 60 s
    long_, short = [r for r in rs if (r.get("secs") or 0) > 60], [r for r in rs if 0 < (r.get("secs") or 0) <= 60]
    if len(long_) >= min_n and len(short) >= min_n:
        hl, hs = sum(r["hit"] for r in long_) / len(long_), sum(r["hit"] for r in short) / len(short)
        if hs > 0 and hl <= hs * 0.5 and eff["boundary"]["final_max_extended"] > 58:
            add("length", "Keep every Short at 58 s or less",
                f"{len(long_)} posts over 60 s: hit rate {hl:.0%}, avg {statistics.mean(r['views'] for r in long_):.0f} "
                f"views; {len(short)} posts up to 60 s: hit rate {hs:.0%}, avg "
                f"{statistics.mean(r['views'] for r in short):.0f} views. YouTube shows long Shorts to far fewer people.",
                {"boundary": {"final_max_extended": 58}},
                [f"{r['views']} views · {r['secs']}s · {r['title'][:60]}" for r in sorted(long_, key=lambda r: -r["views"])[:4]],
                len(long_))
    # streamers: dead vs strong, judged against the channel itself
    rate = sum(r["hit"] for r in rs) / len(rs) if rs else 0
    adj = eff.get("perf", {}).get("streamer_adjust", {})
    for b in tables.get("streamer", []):
        if not b["enough"]:
            continue
        s = b["value"]
        if b["hits"] == 0 and b["median"] <= c["dead_views"] and adj.get(s, 0) < 20:
            add("streamer", f"Raise the bar for {s} (+20 score)",
                f"{b['n']} settled posts, {b['total']} views in total, median {b['median']}: nobody is shown these. "
                f"Likely saturated by other clippers or treated as reused content. +20 means only his biggest "
                f"moments get rendered; it frees render slots for streamers who earn views.",
                {"perf": {"streamer_adjust": {s: 20}}}, [], b["n"])
        elif b["hit_rate"] >= max(0.5, 2 * rate) and adj.get(s, 0) > -10:
            add("streamer", f"Lower the bar for {s} (-10 score)",
                f"{b['n']} settled posts, hit rate {b['hit_rate']:.0%} vs channel {rate:.0%}, avg {b['avg']} views "
                f"({b['lift']}x the channel). More of his moments are worth rendering.",
                {"perf": {"streamer_adjust": {s: -10}}}, [], b["n"])
    # posting time window (ET buckets -> CET window)
    win = {"night 0-6 ET": "06:00-12:00", "morning 6-12 ET": "12:00-18:00", "afternoon 12-18 ET": "18:00-00:00",
           "evening 18-24 ET": "00:00-06:00"}
    good = [b for b in tables.get("post_et", []) if b["enough"] and b["hit_rate"] >= max(0.3, 2 * rate)]
    if good and not eff["posting"].get("window"):
        b = good[0]
        add("timing", f"Post in {b['value']} (CET {win[b['value']]})",
            f"{b['n']} posts in {b['value']}: hit rate {b['hit_rate']:.0%} vs channel {rate:.0%}, avg {b['avg']} views. "
            f"Other buckets: " + ", ".join(f"{x['value']} {x['hit_rate']:.0%} (n={x['n']})"
                                          for x in tables["post_et"] if x is not b),
            {"posting": {"window": win[b["value"]]}}, [], b["n"])
    # score floor: low pipeline scores that never earn views (catches audio triggers and the late-stream drop too)
    sc = {b["value"]: b for b in tables.get("score", []) if b["enough"]}
    floor = eff.get("perf", {}).get("score_floor", 0)
    if "<50" in sc and sc["<50"]["hits"] == 0 and sc["<50"]["avg"] <= c["dead_views"] and floor < 50 and \
            any(sc[k]["hits"] for k in sc if k != "<50"):
        b = sc["<50"]
        add("score", "Never render below score 50 (also audio and late-stream clips)",
            f"{b['n']} posts scored under 50: {b['hits']} hits, avg {b['avg']} views, {b['dead']} dead. Scores 50+ "
            f"hit " + ", ".join(f"{k} {sc[k]['hit_rate']:.0%}" for k in sc if k != "<50") + ". The floor overrides "
            f"--audio-min-score and the late-stream drop; forced clips still render.",
            {"perf": {"score_floor": 50}}, [], b["n"])
    # dead posting-time bucket: leave it out of the window (only when no stronger 'post in' lesson fires)
    cet = {"night 0-6 ET": (6, 12), "morning 6-12 ET": (12, 18), "afternoon 12-18 ET": (18, 24),
           "evening 18-24 ET": (0, 6)}
    if not good and not eff["posting"].get("window"):
        deadb = [b for b in tables.get("post_et", []) if b["enough"] and b["hits"] == 0 and rate > 0]
        if deadb:
            b = max(deadb, key=lambda b: b["n"])
            a0, a1 = cet[b["value"]]
            add("timing", f"Stop posting {a0:02d}:00-{a1 % 24:02d}:00 CET ({b['value']})",
                f"{b['n']} posts in {b['value']}: 0 hits, avg {b['avg']} views. Others: " +
                ", ".join(f"{x['value']} {x['hit_rate']:.0%} (n={x['n']})" for x in tables["post_et"] if x is not b)
                + ". Clips made then wait in the queue for the next window.",
                {"posting": {"window": f"{a1 % 24:02d}:00-{a0:02d}:00"}}, [], b["n"])
    # other dead groups: advice
    for feat in ("type", "trigger", "source", "kind"):
        for b in tables.get(feat, []):
            if b["enough"] and b["hits"] == 0 and b["avg"] <= c["dead_views"] and rate > 0:
                add("advice", f"{feat} = {b['value']} never earns views",
                    f"{b['n']} settled posts, 0 hits, avg {b['avg']} views (channel hit rate {rate:.0%}).", None, [],
                    b["n"])
    # title examples from the channel's own winners
    wins = [r for r in rs if r["hit"] and r["platform"] == "youtube"]
    if len(wins) >= 3 and not eff.get("perf", {}).get("title_examples"):
        add("titles", "Show the titler this channel's winning titles as examples",
            f"{len(wins)} titles earned {c['hit_views']}+ views. The titler gets them as SHAPE examples (never to "
            f"copy words) next to its rules.", {"perf": {"title_examples": True}},
            [f"{r['views']} · {r['title'][:70]}" for r in sorted(wins, key=lambda r: -r["views"])[:5]], len(wins))
    # crowding: advice only (posting gaps live in publish.py's schedule)
    cr = {b["value"]: b for b in tables.get("crowd_2h", []) if b["enough"]}
    if "0 others" in cr and "2+ others" in cr and cr["2+ others"]["avg"] <= 0.5 * cr["0 others"]["avg"]:
        add("advice", "Space uploads out: crowded slots get fewer views",
            f"Posts with 2+ others in the 2 h before: avg {cr['2+ others']['avg']} views (n={cr['2+ others']['n']}); "
            f"with none: avg {cr['0 others']['avg']} (n={cr['0 others']['n']}). Raise the gap in publish.py's "
            f"schedule or lower the daily cap.", None, [], cr["2+ others"]["n"])
    return L


def alerts(stats):
    out = []
    for r in stats.values():
        if r.get("platform") != "youtube" or r.get("privacy") != "public":
            continue
        if r.get("blocked", 0) >= 50:
            out.append(f"🚫 blocked in {r['blocked']} countries (copyright claim): {r['title'][:70]} {r.get('url', '')}")
        elif r.get("blocked"):
            out.append(f"⚠️ blocked in {r['blocked']} countries: {r['title'][:70]} {r.get('url', '')}")
        if r.get("age_restricted"):
            out.append(f"🔞 age-restricted (no Shorts feed): {r['title'][:70]} {r.get('url', '')}")
    return out


def explain(rs, tables):
    """The cheap LLM reads winners vs dead posts and says WHY, plus ideas. Advice only."""
    import llm
    wins = sorted([r for r in rs if r["hit"]], key=lambda r: -r["views"])[:10]
    dead = sorted([r for r in rs if r["dead"]], key=lambda r: r["posted"], reverse=True)[:14]

    def line(r):
        f = r["f"]
        return (f"- {r['views']} views | {r['platform']}/{r['acc']} | {f['streamer']} | {r.get('secs') or '?'}s | "
                f"{f['post_et']} | crowd {f['crowd_2h']} | src {f['source']} | kind {f['kind']} | score "
                f"{r.get('pipeline_score')} | TITLE: {r['title'][:90]} | BANNER: {r['banner'][:80]}")
    strong = [f"{b['feature']}={b['value']}: n={b['n']} hit {b['hit_rate']:.0%} avg {b['avg']} (lift {b['lift']})"
              for t in tables.values() for b in t if b["enough"]]
    prompt = (
        "You analyse a YouTube Shorts / Instagram Reels clip channel that posts livestream moments (mostly GTA 6). "
        "Views are the ground truth. Explain WHY the winners got views and the dead posts did not, using only the data "
        "below. Be concrete (hook words, length, which streamer, time, title shape), no generic advice. Separate what "
        "the data shows from guesses.\n\n"
        f"WINNERS ({len(wins)}):\n" + "\n".join(map(line, wins)) +
        f"\n\nDEAD POSTS (<= {cfg()['dead_views']} views after a day; latest {len(dead)}):\n" + "\n".join(map(line, dead)) +
        "\n\nFEATURE BUCKETS (settled posts):\n" + "\n".join(strong[:60]) +
        '\n\nReply with JSON only: {"summary": "2-3 sentences", "why_winners": ["..."], "why_dead": ["..."], '
        '"ideas": [{"idea": "one concrete change to the clipping workflow", "evidence": "which rows show it", '
        '"confidence": "high|medium|low"}]}')

    def ok(out):
        try:
            return "summary" in json.loads(re.search(r"\{.*\}", out, re.S).group(0))
        except Exception:
            return False
    out, who = llm.ask(prompt, timeout=180, ok=ok)
    try:
        d = json.loads(re.search(r"\{.*\}", out, re.S).group(0))
        d["by"], d["at"] = who, time.time()
        return d
    except Exception:
        return None


def desk_report(rs):
    """30 Nov: search-desk posts vs feed posts on views at judge_days (search traffic grows slowly, so the 48 h
    'settled' numbers undersell it). Views at the age come from snapshots.jsonl (the last one at or before it)."""
    try:
        sys.path.insert(0, HERE)
        import searchname
        days = int(searchname.desk("Grand Theft Auto VI").get("judge_days") or 7)
    except Exception:
        days = 7
    at_h = days * 24
    snaps = {}
    if os.path.exists(SNAPS):
        for ln in open(SNAPS, encoding="utf-8"):
            try:
                d = json.loads(ln)
            except ValueError:
                continue
            if d.get("age_h", 1e9) <= at_h:
                k = d.get("k")
                if k not in snaps or d["age_h"] >= snaps[k]["age_h"]:
                    snaps[k] = d
    groups = {}
    for r in rs:
        if r["age_h"] < at_h:
            continue
        snap = snaps.get(r["key"]) or snaps.get(f"yt:{r.get('id')}")
        v = snap["views"] if snap else r["views"]
        groups.setdefault(r["f"].get("search_desk") or "feed", []).append(v)
    young = {}
    for r in rs:
        if r["age_h"] < at_h:
            young.setdefault(r["f"].get("search_desk") or "feed", []).append(r["views"])
    return {"judge_days": days,
            "judged": {k: {"n": len(v), "median": statistics.median(v), "avg": round(statistics.mean(v)),
                           "total": sum(v)} for k, v in groups.items()},
            "too_young": {k: {"n": len(v), "views_now": sum(v)} for k, v in young.items()}}


def analyze(do_explain=False):
    c = cfg()
    stats = jload(STATS, {}) or collect()
    allr = rows(stats)
    rep = {"at": time.time(), "platforms": {}, "alerts": alerts(stats)}
    lessons = jload(LESSONS, {})
    fresh_ids = set()
    old = jload(REPORT, {})
    for plat, accs in (("youtube_en", ("en",)), ("youtube_de", ("de",)), ("instagram", ("ig",))):
        rs = [r for r in allr if r["acc"] in accs]
        settled = [r for r in rs if r["settled"]]
        tables = {feat: buckets(settled, feat, c["min_n"]) for feat in
                  ("streamer", "streamer_src", "format", "length", "post_et", "post_berlin", "crowd_2h", "source", "type", "trigger", "kind", "score",
                   "review_q", "late_stream", "tease", "title_question", "title_name", "title_len", "title_emoji",
                   "search_desk")}
        views = [r["views"] for r in settled]
        rep["platforms"][plat] = {
            "posts": len(rs), "settled": len(settled), "views": sum(r["views"] for r in rs),
            "likes": sum(r["likes"] for r in rs), "hits": sum(r["hit"] for r in settled),
            "dead": sum(r["dead"] for r in settled), "median": statistics.median(views) if views else 0,
            "top": [{k: r.get(k) for k in ("views", "likes", "title", "url", "secs", "streamer", "avg_watch_s", "reach")}
                    | {"post_et": r["f"]["post_et"]} for r in sorted(rs, key=lambda r: -r["views"])[:8]],
            "tables": tables,
            "search_desk": desk_report(rs),
        }
        if plat != "youtube_en" or len(settled) < c["min_n"]:
            continue   # lessons come from the main channel; DE / IG are too small to tune on (yet)
        for L in propose(settled, tables, c):
            fresh_ids.add(L["id"])
            prev = lessons.get(L["id"], {})
            lessons[L["id"]] = {**L, "status": prev.get("status", "proposed"),
                                "created": prev.get("created", time.time()), "updated": time.time()}
            if (c.get("auto_enable") and L["patch"] and lessons[L["id"]]["status"] == "proposed"
                    and L["strength"] >= c["auto_min_n"]):
                lessons[L["id"]]["status"] = "enabled"
                log(f"auto-enabled {L['id']}: {L['title']}")
        if do_explain:
            ex = explain(settled, tables)
            if ex:
                rep["explain"] = ex
    if "explain" not in rep and old.get("explain"):
        rep["explain"] = old["explain"]
    for k, L in lessons.items():   # proposals the data no longer supports fade out (enabled ones stay)
        if k not in fresh_ids and L["status"] == "proposed":
            L["status"] = "stale"
    rep["lessons"] = sorted(lessons.values(), key=lambda L: (L["status"] != "enabled", L["status"] != "proposed",
                                                             -L.get("strength", 0)))
    jsave(LESSONS, lessons)
    write_applied(lessons)
    jsave(REPORT, rep)
    write_md(rep)
    return rep


# ---------------------------------------------------------------- apply

def _merge(a, b):
    out = dict(a)
    for k, v in b.items():
        out[k] = _merge(out.get(k, {}), v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def write_applied(lessons):
    patch = {}
    for L in lessons.values():
        if L["status"] == "enabled" and L.get("patch"):
            patch = _merge(patch, L["patch"])
    jsave(APPLIED, {"_doc": "written by perf.py from ENABLED lessons; clipcfg merges it over config/clipping.json",
                    **patch})


def set_status(lid, status):
    lessons = jload(LESSONS, {})
    hit = [k for k in lessons if k == lid or k.startswith(lid)]
    if len(hit) != 1:
        raise SystemExit(f"no single lesson matches {lid!r}")
    L = lessons[hit[0]]
    if status == "enabled" and not L.get("patch"):
        raise SystemExit("that one is advice: nothing to apply")
    L["status"], L["updated"] = status, time.time()
    jsave(LESSONS, lessons)
    write_applied(lessons)
    rep = jload(REPORT, {})
    if rep:
        rep["lessons"] = sorted(lessons.values(), key=lambda L: (L["status"] != "enabled", L["status"] != "proposed",
                                                                 -L.get("strength", 0)))
        jsave(REPORT, rep)
        write_md(rep)
    return L


def winning_titles(n=6):
    """For titler.py (perf.title_examples): this channel's best-performing YouTube titles."""
    stats = jload(STATS, {})
    hv = cfg()["hit_views"]
    ws = sorted([r for r in stats.values() if r.get("platform") == "youtube" and r.get("acc") == "en"
                 and r.get("privacy") == "public" and r["views"] >= hv], key=lambda r: -r["views"])[:n]
    return [(r["views"], re.sub(r"\s*#shorts?\b", "", r["title"], flags=re.I).strip()) for r in ws]


# ---------------------------------------------------------------- report

def write_md(rep):
    L = ["# What works: real views vs the pipeline (perf.py)", "",
         f"_Generated {time.strftime('%Y-%m-%d %H:%M', time.localtime(rep['at']))} by `pipeline/perf.py analyze`. "
         f"Only posts older than {cfg()['settle_h']} h count in the tables. hit = {cfg()['hit_views']}+ views, "
         f"dead = {cfg()['dead_views']} or less._", ""]
    for plat, p in rep["platforms"].items():
        L += [f"## {plat}", "", f"{p['posts']} posts ({p['settled']} settled) · {p['views']} views · {p['likes']} likes · "
              f"{p['hits']} hits · {p['dead']} dead · median {p['median']}", ""]
        if p["top"]:
            L += ["Top posts:", ""] + [f"- **{t['views']}** · {t.get('streamer')} · {t.get('secs') or '?'}s · "
                                       f"{t['post_et']} · {t['title']}" for t in p["top"][:5]] + [""]
        strong = [b for t in p["tables"].values() for b in t if b["enough"]]
        if strong:
            L += ["| feature | value | n | hit rate | avg views | lift |", "|---|---|---|---|---|---|"]
            L += [f"| {b['feature']} | {b['value']} | {b['n']} | {b['hit_rate']:.0%} | {b['avg']} | {b['lift']} |"
                  for b in strong]
            L += [""]
    if rep.get("alerts"):
        L += ["## Alerts", ""] + [f"- {a}" for a in rep["alerts"]] + [""]
    ex = rep.get("explain")
    if ex:
        L += ["## Why (LLM reading of winners vs dead posts; advice)", "", ex.get("summary", ""), ""]
        L += ["**Winners:**"] + [f"- {x}" for x in ex.get("why_winners", [])] + [""]
        L += ["**Dead posts:**"] + [f"- {x}" for x in ex.get("why_dead", [])] + [""]
        L += ["**Ideas:**"] + [f"- ({i.get('confidence')}) {i.get('idea')} · _{i.get('evidence')}_" for i in ex.get("ideas", [])] + [""]
    L += ["## Lessons", "", "Enable in the panel (📊 tab) or `perf.py enable ID`. Only enabled lessons change the pipeline.", ""]
    for x in rep.get("lessons", []):
        L += [f"- `{x['id']}` **[{x['status']}]** {x['title']}: {x['why']}"] + [f"  - {e}" for e in x.get("evidence", [])]
    os.makedirs(os.path.dirname(MD), exist_ok=True)
    open(MD, "w", encoding="utf-8").write("\n".join(L) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["collect", "analyze", "lessons", "enable", "disable", "watch"])
    ap.add_argument("id", nargs="?")
    ap.add_argument("--explain", action="store_true", help="analyze: also ask the cheap LLM why winners won")
    a = ap.parse_args()
    if a.cmd == "collect":
        collect()
    elif a.cmd == "analyze":
        rep = analyze(a.explain)
        for plat, p in rep["platforms"].items():
            print(f"{plat}: {p['posts']} posts, {p['views']} views, {p['hits']} hits / {p['settled']} settled")
        print(f"lessons: {sum(1 for L in rep['lessons'] if L['status'] == 'proposed')} proposed · report: "
              f"{os.path.relpath(MD, ROOT)}")
    elif a.cmd == "lessons":
        for L in jload(REPORT, {}).get("lessons", []):
            print(f"{L['id']:<18} [{L['status']}] {L['title']}\n    {L['why']}")
    elif a.cmd in ("enable", "disable"):
        L = set_status(a.id, "enabled" if a.cmd == "enable" else "disabled")
        print(f"{L['id']} {L['status']}: {L['title']}")
    elif a.cmd == "watch":
        last_ex = jload(REPORT, {}).get("explain", {}).get("at", 0)
        while True:
            c = cfg()
            try:
                collect()
                do_ex = time.time() - last_ex > c["explain_every_h"] * 3600
                analyze(do_ex)
                if do_ex:
                    last_ex = time.time()
                log("report updated")
            except Exception as ex:
                log(f"⚠️ {type(ex).__name__}: {str(ex)[:200]}")
            time.sleep(c["every_h"] * 3600)


if __name__ == "__main__":
    main()
