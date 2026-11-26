#!/usr/bin/env python3
"""Project analytics: every number the clipping project produced, from the first session to now.

  .venv/bin/python pipeline/analytics.py            # print a short summary
  .venv/bin/python pipeline/analytics.py report     # write output/analytics/REPORT.md + latest.json (post-mortem)
  .venv/bin/python pipeline/analytics.py snapshot   # take one stream snapshot now (panel.py does this every 5 min)

Sources (read only, nothing in the pipeline changes because of this file):
  Claude      every transcript in ~/.claude/projects/-Users-admin-Documents-Clipping* (chat sessions, subagents and
              the pipeline's own `claude -p` calls: review Sonnet, Haiku backup), priced at API list price
              (the Pro plan pays a flat fee; the $ is what the same work would cost on the API)
  z.ai        output/analytics/llm.jsonl (llm.py logs each GLM call's tokens there)
  Streams     output/live/logs/live-*.log (recording time, chat spikes, scores, render/translate times, errors)
              + output/analytics/snapshots.jsonl (Twitch viewers / game / title every 5 min, taken by panel.py)
  Clips       output/*/clips.jsonl, output/youtube/review.jsonl (3-agent gate), posted.jsonl per account,
              approved / hidden lists, output/analytics/yt_stats.json (views/likes/comments, refreshed by panel.py)
Kept forever: output/analytics/sessions.json remembers every Claude session even after Claude Code prunes old
transcripts, and latest.json is the last full result.
"""
import glob, importlib.util, json, os, re, sys, time
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
CET = ZoneInfo("Europe/Berlin")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUTPUT = os.path.join(ROOT, "output")
DIR = os.path.join(OUTPUT, "analytics")
LLM_LOG = os.path.join(DIR, "llm.jsonl")
SNAPS = os.path.join(DIR, "snapshots.jsonl")
SESS = os.path.join(DIR, "sessions.json")
YT = os.path.join(DIR, "yt_stats.json")
LATEST = os.path.join(DIR, "latest.json")
LOGDIR = os.path.join(OUTPUT, "live", "logs")
YTSTATE = os.path.join(OUTPUT, "youtube")
PROJECTS = os.path.expanduser("~/.claude/projects")
PROJECT_GLOB = "-Users-admin-Documents-Clipping*"
TEST_DIRS = {"e2e-test", "e2e-filter-test"}


def src_of(f):
    """live / overflow / vod / ... from the path (overflow clips are logged in vod/clips.jsonl)."""
    rel = os.path.relpath(f, OUTPUT).split(os.sep)
    return rel[0] if len(rel) > 1 and not rel[0].startswith("..") else "?"


def is_test(f):
    return "test" in src_of(f) or src_of(f) == "?"


def streamer(c, f):
    try:
        sys.path.insert(0, HERE)
        import publish
        return publish.streamer_of(c)
    except Exception:
        return c.get("channel") or c.get("streamer") or f.split(os.sep)[-2]
os.makedirs(DIR, exist_ok=True)

# z.ai GLM price per 1M tokens (in, out). glm flash models are free on z.ai; set ZAI_PRICE="in,out" if yours isn't.
ZAI_PRICE = tuple(float(x) for x in os.environ.get("ZAI_PRICE", "0,0").split(","))


def _load_scan():
    p = os.path.join(ROOT, ".claude", "skills", "cost-tracker", "bin", "scan.py")
    spec = importlib.util.spec_from_file_location("ct_scan", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


SCAN = _load_scan()


def jl(p):
    out = []
    try:
        with open(p, encoding="utf-8", errors="replace") as fh:
            for ln in fh:
                ln = ln.strip()
                if ln:
                    try:
                        out.append(json.loads(ln))
                    except ValueError:
                        pass
    except OSError:
        pass
    return out


def lines(p):
    try:
        return [ln.strip() for ln in open(p, encoding="utf-8") if ln.strip()]
    except OSError:
        return []


def iso(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def ts(s):
    try:
        return datetime.strptime(s[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc).timestamp()
    except Exception:
        return None


def hour(t):
    return iso(t)[:13] + ":00Z"


# ---------------------------------------------------------------- Claude

_FILE_CACHE = {}  # path -> (mtime, parsed)


def _scan_transcript(path):
    """All API responses in one transcript, deduped by message id, priced with the cost tracker's table."""
    msgs, meta = {}, {"entry": "", "cwd": "", "title": "", "ai": "", "first": "", "role": None, "sdk": False}
    with open(path, encoding="utf-8", errors="replace") as f:
        for line in f:
            if not meta["entry"] and '"entrypoint"' in line:
                m = re.search(r'"entrypoint":"([^"]*)"', line)
                meta["entry"] = m.group(1) if m else ""
            if not meta["cwd"] and '"cwd"' in line:
                m = re.search(r'"cwd":"([^"]*)"', line)
                meta["cwd"] = m.group(1) if m else ""
            if '"customTitle"' in line or '"aiTitle"' in line:
                try:
                    d = json.loads(line)
                    meta["title"] = d.get("customTitle") or meta["title"]
                    meta["ai"] = d.get("aiTitle") or meta["ai"]
                except ValueError:
                    pass
            if not meta["first"] and '"type":"user"' in line:
                try:
                    j = json.loads(line)
                    c = j.get("message", {}).get("content")
                    if isinstance(c, list):
                        c = next((b.get("text", "") for b in c if b.get("type") == "text"), "")
                    if meta["role"] is None and isinstance(c, str):
                        meta["role"] = role_of(c, path)
                        meta["sdk"] = j.get("promptSource") == "sdk" or meta["entry"] == "sdk-cli"
                    if isinstance(c, str) and c and not c.startswith("<"):
                        meta["first"] = c
                except ValueError:
                    pass
            if '"type":"assistant"' not in line or '"usage"' not in line:
                continue
            try:
                d = json.loads(line)
            except ValueError:
                continue
            m = d.get("message") or {}
            u = m.get("usage")
            if not u:
                continue
            key = m.get("id") or d.get("requestId") or d.get("uuid")
            msgs[key] = (d.get("timestamp", ""), m.get("model", ""), u, u.get("speed") or "standard")
    ev = []
    for t, model, u, speed in sorted(msgs.values(), key=lambda x: x[0]):
        if model == "<synthetic>":
            continue
        usd, _ = SCAN.cost(model, u, speed)
        ev.append({"t": t, "model": model, "usd": usd, "in": u.get("input_tokens", 0) or 0,
                   "out": u.get("output_tokens", 0) or 0, "cr": u.get("cache_read_input_tokens", 0) or 0,
                   "cw": u.get("cache_creation_input_tokens", 0) or 0})
    return meta, ev


# Every model-using "agent" in the project. (name, kind) — kind "build" = you + Claude building the project,
# "run" = the 24/7 pipeline. Matched on the first prompt each `claude -p` call sends.
ROLES = [
    (r"reviewer 1 of 3: VISUAL", "Reviewer 1 · visual", "run"),
    (r"reviewer 2 of 3: TEXT", "Reviewer 2 · text", "run"),
    (r"reviewer 3 of 3: DOES IT MAKE SENSE", "Reviewer 3 · sense", "run"),
    (r"^Reply with exactly: OK", "Health check (preflight)", "run"),
    (r"^You edit viral (GTA stream|livestream) clips", "Clip writer (title/banner/caption)", "run"),
    (r"^You write TikTok/Reels hooks", "Hook writer (old version)", "run"),
    (r"^Translate a viral (GTA|livestream)", "Translator (DE)", "run"),
    (r"hourly learning agent|shorts-learning-loop", "Learning loop (hourly)", "run"),
    (r"sprint-(morning|evening)", "Sprint scheduled task", "build"),
]


def role_of(text, path=""):
    if "/subagents/" in path:
        try:
            t = json.load(open(path[:-6] + ".meta.json")).get("agentType") or "subagent"
        except (OSError, ValueError):
            t = "subagent"
        return f"Subagent · {t}"
    for rx, name, _ in ROLES:
        if re.search(rx, text[:6000]):
            return name
    return None


def role_kind(name):
    return next((k for _, n, k in ROLES if n == name), "build")


def claude_sessions():
    """One record per session (subagent transcripts folded into their parent), merged into sessions.json."""
    try:
        keep = json.load(open(SESS))
    except (OSError, ValueError):
        keep = {}
    found = {}
    for d in glob.glob(os.path.join(PROJECTS, PROJECT_GLOB)):
        for p in glob.glob(os.path.join(d, "*.jsonl")) + glob.glob(os.path.join(d, "*", "subagents", "*.jsonl")):
            sub = "/subagents/" in p
            sid = os.path.basename(p)[:-6] if not sub else p.split("/")[-3] + ":" + os.path.basename(p)[:-6]
            mt = os.path.getmtime(p)
            c = _FILE_CACHE.get(p)
            if not c or c[0] != mt:
                try:
                    c = (mt, _scan_transcript(p))
                except OSError:
                    continue
                _FILE_CACHE[p] = c
            meta, ev = c[1]
            r = found.setdefault(sid, {"id": sid, "dir": os.path.basename(d), "events": []})
            r.update(entry=meta["entry"], cwd=meta["cwd"], role=meta["role"], parent=sid.split(":")[0] if sub else None,
                     title=(meta["title"] or meta["ai"] or meta["first"] or sid[:8]).replace("\n", " ")[:100])
            r["events"] += ev
    for sid, r in found.items():
        ev = sorted(r.pop("events"), key=lambda e: e["t"])
        if not ev:
            continue
        role = r.get("role")
        if r.get("parent"):
            kind = "subagent"
        elif role and role_kind(role) == "run":
            kind = "review" if role.startswith("Reviewer") else "pipeline"
        else:
            kind = "chat"
        r["agent"] = role or ("Main chat (you + Claude)" if kind == "chat" else "Pipeline · other")
        hours, models = {}, {}
        for e in ev:
            t = ts(e["t"])
            if t:
                h = hour(t)
                hours[h] = hours.get(h, 0) + e["usd"]
            mm = models.setdefault(e["model"], {"usd": 0, "calls": 0})
            mm["usd"] += e["usd"]
            mm["calls"] += 1
        r.update(kind=kind, start=ev[0]["t"], end=ev[-1]["t"], calls=len(ev), usd=sum(e["usd"] for e in ev),
                 tin=sum(e["in"] for e in ev), tout=sum(e["out"] for e in ev), cread=sum(e["cr"] for e in ev),
                 cwrite=sum(e["cw"] for e in ev), hours=hours, models=models,
                 clip=_review_clip(r["dir"]) if kind == "review" else None)
        keep[sid] = r  # newer scan wins; sessions whose transcripts were pruned stay as they were
    tmp = SESS + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(keep, fh)
    os.replace(tmp, SESS)
    return list(keep.values())


def _review_clip(projdir):
    """-Users-admin-Documents-Clipping-output-review-output-live-2026-11-18-caseoh--212115 -> clip key (fuzzy)."""
    m = re.search(r"-output-review-(.*)$", projdir)
    return re.sub(r"[^a-z0-9]", "", m.group(1).lower()) if m else None


def clip_key(path):
    rel = os.path.relpath(os.path.splitext(path)[0], ROOT)
    return re.sub(r"[^a-z0-9]", "", rel.lower())


# ---------------------------------------------------------------- live logs

RX = {
    "status": re.compile(r"^status: (.*)$"),
    "slot": re.compile(r"^\[([^\]]+)\] ▶ recording slot (.*)$"),
    "freed": re.compile(r"^\[([^\]]+)\] ■ slot freed"),
    "ended": re.compile(r"^\[([^\]]+)\] stream ended/offline"),
    "spike": re.compile(r"^\[([^\]]+)\] 🔥 chat spike z=([\d.]+) x([\d.]+) \((\w+)\)"),
    "score": re.compile(r"^\[([^\]]+)\] (?:⏭\s+)?score (\d+)(?: < \d+)? \(chat ([\d.]+) \+ audio ([\d.]+)\)(.*)$"),
    "ready": re.compile(r"^\[([^\]]+)\] ✅ (\w+) clip ready in (\d+)s after the moment \(render (\d+)s\): (\S+)"),
    "trans": re.compile(r"^\[([^\]]+)\] 🌍 (\d+)/(\d+) translated \((\d+)s\)"),
    "facecam": re.compile(r"^\[([^\]]+)\] facecam: (.*)$"),
    "err": re.compile(r"^\[([^\]]+)\] (.*(?:failed|error|Error|Traceback|not enough buffer).*)$"),
}


def parse_live_logs():
    """Events from every live-*.log. Two copies of live.py ran at once for a while; duplicates are dropped."""
    ev, seen, status = [], set(), []
    for p in sorted(glob.glob(os.path.join(LOGDIR, "live-*.log"))):
        m = re.search(r"live-(\d{8})-\d{4}\.log$", p)
        if not m:
            continue
        day = datetime.strptime(m.group(1), "%Y%m%d")
        prev = None
        for ln in open(p, encoding="utf-8", errors="replace"):
            mm = re.match(r"^(\d\d):(\d\d):(\d\d) (.*)$", ln.rstrip("\n"))
            if not mm:
                continue
            local = day.replace(hour=int(mm.group(1)), minute=int(mm.group(2)), second=int(mm.group(3)))
            if prev and local < prev - timedelta(hours=1):
                day += timedelta(days=1)
                local += timedelta(days=1)
            prev = local
            t = local.timestamp()  # log clock is the Mac's local time
            body = mm.group(4)
            if body.startswith("live.py exited"):
                ev.append({"k": "restart", "t": t})
                continue
            s = RX["status"].match(body)
            if s:
                chans = {}
                for part in s.group(1).split(", "):
                    k, _, v = part.partition("=")
                    if k != "render queue":
                        chans[k] = v
                status.append((t, chans))
                continue
            for k in ("slot", "freed", "ended", "spike", "score", "ready", "trans", "err"):
                x = RX[k].match(body)
                if not x:
                    continue
                key = (k, x.group(1), int(t // 20))
                if key in seen:
                    break
                seen.add(key)
                e = {"k": k, "t": t, "ch": x.group(1)}
                if k == "slot":
                    v = re.search(r"(\d{1,3}(?:,\d{3})+|\d{3,})\s+\S*\s*$", x.group(2))
                    e["title"] = x.group(2)
                    e["viewers"] = int(v.group(1).replace(",", "")) if v else None
                elif k == "spike":
                    e.update(z=float(x.group(2)), ratio=float(x.group(3)), type=x.group(4))
                elif k == "score":
                    e.update(score=int(x.group(2)), chat=float(x.group(3)), audio=float(x.group(4)),
                             rendered="render queue" in x.group(5))
                elif k == "ready":
                    e.update(type=x.group(2), latency=int(x.group(3)), render=int(x.group(4)), file=x.group(5))
                elif k == "trans":
                    e.update(ok=int(x.group(2)), of=int(x.group(3)), secs=int(x.group(4)))
                elif k == "err":
                    e["msg"] = x.group(2)[:160]
                ev.append(e)
                break
    status.sort(key=lambda x: x[0])
    return ev, status


# ---------------------------------------------------------------- snapshots (panel.py calls take_snapshot)

_HELIX = None


def watchlist():
    logs = sorted(glob.glob(os.path.join(LOGDIR, "live-*.log")), key=os.path.getmtime)
    for p in reversed(logs):
        for ln in reversed(open(p, encoding="utf-8", errors="replace").read().splitlines()):
            m = re.match(r"^\d\d:\d\d:\d\d watchlist (.*?) → ", ln)
            if m:
                return [x.strip() for x in m.group(1).split(",") if x.strip()]
    return []


def recording_now():
    logs = sorted(glob.glob(os.path.join(LOGDIR, "live-*.log")), key=os.path.getmtime)
    if not logs:
        return []
    for ln in reversed(open(logs[-1], encoding="utf-8", errors="replace").read().splitlines()):
        m = re.match(r"^\d\d:\d\d:\d\d status: (.*)$", ln)
        if m:
            return [p.partition("=")[0] for p in m.group(1).split(", ") if p.endswith("=REC")]
    return []


def take_snapshot():
    """Viewers / game / title / uptime of every watchlist streamer on Twitch, appended to snapshots.jsonl."""
    global _HELIX
    sys.path.insert(0, HERE)
    import twitch_api
    wl = [w for w in watchlist() if not w.startswith("yt:")]
    rec = recording_now()
    row = {"t": time.time(), "rec": rec, "streams": {}}
    if wl:
        try:
            _HELIX = _HELIX or twitch_api.Helix()
            live = _HELIX.live(wl[:100])
        except Exception:
            _HELIX = None
            _HELIX = twitch_api.Helix()
            live = _HELIX.live(wl[:100])
        for login in wl:
            s = live.get(login.lower())
            row["streams"][login] = {"viewers": s["viewer_count"], "game": s["game_name"], "title": s["title"][:120],
                                     "started": s["started_at"], "lang": s.get("language")} if s else None
    with open(SNAPS, "a") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    return row


def refresh_yt_stats(P, lock):
    """Views / likes / comments for every posted video, per account. P = the publish module."""
    try:
        cache = json.load(open(YT))
    except (OSError, ValueError):
        cache = {}
    for name in P.load_accounts():
        with lock:
            P.use_account(name)
            ids = [p.get("video_id") for p in P.read_jsonl(P.POSTED) if p.get("video_id")]
            if not ids or not os.path.exists(P.TOKEN):
                continue
            try:
                yt = P.service()
            except BaseException as ex:  # service() sys.exit()s when the sign-in is gone
                cache.setdefault("_errors", {})[name] = str(ex)[:200]
                continue
        for i in range(0, len(ids), 50):
            try:
                r = yt.videos().list(part="statistics,status", id=",".join(ids[i:i + 50])).execute()
            except Exception as ex:
                cache.setdefault("_errors", {})[name] = str(ex)[:200]
                break
            for it in r.get("items", []):
                st = it.get("statistics", {})
                cache[it["id"]] = {"views": int(st.get("viewCount", 0)), "likes": int(st.get("likeCount", 0)),
                                   "comments": int(st.get("commentCount", 0)),
                                   "privacy": it.get("status", {}).get("privacyStatus"), "at": time.time()}
    cache["_at"] = time.time()
    with open(YT, "w") as fh:
        json.dump(cache, fh)
    return cache


# ---------------------------------------------------------------- clips

# Review-gate failure causes for the 📊 "Why the review gate failed clips" box (20 Nov: 228 of ~400 fails were "other",
# because only reasons starting with a CODE: were named). Order: the reviewer's own CODE -> learn.py's rejection
# classes (same classes the rule learner uses) -> the extra patterns below -> "other".
_LEARN_LABEL = {"nsfw": "NSFW", "layout": "LAYOUT", "incoherent_scenes": "INCOHERENT", "no_gameplay": "GAMEPLAY",
                "title_mismatch": "title claims what isn't shown", "no_payoff": "ends before payoff / no setup",
                "menu_screen": "menu / loading screen", "garbled_text": "garbled captions", "translation": "bad translation",
                "dark_night": "dark footage (no longer a fail)", "thumbnail": "thumbnail (no longer a fail)",
                "spoiler": "spoiler"}
_EXTRA = [
    ("ends before payoff / no setup", r"end card|live now|ride.?off|driving away|right back|unfinished (fragment|question)"
     r"|doesn.t end cleanly|ends? on (blurr?y|a blurred|the caption)|before the payoff completes"),
    ("payoff not visible", r"not (clearly |cleanly )?(visible|shown|seen)|never (visibly|clearly)|falls between frames"
     r"|isn.t cleanly shown|not visibly confirmed|does not land"),
    ("title rule (GTA 6 / streamer name)", r"gta 6.{0,40}(mandatory|required|must)|(lacks|missing|without|no literal)"
     r".{0,30}gta 6|streamer name|names streamer|unverifiable name"),
    ("slur / banned speech", r"slur|n-word|nigg|self-harm|kill (him|her)self"),
    ("blurred / washed-out frames", r"blur|washed|pink|underwater|black_s|black frame|black screen"),
    ("not live gameplay / scene jump", r"real-world|bodycam|not (live )?gta 6 gameplay|continuity|jumping between|timeline"),
    ("tags rule", r"hashtag|\btags?\b"),
    ("body-focus framing", r"rear|leggings|body-focus"),
]


def fail_cause(v):
    """One cause label for a reviewer's FAIL, or None when it is not a real fail (skipped to save a call, error)."""
    reason = (v.get("reason") or "").strip() or " ; ".join(v.get("issues") or [])
    if v.get("skipped") or v.get("error") or re.match(r"(not run|reviewer error)", reason, re.I):
        return None
    if not reason:
        return "no reason logged"
    m = re.match(r"^([A-Z]{4,}):", reason)
    if m:
        return m.group(1)
    try:
        sys.path.insert(0, HERE)
        from learn import classify
        k = next((c for c in classify(reason) if c != "other"), None)
        if k:
            return _LEARN_LABEL.get(k, k)
    except Exception:
        pass
    low = reason.lower()
    return next((lab for lab, pat in _EXTRA if re.search(pat, low)), "other")


def all_clips():
    rows = {}
    for p in glob.glob(os.path.join(OUTPUT, "*", "clips.jsonl")):
        for c in jl(p):
            f = c.get("file")
            if not f or is_test(f):
                continue
            src = src_of(f)
            ch = streamer(c, f)
            rows[f] = {"file": f, "key": clip_key(f), "src": src, "ch": ch.replace("yt:", "") if ch else "?",
                       "type": c.get("type"), "score": c.get("score"), "z": c.get("z"), "ratio": c.get("ratio"),
                       "moment": c.get("moment"), "ready": c.get("ready"), "hook": c.get("hook") or c.get("title"),
                       "exists": os.path.exists(f), "views_src": c.get("views")}
    review = {}
    for r in jl(os.path.join(YTSTATE, "review.jsonl")):
        review[r.get("file")] = r  # last verdict wins
    posted = {}
    for acc_dir in [YTSTATE] + [d for d in glob.glob(os.path.join(YTSTATE, "*")) if os.path.isdir(d)]:
        acc = "en" if acc_dir == YTSTATE else os.path.basename(acc_dir)
        seen = set()
        for p in reversed(jl(os.path.join(acc_dir, "posted.jsonl"))):  # latest record per video wins
            # 24 Nov: publish.py logs each upload twice (uploaded + "done"); counting both doubled every view total
            if p.get("video_id") in seen:
                continue
            seen.add(p.get("video_id"))
            base = re.sub(r"\.de\.mp4$", ".mp4", p.get("file", ""))
            posted.setdefault(base, []).append({"acc": acc, "id": p.get("video_id"), "url": p.get("url"),
                                                "at": p.get("at"), "title": p.get("title"), "slot": p.get("slot")})
    approved = set(lines(os.path.join(YTSTATE, "approved.txt")))
    for d in glob.glob(os.path.join(YTSTATE, "*", "approved.txt")):
        approved |= set(lines(d))
    hidden = set(lines(os.path.join(YTSTATE, "panel-hidden.txt")))
    try:
        yt = json.load(open(YT))
    except (OSError, ValueError):
        yt = {}
    for f in set(review) | set(posted):
        if f and f not in rows and not is_test(f):
            rows[f] = {"file": f, "key": clip_key(f), "src": src_of(f), "ch": streamer({"file": f}, f),
                       "type": None, "score": None, "exists": os.path.exists(f)}
    for f, r in rows.items():
        rv = review.get(f)
        if rv:
            v = rv.get("verdicts", {})
            r["review"] = {"passed": bool(rv.get("passed")), "votes": rv.get("votes"), "nsfw": bool(rv.get("nsfw")),
                           "secs": rv.get("secs"), "t": rv.get("ts"),
                           "who": {k: {"pass": x.get("pass"), "model": x.get("model"), "reason": x.get("reason"),
                                       "cause": fail_cause(x) if x.get("pass") is False else None}
                                   for k, x in v.items()},
                           "tech": rv.get("tech"),
                           # 20 Nov audit: severity policy (policy.py) - disposition + counts by severity
                           "disposition": rv.get("disposition") or ("approve" if rv.get("passed") else "reject"),
                           "policy": {k: (rv.get("policy") or {}).get(k) for k in ("reason", "score", "counts")}}
        ps = posted.get(f, [])
        for p in ps:
            p.update({k: yt.get(p["id"], {}).get(k) for k in ("views", "likes", "comments", "privacy")})
        r["posted"] = ps
        r["views"] = sum(p.get("views") or 0 for p in ps) if any(p.get("views") is not None for p in ps) else None
        r["approved"] = f in approved
        r["hidden"] = f in hidden
        r["latency"] = round(r["ready"] - r["moment"]) if r.get("ready") and r.get("moment") else None
        try:  # 23 Nov (from Clippy): context-gate kind + sub-scores and the cold-open tease, for the quality tables
            dj = json.load(open(os.path.splitext(f)[0] + ".decision.json"))
        except (OSError, ValueError):
            dj = {}
        g = dj.get("gate") or {}
        r["kind"] = g.get("kind")
        r["legible"] = g.get("legible")
        r["teased"] = bool((dj.get("final") or {}).get("tease")) if dj.get("final") else None
        first = min((p for p in ps if p.get("at")), key=lambda p: p["at"], default=None)
        r["post_hour"] = datetime.fromtimestamp(first["at"], CET).hour if first else None
        r["slot"] = first.get("slot") if first else None
    return list(rows.values()), yt


# ---------------------------------------------------------------- agents

ZAI_ROLE = [("claude_meta", "Clip writer (title/banner/caption)"), ("translat", "Translator (DE)"),
            ("text_agent", "Reviewer 2 · text"), ("sense_agent", "Reviewer 3 · sense"), ("visual", "Reviewer 1 · visual")]


def agent_table(sessions, llm, reviews):
    """Cost, calls, models and a usefulness signal for every agent, plus plain-language keep/watch/remove advice."""
    A = {}

    def a(name, kind):
        return A.setdefault(name, {"agent": name, "kind": kind, "usd": 0.0, "calls": 0, "sessions": 0, "tokens": 0,
                                   "out": 0, "models": {}, "first": None, "last": None, "fallbacks": 0, "fails": 0})

    for s in sessions:
        r = a(s.get("agent") or "?", "build" if s["kind"] in ("chat", "subagent") else "run")
        r["usd"] += s["usd"]
        r["calls"] += s["calls"]
        r["sessions"] += 1
        r["tokens"] += s["tin"] + s["tout"] + s["cread"] + s["cwrite"]
        r["out"] += s["tout"]
        for m, v in s["models"].items():
            mm = r["models"].setdefault(m, {"usd": 0, "calls": 0})
            mm["usd"] += v["usd"]
            mm["calls"] += v["calls"]
        r["first"] = min(filter(None, [r["first"], s.get("start")]), default=None)
        r["last"] = max(filter(None, [r["last"], s.get("end")]), default=None)
        if s["kind"] == "pipeline" and r["agent"] != "Health check (preflight)":
            r["fallbacks"] += 1  # a pipeline `claude -p` text call only happens when z.ai failed (llm.py backup)
    for e in llm:
        name = next((n for k, n in ZAI_ROLE if k in e.get("caller", "")), "z.ai · " + e.get("caller", "?"))
        r = a(name, "run")
        if e.get("backend") != "zai":
            continue  # the claude backup is already counted from its transcript
        r["calls"] += 1
        r["tokens"] += (e.get("in") or 0) + (e.get("out") or 0)
        r["out"] += e.get("out") or 0
        r["usd"] += ((e.get("in") or 0) * ZAI_PRICE[0] + (e.get("out") or 0) * ZAI_PRICE[1]) / 1e6
        r["fails"] += 0 if e.get("ok", True) else 1
        mm = r["models"].setdefault(e.get("model") or "glm (z.ai)", {"usd": 0, "calls": 0})
        mm["calls"] += 1
        t = iso(e["t"])
        r["first"] = min(filter(None, [r["first"], t]))
        r["last"] = max(filter(None, [r["last"], t]))

    # reviewer usefulness from every verdict ever given (not just the latest per clip)
    RV = {}
    names = {"visual": "Reviewer 1 · visual", "text": "Reviewer 2 · text", "sense": "Reviewer 3 · sense"}
    for row in reviews:
        v = row.get("verdicts") or {}
        v = {k: x for k, x in v.items() if not x.get("skipped")}  # visual not run to save money: not a verdict
        fails = [k for k, x in v.items() if x.get("pass") is False and not x.get("error")]
        for k, x in v.items():
            R = RV.setdefault(k, {"agent": names.get(k, k), "n": 0, "fails": 0, "solo": 0, "errors": 0, "nsfw": 0,
                                  "models": {}, "solo_examples": []})
            R["n"] += 1
            R["models"][x.get("model") or "?"] = R["models"].get(x.get("model") or "?", 0) + 1
            if x.get("error"):
                R["errors"] += 1
            elif x.get("pass") is False:
                R["fails"] += 1
                R["nsfw"] += (x.get("reason") or "").startswith("NSFW")
                if fails == [k]:
                    R["solo"] += 1
                    if len(R["solo_examples"]) < 3:
                        R["solo_examples"].append((x.get("reason") or "")[:140])
            # z.ai calls before llm.py logged them: count them from the verdicts so call counts stay complete
            if x.get("model") == "zai" and not any(e.get("caller", "").startswith("review:") for e in llm):
                r = a(names.get(k, k), "run")
                r["calls"] += 1
                mm = r["models"].setdefault("glm (z.ai, tokens not logged yet)", {"usd": 0, "calls": 0})
                mm["calls"] += 1
                if row.get("ts"):
                    t = iso(row["ts"])
                    r["first"] = min(filter(None, [r["first"], t]))
                    r["last"] = max(filter(None, [r["last"], t]))
    for R in RV.values():
        R["fail_rate"] = round(100 * R["fails"] / R["n"]) if R["n"] else None
        R["solo_rate"] = round(100 * R["solo"] / R["fails"]) if R["fails"] else None
        if R["agent"] in A:
            A[R["agent"]]["review"] = R

    rows = sorted(A.values(), key=lambda r: (-r["usd"], -r["calls"]))
    total = sum(r["usd"] for r in rows) or 1
    for r in rows:
        r["share"] = round(100 * r["usd"] / total, 1)
        r["usd_per_call"] = r["usd"] / r["calls"] if r["calls"] else None
        r["top_model"] = max(r["models"].items(), key=lambda kv: (kv[1]["usd"], kv[1]["calls"]))[0] if r["models"] else None

    # advice
    adv = []

    def say(level, agent, text):
        adv.append({"level": level, "agent": agent, "text": text})

    big = [R for R in RV.values() if R["n"] >= 8]
    for R in big:
        R["usd"] = A.get(R["agent"], {}).get("usd", 0)
        if R["fails"] == 0:
            say("remove", R["agent"], f"Passed all {R['n']} clips it saw. A gate that never says no adds time, not safety.")
        elif R["solo"]:
            say("keep", R["agent"], f"Caught {R['solo']} problem(s) nobody else caught ({R['solo_rate']}% of its fails), "
                f"e.g. “{R['solo_examples'][0]}”.")
        else:
            say("watch", R["agent"], f"Failed {R['fails']} of {R['n']} clips ({R['fail_rate']}%), but never alone: another "
                f"reviewer always failed the same clip.")
        if R["errors"] and R["errors"] / R["n"] > 0.15:
            say("watch", R["agent"], f"Errored on {R['errors']} of {R['n']} reviews; each error blocks the clip (fail-closed).")
    overlap = [R for R in big if R["fails"] and not R["solo"]]
    if len(overlap) >= 2:
        # dropping ONE overlapping reviewer changes no past decision; pick the one that is cheapest to lose
        cand = [R for R in overlap if "visual" not in R["agent"]] or overlap  # sense reads the visual reviewer's notes
        drop = min(cand, key=lambda R: (R["fails"], R["usd"]))
        say("remove", drop["agent"], f"Candidate to drop: in {drop['n']} reviews, removing it would not have changed a single "
            f"verdict (every clip it failed was failed by another reviewer too), and it fails the fewest clips. "
            f"Drop only one: the overlap is between them.")
        vis = next((R for R in overlap if "visual" in R["agent"]), None)
        if vis and vis["usd"] > 1:
            say("watch", vis["agent"], f"The most expensive reviewer (${vis['usd']:.2f}, Sonnet). Reviewer 3 reads its scene "
                f"description, so don't remove it; try Haiku (REVIEW_VISUAL_MODEL=haiku) and compare fail rates.")
    if big:
        n = max(R["n"] for R in big)
        ok = sum(1 for row in reviews if row.get("passed"))
        if n and ok / n < 0.15:
            say("watch", "3-agent gate", f"Only {ok} of {n} reviews passed. Either the clips are weak (see the score/viewer "
                f"tables) or the gate is stricter than the channel needs. Check a few FAILs by hand.")
    hc = A.get("Health check (preflight)")
    if hc and hc["usd"] > 0.05:
        say("remove", hc["agent"], f"{hc['calls']} 'Reply OK' pings cost ${hc['usd']:.2f} at API price. `claude --version` or "
            f"a z.ai ping checks the same thing for free.")
    recent = iso(time.time() - 12 * 3600)
    for r in rows:
        r["active"] = bool(r["last"] and r["last"] >= recent)
        if r["kind"] == "run" and r["fallbacks"] >= 3 and r["active"]:
            say("watch", r["agent"], f"Ran on Claude Haiku {r['fallbacks']}× (z.ai backup, or before z.ai was wired in). "
                f"From now on llm.py logs every z.ai miss, so this number shows real fallbacks.")
    build = [r for r in rows if r["kind"] == "build"]
    if build:
        top = max(build, key=lambda r: r["usd"])
        m = top["top_model"]
        say("watch", top["agent"], f"{top['share']}% of all money is {top['agent'].lower()} on {m}. Building/fixing the pipeline "
            f"costs far more than running it; longer sessions re-read a big context on every turn (cache reads).")
    subs = [r for r in rows if r["agent"].startswith("Subagent")]
    for r in subs:
        if r["usd"] > 1 and r["sessions"]:
            say("watch", r["agent"], f"{r['sessions']} runs, ${r['usd']:.2f} (${r['usd'] / r['sessions']:.2f} each).")
    ll = A.get("Learning loop (hourly)")
    if ll:
        try:
            changes = sum(1 for ln in open(os.path.join(ROOT, "research", "LEARNING-LOG.md")) if ln.startswith(("- ", "* ")))
        except OSError:
            changes = 0
        say("watch", ll["agent"], f"{ll['sessions']} runs, ${ll['usd']:.2f}, {changes} logged changes. Keep it if those "
            f"changes move pass-rate or views; otherwise run it every 3 h instead of hourly.")
    order = {"remove": 0, "watch": 1, "keep": 2}
    adv.sort(key=lambda x: order[x["level"]])
    return {"rows": rows, "advice": adv, "reviewers": list(RV.values())}


# ---------------------------------------------------------------- everything

def collect():
    now = time.time()
    sessions = claude_sessions()
    llm = jl(LLM_LOG)
    events, status = parse_live_logs()
    snaps = jl(SNAPS)
    clips, ytc = all_clips()

    # --- money / tokens
    kinds = {}
    hours = {}
    models = {}
    for s in sessions:
        k = kinds.setdefault(s["kind"], {"usd": 0, "sessions": 0, "calls": 0, "tin": 0, "tout": 0, "cread": 0, "cwrite": 0})
        k["sessions"] += 1
        for f in ("usd", "calls", "tin", "tout", "cread", "cwrite"):
            k[f] += s[f]
        for h, v in s["hours"].items():
            hours.setdefault(h, {})
            hours[h][s["kind"]] = hours[h].get(s["kind"], 0) + v
        for m, v in s["models"].items():
            mm = models.setdefault(m, {"usd": 0, "calls": 0})
            mm["usd"] += v["usd"]
            mm["calls"] += v["calls"]
    zai = {"calls": 0, "tin": 0, "tout": 0, "fails": 0, "secs": 0, "by": {}, "backend": {}}
    for e in llm:
        b = e.get("backend", "?")
        zai["backend"][b] = zai["backend"].get(b, 0) + 1
        if b != "zai":
            continue
        zai["calls"] += 1
        zai["fails"] += 0 if e.get("ok", True) else 1
        zai["tin"] += e.get("in", 0) or 0
        zai["tout"] += e.get("out", 0) or 0
        zai["secs"] += e.get("secs", 0) or 0
        who = e.get("caller", "?")
        zai["by"][who] = zai["by"].get(who, 0) + 1
        h = hour(e["t"])
        hours.setdefault(h, {})
        hours[h]["zai_tok"] = hours[h].get("zai_tok", 0) + (e.get("in", 0) or 0) + (e.get("out", 0) or 0)
    zai["usd"] = (zai["tin"] * ZAI_PRICE[0] + zai["tout"] * ZAI_PRICE[1]) / 1e6
    agents = agent_table(sessions, llm, jl(os.path.join(YTSTATE, "review.jsonl")))

    # review Sonnet cost per clip
    rcost = {}
    for s in sessions:
        if s["kind"] == "review" and s.get("clip"):
            rcost[s["clip"]] = rcost.get(s["clip"], 0) + s["usd"]
    for c in clips:
        c["review_usd"] = next((v for k, v in rcost.items() if k.endswith(c["key"][-40:]) or c["key"].endswith(k[-40:])), None)

    # --- streams
    ST = {}

    def st(ch):
        ch = ch.replace("yt:", "").lower()
        return ST.setdefault(ch, {"ch": ch, "rec_min": 0, "slots": 0, "ends": 0, "viewers": [], "spikes": 0, "z": [],
                                  "ratio": [], "game_sp": 0, "talk_sp": 0, "scored": 0, "rendered": 0, "low": 0,
                                  "scores": [], "ready": 0, "latency": [], "render": [], "trans": 0, "trans_s": [],
                                  "errors": 0, "err_last": None, "first": None, "last": None})

    for (t1, c1), (t2, _) in zip(status, status[1:] + [(status[-1][0] + 120, {})] if status else []):
        gap = min(t2 - t1, 300) / 60
        for ch, v in c1.items():
            if v == "REC":
                s = st(ch)
                s["rec_min"] += gap
                s["first"] = s["first"] or t1
                s["last"] = t1
                h = hour(t1)
                hours.setdefault(h, {})
                hours[h]["rec_min"] = hours[h].get("rec_min", 0) + gap
    restarts = 0
    for e in events:
        if e["k"] == "restart":
            restarts += 1
            continue
        s = st(e["ch"])
        h = hour(e["t"])
        hours.setdefault(h, {})
        k = e["k"]
        if k == "slot":
            s["slots"] += 1
            if e.get("viewers"):
                s["viewers"].append(e["viewers"])
        elif k == "ended":
            s["ends"] += 1
        elif k == "spike":
            s["spikes"] += 1
            s["z"].append(e["z"])
            s["ratio"].append(e["ratio"])
            s["game_sp" if e["type"] == "game" else "talk_sp"] += 1
            hours[h]["spikes"] = hours[h].get("spikes", 0) + 1
        elif k == "score":
            s["scored"] += 1
            s["scores"].append(e["score"])
            s["rendered" if e["rendered"] else "low"] += 1
        elif k == "ready":
            s["ready"] += 1
            s["latency"].append(e["latency"])
            s["render"].append(e["render"])
            hours[h]["rendered"] = hours[h].get("rendered", 0) + 1
        elif k == "trans":
            s["trans"] += e["ok"]
            s["trans_s"].append(e["secs"])
        elif k == "err":
            s["errors"] += 1
            s["err_last"] = e["msg"]
    # viewers from snapshots (only while that streamer was being recorded, plus all-live for context)
    for sn in snaps:
        h = hour(sn["t"])
        hours.setdefault(h, {})
        recv = 0
        for ch, v in (sn.get("streams") or {}).items():
            if not v:
                continue
            s = st(ch)
            s.setdefault("snap_viewers", []).append(v["viewers"])
            if ch in sn.get("rec", []):
                s["viewers"].append(v["viewers"])
                recv += v["viewers"]
            s["game"] = v.get("game")
            s["lang"] = v.get("lang")
        if recv:
            hours[h]["rec_viewers"] = max(hours[h].get("rec_viewers", 0), recv)
    avg = lambda a: round(sum(a) / len(a), 1) if a else None
    for c in clips:
        s = st(c["ch"])
        s.setdefault("clips", []).append(c)
    streams = []
    for ch, s in ST.items():
        cl = s.pop("clips", [])
        rv = [c for c in cl if c.get("review")]
        s.update(
            rec_min=round(s["rec_min"]), avg_viewers=avg(s["viewers"]), peak_viewers=max(s["viewers"]) if s["viewers"] else None,
            live_viewers=avg(s.pop("snap_viewers", [])),
            spikes_per_h=round(s["spikes"] / (s["rec_min"] / 60), 2) if s["rec_min"] >= 10 else None,
            avg_z=avg(s.pop("z")), avg_ratio=avg(s.pop("ratio")), avg_score=avg(s.pop("scores")),
            render_rate=round(100 * s["rendered"] / s["scored"]) if s["scored"] else None,
            avg_latency=avg(s.pop("latency")), avg_render=avg(s.pop("render")), avg_trans=avg(s.pop("trans_s")),
            clips=len(cl), reviewed=len(rv), passed=sum(1 for c in rv if c["review"]["passed"]),
            nsfw=sum(1 for c in rv if c["review"]["nsfw"]),
            pass_rate=round(100 * sum(1 for c in rv if c["review"]["passed"]) / len(rv)) if rv else None,
            posted=sum(1 for c in cl if c.get("posted")), views=sum(c.get("views") or 0 for c in cl),
            clip_score=avg([c["score"] for c in cl if isinstance(c.get("score"), (int, float))]),
        )
        s.pop("viewers")
        streams.append(s)
    streams.sort(key=lambda s: (-(s["rec_min"] or 0), -s["clips"]))

    # --- hourly clip outcomes
    for c in clips:
        if c.get("review") and c["review"].get("t"):
            h = hour(c["review"]["t"])
            hours.setdefault(h, {})
            hours[h]["reviewed"] = hours[h].get("reviewed", 0) + 1
            if c["review"]["passed"]:
                hours[h]["passed"] = hours[h].get("passed", 0) + 1
        for p in c.get("posted", []):
            if p.get("at"):
                h = hour(p["at"])
                hours.setdefault(h, {})
                hours[h]["posted"] = hours[h].get("posted", 0) + 1

    # --- quality buckets
    def bucket(rows, keyf, edges, labels):
        out = []
        for lo, hi, lab in zip(edges, edges[1:] + [1e18], labels):
            sub = [c for c in rows if keyf(c) is not None and lo <= keyf(c) < hi]
            rv = [c for c in sub if c.get("review")]
            vw = [c["views"] for c in sub if c.get("views") is not None]
            out.append({"label": lab, "n": len(sub), "reviewed": len(rv),
                        "pass_rate": round(100 * sum(c["review"]["passed"] for c in rv) / len(rv)) if rv else None,
                        "posted": sum(1 for c in sub if c.get("posted")), "avg_views": avg(vw),
                        "avg_score": avg([c["score"] for c in sub if isinstance(c.get("score"), (int, float))])})
        return out

    vmap = {s["ch"]: s["avg_viewers"] or s["live_viewers"] for s in streams}
    for c in clips:
        c["stream_viewers"] = vmap.get(c["ch"])
    quality = {
        "by_score": bucket(clips, lambda c: c.get("score") if isinstance(c.get("score"), (int, float)) else None,
                           [0, 35, 50, 70], ["< 35", "35–49", "50–69", "70+"]),
        "by_viewers": bucket(clips, lambda c: c.get("stream_viewers"), [0, 20000, 50000, 100000],
                             ["< 20k", "20k–50k", "50k–100k", "100k+"]),
        "by_type": [dict(b, label=t) for t in ("game", "talk") for b in
                    bucket([c for c in clips if c.get("type") == t], lambda c: 1, [0], [t])],
        "by_src": [dict(b, label=s) for s in sorted({c["src"] for c in clips}) for b in
                   bucket([c for c in clips if c["src"] == s], lambda c: 1, [0], [s])],
        # 23 Nov, borrowed from Clippy insights: which kinds of moment / hooks / posting times earn views
        "by_kind": [dict(b, label=k) for k in sorted({c["kind"] for c in clips if c.get("kind")}) for b in
                    bucket([c for c in clips if c.get("kind") == k], lambda c: 1, [0], [k])],
        "by_legible": bucket(clips, lambda c: c.get("legible"), [0, 4, 7], ["0-3", "4-6", "7-10"]),
        "by_tease": [dict(b, label=lab) for v, lab in ((True, "cold-open tease"), (False, "no tease")) for b in
                     bucket([c for c in clips if c.get("teased") is v], lambda c: 1, [0], [lab])],
        "by_post_hour_cet": bucket([c for c in clips if c.get("post_hour") is not None], lambda c: c["post_hour"],
                                   [0, 6, 12, 18], ["00-05", "06-11", "12-17", "18-23"]),
        "by_slot": [dict(b, label=sl) for sl in sorted({c["slot"] for c in clips if c.get("slot")}) for b in
                    bucket([c for c in clips if c.get("slot") == sl], lambda c: 1, [0], [sl])],
    }
    reasons = {}
    for c in clips:
        for who, v in (c.get("review") or {}).get("who", {}).items():
            r = v.get("cause") if v.get("pass") is False else None
            if r:  # None = not a real fail (reviewer skipped to save a paid call, or errored)
                reasons.setdefault(who, {}).setdefault(r, 0)
                reasons[who][r] += 1

    claude_usd = sum(k["usd"] for k in kinds.values())
    rendered = sum(s["ready"] for s in streams) + sum(1 for c in clips if c["src"] != "live")
    reviewed = sum(1 for c in clips if c.get("review"))
    passed = sum(1 for c in clips if c.get("review") and c["review"]["passed"])
    posted_n = sum(1 for c in clips if c.get("posted"))
    starts = [s["start"] for s in sessions if s.get("start")]
    totals = {
        "first": min(starts) if starts else None, "now": iso(now),
        "claude_usd": claude_usd, "zai_usd": zai["usd"], "total_usd": claude_usd + zai["usd"],
        "tokens": sum(k["tin"] + k["tout"] + k["cread"] + k["cwrite"] for k in kinds.values()) + zai["tin"] + zai["tout"],
        "sessions": sum(1 for s in sessions if s["kind"] == "chat"),
        "subagents": sum(1 for s in sessions if s["kind"] == "subagent"),
        "pipeline_calls": sum(s["calls"] for s in sessions if s["kind"] in ("review", "pipeline")) + zai["calls"],
        "rec_hours": round(sum(s["rec_min"] for s in streams) / 60, 1),
        "streamers": sum(1 for s in streams if s["rec_min"] or s["clips"]),
        "spikes": sum(s["spikes"] for s in streams), "clips": len(clips), "rendered": rendered,
        "reviewed": reviewed, "passed": passed, "posted": posted_n, "restarts": restarts,
        "views": sum(c.get("views") or 0 for c in clips), "errors": sum(s["errors"] for s in streams),
        "build_usd": kinds.get("chat", {}).get("usd", 0) + kinds.get("subagent", {}).get("usd", 0),
        "run_usd": kinds.get("review", {}).get("usd", 0) + kinds.get("pipeline", {}).get("usd", 0) + zai["usd"],
    }
    totals["usd_per_clip"] = totals["run_usd"] / rendered if rendered else None
    totals["usd_per_passed"] = totals["total_usd"] / passed if passed else None
    totals["usd_per_post"] = totals["total_usd"] / posted_n if posted_n else None

    for s in sessions:
        s.pop("hours", None)
    out = {
        "generated": iso(now), "totals": totals, "kinds": kinds, "models": models, "zai": zai,
        "hours": [dict(v, h=h) for h, v in sorted(hours.items())],
        "sessions": sorted(sessions, key=lambda s: s.get("start") or "", reverse=True),
        "streams": streams, "clips": sorted(clips, key=lambda c: c.get("ready") or c.get("moment") or 0, reverse=True),
        "quality": quality, "reasons": reasons, "agents": agents["rows"], "advice": agents["advice"],
        "reviewers": agents["reviewers"], "snapshots": len(snaps),
        "last_snapshot": snaps[-1] if snaps else None, "yt_at": ytc.get("_at"), "yt_errors": ytc.get("_errors"),
        "zai_price": ZAI_PRICE,
    }
    tmp = LATEST + ".tmp"
    with open(tmp, "w") as fh:
        json.dump(out, fh, ensure_ascii=False)
    os.replace(tmp, LATEST)
    return out


def report(d):
    T = d["totals"]
    m = lambda x: f"${x:,.2f}" if x is not None else "–"
    L = [f"# Clipping project — analytics report", "", f"Generated {d['generated']} · data from {T['first']}", "",
         "## Totals", "",
         f"- Money (API list price): **{m(T['total_usd'])}** — building/chat {m(T['build_usd'])}, running the pipeline {m(T['run_usd'])}",
         f"- Tokens: {T['tokens']:,} · chat sessions {T['sessions']} · pipeline model calls {T['pipeline_calls']}",
         f"- Streams recorded: {T['rec_hours']} h across {T['streamers']} streamers · chat spikes {T['spikes']}",
         f"- Clips: {T['clips']} made · {T['reviewed']} reviewed · {T['passed']} passed the 3-agent gate · {T['posted']} posted · {T['views']:,} views",
         f"- Cost per rendered clip (run cost): {m(T['usd_per_clip'])} · per passed clip (all-in): {m(T['usd_per_passed'])} · per post: {m(T['usd_per_post'])}",
         f"- live.py restarts: {T['restarts']} · logged errors: {T['errors']}", "",
         "## Agents (who works, which model, cost)", "", "| agent | job | main model | calls | tokens | cost | share | fails · alone |",
         "|---|---|---|---:|---:|---:|---:|---:|"] + [
        f"| {a['agent']} | {'building' if a['kind'] == 'build' else 'pipeline'} | {a['top_model']} | {a['calls']} | {a['tokens']:,} | "
        f"{m(a['usd'])} | {a['share']}% | " + (f"{a['review']['fail_rate']}% · {a['review']['solo']}" if a.get('review') else "–") + " |"
        for a in d["agents"]] + ["", "### Advice", ""] + [f"- **{x['level'].upper()}** {x['agent']}: {x['text']}" for x in d["advice"]] + ["",
         "## Streamers", "", "| streamer | rec min | avg viewers | spikes/h | avg z | scored | rendered % | clips | pass % | posted | views |",
         "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for s in d["streams"]:
        L.append(f"| {s['ch']} | {s['rec_min']} | {s['avg_viewers'] or s['live_viewers'] or '–'} | {s['spikes_per_h'] or '–'} | "
                 f"{s['avg_z'] or '–'} | {s['scored']} | {s['render_rate'] if s['render_rate'] is not None else '–'} | "
                 f"{s['clips']} | {s['pass_rate'] if s['pass_rate'] is not None else '–'} | {s['posted']} | {s['views']} |")
    for name, rows in d["quality"].items():
        L += ["", f"## Quality {name.replace('_', ' ')}", "", "| bucket | clips | reviewed | pass % | posted | avg views | avg score |",
              "|---|---:|---:|---:|---:|---:|---:|"]
        for b in rows:
            L.append(f"| {b['label']} | {b['n']} | {b['reviewed']} | {b['pass_rate'] if b['pass_rate'] is not None else '–'} | "
                     f"{b['posted']} | {b['avg_views'] if b['avg_views'] is not None else '–'} | {b['avg_score'] or '–'} |")
    L += ["", "## Why the review gate failed clips", ""]
    for who, r in d["reasons"].items():
        L.append(f"- {who}: " + ", ".join(f"{k} {v}" for k, v in sorted(r.items(), key=lambda x: -x[1])))
    L += ["", "## Money by model", ""]
    for k, v in sorted(d["models"].items(), key=lambda x: -x[1]["usd"]):
        L.append(f"- {k}: {m(v['usd'])} over {v['calls']} calls")
    L.append(f"- z.ai GLM: {d['zai']['calls']} calls, {d['zai']['tin'] + d['zai']['tout']:,} tokens, {m(d['zai']['usd'])}")
    p = os.path.join(DIR, "REPORT.md")
    with open(p, "w") as fh:
        fh.write("\n".join(L) + "\n")
    return p


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "summary"
    if cmd == "snapshot":
        print(json.dumps(take_snapshot(), indent=1)[:2000])
    else:
        t0 = time.time()
        d = collect()
        if cmd == "report":
            print("wrote", report(d))
        print(json.dumps(d["totals"], indent=1))
        print(f"({time.time() - t0:.1f}s, {len(d['sessions'])} sessions, {len(d['clips'])} clips, {len(d['streams'])} streams)")
