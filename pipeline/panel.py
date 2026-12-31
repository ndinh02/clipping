#!/usr/bin/env python3
"""Live control panel: watch the recorded streams, review finished clips, approve them per YouTube account.

  .venv/bin/python pipeline/panel.py              # http://localhost:8790  (this Mac only)
  .venv/bin/python pipeline/panel.py --lan        # also reachable from your phone on the same Wi-Fi (prints a
                                                  #   link with a secret key; without the key every request is refused)

It only reads the pipeline's files and writes the same approval files `publish.py approve` writes
(output/youtube/approved.txt, output/youtube/<account>/approved.txt). The publish watchers pick approvals up on
their next loop and keep their own pacing (gap / cap / streak), so "approve" means "post when it's allowed".
Panel-only state: output/youtube/panel-hidden.txt (clips you dismissed from the review list).
Standard library only; launch.sh starts it automatically.
"""
import argparse, glob, json, os, re, secrets, socket, subprocess, sys, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import publish as P  # noqa: E402  (reuses the exact queue / approval logic the watchers use)
import publish_ig as IG  # noqa: E402  (Instagram status: what publish_ig.py watch posted / will post)
import analytics as AN  # noqa: E402  (the Analytics tab: cost, tokens, agents, streams, clip quality)

ROOT = P.ROOT
OUTPUT = os.path.realpath(os.path.join(ROOT, "output"))
BUFFER = os.path.join(ROOT, ".buffer")
LOGDIR = os.path.join(OUTPUT, "live", "logs")
HIDDEN = os.path.join(P.ROOT_STATE, "panel-hidden.txt")
FRAMES = os.path.realpath(os.path.join(tempfile.gettempdir(), "clip-panel"))
LOCK = threading.Lock()  # publish.py keeps the current account in module globals
KEY = None
os.makedirs(FRAMES, exist_ok=True)


# ---------- state ----------

# Owner 24 Nov: the panel watches the EN YouTube channel + Instagram, not the DE channel (its watcher still posts).
# PANEL_ACCOUNTS="en de" brings DE back into the panel.
PANEL_ACCOUNTS = os.environ.get("PANEL_ACCOUNTS", "en").split()


def accounts():
    """Accounts shown in the panel: in PANEL_ACCOUNTS, with a channel in accounts.json and a saved sign-in."""
    out = {}
    for k, v in P.load_accounts().items():
        _, tok = P.account_paths(k)
        if k in PANEL_ACCOUNTS and v.get("channel") and os.path.exists(tok):
            out[k] = v
    return out


# same defaults as `publish_ig.py watch` (launch.sh runs it without flags)
def ig_args():
    """Same settings `publish_ig.py watch` starts with (config instagram.* + its flag defaults). 29 Nov: the old
    hard-coded copy (20/day, 20 min, no pick) made the panel show the wrong cap and 0 waiting."""
    try:
        c = IG.ig_cfg()
    except Exception:
        c = {}
    return argparse.Namespace(follow="en", gap=float(c.get("gap_min", 180)), daily_max=int(c.get("daily_max", 6)),
                              pick=c.get("pick", "best"), min_priority=float(c.get("min_priority", 0)), max_age=12,
                              delay=0, max_secs=42, overflow=True, overflow_age=36, every=60, dry_run=True)


def ig_state():
    """Instagram summary + per-clip status. Read-only: Instagram mirrors the EN channel's public posts by itself."""
    if not os.path.exists(IG.SECRET):
        return None, {}
    try:
        user = json.load(open(IG.SECRET)).get("username", "")  # only the handle; the token never leaves the file
    except (OSError, ValueError):
        user = ""
    IG_ARGS = ig_args()
    done, yt = IG.ig_posted(), IG.yt_posted(IG_ARGS.follow)
    try:
        due = [r["file"] for r in IG.due(IG_ARGS)]
    except Exception:
        due = []
    recent = IG.recent_posts()
    last = max((r.get("t", 0) for r in done.values()), default=0)
    running = subprocess.run(["pgrep", "-f", "pipeline/publish_ig.py watch"], capture_output=True).returncode == 0
    summary = {"user": user, "used": len(recent), "cap": IG_ARGS.daily_max, "waiting": len(due), "running": running,
               "next": max(0, last + IG_ARGS.gap * 60 - time.time()) if len(recent) < IG_ARGS.daily_max else None}
    per = {}
    for f, r in done.items():
        if r.get("event") == "done":
            per[f] = {"state": "posted", "url": r.get("url")}
        elif r.get("event") == "publishing":
            per[f] = {"state": "unconfirmed"}
    for i, f in enumerate(due):
        per.setdefault(f, {"state": "next" if i == 0 else "queued", "pos": i + 1})
    for f, r in yt.items():  # public on YouTube but not due: too old or too long
        if f not in per:
            video = r.get("uploaded") or f
            long_ = os.path.exists(video) and IG.video_secs(video) > IG_ARGS.max_secs
            per[f] = {"state": "skipped", "why": f"longer than {IG_ARGS.max_secs:g}s" if long_ else "too old"}
    return summary, per


def ns_for(name, acc):
    return P.argparse.Namespace(auto=False, min_score=None, gap=15, daily_max=20, launch=True, max_age=6,
                                max_streak=1, lang=acc.get("lang", name), streamers=acc.get("streamers", []),
                                channel=acc.get("channel", ""))


def read_lines(p):
    try:
        return {ln.strip() for ln in open(p, encoding="utf-8")} - {""}
    except OSError:
        return set()


def live_status():
    logs = sorted(glob.glob(os.path.join(LOGDIR, "live-*.log")), key=os.path.getmtime)
    chans, queue, tail, when = {}, None, [], None
    if logs:
        lines = open(logs[-1], encoding="utf-8", errors="replace").read().splitlines()
        tail = lines[-40:]
        for ln in reversed(lines):
            m = re.match(r"^(\d\d:\d\d:\d\d) status: (.*)$", ln)
            if m:
                when = m.group(1)
                for part in m.group(2).split(", "):
                    k, _, v = part.partition("=")
                    if k == "render queue":
                        queue = v
                    else:
                        chans[k] = v
                break
    running = subprocess.run(["pgrep", "-f", "lanes/streamer/live.py"], capture_output=True).returncode == 0
    return {"running": running, "channels": chans, "render_queue": queue, "at": when, "log": tail}


_DUR = {}


def duration_secs(f):
    """Clip length, cached by mtime (ffprobe once per file version)."""
    try:
        mt = os.path.getmtime(f)
    except OSError:
        return None
    hit = _DUR.get(f)
    if hit and hit[0] == mt:
        return hit[1]
    try:
        d = round(float(IG.video_secs(f)), 1)
    except Exception:
        d = None
    _DUR[f] = (mt, d)
    return d


_TERMS = {"mtime": None, "terms": []}


def search_terms():
    """Searched names (missions, places, endings...) from config/search_terms.json, longest first."""
    p = os.path.join(ROOT, "config", "search_terms.json")
    try:
        mt = os.path.getmtime(p)
    except OSError:
        return []
    if _TERMS["mtime"] != mt:
        out = set()

        def walk(x, key=""):
            if isinstance(x, str):
                if not key.startswith("_") and len(x) > 3:
                    out.add(x)
            elif isinstance(x, list):
                for y in x:
                    walk(y, key)
            elif isinstance(x, dict):
                if "term" in x:
                    walk(x["term"], key)
                else:
                    for k, v in x.items():
                        if k in ("generic", "places_too_common") or k.startswith("_") or isinstance(v, (int, float)):
                            continue
                        walk(v, k)
        try:
            walk(json.load(open(p, encoding="utf-8")))
        except (OSError, ValueError):
            pass
        out = {x for x in out if not re.match(r"(?i)gta\b|grand theft", x)}  # the game name is not a search hit
        _TERMS.update(mtime=mt, terms=sorted(out, key=len, reverse=True))
    return _TERMS["terms"]


def search_term_of(title):
    t = f" {(title or '').lower()} "
    return next((x for x in search_terms() if f" {x.lower()} " in t or f" {x.lower()}" in t), None)


def social_title(base, ext):
    """First line of CLIP.ig.txt / CLIP.tiktok.txt (what that platform shows as the caption opener)."""
    try:
        with open(base + ext, encoding="utf-8") as fh:
            return next((ln.strip() for ln in fh if ln.strip()), "")
    except OSError:
        return ""


def platform_caps():
    try:
        import clipcfg
        ig, tt = clipcfg.get("instagram") or {}, clipcfg.get("tiktok") or {}
    except Exception:
        ig, tt = {}, {}
    return {"youtube": 180.0, "instagram": float(ig.get("max_secs") or 42),
            "tiktok": float(tt.get("max_secs") or 35)}


FIT_WHY = {"jank": "jank meme: feed pick", "easter_egg": "easter egg: feed pick",
           "feed_short": "short + legible: fits", "ranking": "daily ranking: fits"}


def clip_format_info(f):
    """(format, legible, route) for the panel: route = how render_seam's waterfall picked the format."""
    try:
        import platformfit
        fmt, lg = platformfit.clip_format(f), platformfit.legible(f)
        d = platformfit._jload(platformfit._base(f) + ".decision.json")
    except Exception:
        return "feed_short", None, {}
    rt = d.get("format_route") or {}
    return fmt, lg, {k: rt.get(k) for k in ("auto", "kind", "term", "stamp") if rt.get(k) not in (None, "")}


def platform_fit(f, platform, dur):
    """(ok, short reason) for the format rule alone (platformfit.fits); a broken check fails closed."""
    try:
        import platformfit
        ok, why = platformfit.fits(f, platform, secs=dur or 0.0)
    except Exception as e:
        return False, f"fit check failed: {e}"[:80]
    if ok:
        return ok, FIT_WHY.get(why, "fits")
    m = re.match(r"format (\w+) not for", why)
    if m:
        return ok, f"skipped: {m.group(1).replace('_', ' ')} is not a {platform} format"
    m = re.match(r"\w+ (\d+)s > ([\d.]+)s", why)
    if m:
        return ok, f"skipped: {m.group(1)} s, cap {m.group(2)} s"
    m = re.match(r"feed_short legible (\S+) < (\S+)", why)
    if m:
        return ok, ("skipped: never scored for legibility" if m.group(1) == "?"
                    else f"skipped: legible {float(m.group(1)):g}, needs {m.group(2)}")
    return ok, "skipped: " + why


IG_UPLOAD_MAX_S = 43.0   # publish_ig.UPLOAD_MAX_S


def set_clip_target(f, platform, on):
    """One per-clip tick in the panel. Off = the owner keeps the clip off that platform. On where the format rule
    skips the clip = force it there (the owner's call; review, rights and upload limits still apply)."""
    import ownergate
    if platform not in ownergate.PLATFORMS:
        raise ValueError(f"unknown platform {platform!r}")
    t = ownergate.targets(f)
    t[platform] = bool(on)
    ownergate.set_targets(f, t)
    if platform != "youtube":
        ownergate.set_force(f, {platform: bool(on) and not platform_fit(f, platform, duration_secs(f))[0]})


def platform_view(f, platform, dur, on_globally):
    """What the panel shows per platform: rule verdict, the owner's force, the global switch -> will it post?"""
    import ownergate
    if platform == "youtube":
        rule_ok, note = True, "takes every format"
    else:
        rule_ok, note = platform_fit(f, platform, dur)
    forced = platform != "youtube" and ownergate.forced(f, platform)
    fits = rule_ok
    if forced and not rule_ok:
        if platform == "instagram" and dur and dur > IG_UPLOAD_MAX_S:
            note = f"your pick, but Instagram uploads fail over {IG_UPLOAD_MAX_S:g} s"
        else:
            fits, note = True, "your pick (rule: " + note.replace("skipped: ", "") + ")"
    if not on_globally:
        fits, note = False, f"{platform.capitalize() if platform != 'tiktok' else 'TikTok'} is switched off for every clip"
    return {"fits": fits, "rule_ok": rule_ok, "forced": forced, "on": on_globally, "note": note}


def state():
    import ownergate
    caps = platform_caps()
    plat_on = ownergate.platforms()
    accs = accounts()
    hidden = read_lines(HIDDEN)
    kept = read_lines(KEEP)
    notes = {}
    for n in P.read_jsonl(NOTES):  # latest note per clip
        notes[n.get("file")] = {k: n.get(k) for k in ("note", "status", "result", "ts", "stage")}
    per = {}
    with LOCK:
        for name, acc in accs.items():
            P.use_account(name)
            a = ns_for(name, acc)
            e = P.effective(a)
            ok, done = P.approved(), P.posted()
            good = {c["file"]: g for c, g in P.pending(e)}
            last, n = P.streak()
            per[name] = {
                "channel": acc["channel"], "lang": a.lang, "streamers": a.streamers,
                "window": e.label, "gap": e.gap, "cap": e.daily_max, "used": P.posts_today(),
                "next": max(0, P.last_post_time() + e.gap * 60 - time.time()),
                "auto": bool(e.auto), "min_score": e.min_score, "streak": [last, n],
                "approved": ok, "posted": {f: p.get("url") for f, p in done.items()}, "good": good,
            }
        mode = P.get_mode()
        clips = P.clips()
    ig, ig_per = ig_state()
    revs = {}
    for rv in P.read_jsonl(P.REVIEW_LOG):
        if rv.get("file"):
            revs[rv["file"]] = rv  # last verdict wins
    REJECT_DELETE_S = 180  # review.py deletes rejected clips 3 min after the verdict
    rows = []
    for c in clips[:120]:
        f = c["file"]
        m = P.sidecar(f)
        base = os.path.splitext(f)[0]
        r = {
            "file": f, "rel": os.path.relpath(f, ROOT), "streamer": P.streamer_of(c), "score": c.get("score"),
            "type": c.get("type") or m.get("TYPE"), "ready": c.get("ready") or os.path.getmtime(f),
            "title": m.get("TITLE") or "", "banner": m.get("BANNER") or c.get("hook") or "",
            "caption": m.get("CAPTION") or "", "pin": m.get("PIN") or "", "vod": c.get("vod"),
            "thumb": base + ".thumb.jpg" if os.path.exists(base + ".thumb.jpg") else None,
            "hidden": f in hidden, "variants": {}, "acc": {}, "note": notes.get(f),
        }
        rv = revs.get(f)
        if rv and not rv.get("passed") and any(k in f for k in kept):  # owner pressed Cancel: no delete, no 2nd try
            vs = rv.get("verdicts") or {}
            why = next((f"{k}: {v.get('reason')}" for k, v in vs.items() if not v.get("pass") and not v.get("skipped")), "")
            r["review"] = {"status": "kept", "reason": why[:220]}
        elif rv and rv.get("passed"):
            r["review"] = {"status": "approved", "second": bool(rv.get("second_chance")),
                           "score": (rv.get("policy") or {}).get("score")}
        elif rv and rv.get("disposition") in ("hold", "error") and (rv.get("disposition") == "hold" or rv.get("retry")):
            # 20 Nov audit: no blocker (or reviewers down after a retry); the owner decides
            pol = rv.get("policy") or {}
            r["review"] = {"status": "hold", "reason": (pol.get("reason") or "")[:260], "score": pol.get("score"),
                           "policy_ok": bool(pol.get("policy_approved")),
                           "delete_at": rv["ts"] + float(HOLD_H) * 3600}
        elif rv and rv.get("disposition") == "repair":
            r["review"] = {"status": "pending", "second": True}
        elif rv and rv.get("second_chance_pending"):  # review.py is applying the reviewers' feedback + re-reviewing
            r["review"] = {"status": "pending", "second": True}
        elif rv:
            vs = rv.get("verdicts") or {}
            why = next((f"{k}: {v.get('reason') or '; '.join(map(str, v.get('issues') or []))}" for k, v in vs.items()
                        if not v.get("pass") and not v.get("skipped")), "")
            pending_retry = rv.get("errors") and not rv.get("retry")
            pol = (rv.get("policy") or {}).get("reason")
            why = (pol or why)
            r["review"] = {"status": "pending" if pending_retry else "rejected", "reason": why[:220],
                           "delete_at": None if pending_retry else rv["ts"] + REJECT_DELETE_S}
        else:  # review.py reviews every clip (owner, 18 Nov)
            r["review"] = {"status": "pending"}

        for name, s in per.items():
            if f in s["posted"]:
                st = "posted"
            elif f in s["approved"]:
                st = "approved"
            elif f not in s["good"]:
                st = "blocked"   # already on another channel, or a gate holds it
            elif s["good"][f]:
                st = "auto"      # will go out without approval (auto/sleep mode)
            else:
                st = "review"
            r["acc"][name] = {"state": st, "url": s["posted"].get(f)}
        if ig is not None:
            r["ig"] = ig_per.get(f, {"state": "waiting"})  # waiting = not public on YouTube yet
        r["decision"] = os.path.exists(base + ".decision.json")
        dur = duration_secs(f)
        r["duration_secs"] = dur
        r["search_term"] = search_term_of(r["title"])
        own = ownergate.entry(f)
        r["owner"] = {k: own[k] for k in ("hold", "reject") if own.get(k)}
        r["targets"] = ownergate.targets(f)
        ig_t, tt_t = social_title(base, ".ig.txt"), social_title(base, ".tiktok.txt")
        # 30 Nov: the format router (render_seam.choose_format) + platformfit decide where a clip may go
        fmt, lg, route = clip_format_info(f)
        r.update(format=fmt, legible=lg, format_route=route)
        pv = {p: platform_view(f, p, dur, plat_on[p]) for p in ("youtube", "instagram", "tiktok")}
        r["platform_variants"] = {
            "youtube": {"label": "YouTube Shorts" + (" · Search" if fmt in ("search_mission", "small_search") else ""),
                        "title": r["title"], "durationSecs": dur, **pv["youtube"]},
            "instagram": {"label": f"Instagram Reel (≤{caps['instagram']:g}s)", "title": ig_t or r["title"],
                          "durationSecs": dur, **pv["instagram"]},
            "tiktok": {"label": f"TikTok (≤{caps['tiktok']:g}s)", "title": (tt_t or r["title"]).split(" #")[0],
                       "durationSecs": dur, **pv["tiktok"]},
        }
        if rv:
            vs = rv.get("verdicts") or {}
            r["verdicts"] = [{"reviewer": k, "pass": bool(v.get("pass")), "quality": v.get("quality"),
                              "reason": str(v.get("reason") or "")[:240], "model": v.get("model")}
                             for k, v in vs.items() if v and not v.get("skipped")]
        rows.append(r)
    for s in per.values():
        for k in ("approved", "posted", "good"):
            s.pop(k)
    try:
        import clipcfg
        rem = clipcfg.due_reminders()
    except Exception:
        rem = []
    try:
        import comments
        dem = [{k: c.get(k) for k in ("id", "author", "text", "request", "likes", "video_title")} for c in comments.demands()]
    except Exception:
        dem = []
    return {"now": time.time(), "mode": mode, "accounts": per, "ig": ig, "live": live_status(), "clips": rows,
            "platforms": plat_on,
            "reminders": rem, "pendingDemands": dem}


# ---------- actions ----------

def approve(f, name, on=True):
    with LOCK:
        P.use_account(name)
        if on and os.path.exists(f):
            P.add_lines(P.APPROVED, [f])
        elif not on:
            P.remove_lines(P.APPROVED, lambda x: x == f)


def hide(f, on=True):
    have = read_lines(HIDDEN)
    have = have | {f} if on else have - {f}
    with open(HIDDEN, "w") as fh:
        fh.writelines(x + "\n" for x in sorted(have))
    if on:
        keep(f, False)  # hiding = remove it, so it is no longer kept either


try:
    import clipcfg
    HOLD_H = clipcfg.get("review").get("hold_expire_h", 12)
except Exception:
    HOLD_H = 12
KEEP = os.path.join(P.ROOT_STATE, "keep.txt")  # owner 20 Nov: Cancel on a rejected clip (review.py kept())
NOTES = os.path.join(P.ROOT_STATE, "owner-notes.jsonl")  # comment box on kept clips -> review.py process_notes()


def add_note(f, note):
    """Queue the owner's comment: review.py rewrites the text following it, then runs all 3 reviewers again."""
    note = " ".join(str(note or "").split())[:1000]
    if not note:
        raise ValueError("empty note")
    with LOCK, P.locked(NOTES):  # review.py rewrites this file from another process
        with open(NOTES, "a", encoding="utf-8") as fh:
            fh.write(json.dumps({"ts": time.time(), "file": f, "note": note, "status": "queued"}, ensure_ascii=False) + "\n")


def keep(f, on=True):
    """Cancel the auto-delete + second-try audit of a rejected clip (genuine clip, title/description fixed by hand)."""
    with LOCK:
        have = read_lines(KEEP)
        have = have | {f} if on else have - {f}
        with open(KEEP, "w") as fh:
            fh.writelines(x + "\n" for x in sorted(have))


def set_mode(m):
    with LOCK:
        os.makedirs(P.ROOT_STATE, exist_ok=True)
        with open(P.MODE, "w") as fh:
            fh.write(m)


def segments(ch):
    segs = sorted(glob.glob(os.path.join(BUFFER, ch, "*.ts")), key=lambda p: int(re.sub(r"\D", "", os.path.basename(p)) or 0))
    return segs[:-1]  # the newest one is still being written


def frame(ch):
    segs = segments(ch)
    if not segs:
        return None
    out = os.path.join(FRAMES, f"{ch}.jpg")
    src = segs[-1]
    stamp = out + ".src"
    if os.path.exists(out) and os.path.exists(stamp) and open(stamp).read() == src:
        return out  # still the same segment: reuse the frame
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", src, "-frames:v", "1", "-vf", "scale=640:-2", "-q:v", "6", out],
                   capture_output=True, timeout=15)
    with open(stamp, "w") as fh:
        fh.write(src)
    return out if os.path.exists(out) else None


def cover(f):
    """A card picture for a clip: its cover (CLIP.thumb.jpg) or, without one, a frame at 40% of the clip
    (cached in the temp dir per file version)."""
    base = os.path.splitext(f)[0]
    if os.path.exists(base + ".thumb.jpg"):
        return base + ".thumb.jpg"
    import hashlib
    out = os.path.join(FRAMES, "cover-" + hashlib.md5(f"{f}|{os.path.getmtime(f)}".encode()).hexdigest()[:16] + ".jpg")
    if not os.path.exists(out):
        at = max(0.5, (duration_secs(f) or 10) * 0.4)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{at:.1f}", "-i", f, "-frames:v", "1", "-vf", "scale=360:-2",
                        "-q:v", "5", out], capture_output=True, timeout=20)
    return out if os.path.exists(out) else None


def peek(ch, secs=30):
    """The last ~30 s of a recording as a browser-playable mp4 (stream copy, takes about a second)."""
    segs = segments(ch)[-max(1, secs // 6):]
    if not segs:
        return None
    lst = os.path.join(FRAMES, f"{ch}.txt")
    out = os.path.join(FRAMES, f"{ch}-peek.mp4")
    with open(lst, "w") as fh:
        fh.writelines(f"file '{s}'\n" for s in segs)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                    "-bsf:a", "aac_adtstoasc", "-movflags", "+faststart", out], capture_output=True, timeout=30)
    return out if os.path.exists(out) else None


# ---------- analytics ----------

_AN = {"t": 0, "d": None}
AN_LOCK = threading.Lock()


ANALYSIS_RUN = os.path.join(OUTPUT, "perf", "analysis_run.json")


def _perf_busy():
    return subprocess.run(["pgrep", "-f", "pipeline/perf.py (collect|analyze)"], capture_output=True).returncode == 0


def analysis_run():
    """{started, finished, ok, error, running} of the last panel-started analysis (1 Dec, Home page)."""
    try:
        r = json.load(open(ANALYSIS_RUN))
    except (OSError, ValueError):
        r = {}
    r["running"] = bool(r.get("started") and not r.get("finished") and _perf_busy())
    if r.get("started") and not r.get("finished") and not r["running"]:
        r["error"] = r.get("error") or "interrupted (panel restarted mid-run?)"
    return r


def start_analysis():
    """perf.py collect, then analyze --explain (real views -> per-video 7-day table + reasons). False if one runs."""
    if _perf_busy():
        return False
    py = os.path.join(ROOT, ".venv", "bin", "python")

    def save(d):
        tmp = ANALYSIS_RUN + ".tmp"
        json.dump(d, open(tmp, "w"))
        os.replace(tmp, ANALYSIS_RUN)

    def work():
        st = {"started": time.time()}
        save(st)
        with open(os.path.join(LOGDIR, "perf-panel.log"), "a") as log:
            for step in (["collect"], ["analyze", "--explain"]):
                r = subprocess.run([py, "pipeline/perf.py", *step], cwd=ROOT, stdout=log, stderr=subprocess.PIPE,
                                   text=True)
                log.write(r.stderr)
                if r.returncode:
                    st.update(finished=time.time(), ok=False,
                              error=f"perf.py {step[0]} exit {r.returncode}: {(r.stderr.strip().splitlines() or [''])[-1][:200]}")
                    return save(st)
        st.update(finished=time.time(), ok=True)
        save(st)

    os.makedirs(os.path.dirname(ANALYSIS_RUN), exist_ok=True)
    save({"started": time.time()})
    threading.Thread(target=work, daemon=True).start()
    return True


_POSTED = {"t": 0, "d": {}}


def posted_urls():
    """file -> [{where, url}] over every panel YouTube account + Instagram. Cached 60 s (the Produce tab polls)."""
    if time.time() - _POSTED["t"] < 60:
        return _POSTED["d"]
    out = {}
    with LOCK:
        for name, acc in accounts().items():
            P.use_account(name)
            for f, p in P.posted().items():
                if p.get("url"):
                    out.setdefault(f, []).append({"where": f"YouTube {acc.get('channel') or name}", "url": p["url"]})
    try:
        for f, r in IG.ig_posted().items():
            if r.get("event") == "done" and r.get("url"):
                out.setdefault(f, []).append({"where": "Instagram", "url": r["url"]})
    except Exception:
        pass
    _POSTED.update(t=time.time(), d=out)
    return out


_PIPES = {"t": 0, "d": None}


def pipelines_data():
    """2 Dec: every video pipeline (lanes) with its services, counts and recent videos. Cached 20 s."""
    if _PIPES["d"] is None or time.time() - _PIPES["t"] > 20:
        import pipelines
        _PIPES.update(t=time.time(), d=pipelines.summary(posted_urls()))
    return _PIPES["d"]


def pipeline_service(svc, on):
    """./launch.sh start|stop <svc> for a pipeline or helper service (detached; its loop keeps it up)."""
    import pipelines
    if svc not in pipelines.service_state():
        raise ValueError(f"unknown service {svc!r}")
    subprocess.Popen(["zsh", "./launch.sh", "start" if on else "stop", svc], cwd=ROOT, start_new_session=True,
                     stdout=open(os.path.join(LOGDIR, "panel-services.log"), "a"), stderr=subprocess.STDOUT)
    _PIPES["d"] = None


def home_data():
    """GET /api/home: what the Home page needs, cheap (reads files, no API calls)."""
    import perf
    rep = perf.jload(perf.REPORT, {})
    queue = 0
    for c in state()["clips"]:   # same rules as stateOf() in panel.html: only 'needs review' counts
        en = ((c.get("acc") or {}).get("en") or {}).get("state") or "review"
        rv = (c.get("review") or {}).get("status")
        own = c.get("owner") or {}
        if en in ("posted", "approved", "auto") or own.get("reject") or c.get("hidden") or rv in ("rejected", "hold") \
                or own.get("hold"):
            continue
        queue += 1
    plats = rep.get("platforms") or {}
    feats = ("streamer", "source", "length", "post_et", "crowd_2h", "kind", "score", "format", "title_name",
             "late_stream", "search_desk")

    def block(key, legacy=False):
        """One platform's 7-day verdicts, drivers and LLM reasons (2 Dec: YouTube, Instagram and TikTok)."""
        pl = plats.get(key) or {}
        p7 = pl.get("posts_7d") or (rep.get("posts_7d") if legacy else None) or {}
        for side in ("top", "bottom"):   # cleanup.py deletes posted files: no cover to ask for then
            for p in p7.get(side) or []:
                if p.get("file") and not os.path.exists(p["file"]):
                    p["file"] = None
        ex = pl.get("explain") or (rep.get("explain") if legacy else None) or {}
        # strongest feature buckets (enough posts): the "what wins / what loses" chart
        bs = [b for f in feats for b in (pl.get("tables") or {}).get(f, []) if b.get("enough") and b.get("lift")]
        drivers = sorted([b for b in bs if b["lift"] >= 1.25], key=lambda b: -b["lift"])[:6] + \
            sorted([b for b in bs if b["lift"] <= 0.7], key=lambda b: b["lift"])[:6]
        return {"connected": bool(pl),
                "drivers": [{k: b.get(k) for k in ("feature", "value", "lift", "n", "hit_rate", "avg")} for b in drivers],
                "posts_7d": {k: p7.get(k) for k in ("days", "n", "median", "hit_views", "dead_views", "top", "bottom")},
                "explain": {k: ex.get(k) for k in ("summary", "why_winners", "why_dead", "per_video", "at", "by")},
                "channel": {k: pl.get(k) for k in ("posts", "settled", "views", "hits", "dead", "median")}}

    by = {"youtube": block("youtube_en", legacy=True), "instagram": block("instagram"), "tiktok": block("tiktok")}
    if not by["tiktok"]["connected"]:
        try:
            import publish_tiktok as TT
            scope = (TT.secret().get("scope") or "") if os.path.exists(TT.SECRET) else ""
        except Exception:
            scope = ""
        by["tiktok"]["why_empty"] = (
            "TikTok sends no view numbers yet: the sign-in lacks the video.list permission." if scope else
            "TikTok is not signed in.")
        by["tiktok"]["connect_cmd"] = ".venv/bin/python pipeline/publish_tiktok.py auth --scopes user.info.basic,video.upload,video.list"
    return {"queue": queue, "analysed_at": rep.get("at"), "run": analysis_run(), "by_platform": by,
            **{k: by["youtube"][k] for k in ("drivers", "posts_7d", "explain", "channel")},
            "alerts": rep.get("alerts") or []}


def analytics_data(max_age=20):
    with AN_LOCK:
        if not _AN["d"] or time.time() - _AN["t"] > max_age:
            _AN["d"], _AN["t"] = AN.collect(), time.time()
        return _AN["d"]


def analytics_loop():
    """Stream snapshot every 5 min (Twitch viewers/game/title), YouTube views every 30 min. Errors never stop it."""
    last_yt = 0
    while True:
        try:
            AN.take_snapshot()
        except Exception as ex:
            print("analytics snapshot failed:", ex, flush=True)
        if time.time() - last_yt > 1800:
            last_yt = time.time()
            try:
                AN.refresh_yt_stats(P, LOCK)
            except Exception as ex:
                print("analytics yt stats failed:", ex, flush=True)
        time.sleep(300)


def csv_of(rows, cols):
    import csv, io
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(cols)
    for r in rows:
        w.writerow([json.dumps(r.get(c), ensure_ascii=False) if isinstance(r.get(c), (dict, list)) else r.get(c) for c in cols])
    return buf.getvalue()


# ---------- http ----------

TYPES = {".mp4": "video/mp4", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png"}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def allowed(self):
        if not KEY or self.client_address[0] in ("127.0.0.1", "::1"):
            return True  # the Mac itself never needs the key; only Wi-Fi devices do
        q = parse_qs(urlparse(self.path).query)
        cookie = self.headers.get("Cookie", "")
        return q.get("k", [""])[0] == KEY or f"panelkey={KEY}" in cookie

    def send(self, code, body, ctype="application/json", extra=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body).encode()
        elif isinstance(body, str):
            body = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        self.wfile.write(body)

    def file(self, p):
        p = os.path.realpath(p)
        if not (p.startswith(OUTPUT + os.sep) or p.startswith(FRAMES + os.sep)) or not os.path.isfile(p):
            return self.send(404, {"error": "not found"})
        size = os.path.getsize(p)
        ctype = TYPES.get(os.path.splitext(p)[1].lower(), "application/octet-stream")
        start, end = 0, size - 1
        rng = re.match(r"bytes=(\d*)-(\d*)", self.headers.get("Range", ""))
        if rng:
            if rng.group(1):
                start = int(rng.group(1))
                end = int(rng.group(2)) if rng.group(2) else end
            elif rng.group(2):
                start = max(0, size - int(rng.group(2)))
            end = min(end, size - 1)
        self.send_response(206 if rng else 200)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        self.send_header("Cache-Control", "no-store" if p.startswith(FRAMES) else "max-age=60")
        if rng:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        self.end_headers()
        with open(p, "rb") as fh:
            fh.seek(start)
            left = end - start + 1
            try:
                while left > 0:
                    chunk = fh.read(min(256 * 1024, left))
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    left -= len(chunk)
            except (BrokenPipeError, ConnectionResetError):
                pass

    def do_GET(self):
        if not self.allowed():
            return self.send(403, "forbidden: open the link with ?k=… that panel.py printed", "text/plain")
        u = urlparse(self.path)
        q = parse_qs(u.query)
        try:
            if u.path == "/":
                extra = {"Set-Cookie": f"panelkey={KEY}; Path=/; SameSite=Strict"} if KEY else None
                return self.send(200, open(os.path.join(HERE, "panel.html"), encoding="utf-8").read(),
                                 "text/html; charset=utf-8", extra)
            if u.path == "/api/state":
                return self.send(200, state())
            if u.path == "/api/home":   # 1 Dec: Home page (review queue + per-video analysis at 7 days)
                return self.send(200, home_data())
            if u.path == "/api/perf":   # perf.py report: real views -> lessons (24 Nov)
                import perf
                return self.send(200, perf.jload(perf.REPORT, {}))
            if u.path == "/api/analytics":
                return self.send(200, analytics_data(0 if q.get("fresh") else 20))
            if u.path == "/api/insights":   # 29 Nov phase 2: Insights tab (perf stats + Studio export + cost)
                import insights
                import audience
                threading.Thread(target=audience.refresh_if_stale, daemon=True).start()   # twice a day, if signed in
                # cost comes from the analytics cache (analytics_loop keeps it warm); never wait ~30 s for a rebuild
                return self.send(200, insights.build(_AN["d"], tuple(PANEL_ACCOUNTS)))
            if u.path == "/api/produce/search":   # 29 Nov phase 3: moments from viewer clips + mission cards
                import produce
                rows = produce.search(q.get("q", [""])[0], q.get("streamer", [""])[0], q.get("source", ["all"])[0],
                                      limit=60, include_unrighted=bool(q.get("all")), any_game=bool(q.get("anygame")))
                idx = produce.index()
                streamers = sorted({v["streamer"] for v in idx["vods"].values() if v["streamer"]})
                return self.send(200, {"results": rows, "indexed": len(idx["moments"]), "vods": len(idx["vods"]),
                                       "streamers": [{"name": n, "rights": produce.rights_ok(n)[0]} for n in streamers],
                                       "suggestions": produce.suggestions()})
            if u.path == "/api/produce/jobs":
                import produce
                return self.send(200, {"jobs": produce.jobs()[-40:][::-1], "worker": produce.worker_running()})
            if u.path == "/api/pipelines":   # 2 Dec: every lane's pipeline + its recent videos (Produce tab)
                return self.send(200, pipelines_data())
            if u.path == "/api/comments":   # 29 Nov phase 4: watcher comments (synced every 30 min in the background)
                import comments
                threading.Thread(target=comments.sync, daemon=True).start()   # no-op while the last sync is fresh
                d = comments.load()
                rows = sorted(d["comments"].values(), key=lambda c: c.get("published") or "", reverse=True)
                return self.send(200, {"comments": rows[:200], "synced": d.get("synced"), "errors": d.get("errors") or {},
                                       "demands": len(comments.demands())})
            if u.path == "/api/channels":   # 29 Nov phase 5: editable posting settings
                import channelcfg
                return self.send(200, channelcfg.read_all())
            if u.path == "/api/analytics.csv":
                d = analytics_data()
                t = q.get("t", ["clips"])[0]
                rows = {"clips": d["clips"], "streams": d["streams"], "agents": d["agents"], "sessions": d["sessions"],
                        "hours": d["hours"]}.get(t)
                if rows is None:
                    return self.send(404, {"error": "unknown table"})
                cols = sorted({k for r in rows for k in r}, key=lambda k: (k not in ("agent", "ch", "file", "h", "id", "title"), k))
                return self.send(200, csv_of(rows, cols), "text/csv; charset=utf-8",
                                 {"Content-Disposition": f'attachment; filename="clipping-{t}.csv"'})
            if u.path == "/api/analytics/report":
                pth = AN.report(analytics_data(0))
                return self.send(200, open(pth, encoding="utf-8").read(), "text/markdown; charset=utf-8",
                                 {"Content-Disposition": 'attachment; filename="REPORT.md"'})
            if u.path == "/api/decision":  # per-clip decision record (decision.py), compact
                f = os.path.realpath(q.get("f", [""])[0])
                if not f.startswith(OUTPUT + os.sep):
                    return self.send(400, {"error": "bad file"})
                import decision
                return self.send(200, decision.read(f) or {"error": "no decision record for this clip"})
            if u.path == "/media":
                return self.file(q.get("f", [""])[0])
            if u.path == "/cover":
                f = os.path.realpath(q.get("f", [""])[0])
                if not f.startswith(OUTPUT + os.sep) or not os.path.exists(f):
                    return self.send(404, {"error": "no clip"})
                pic = cover(f)
                return self.file(pic) if pic else self.send(404, {"error": "no frame"})
            if u.path == "/frame":
                ch = re.sub(r"[^\w:.-]", "", q.get("ch", [""])[0]).replace(":", "_")
                f = frame(ch)
                return self.file(f) if f else self.send(404, {"error": "no recording"})
            if u.path == "/peek":
                ch = re.sub(r"[^\w:.-]", "", q.get("ch", [""])[0]).replace(":", "_")
                f = peek(ch)
                return self.file(f) if f else self.send(404, {"error": "no recording"})
        except Exception as ex:
            return self.send(500, {"error": f"{type(ex).__name__}: {ex}"})
        self.send(404, {"error": "not found"})

    def do_POST(self):
        if not self.allowed():
            return self.send(403, {"error": "forbidden"})
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length") or 0)) or b"{}")
            f = os.path.realpath(body.get("file", "")) if body.get("file") else ""
            if f and not f.startswith(OUTPUT + os.sep):
                return self.send(400, {"error": "bad file"})
            path = urlparse(self.path).path
            if path in ("/api/approve", "/api/unapprove"):
                if body.get("account") not in accounts():
                    return self.send(400, {"error": "unknown account"})
                approve(f, body["account"], path == "/api/approve")
            elif path == "/api/hold" and f:
                import ownergate
                ownergate.set_hold(f, bool(body.get("on", True)), body.get("reason") or "")
            elif path in ("/api/reject", "/api/restore") and f:
                import ownergate
                on = path == "/api/reject"
                ownergate.set_reject(f, on, body.get("reason") or "")
                if on:
                    for name in accounts():
                        approve(f, name, False)   # a rejected clip leaves the approved list too
                hide(f, on)
            elif path == "/api/publish" and f:
                # "Publish now" = approve for the panel's accounts; the watchers still apply pacing, review and rights
                import ownergate
                if ownergate.entry(f).get("hold") or ownergate.entry(f).get("reject"):
                    return self.send(400, {"error": "clip is on hold or rejected: resume / restore it first"})
                if isinstance(body.get("targets"), dict):
                    ownergate.set_targets(f, body["targets"])
                for name in accounts():
                    if ownergate.targets(f).get("youtube"):
                        approve(f, name, True)
            elif path == "/api/clip/update" and f:
                import ownergate
                import retitle
                if body.get("target"):
                    try:
                        set_clip_target(f, str(body["target"]), bool(body.get("on")))
                    except ValueError as ex:
                        return self.send(400, {"error": str(ex)})
                if isinstance(body.get("targets"), dict):
                    ownergate.set_targets(f, body["targets"])
                fields = {k: body[k] for k in ("title", "caption") if isinstance(body.get(k), str)}
                try:
                    changed = retitle.set_text(f, fields) if fields else []
                except ValueError as ex:
                    return self.send(400, {"error": str(ex)})
                return self.send(200, {"ok": True, "changed": changed})
            elif path in ("/api/hide", "/api/unhide"):
                hide(f, path == "/api/hide")
            elif path in ("/api/keep", "/api/unkeep"):
                keep(f, path == "/api/keep")
            elif path == "/api/note" and f:
                keep(f, True)   # a commented clip is kept (never auto-deleted while you work on it)
                add_note(f, body.get("note"))
            elif path in ("/api/perf/enable", "/api/perf/disable"):
                import perf
                try:
                    perf.set_status(str(body.get("id", "")), "enabled" if path.endswith("enable") else "disabled")
                except SystemExit as ex:
                    return self.send(400, {"error": str(ex)})
            elif path in ("/api/insights/refresh", "/api/analysis/run"):   # collect + analyze --explain, background
                started = start_analysis()
                return self.send(200, {"ok": True, "started": started, "run": analysis_run()})
            elif path == "/api/produce/submit":
                import produce
                try:
                    job = produce.submit(str(body.get("vod", "")), body.get("t"), str(body.get("streamer", "")),
                                         str(body.get("title") or ""), fmt=str(body.get("format") or ""))
                except (ValueError, TypeError) as ex:
                    return self.send(400, {"error": str(ex)})
                return self.send(200, {"ok": True, "job": job})
            elif path == "/api/pipelines/service":   # 2 Dec: start/stop one pipeline service from the Produce tab
                try:
                    pipeline_service(str(body.get("service", "")), bool(body.get("on")))
                except ValueError as e:
                    return self.send(400, {"error": str(e)})
                return self.send(200, {"ok": True})
            elif path == "/api/produce/cancel":
                import produce
                return self.send(200, {"ok": produce.cancel(str(body.get("id", "")))})
            elif path == "/api/comments/sync":
                import comments
                new, tot, errs = comments.sync(force=True)
                return self.send(200, {"ok": True, "new": new, "total": tot, "errors": errs})
            elif path in ("/api/comments/draft", "/api/comments/reply", "/api/comments/status"):
                import comments
                cid = str(body.get("id", ""))
                try:
                    if path.endswith("draft"):
                        rec = comments.draft(cid)
                    elif path.endswith("reply"):   # the owner pressed Send on exactly this text
                        rec = comments.reply(cid, body.get("text"))
                    else:
                        rec = comments.set_status(cid, str(body.get("status", "")))
                except (KeyError, ValueError, RuntimeError) as ex:
                    return self.send(400, {"error": str(ex).strip("'")})
                return self.send(200, {"ok": True, "comment": rec})
            elif path == "/api/channels/save":
                import channelcfg
                plat = body.get("platform")
                try:
                    if plat == "youtube":
                        n = channelcfg.save_youtube(str(body.get("name", "")), body.get("gap"), body.get("cap"))
                        return self.send(200, {"ok": True, "windows": n, "live": True})
                    if plat in channelcfg.LIMITS and isinstance(body.get("values"), dict):
                        changed = channelcfg.save_platform(plat, body["values"])
                        return self.send(200, {"ok": True, "changed": changed, "live": False})
                except (ValueError, KeyError) as ex:
                    return self.send(400, {"error": str(ex).strip("'")})
                return self.send(400, {"error": "bad request"})
            elif path == "/api/channels/restart":
                import channelcfg
                try:
                    return self.send(200, {"ok": True, **channelcfg.restart(str(body.get("platform", "")))})
                except ValueError as ex:
                    return self.send(400, {"error": str(ex)})
            elif path == "/api/platform":   # 30 Nov: global on/off per platform (every publisher, live)
                import ownergate
                try:
                    return self.send(200, {"ok": True, "platforms": ownergate.set_platform(
                        str(body.get("platform", "")), bool(body.get("on")))})
                except ValueError as ex:
                    return self.send(400, {"error": str(ex)})
            elif path == "/api/reminder/done" and body.get("text"):
                import clipcfg
                clipcfg.reminder_done(str(body["text"]))
            elif path == "/api/mode" and body.get("mode") in ("awake", "sleep"):
                set_mode(body["mode"])
            else:
                return self.send(404, {"error": "not found"})
            return self.send(200, {"ok": True})
        except Exception as ex:
            return self.send(500, {"error": f"{type(ex).__name__}: {ex}"})


def main():
    global KEY
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--port", type=int, default=8790)
    ap.add_argument("--lan", action="store_true", help="listen on the Wi-Fi too (phone), protected by a secret key")
    a = ap.parse_args()
    host = "127.0.0.1"
    if a.lan:
        host = "0.0.0.0"
        kf = os.path.join(ROOT, ".secrets", "panel_key.txt")
        KEY = open(kf).read().strip() if os.path.exists(kf) else None
        if not KEY:
            KEY = secrets.token_urlsafe(16)
            os.makedirs(os.path.dirname(kf), exist_ok=True)
            with open(kf, "w") as fh:
                fh.write(KEY)
    threading.Thread(target=analytics_loop, daemon=True).start()
    try:   # a produce job left "running" by a worker that died goes back to the queue (once)
        import produce
        produce.recover()
        if any(j["status"] == "queued" for j in produce.jobs()):
            produce.start_worker()
    except Exception as ex:
        print("produce recover failed:", ex, flush=True)
    srv = ThreadingHTTPServer((host, a.port), H)
    print(f"clip panel → http://localhost:{a.port}" + (f"/?k={KEY}" if KEY else ""), flush=True)
    if a.lan:
        ip = subprocess.run(["ipconfig", "getifaddr", "en0"], capture_output=True, text=True).stdout.strip() \
            or socket.gethostbyname(socket.gethostname())
        print(f"phone      → http://{ip}:{a.port}/?k={KEY}", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
