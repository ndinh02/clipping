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
IG_ARGS = argparse.Namespace(follow="en", gap=20, daily_max=20, max_age=12, delay=0, max_secs=42)


def ig_state():
    """Instagram summary + per-clip status. Read-only: Instagram mirrors the EN channel's public posts by itself."""
    if not os.path.exists(IG.SECRET):
        return None, {}
    try:
        user = json.load(open(IG.SECRET)).get("username", "")  # only the handle; the token never leaves the file
    except (OSError, ValueError):
        user = ""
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
                                max_streak=3, lang=acc.get("lang", name), streamers=acc.get("streamers", []),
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
    running = subprocess.run(["pgrep", "-f", "pipeline/live.py"], capture_output=True).returncode == 0
    return {"running": running, "channels": chans, "render_queue": queue, "at": when, "log": tail}


def state():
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

        for lang in [l for l in ("de",) if l in per]:  # translation preview only when its channel is in the panel
            v = f"{base}.{lang}.mp4"
            if os.path.exists(v):
                r["variants"][lang] = {"file": v, "title": P.sidecar(v).get("TITLE", ""),
                                       "thumb": f"{base}.{lang}.thumb.jpg" if os.path.exists(f"{base}.{lang}.thumb.jpg") else None}
        for name, s in per.items():
            if f in s["posted"]:
                st = "posted"
            elif f in s["approved"]:
                st = "approved"
            elif f not in s["good"]:
                st = "blocked"   # already on another channel and no translation for this one
            elif s["good"][f]:
                st = "auto"      # will go out without approval (auto/sleep mode)
            else:
                st = "review"
            r["acc"][name] = {"state": st, "url": s["posted"].get(f)}
        if ig is not None:
            r["ig"] = ig_per.get(f, {"state": "waiting"})  # waiting = not public on YouTube yet
        r["decision"] = os.path.exists(base + ".decision.json")
        rows.append(r)
    for s in per.values():
        for k in ("approved", "posted", "good"):
            s.pop(k)
    try:
        import clipcfg
        rem = clipcfg.due_reminders()
    except Exception:
        rem = []
    return {"now": time.time(), "mode": mode, "accounts": per, "ig": ig, "live": live_status(), "clips": rows,
            "reminders": rem}


# ---------- actions ----------

def approve(f, name, on=True):
    with LOCK:
        P.use_account(name)
        have = P.approved()
        if on and f not in have and os.path.exists(f):
            with open(P.APPROVED, "a") as fh:
                fh.write(f + "\n")
        elif not on and f in have:
            lines = [ln for ln in open(P.APPROVED, encoding="utf-8") if ln.strip() != f]
            tmp = P.APPROVED + ".tmp"
            with open(tmp, "w") as fh:
                fh.writelines(lines)
            os.replace(tmp, P.APPROVED)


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
    with LOCK:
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
            if u.path == "/api/perf":   # perf.py report: real views -> lessons (24 Nov)
                import perf
                return self.send(200, perf.jload(perf.REPORT, {}))
            if u.path == "/api/analytics":
                return self.send(200, analytics_data(0 if q.get("fresh") else 20))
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
    srv = ThreadingHTTPServer((host, a.port), H)
    print(f"clip panel → http://localhost:{a.port}" + (f"/?k={KEY}" if KEY else ""), flush=True)
    if a.lan:
        ip = subprocess.run(["ipconfig", "getifaddr", "en0"], capture_output=True, text=True).stdout.strip() \
            or socket.gethostbyname(socket.gethostname())
        print(f"phone      → http://{ip}:{a.port}/?k={KEY}", flush=True)
    srv.serve_forever()


if __name__ == "__main__":
    main()
