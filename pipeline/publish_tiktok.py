#!/usr/bin/env python3
"""Auto-send finished clips to TikTok through TikTok's official Content Posting API (borrowed from Clippy, 24 Nov).

  .venv/bin/python pipeline/publish_tiktok.py auth           # one-time: client key/secret + sign in (see WORKFLOW.md)
  .venv/bin/python pipeline/publish_tiktok.py check          # token works? which account? which privacy levels?
  .venv/bin/python pipeline/publish_tiktok.py queue          # what would go out next
  .venv/bin/python pipeline/publish_tiktok.py run            # send what is due now (one per --gap)
  .venv/bin/python pipeline/publish_tiktok.py watch          # loop forever (launch.sh service "tiktok")
  .venv/bin/python pipeline/publish_tiktok.py run --dry-run  # show what would be sent, no sign-in, no upload
  .venv/bin/python pipeline/publish_tiktok.py tags "#lucia" "#gta6trailer" --source "Creator Search 7d"
  .venv/bin/python pipeline/publish_tiktok.py stats          # views/likes/shares of our TikToks (needs video.list)

Two modes (config tiktok.mode):
  draft  (default) — the video lands in the TikTok app's inbox; the caption is pushed to your phone (ntfy) and shown
         as a Mac notification, so posting is: open TikTok → inbox → paste caption → Post. This is what Clippy does,
         because an app TikTok has not audited can't post publicly. Scope: video.upload.
  direct — posts straight to the profile (scope video.publish). Until TikTok audits the app, it only accepts
         privacy SELF_ONLY (only you see it), so leave this off until the audit passes, then set tiktok.privacy
         to PUBLIC_TO_EVERYONE.

What gets sent: clips the YouTube account (--follow, default en) has already published PUBLIC, plus review-approved
TikTok-only casual clips. The latter are short music moments that must never go to YouTube. Newest first, max
--max-age hours old, never twice, never a repost of a clip TikTok already has.
Caption: CLIP.tiktok.txt from render_seam (CLIP.<lang>.tiktok.txt for a non-English --follow account) + up to 2 trend
tags (the `tags` command, fresh for 3 days; else config tiktok.search_tags). Ad clips: the branded-content toggle is
set (direct) or the reminder goes with the caption (draft).
Pacing: --gap minutes between sends and --daily-max per rolling 24 h, from config tiktok.gap_min / daily_max (240 / 3).
TikTok reach drops when an account dumps many near-identical clips a day; Clippy settled on 3-5/day.
Order (27 Nov audit): --pick best = Instagram's priority (review x10 + jank/search bonus) minus a length penalty over
tiktok.max_secs; nothing below tiktok.min_priority goes out. --pick newest = the old order.
Secrets: .secrets/tiktok.json (chmod 600, never printed; access token lasts 2 h and is refreshed with the 180-day
refresh token, which TikTok rotates on every refresh). State: output/tiktok/posted.jsonl.
"""
import argparse, base64, getpass, hashlib, json, os, re, secrets as rnd, subprocess, sys, time
from urllib.parse import urlencode, urlparse, parse_qs

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import publish_ig as IG  # noqa: E402  (yt_posted / lang_of / video_secs / with_cover: same source of clips)

SECRET = os.path.join(ROOT, ".secrets", "tiktok.json")
STATE = os.path.join(ROOT, "output", "tiktok")
POSTED = os.path.join(STATE, "posted.jsonl")
STATS = os.path.join(STATE, "stats.json")
TRENDING = os.path.join(STATE, "trending_tags.json")
API = "https://open.tiktokapis.com/v2"
AUTH_URL = "https://www.tiktok.com/v2/auth/authorize/"
SCOPES = "user.info.basic,video.upload"   # + video.list (Display API, for stats) / video.publish (direct mode) via --scopes
MAX_CAPTION = 2200
CHUNK = 10 * 1024 * 1024        # TikTok: chunks 5-64 MB, last one may be up to 128 MB; < 64 MB files go in one piece
DONE_STATES = ("SEND_TO_USER_INBOX", "PUBLISH_COMPLETE")


def log(*a):
    print(time.strftime("%H:%M:%S"), "[tt]", *a, flush=True)


def env(key):
    """os.environ, else the project's .env (nothing else loads it; launch.sh doesn't source it)."""
    if os.environ.get(key):
        return os.environ[key]
    try:
        with open(os.path.join(ROOT, ".env")) as fh:
            for ln in fh:
                k, _, v = ln.strip().partition("=")
                if k == key and v:
                    return v.strip().strip('"\'')
    except OSError:
        pass
    return ""


def cfg():
    try:
        import clipcfg
        return clipcfg.get("tiktok") or {}
    except Exception:
        return {}


def append(rec):
    os.makedirs(STATE, exist_ok=True)
    with open(POSTED, "a") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")


# ---------- auth ----------

def secret():
    if not os.path.exists(SECRET):
        sys.exit("not signed in: run  .venv/bin/python pipeline/publish_tiktok.py auth")
    with open(SECRET) as fh:
        return json.load(fh)


def save_secret(s):
    os.makedirs(os.path.dirname(SECRET), exist_ok=True)
    fd = os.open(SECRET, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as fh:
        json.dump(s, fh)


def _token_call(form):
    import requests
    try:
        r = requests.post(f"{API}/oauth/token/", data=form, timeout=60,
                          headers={"Content-Type": "application/x-www-form-urlencoded"})
        j = r.json()
    except (requests.RequestException, ValueError) as ex:
        raise RuntimeError(f"oauth/token: {type(ex).__name__}") from None
    if "access_token" not in j:   # never echo the form (it holds the secret)
        raise RuntimeError(f"oauth/token: {j.get('error')} {j.get('error_description', '')[:150]}")
    return j


def _store_tokens(s, j):
    now = time.time()
    s.update(access_token=j["access_token"], refresh_token=j.get("refresh_token", s.get("refresh_token")),
             open_id=j.get("open_id", s.get("open_id")), scope=j.get("scope", s.get("scope")),
             expires_at=now + int(j.get("expires_in", 86400)),
             refresh_expires_at=now + int(j.get("refresh_expires_in", 365 * 86400)))
    save_secret(s)
    return s


def token():
    """A valid access token; refreshed (and saved) when it has < 10 min left."""
    s = secret()
    if time.time() < s.get("expires_at", 0) - 600:
        return s["access_token"]
    if time.time() > s.get("refresh_expires_at", 0):
        raise RuntimeError("code auth: TikTok refresh token expired → run `publish_tiktok.py auth`")
    j = _token_call({"client_key": s["client_key"], "client_secret": s["client_secret"],
                     "grant_type": "refresh_token", "refresh_token": s["refresh_token"]})
    return _store_tokens(s, j)["access_token"]


def api(method, path, body=None, params=None, tok=None):
    import requests
    tok = tok or token()
    try:   # token in a header, network errors re-raised without the URL: secrets never reach a log line
        r = requests.request(method, f"{API}/{path.lstrip('/')}", params=params, json=body, timeout=60,
                             headers={"Authorization": f"Bearer {tok}",
                                      "Content-Type": "application/json; charset=UTF-8"})
    except requests.RequestException as ex:
        raise RuntimeError(f"{path}: network error ({type(ex).__name__})") from None
    try:
        j = r.json()
    except ValueError:
        j = {"error": {"code": str(r.status_code), "message": r.text[:300]}}
    e = j.get("error") or {}
    if r.status_code >= 400 or e.get("code") not in (None, "ok"):
        raise RuntimeError(f"{path}: {e.get('message') or r.status_code} (code {e.get('code')})")
    return j.get("data") or {}


def _catch_redirect(redirect_uri, timeout=300):
    """redirect_uri on localhost: catch TikTok's redirect ourselves. Returns the full URL or None."""
    from http.server import BaseHTTPRequestHandler, HTTPServer
    u = urlparse(redirect_uri)
    got = {}

    class H(BaseHTTPRequestHandler):
        def do_GET(self):
            got["url"] = f"{redirect_uri.split('?')[0]}?{urlparse(self.path).query}"
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write("TikTok sign-in received — you can close this tab.".encode())

        def log_message(self, *a):
            pass
    srv = HTTPServer((u.hostname, u.port or 80), H)
    srv.timeout = timeout
    srv.handle_request()
    return got.get("url")


def cmd_auth(a):
    print("TikTok sign-in (details in WORKFLOW.md → TikTok). Nothing you paste is printed or logged.\n"
          "You need: an app on developers.tiktok.com with Login Kit + Content Posting API, and its redirect URI.\n")
    old = secret() if os.path.exists(SECRET) else {}
    ck = input(f"Client key{' [Enter = keep]' if old.get('client_key') else ''}: ").strip() or old.get("client_key")
    cs = getpass.getpass(f"Client secret (hidden){' [Enter = keep]' if old.get('client_secret') else ''}: ").strip() \
        or old.get("client_secret")
    ru = input(f"Redirect URI exactly as registered{' [' + old['redirect_uri'] + ']' if old.get('redirect_uri') else ''}: ").strip() \
        or old.get("redirect_uri")
    if not (ck and cs and ru):
        sys.exit("client key, client secret and redirect URI are all needed")
    scopes = a.scopes or SCOPES
    verifier = base64.urlsafe_b64encode(rnd.token_bytes(48)).decode().rstrip("=")
    challenge = hashlib.sha256(verifier.encode()).hexdigest()   # TikTok desktop PKCE: hex SHA-256 (not base64)
    state = rnd.token_urlsafe(16)
    url = AUTH_URL + "?" + urlencode({"client_key": ck, "scope": scopes, "response_type": "code", "redirect_uri": ru,
                                      "state": state, "code_challenge": challenge, "code_challenge_method": "S256"})
    subprocess.run(["open", url], check=False)
    print(f"\nA browser tab opened for TikTok sign-in (scopes: {scopes}). If not, open:\n{url}\n")
    local = urlparse(ru).hostname in ("localhost", "127.0.0.1")
    back = _catch_redirect(ru) if local else None
    if not back:
        back = input("After approving, paste the full URL the browser landed on: ").strip()
    q = parse_qs(urlparse(back).query)
    if q.get("state", [""])[0] != state:
        sys.exit("state mismatch — start `auth` again (don't reuse an old link)")
    if "code" not in q:
        sys.exit(f"TikTok returned no code: {q.get('error', ['?'])[0]} {q.get('error_description', [''])[0][:150]}")
    j = _token_call({"client_key": ck, "client_secret": cs, "code": q["code"][0], "grant_type": "authorization_code",
                     "redirect_uri": ru, "code_verifier": verifier})
    s = _store_tokens({"client_key": ck, "client_secret": cs, "redirect_uri": ru, "saved": time.time()}, j)
    print(f"✅ saved → {os.path.relpath(SECRET, ROOT)} (scopes: {s.get('scope')})")
    cmd_check(a)


def cmd_check(a):
    s = secret()
    me = api("GET", "user/info/", params={"fields": "open_id,display_name"}).get("user", {})
    print(f"TikTok: {me.get('display_name')} · scopes: {s.get('scope')} · mode: {cfg().get('mode', 'draft')}")
    if "video.publish" in (s.get("scope") or ""):
        try:
            ci = api("POST", "post/publish/creator_info/query/", {})
            print(f"  direct post: privacy options {ci.get('privacy_level_options')} · "
                  f"max {ci.get('max_video_post_duration_sec')} s"
                  + ("  (only SELF_ONLY = app not audited yet → keep mode 'draft')"
                     if ci.get("privacy_level_options") == ["SELF_ONLY"] else ""))
        except RuntimeError as ex:
            print(f"  direct post: {str(ex)[:150]}")
    print(f"  refresh token valid for {max(0, (s.get('refresh_expires_at', 0) - time.time()) / 86400):.0f} more days")


# ---------- what to send ----------

def tt_posted():
    """file -> latest record. An 'uploading' line without 'done'/'failed' = a crash mid-send: never retried blindly."""
    return {r["file"]: r for r in IG.read_jsonl(POSTED) if r.get("file")}


def trend_tags(max_age_days=3):
    """Clippy: the 2 tags the caption adds from TikTok Creator Search Insights (refresh with `tags`)."""
    try:
        if time.time() - os.path.getmtime(TRENDING) < max_age_days * 86400:
            return list(json.load(open(TRENDING)).get("tags", []))[:2]
    except (OSError, ValueError):
        pass
    return list(cfg().get("search_tags") or [])[:2]


def caption_for(r, lang):
    """(caption, ad?, reminder lines). Reminder lines = '(TikTok: …)' notes render_seam adds for ad clips."""
    base = os.path.splitext(r.get("uploaded") or r["file"])[0]
    if base.endswith(f".{lang}"):
        base = base[: -len(lang) - 1]
    cands = ([f"{base}.{lang}.tiktok.txt"] if lang != "en" else []) + [f"{base}.tiktok.txt"]
    text = next((open(p, encoding="utf-8").read() for p in cands if os.path.exists(p)), None)
    if text is None:   # older clip: the Instagram caption, else the YouTube title
        text = IG.caption_for(r, lang)
    notes = [ln.strip() for ln in text.splitlines() if re.fullmatch(r"\(.*\)", ln.strip())]
    text = "\n".join(ln for ln in text.splitlines() if ln.strip() not in notes).strip()
    have = {t.lower() for t in re.findall(r"#\w+", text)}
    extra = [t if t.startswith("#") else f"#{t}" for t in trend_tags()]
    extra = [t for t in extra if t.lower() not in have]
    if extra:
        lines = text.splitlines()
        tag_i = next((k for k in range(len(lines)) if "#" in lines[k]), None)
        if tag_i is not None:
            lines[tag_i] = (lines[tag_i] + " " + " ".join(extra)).strip()
        else:
            lines.append(" ".join(extra))
        text = "\n".join(lines)
    ad = bool(re.search(r"(^|\s)#(ad|werbung)\b", text, re.I))
    return text[:MAX_CAPTION], ad, notes


def due(a):
    done = tt_posted()
    now = time.time()
    try:  # repost.py: never put a second copy of a clip on TikTok
        import repost
        orig = repost.originals()
    except Exception:
        orig = {}
    rows = []
    for f, r in IG.yt_posted(a.follow).items():
        prev = done.get(f) or done.get(orig.get(f))
        if prev and not (prev.get("event") == "failed" and prev.get("retry")):
            continue
        if a.max_age and now - r["at"] > a.max_age * 3600:
            continue
        if now - r["at"] < a.delay * 60:
            continue
        video = r.get("uploaded") or f
        if os.path.exists(video):
            rows.append({**r, "video": video})
    rows += tiktok_only_rows(a, done, orig, now)
    seen = {r["file"] for r in rows}
    rows += [r for r in direct_rows(a, done, orig, now) if r["file"] not in seen]
    # 30 Nov platform split: TikTok only gets feed-scroll formats (tiktok-only casual clips are their own lane)
    rows = [r for r in rows if r.get("tiktok_only") or IG.format_ok(r, "tiktok")]
    import rights  # clips without a valid TikTok rights record (or on manual hold) never block the queue head
    rows = [r for r in rows if rights.gate_safe(r["file"], "tiktok", r.get("streamer") or "", record=False)["ok"]]
    import ownergate  # panel: owner hold / reject / TikTok switched off for this clip
    rows = [r for r in rows if ownergate.allowed(r["file"], "tiktok")]
    rows.sort(key=lambda r: r["at"], reverse=True)
    if a.pick == "best":   # best first (newest breaks ties); below --min-priority never goes out
        for r in rows:
            r["prio"], r["why"] = priority(r)
        rows = [r for r in rows if r["prio"] >= a.min_priority]
        rows.sort(key=lambda r: (r["prio"], r["at"]), reverse=True)
    return rows


def tiktok_only_rows(a, done, orig, now=None):
    """Review-approved casual clips that are intentionally excluded from YouTube.

    ``review.py`` records the final 3-agent verdict in the shared review log.
    That is the approval signal here; ``approved.txt`` is a YouTube queue and
    deliberately does not contain these files.
    """
    import publish as P
    now = time.time() if now is None else now
    reviews = {r["file"]: r for r in P.read_jsonl(P.REVIEW_LOG) if r.get("file")}
    rows = []
    for c in P.clips():
        f = c.get("file") or ""
        if "/output/casual/" not in f or not P.tiktok_only(c) or not os.path.exists(f):
            continue
        prev = done.get(f) or done.get(orig.get(f))
        if prev and not (prev.get("event") == "failed" and prev.get("retry")):
            continue
        gate_on = P.review_passed() is not None
        rv = reviews.get(f) or {}
        if gate_on and not rv.get("passed"):
            continue
        if not gate_on and rv and rv.get("passed") is False and rv.get("disposition") != "hold":
            continue
        at = float(rv.get("ts") or c.get("ready") or os.path.getmtime(f))
        if a.max_age and now - at > a.max_age * 3600:
            continue
        if now - at < a.delay * 60:
            continue
        rows.append({**c, "file": f, "video": f, "at": at,
                     "streamer": c.get("streamer") or P.streamer_of(c), "tiktok_only": True})
    return rows


def direct_rows(a, done, orig, now=None):
    """30 Nov: review-passed clips of config tiktok.direct_formats (jank, easter_egg), plus clips the owner forced onto
    TikTok in the panel, straight from the clip logs, so
    the gameplay formats TikTok loops best never wait for YouTube's daily cap. English renders only; the format /
    length / rights / owner gates still run in due()."""
    import publish as P, platformfit, ownergate
    now = time.time() if now is None else now
    want = set(cfg().get("direct_formats") or platformfit.DEFAULTS["tiktok"]["direct_formats"])
    reviews = {r["file"]: r for r in P.read_jsonl(P.REVIEW_LOG) if r.get("file")}
    rows = []
    for c in P.clips():
        f = c.get("file") or ""
        if not f or re.search(r"\.[a-z]{2}\.mp4$", f) or f.endswith("-phone.mp4") or not os.path.exists(f):
            continue
        if P.tiktok_only(c) or (platformfit.clip_format(f) not in want and not ownergate.forced(f, "tiktok")):
            continue
        prev = done.get(f) or done.get(orig.get(f))
        if prev and not (prev.get("event") == "failed" and prev.get("retry")):
            continue
        gate_on = P.review_passed() is not None
        rv = reviews.get(f) or {}
        if gate_on and not rv.get("passed"):
            continue
        if not gate_on and rv and rv.get("passed") is False and rv.get("disposition") != "hold":
            continue
        at = float(rv.get("ts") or c.get("ready") or os.path.getmtime(f))
        if a.max_age and now - at > a.max_age * 3600:
            continue
        if now - at < a.delay * 60:
            continue
        rows.append({**c, "file": f, "video": f, "at": at, "src": "tiktok-direct",
                     "streamer": c.get("streamer") or P.streamer_of(c)})
    return rows


def priority(r):
    """27 Nov TikTok audit (research/tiktok-studio-2026-11-27): the first post was 58 s long, review 4.67, and lost
    nearly everyone at 0:02 (6.6 s average watch, 0.3% finished). Same ranking as Instagram (publish_ig.priority:
    review x10 + jank/search bonus), minus length_penalty points per 10 s over tiktok.max_secs."""
    pts, why = IG.priority(r)
    c = cfg()
    limit, per10 = c.get("max_secs", 35), c.get("length_penalty", 6)
    secs = IG.video_secs(r["video"])
    if limit and secs > limit:
        cut = round((secs - limit) / 10 * per10, 1)
        pts -= cut
        why += f", {secs:.0f}s -{cut:g}"
    return round(pts, 1), why


def recent_posts(hours=24):
    t = time.time() - hours * 3600
    return [r for r in tt_posted().values() if r.get("event") in ("done", "uploading") and r.get("t", 0) >= t]


# ---------- upload ----------

def _chunks(size):
    if size <= 60_000_000:   # stay clearly under TikTok's 64 MB single-chunk limit (MB vs MiB is ambiguous)
        return size, 1
    return CHUNK, size // CHUNK     # the last chunk takes the remainder (allowed up to 128 MB)


def upload(video, caption, ad, mode, privacy):
    import requests
    size = os.path.getsize(video)
    chunk, n = _chunks(size)
    src = {"source": "FILE_UPLOAD", "video_size": size, "chunk_size": chunk, "total_chunk_count": n}
    if mode == "direct":
        body = {"post_info": {"title": caption, "privacy_level": privacy, "disable_comment": False,
                              "disable_duet": False, "disable_stitch": False, "video_cover_timestamp_ms": 0,
                              "brand_content_toggle": ad, "brand_organic_toggle": False},
                "source_info": src}
        init = api("POST", "post/publish/video/init/", body)
    else:
        init = api("POST", "post/publish/inbox/video/init/", {"source_info": src})
    pid, url = init["publish_id"], init["upload_url"]
    with open(video, "rb") as fh:
        for i in range(n):
            start = i * chunk
            end = size - 1 if i == n - 1 else start + chunk - 1
            fh.seek(start)
            data = fh.read(end - start + 1)
            try:
                r = requests.put(url, data=data, timeout=600, headers={
                    "Content-Type": "video/mp4", "Content-Length": str(len(data)),
                    "Content-Range": f"bytes {start}-{end}/{size}"})
            except requests.RequestException as ex:
                raise RuntimeError(f"upload failed ({type(ex).__name__})") from None
            if r.status_code >= 400:
                raise RuntimeError(f"upload failed: chunk {i + 1}/{n} HTTP {r.status_code} {r.text[:150]}")
            if os.environ.get("TT_DEBUG"):
                log(f"   chunk {i + 1}/{n} bytes {start}-{end}/{size} → HTTP {r.status_code}")
    return pid


def wait_status(pid, wait_s=1500):   # 25 Nov: sandbox took ~8.5 min to move a 66 MB clip to the inbox
    st = {}
    for _ in range(max(1, wait_s // 10)):
        time.sleep(10)
        st = api("POST", "post/publish/status/fetch/", {"publish_id": pid})
        if os.environ.get("TT_DEBUG"):
            log(f"   status {st.get('status')} {st.get('fail_reason') or ''} uploaded {st.get('uploaded_bytes')}")
        if st.get("status") in DONE_STATES + ("FAILED",):
            break
    return st


def notify(title, body, click=None):
    """Draft mode: caption to the phone (ntfy, topic from NTFY_TOPIC or config tiktok.ntfy_topic) + a Mac
    notification. Only the caption goes out (public anyway once posted), never anything private."""
    topic = env("NTFY_TOPIC") or cfg().get("ntfy_topic")
    click = click or cfg().get("click_url") or "tiktok://"   # app scheme: https://www.tiktok.com opened the browser (25 Nov)
    sent = False
    if topic:
        import requests
        try:   # JSON publish: UTF-8 title/body (an HTTP header can't carry emoji)
            requests.post("https://ntfy.sh/", json={"topic": topic, "title": title, "message": body,
                                                    "tags": ["clapper"], "click": click}, timeout=15).raise_for_status()
            sent = True
        except requests.RequestException as ex:
            log(f"⚠️  ntfy push failed ({type(ex).__name__})")
    script = f'display notification {json.dumps(body[:200])} with title {json.dumps(title)} sound name "Glass"'
    subprocess.run(["osascript", "-e", script], capture_output=True)
    return sent


def post_one(r, a):
    c = cfg()
    mode, privacy = c.get("mode", "draft"), c.get("privacy", "SELF_ONLY")
    cap, ad, notes = caption_for(r, IG.lang_of(a.follow))
    rel = os.path.relpath(r["video"], ROOT)
    import rights  # default-deny rights gate: a YouTube post is not a TikTok licence
    rg = rights.gate_safe(r["file"], "tiktok", r.get("streamer") or "", record=not a.dry_run)
    if not rg["ok"]:
        log(f"⛔ not sending {rel}: {rg['reason']}")
        return False
    cap = rights.disclose(cap, rg, "tiktok")[:MAX_CAPTION]
    ad = ad or bool(rg.get("disclosure", {}).get("ad"))  # ad label -> branded-content toggle in upload()
    if a.dry_run:
        log(f"[dry-run] would send ({mode}{', ' + privacy if mode == 'direct' else ''}{', AD' if ad else ''}) {rel}\n"
            + "\n".join("     | " + ln for ln in cap.splitlines()))
        return True
    log(f"⬆️  {rel} ({mode})")
    base = {"file": r["file"], "video": r["video"], "streamer": r.get("streamer"), "mode": mode, "caption": cap,
            "t": time.time()}
    video = r["video"] if a.no_cover else IG.with_cover(r["video"])
    append({**base, "event": "uploading"})   # written first: a crash after this never double-sends
    try:
        pid = upload(video, cap, ad, mode, privacy)
        st = wait_status(pid)
    except RuntimeError as ex:
        # a refused init (bad token, rate limit, spam-risk) did not reach TikTok: allowed to retry next round
        append({**base, "event": "failed", "error": str(ex)[:200], "retry": "init" in str(ex), "t": time.time()})
        raise
    status = st.get("status")
    if status and status.startswith("PROCESSING"):
        # bytes are all with TikTok, it is just slow: count it as sent (no resend = no duplicate draft)
        log(f"⏳ TikTok still {status} after 25 min; treating as sent — check the inbox")
        status = "SEND_TO_USER_INBOX" if mode == "draft" else status
    if status not in DONE_STATES and not (status or "").startswith("PROCESSING"):
        append({**base, "event": "failed", "publish_id": pid, "status": status, "error": st.get("fail_reason"),
                "t": time.time()})
        log(f"❌ TikTok {status}: {st.get('fail_reason')}")
        return False
    ids = st.get("publicaly_available_post_id") or st.get("publicly_available_post_id") or []
    rec = {**base, "event": "done", "publish_id": pid, "status": status, "privacy": privacy if mode == "direct"
           else "draft", "at": base["t"], "t": time.time()}
    if ids:
        rec["video_id"] = str(ids[0])
    append(rec)
    if mode == "draft":
        body = cap + ("\n\n" + "\n".join(notes) if notes else "")
        pushed = notify(f"TikTok draft: {r.get('streamer') or 'new clip'}", body)
        log(f"✅ in the TikTok inbox — caption {'pushed to phone' if pushed else 'in posted.jsonl (no NTFY_TOPIC)'}")
    else:
        log(f"✅ posted ({privacy}){' id ' + rec['video_id'] if ids else ''}")
    return True


def drain(a):
    """Send at most one clip if pacing allows. Returns seconds until the next allowed send."""
    recent = recent_posts()
    if len(recent) >= a.daily_max:
        return 600
    last = max((r["t"] for r in recent), default=0)
    wait = a.gap * 60 - (time.time() - last)
    if wait > 0 and not a.dry_run:
        return wait
    rows = due(a)
    if not rows:
        return a.every
    post_one(rows[0], a)
    return a.every if a.dry_run else a.gap * 60


def cmd_queue(a):
    rows = due(a)
    print(f"sent in last 24 h: {len(recent_posts())}/{a.daily_max} · waiting: {len(rows)} · "
          f"mode {cfg().get('mode', 'draft')} · trend tags {' '.join(trend_tags()) or '—'}")
    for r in rows[:15]:
        pr = f"{r['prio']:>5.1f} " if "prio" in r else ""
        print(f"  {pr}{time.strftime('%H:%M', time.localtime(r['at']))}  {r.get('streamer', '?'):<16} "
              f"{os.path.relpath(r['video'], ROOT)}" + (f"  ({r['why']})" if r.get("why") else ""))
    for r in tt_posted().values():
        if r.get("event") == "uploading":
            print(f"  ⚠️  unconfirmed send (check the TikTok inbox): {os.path.relpath(r['video'], ROOT)}")


def cmd_run(a):
    if a.dry_run:
        for r in due(a)[: a.daily_max]:
            post_one(r, a)
        return
    wait = drain(a)
    if wait > a.every:
        log(f"next send allowed in {wait / 60:.0f} min")


def cmd_watch(a):
    log(f"watching: TikTok ({cfg().get('mode', 'draft')}) follows YouTube [{a.follow}] · gap {a.gap:g} min · "
        f"max {a.daily_max}/24 h")
    if not a.dry_run:
        secret()
    while True:
        try:
            wait = drain(a)
        except Exception as ex:   # network drop / API error: never let the watcher die at peak
            msg = str(ex)
            if "access_token_invalid" in msg or "code auth" in msg or "scope_not_authorized" in msg:
                log(f"❌ TikTok sign-in invalid → run `publish_tiktok.py auth`. Retrying in 10 min. ({msg[:120]})")
                wait = 600
            elif "rate_limit" in msg or "spam_risk" in msg:
                log(f"⚠️  TikTok rate/spam limit ({msg[:80]}); waiting 60 min")
                wait = 3600
            else:
                log(f"⚠️  {msg[:200]} — retrying in 3 min")
                wait = 180
        time.sleep(max(a.every, min(wait, 3600)))


# ---------- trend tags + stats ----------

def cmd_tags(a):
    tags = ["#" + re.sub(r"[^\w]", "", t.lstrip("#")).lower() for t in a.tags][:2]
    tags = [t for t in tags if len(t) > 1]
    os.makedirs(STATE, exist_ok=True)
    with open(TRENDING, "w") as fh:
        json.dump({"tags": tags, "source": a.source, "at": time.strftime("%Y-%m-%dT%H:%M")}, fh, ensure_ascii=False)
    print(f"{os.path.relpath(TRENDING, ROOT)}: {' '.join(tags) or '(cleared)'} — used for 3 days")


def list_videos(max_pages=10):
    out, cursor = [], None
    fields = "id,title,video_description,create_time,share_url,duration,view_count,like_count,comment_count,share_count"
    for _ in range(max_pages):
        d = api("POST", "video/list/", {"max_count": 20, **({"cursor": cursor} if cursor else {})},
                params={"fields": fields})
        out += d.get("videos") or []
        cursor = d.get("cursor")
        if not d.get("has_more"):
            break
    return out


def match(videos, posted):
    """Draft posts get their TikTok id only once you tap Post, so match by caption (Clippy's trick)."""
    from difflib import SequenceMatcher
    by_id = {r.get("video_id"): f for f, r in posted.items() if r.get("video_id")}
    out = {}
    for v in videos:
        f = by_id.get(str(v.get("id")))
        if not f:
            desc = (v.get("video_description") or v.get("title") or "").lower()
            best, score = None, 0.0
            for pf, r in posted.items():
                if r.get("event") != "done" or not r.get("caption"):
                    continue
                s = SequenceMatcher(None, desc[:150], r["caption"].lower()[:150]).ratio()
                if s > score:
                    best, score = pf, s
            f = best if score >= 0.6 else None
        out[str(v.get("id"))] = f
    return out


def collect():
    """{tt:<id>: perf-style record}; empty when not signed in or video.list missing. Used by perf.py."""
    if not os.path.exists(SECRET) or "video.list" not in (secret().get("scope") or ""):
        return {}
    posted, now, out = tt_posted(), time.time(), {}
    videos = list_videos()
    files = match(videos, posted)
    for v in videos:
        vid = str(v.get("id"))
        f = files.get(vid)
        r = posted.get(f, {}) if f else {}
        out[f"tt:{vid}"] = {"platform": "tiktok", "acc": "tt", "id": vid, "file": f, "uploaded": r.get("video"),
                            "streamer": r.get("streamer"), "title": (v.get("video_description") or v.get("title")
                                                                     or "").split("\n")[0][:120],
                            "url": v.get("share_url"), "posted": v.get("create_time"), "secs": v.get("duration"),
                            "views": int(v.get("view_count") or 0), "likes": int(v.get("like_count") or 0),
                            "comments": int(v.get("comment_count") or 0), "shares": v.get("share_count"), "at": now}
    return out


def cmd_stats(a):
    st = collect()
    if not st:
        sys.exit("no stats: sign in with the video.list scope (`publish_tiktok.py auth`)")
    os.makedirs(STATE, exist_ok=True)
    with open(STATS, "w") as fh:
        json.dump(st, fh, ensure_ascii=False, indent=1)
    for r in sorted(st.values(), key=lambda r: -r["views"])[:20]:
        print(f"  {r['views']:>8,} views {r['likes']:>6,} ♥ {str(r.get('shares') or 0):>5} ↗  "
              f"{(r.get('streamer') or '?'):<14} {r['title'][:60]}{'' if r['file'] else '  (not ours / unmatched)'}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["auth", "check", "queue", "run", "watch", "tags", "stats"])
    ap.add_argument("tags", nargs="*", help="tags: up to 2 trend tags (none = clear)")
    ap.add_argument("--source", default="", help="tags: where they came from (kept in the file)")
    ap.add_argument("--follow", default="en", help="YouTube account whose public posts are mirrored (default en)")
    c = cfg()   # 27 Nov: defaults live in config tiktok.* (few, short, best clips a day); flags override
    ap.add_argument("--gap", type=float, default=c.get("gap_min", 240),
                    help="minutes between TikTok sends (config tiktok.gap_min, default 240)")
    ap.add_argument("--daily-max", type=int, default=c.get("daily_max", 3),
                    help="max sends per rolling 24 h (config tiktok.daily_max, default 3)")
    ap.add_argument("--pick", choices=["best", "newest"], default=c.get("pick", "best"),
                    help="which waiting clip goes next: best = review quality + jank/search bonus - length penalty")
    ap.add_argument("--min-priority", type=float, default=c.get("min_priority", 0),
                    help="best mode: never send clips below this priority (config tiktok.min_priority)")
    ap.add_argument("--max-age", type=float, default=36, help="only clips YouTube posted in the last N hours (0 = any)")
    ap.add_argument("--delay", type=float, default=0, help="wait N min after the YouTube post before TikTok")
    ap.add_argument("--every", type=int, default=60, help="watch: seconds between checks")
    ap.add_argument("--no-cover", action="store_true", help="send the clip as is, without the big-text cover frame")
    ap.add_argument("--scopes", default="", help=f"auth: scopes to ask for (default {SCOPES})")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    {"auth": cmd_auth, "check": cmd_check, "queue": cmd_queue, "run": cmd_run, "watch": cmd_watch, "tags": cmd_tags,
     "stats": cmd_stats}[a.cmd](a)


if __name__ == "__main__":
    main()
