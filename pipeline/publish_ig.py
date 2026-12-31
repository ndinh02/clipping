#!/usr/bin/env python3
"""Auto-post finished clips to Instagram as Reels, through Instagram's official Content Publishing API.

  .venv/bin/python pipeline/publish_ig.py auth           # one-time: paste App ID / App Secret / token (see WORKFLOW.md)
  .venv/bin/python pipeline/publish_ig.py check          # token works? which account? API posts used in the last 24 h
  .venv/bin/python pipeline/publish_ig.py queue          # what would go out next
  .venv/bin/python pipeline/publish_ig.py run            # post what is due now (one per --gap)
  .venv/bin/python pipeline/publish_ig.py watch          # loop forever (launch.sh service "instagram")
  .venv/bin/python pipeline/publish_ig.py run --dry-run  # show what would be posted, no sign-in, no upload

What gets posted: clips the YouTube account (--follow, default en) has already published PUBLIC; when those run out,
also clips approved / review-passed for YouTube that are waiting on its daily cap (--no-overflow to turn off). Those already passed
your approval / the 3-agent review gate, so Instagram never gets a clip YouTube didn't. Newest first, only clips
YouTube posted in the last --max-age hours, never the same clip twice.
Caption: CLIP.ig.txt from render_seam (CLIP.<lang>.ig.txt for a non-English --follow account), trimmed to Instagram's
rules: max 5 hashtags (cap since Dec 2025), max 2200 characters.
Story: each Reel is also posted as a Story (config instagram.story, --no-story; log output/instagram/stories.jsonl).
Pacing: --gap minutes between posts (default 180) and --daily-max per rolling 24 h (default 6), both from config
instagram.*. 27 Nov audit: ~40 reposts a day got a median of 127 views and 0 shares, so Instagram now takes only the
best few: --pick best ranks waiting clips by review quality + a bonus for jank clips and mission/ending names (priority()). Instagram's own API
cap is 100 posts / 24 h; posting dozens of near-identical clips a day is what gets reach throttled, so stay well under.

How it uploads: Facebook-Login flavour of the API (graph.facebook.com + rupload.facebook.com resumable upload). That is
the only official way to send a LOCAL video file; the Instagram-Login flavour needs the video at a public URL.
Needs: an Instagram Professional account (Creator or Business) linked to a Facebook Page, and a Meta app you own
(development mode is enough for your own account). Permissions: instagram_basic, instagram_content_publish,
pages_show_list, pages_read_engagement.
Secrets: .secrets/instagram.json (chmod 600, never printed). State: output/instagram/posted.jsonl.
"""
import argparse, getpass, json, os, re, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SECRET = os.path.join(ROOT, ".secrets", "instagram.json")
STATE = os.path.join(ROOT, "output", "instagram")
POSTED = os.path.join(STATE, "posted.jsonl")
YT = os.path.join(ROOT, "output", "youtube")
API = "v27.0"
GRAPH = f"https://graph.facebook.com/{API}"
RUPLOAD = f"https://rupload.facebook.com/ig-api-upload/{API}"
MAX_CAPTION, MAX_TAGS = 2200, 5


def log(*a):
    print(time.strftime("%H:%M:%S"), "[ig]", *a, flush=True)


def read_jsonl(p):
    out = []
    if os.path.exists(p):
        with open(p, encoding="utf-8") as fh:
            for ln in fh:
                try:
                    out.append(json.loads(ln))
                except ValueError:
                    pass
    return out


def append(rec):
    os.makedirs(STATE, exist_ok=True)
    with open(POSTED, "a") as fh:
        fh.write(json.dumps(rec) + "\n")


# ---------- auth ----------

def secret():
    if not os.path.exists(SECRET):
        sys.exit("not signed in: run  .venv/bin/python pipeline/publish_ig.py auth")
    with open(SECRET) as fh:
        return json.load(fh)


def api(method, path, token, **params):
    import requests
    try:   # token in a header, and network errors re-raised without the URL: secrets never reach a log line
        r = requests.request(method, f"{GRAPH}/{path.lstrip('/')}", params=params, timeout=60,
                             headers={"Authorization": f"OAuth {token}"})
    except requests.RequestException as ex:
        raise RuntimeError(f"{path}: network error ({type(ex).__name__})") from None
    try:
        j = r.json()
    except ValueError:
        j = {"error": {"message": r.text[:300]}}
    if r.status_code >= 400 or "error" in j:
        e = j.get("error", {})
        raise RuntimeError(f"{path}: {e.get('message', r.status_code)} (code {e.get('code')}/{e.get('error_subcode')})")
    return j


def save_secret(ig_id, username, page, token, app_id):
    os.makedirs(os.path.dirname(SECRET), exist_ok=True)
    fd = os.open(SECRET, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as fh:
        json.dump({"ig_user_id": ig_id, "username": username, "page": page, "token": token, "app_id": app_id,
                   "saved": time.time()}, fh)
    print(f"✅ saved: @{username} → {os.path.relpath(SECRET, ROOT)}")


def auth_unified(clipboard=False):
    """Newer apps: 'API setup with Unified login' → Generate access tokens. The token is a system-user token
    (never expires, no Facebook Page needed); /me is the system user, the IG accounts come from assigned_instagram_accounts."""
    tok = "" if clipboard else getpass.getpass("Access token from 'Generate access tokens' (hidden; or copy it and just press Enter): ").strip()
    if not tok:   # some terminals block paste into a hidden prompt → read the clipboard instead
        import subprocess
        tok = subprocess.run(["pbpaste"], capture_output=True, text=True).stdout.strip()
        print(f"(read {len(tok)} characters from the clipboard)")
    if not tok.startswith(("EA", "IG")) or " " in tok or len(tok) < 40:
        sys.exit("That doesn't look like an access token (it should start with EA or IG). Copy it again and retry.")
    accts = api("GET", "me/assigned_instagram_accounts", tok, fields="id,username").get("data", [])
    if not accts:
        sys.exit("This token sees no Instagram account. Accept the Instagram Tester invite (instagram.com → Settings →\n"
                 "Website permissions → Apps and websites → Tester invites), then generate the token again.")
    for i, x in enumerate(accts):
        print(f"  {i + 1}. @{x.get('username')}")
    pick = accts[0] if len(accts) == 1 else accts[int(input("Which account? ").strip()) - 1]
    save_secret(pick["id"], pick.get("username"), None, tok, None)


def cmd_auth(a):
    print("Instagram sign-in (details in WORKFLOW.md → Instagram auto-posting). Nothing you paste is printed or logged.\n"
          "  1 = new apps: Use cases → Instagram → 'API setup with Unified login' → Generate access tokens\n"
          "  2 = older apps: Graph API Explorer user token + App ID/Secret (needs a linked Facebook Page)\n")
    if getattr(a, "clipboard", False) or input("Which kind of token? [1/2] ").strip() != "2":
        auth_unified(getattr(a, "clipboard", False))
        return cmd_check(a)
    app_id = input("App ID: ").strip()
    app_secret = getpass.getpass("App Secret (hidden): ").strip()
    short = getpass.getpass("User token from Graph API Explorer (hidden): ").strip()
    long_user = api("GET", "oauth/access_token", short, grant_type="fb_exchange_token", client_id=app_id,
                    client_secret=app_secret, fb_exchange_token=short)["access_token"]
    pages = api("GET", "me/accounts", long_user, fields="name,access_token,instagram_business_account{id,username}")
    linked = [p for p in pages.get("data", []) if p.get("instagram_business_account")]
    if not linked:
        sys.exit("No Facebook Page with a linked Instagram Professional account was found for this token.\n"
                 "Link them (Instagram app → Settings → Account type and tools / Accounts Center), and make sure the "
                 "token has pages_show_list + instagram_basic.")
    for i, p in enumerate(linked):
        print(f"  {i + 1}. @{p['instagram_business_account'].get('username')}  (Page: {p['name']})")
    pick = linked[0] if len(linked) == 1 else linked[int(input("Which account? ").strip()) - 1]
    ig = pick["instagram_business_account"]
    # a Page token made from a long-lived user token does not expire (until the password / app access changes)
    save_secret(ig["id"], ig.get("username"), pick["name"], pick["access_token"], app_id)
    cmd_check(a)


def cmd_check(a):
    s = secret()
    me = api("GET", s["ig_user_id"], s["token"], fields="username,media_count")
    lim = api("GET", f"{s['ig_user_id']}/content_publishing_limit", s["token"], fields="config,quota_usage")
    d = (lim.get("data") or [{}])[0]
    total = (d.get("config") or {}).get("quota_total", "?")
    print(f"@{me.get('username')} · {me.get('media_count')} posts · "
          f"API posts in last 24 h: {d.get('quota_usage', '?')}/{total}")


# ---------- what to post ----------

def yt_posted(acc):
    path = os.path.join(YT if acc == "en" else os.path.join(YT, acc), "posted.jsonl")
    out = {}
    for r in read_jsonl(path):
        if r.get("event") == "done" and r.get("privacy") == "public" and r.get("file"):
            out.setdefault(r["file"], r)
    return out


def ig_posted():
    """file -> latest record. A 'publishing' line without 'done' = a crash mid-publish: never retried blindly."""
    out = {}
    for r in read_jsonl(POSTED):
        out[r["file"]] = r
    return out


def tiktok_only(file):
    """True for a clip deliberately cleared for TikTok but barred from every other publisher.

    The sidecar is the durable routing decision.  The render logs are append-only and may
    predate the decision or be rewritten during a recovery pass.
    """
    return bool(file and os.path.exists(os.path.splitext(file)[0] + ".tiktok_only"))


def lang_of(acc):
    try:
        with open(os.path.join(YT, "accounts.json")) as fh:
            return json.load(fh).get(acc, {}).get("lang", acc)
    except (OSError, ValueError):
        return "en"


def caption_for(r, lang):
    base = os.path.splitext(r.get("uploaded") or r["file"])[0]
    if base.endswith(f".{lang}"):
        base = base[: -len(lang) - 1]
    cands = ([f"{base}.{lang}.ig.txt"] if lang != "en" else []) + [f"{base}.ig.txt"]
    text = next((open(p, encoding="utf-8").read() for p in cands if os.path.exists(p)), None)
    if text is None:   # older clip: fall back to the YouTube title
        import topic
        cat = topic.clip_category(r["file"])
        tags = " ".join(t for t in (topic.hashtag(cat), topic.broad_tag(cat)) if t)
        text = re.sub(r"\s*#shorts\b", "", r.get("title", "stream moment"), flags=re.I) + "\n\n" + tags
    seen = []

    def keep(m):   # Instagram counts at most 5 hashtags; drop the rest instead of failing the post
        t = m.group(2).lower()
        if t in seen or len(seen) >= MAX_TAGS:
            return m.group(1)
        seen.append(t)
        return m.group(0)
    text = re.sub(r"(^|\s)#(\w+)", keep, text)
    text = re.sub(r"[ \t]+\n", "\n", re.sub(r"(?<=\S) {2,}", " ", text)).strip()
    return text[:MAX_CAPTION]


_LEN = {}


def video_secs(path):
    if path not in _LEN:
        import subprocess
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                             capture_output=True, text=True).stdout.strip()
        try:
            _LEN[path] = float(out)
        except ValueError:
            _LEN[path] = 0.0
    return _LEN[path]


def ig_cfg():
    try:
        sys.path.insert(0, HERE)
        import clipcfg
        return clipcfg.get("instagram") or {}
    except Exception:
        return {}


SEARCH_TAIL = re.compile(r"·\s*gta (?:6|vi)\b[^·\n]*\b(?:mission|reaction|ending|side quest)\b", re.I)


def _jload(p):
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return {}


def priority(r):
    """27 Nov (IG audit: median 127 views, 0 shares, ~40 near-identical reposts a day): Instagram gets only the best
    few clips a day, and clips that carry something of ours rank first. (points, why).
      base   = 3-agent review quality x10 (else the context gate's score x10, else the trigger score, else 50)
      +jank  = gameplay-only meme clip (*_jk): the game is the star, not someone else's stream
      +search= a grounded mission / ending / side-quest name (searchname tail in the caption, or CLIP.mission.json)
    Bonus sizes come from config instagram.bonus."""
    f = r["file"]
    base = re.sub(r"\.[a-z]{2}$", "", os.path.splitext(f)[0])
    dec = _jload(base + ".decision.json")
    rv, gate, trig = dec.get("review") or {}, dec.get("gate") or {}, dec.get("trigger") or {}
    if isinstance(rv.get("score"), (int, float)):
        pts, why = rv["score"] * 10, [f"review {rv['score']:.1f}"]
    elif isinstance(gate.get("score"), (int, float)):
        pts, why = gate["score"] * 10, [f"gate {gate['score']:g}"]
    elif isinstance(trig.get("score"), (int, float)):
        pts, why = float(trig["score"]), [f"trigger {trig['score']:g}"]
    else:
        pts, why = 50.0, ["no score"]
    bonus = {"jank": 40, "search": 15, **(ig_cfg().get("bonus") or {})}
    try:  # 30 Nov: jank AND easter_egg are pure gameplay (the game is the star): both rank first on the feed apps
        import platformfit
        fmt = platformfit.clip_format(f)
    except Exception:
        fmt = "jank" if re.search(r"_jk$", base) else ""
    if fmt in ("jank", "easter_egg"):
        pts += bonus["jank"]
        why.append(f"{fmt} +{bonus['jank']:g}")
    cap = ""
    for p in (base + ".ig.txt", base + ".txt"):
        if os.path.exists(p):
            cap = open(p, encoding="utf-8").read()
            break
    if os.path.exists(base + ".mission.json") or SEARCH_TAIL.search(cap):
        pts += bonus["search"]
        why.append(f"search +{bonus['search']:g}")
    return round(pts, 1), ", ".join(why)


FMT_SEEN = {}  # file -> last logged format refusal (log once, not every watch tick)


UPLOAD_MAX_S = 43.0   # this account's resumable upload fails above ~43 s (tested 20 Nov)


def too_long(a, f, video):
    """Over --max-secs (config instagram.max_secs). A clip the owner forced onto Instagram in the panel may pass
    that rule, but never the ~43 s upload limit."""
    cap = getattr(a, "max_secs", 0)
    if not cap:
        return False
    secs = video_secs(video)
    if secs <= cap:
        return False
    try:
        import ownergate
        return not (ownergate.forced(f, "instagram") and secs <= UPLOAD_MAX_S)
    except Exception:
        return True


def format_ok(r, platform="instagram"):
    """30 Nov (platform split, platformfit.py): only config <platform>.allowed_formats go out (no search_mission),
    a feed_short only with the context gate's legible >= min_legible and <= max_secs."""
    try:
        import ownergate
        if ownergate.forced(r["file"], platform):   # owner ticked it in the panel: their call beats the format rule
            return True
        import platformfit
        ok, why = platformfit.fits(r["file"], platform, secs=video_secs(r.get("video") or r["file"]))
    except Exception as e:  # a broken check keeps the clip off this platform rather than posting the wrong format
        ok, why = False, f"format check failed: {str(e)[:80]}"
    if not ok and FMT_SEEN.get(r["file"]) != why:
        FMT_SEEN[r["file"]] = why
        log(f"{platform}: skip {os.path.basename(r['file'])}: {why}")
    return ok


def due(a):
    done = ig_posted()
    now = time.time()
    rows = []
    try:  # repost.py: never put a second copy of a clip on Instagram
        import repost
        orig = repost.originals()
    except Exception:
        orig = {}
    for f, r in yt_posted(a.follow).items():
        if f in done or orig.get(f) in done:
            continue
        if a.max_age and now - r["at"] > a.max_age * 3600:
            continue
        if now - r["at"] < a.delay * 60:
            continue
        video = r.get("uploaded") or f
        if not os.path.exists(video):
            continue
        # this account's resumable upload is rejected ("ProcessingFailedError") above ~43 s (tested 20 Nov): skip, don't retry forever
        if too_long(a, f, video):
            continue
        rows.append({**r, "video": video})
    rows = sorted(rows, key=lambda r: r["at"], reverse=True)
    if getattr(a, "overflow", True):
        seen = {r["file"] for r in rows}
        rows += [r for r in overflow(a, done, orig) if r["file"] not in seen]
    rows = [r for r in rows if format_ok(r)]   # 30 Nov platform split: Reels only gets feed-scroll formats
    import rights  # clips without a valid Instagram rights record (or on manual hold) never block the queue head
    rows = [r for r in rows if rights.gate_safe(r["file"], "instagram", r.get("streamer") or "", record=False)["ok"]]
    import ownergate  # panel: owner hold / reject / Instagram switched off for this clip
    rows = [r for r in rows if ownergate.allowed(r["file"], "instagram")]
    if a.pick == "best":   # best first (newest breaks ties); below --min-priority never goes out
        for r in rows:
            r["prio"], r["why"] = priority(r)
        rows = [r for r in rows if r["prio"] >= a.min_priority]
        rows.sort(key=lambda r: (r["prio"], r["at"]), reverse=True)
    return rows


def _lines(p):
    try:
        return {ln.strip() for ln in open(p, encoding="utf-8")} - {""}
    except OSError:
        return set()


def overflow(a, done, orig):
    """24 Nov (owner: "Insta still needs more inputs, YouTube reached its max posts per day"): once YouTube's public
    posts are used up, also take clips that are approved for YouTube (approved.txt) or passed the 3-agent review gate
    but are still waiting on YouTube's daily cap. Never held / rejected / hidden clips. Newest first, within
    --overflow-age hours of being made. When YouTube posts it later, Instagram already has it and skips it."""
    yt_state = YT if a.follow == "en" else os.path.join(YT, a.follow)
    ok = _lines(os.path.join(yt_state, "approved.txt"))
    passed, failed = set(), set()
    for rv in read_jsonl(os.path.join(YT, "review.jsonl")):  # last verdict wins
        f = rv.get("file")
        if not f:
            continue
        if rv.get("passed"):
            passed.add(f); failed.discard(f)
        else:
            passed.discard(f); failed.add(f)
    hidden = _lines(os.path.join(YT, "panel-hidden.txt"))
    yt_done = set(yt_posted(a.follow))
    now, out = time.time(), []
    try:
        import publish as _pub
    except Exception:
        _pub = None
    for f in (ok - failed) | passed:
        if (f in done or orig.get(f) in done or f in hidden or f in yt_done or not os.path.exists(f)
                or tiktok_only(f)):
            continue
        if f.endswith("-phone.mp4") or re.search(r"\.[a-z]{2}\.mp4$", f):
            continue
        at = os.path.getmtime(f)
        if a.overflow_age and now - at > a.overflow_age * 3600:
            continue
        if too_long(a, f, f):
            continue
        title = ""
        try:
            m = re.search(r"^TITLE:\s*(.+)$", open(os.path.splitext(f)[0] + ".txt", encoding="utf-8").read(), re.M)
            title = m.group(1).strip() if m else ""
        except OSError:
            pass
        who = (_pub.streamer_of({"file": f}) if _pub else "") or os.path.basename(os.path.dirname(f))
        out.append({"file": f, "video": f, "at": at, "title": title, "src": "ig-first",
                    "streamer": who})
    return sorted(out, key=lambda r: r["at"], reverse=True)


def recent_posts(hours=24):
    t = time.time() - hours * 3600
    return [r for r in ig_posted().values() if r.get("event") in ("done", "publishing") and r.get("t", 0) >= t]


# ---------- upload ----------

COVERS = os.path.join(ROOT, "output", "instagram", "covered")


def with_cover(video):
    """Instagram takes a Reel's cover from a frame of the video. When config instagram.cover_frame is false (default
    since 12 Dec audit: 1/30s static thumbnail flash hurt 0-3s Reel retention and forced a full re-encode), keep
    the original video untouched."""
    if not (ig_cfg().get("cover_frame", False)):
        return video
    import subprocess
    thumb = os.path.splitext(video)[0] + ".thumb.jpg"
    if not os.path.exists(thumb):
        return video
    os.makedirs(COVERS, exist_ok=True)
    out = os.path.join(COVERS, os.path.relpath(video, ROOT).replace(os.sep, "_"))
    if os.path.exists(out) and os.path.getmtime(out) >= max(os.path.getmtime(video), os.path.getmtime(thumb)):
        return out
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", video, "-loop", "1", "-t", "1", "-i", thumb, "-filter_complex",
           "[1:v]scale=1080:1920,format=yuv420p[c];[0:v][c]overlay=enable='lt(n,1)'[v]", "-map", "[v]", "-map", "0:a?",
           "-c:v", "h264_videotoolbox", "-b:v", "10M", "-profile:v", "high", "-pix_fmt", "yuv420p", "-c:a", "copy",
           "-movflags", "+faststart", out]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode or not os.path.exists(out):
        log(f"⚠️  cover frame failed, posting without it: {r.stderr.strip()[:150]}")
        return video
    return out


STORIES = os.path.join(STATE, "stories.jsonl")  # own file: posted.jsonl's last line per clip must stay the Reel's


def upload_reel(s, video, caption, media_type="REELS"):
    import requests
    extra = {"caption": caption} if caption else {}
    c = api("POST", f"{s['ig_user_id']}/media", s["token"], media_type=media_type, upload_type="resumable", **extra)
    cid = c["id"]
    size = os.path.getsize(video)
    try:
        with open(video, "rb") as fh:
            r = requests.post(c.get("uri") or f"{RUPLOAD}/{cid}", data=fh, timeout=600, headers={
                "Authorization": f"OAuth {s['token']}", "offset": "0", "file_size": str(size)})
        ok = r.status_code < 400 and r.json().get("success")
    except (requests.RequestException, ValueError) as ex:
        raise RuntimeError(f"upload failed ({type(ex).__name__})") from None
    if not ok:
        raise RuntimeError(f"upload failed: {r.status_code} {r.text[:200]}")
    for _ in range(40):   # ~10 min; Reels usually finish in 30-90 s
        st = api("GET", cid, s["token"], fields="status_code,status")
        code = st.get("status_code")
        if code == "FINISHED":
            return cid
        if code in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram processing {code}: {st.get('status')}")
        time.sleep(15)
    raise RuntimeError("Instagram still processing after 10 min; container left unpublished")


def post_one(r, a):
    cap = caption_for(r, lang_of(a.follow))
    if ig_cfg().get("opener", True) and lang_of(a.follow) == "en":
        try:   # 27 Nov: line 1 = streamer-free game joke (igline.py); the 🎥 credit line keeps the name
            import igline
            line, src = igline.opener(r["video"], r.get("streamer") or "", write=not a.dry_run)
            cap = igline.apply(cap, line, r.get("streamer") or "")[:MAX_CAPTION]
            if line:
                log(f"   opener ({src}): {line}")
        except Exception as ex:   # the opener is a nicety: never block a post over it
            log(f"⚠️  opener skipped: {str(ex)[:120]}")
    rel = os.path.relpath(r["video"], ROOT)
    import rights  # default-deny rights gate: a YouTube post is not an Instagram licence
    rg = rights.gate_safe(r["file"], "instagram", r.get("streamer") or "", record=not a.dry_run)
    if not rg["ok"]:
        log(f"⛔ not posting {rel}: {rg['reason']}")
        return False
    cap = rights.disclose(cap, rg, "instagram")[:MAX_CAPTION]
    if rg.get("disclosure", {}).get("ad"):
        log("💼 paid campaign clip: turn on 'Paid partnership' in the Instagram app (the API can't set it)")
    if a.dry_run:
        log(f"[dry-run] would post {rel}\n" + "\n".join("     | " + ln for ln in cap.splitlines()))
        return True
    s = secret()
    log(f"⬆️  {rel}")
    cid = upload_reel(s, r["video"] if a.no_cover else with_cover(r["video"]), cap)
    base = {"file": r["file"], "video": r["video"], "streamer": r.get("streamer"), "container": cid, "t": time.time()}
    append({**base, "event": "publishing"})   # written first: a crash after this never double-posts
    mid = api("POST", f"{s['ig_user_id']}/media_publish", s["token"], creation_id=cid)["id"]
    link = api("GET", mid, s["token"], fields="permalink").get("permalink", "")
    # privacy/at/url/video_id/event keep the posted.jsonl shape crsubmit.py reads
    append({**base, "event": "done", "media_id": mid, "video_id": mid, "url": link, "privacy": "public",
            "at": base["t"], "t": time.time()})
    log(f"✅ {link}")
    if story_on() and not a.no_story:
        post_story(s, r)
    return True


def story_on():
    try:
        sys.path.insert(0, HERE)
        import clipcfg
        return bool(clipcfg.get("instagram").get("story", True))
    except Exception:
        return True


def post_story(s, r):
    """Borrowed from Clippy (22 Nov): the same video as a Story, so followers see it in the tray as well as in Reels.
    Plain video (no cover frame), Stories cap at 60 s. A failed Story never fails the Reel; it is only logged."""
    rec = {"file": r["file"], "t": time.time()}
    try:
        if video_secs(r["video"]) > 60:
            raise RuntimeError("longer than 60 s")
        cid = upload_reel(s, r["video"], None, media_type="STORIES")
        sid = api("POST", f"{s['ig_user_id']}/media_publish", s["token"], creation_id=cid)["id"]
        rec.update(ok=True, media_id=sid)
        log(f"   + Story {sid}")
    except Exception as ex:
        rec.update(ok=False, error=str(ex)[:200])
        log(f"   ⚠️  Story skipped: {str(ex)[:160]}")
    os.makedirs(STATE, exist_ok=True)
    with open(STORIES, "a") as fh:
        fh.write(json.dumps(rec) + "\n")


def drain(a):
    """Post at most one clip if pacing allows. Returns seconds until the next allowed post."""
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
    r24 = recent_posts()
    print(f"posted in last 24 h: {len(r24)}/{a.daily_max} · waiting: {len(rows)}")
    for r in rows[:15]:
        pr = f"{r['prio']:>5.1f} " if "prio" in r else ""
        print(f"  {pr}{time.strftime('%H:%M', time.localtime(r['at']))}  {r.get('streamer', '?'):<16} "
              f"{os.path.relpath(r['video'], ROOT)}" + (f"  ({r['why']})" if r.get("why") else ""))
    stuck = [r for r in ig_posted().values() if r.get("event") == "publishing"]
    for r in stuck:
        print(f"  ⚠️  unconfirmed publish (check Instagram): {os.path.relpath(r['video'], ROOT)}")


def cmd_run(a):
    if a.dry_run:
        for r in due(a)[: a.daily_max]:
            post_one(r, a)
        return
    wait = drain(a)
    if wait > a.every:
        log(f"next post allowed in {wait / 60:.0f} min")


def cmd_watch(a):
    log(f"watching: Instagram follows YouTube [{a.follow}] · gap {a.gap:g} min · max {a.daily_max}/24 h · "
        f"pick {a.pick}" + (f" (min priority {a.min_priority:g})" if a.pick == "best" else ""))
    if not a.dry_run:
        secret()
    while True:
        try:
            wait = drain(a)
        except Exception as ex:   # network drop / API error: never let the watcher die at peak
            msg = str(ex)
            if "code 190" in msg:
                log(f"❌ Instagram token expired/revoked → run `publish_ig.py auth`. Retrying in 10 min. ({msg[:120]})")
                wait = 600
            elif "2207042" in msg or "code 9/" in msg:
                log("⚠️  Instagram's 24 h publishing limit reached; waiting 30 min")
                wait = 1800
            else:
                log(f"⚠️  {msg[:200]} — retrying in 3 min")
                wait = 180
        time.sleep(max(a.every, min(wait, 1800)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["auth", "check", "queue", "run", "watch"])
    ap.add_argument("--follow", default="en", help="YouTube account whose public posts are mirrored (default en)")
    cfg = ig_cfg()   # 27 Nov: defaults live in config instagram.* (few, best clips a day); flags override
    ap.add_argument("--gap", type=float, default=cfg.get("gap_min", 180),
                    help="minutes between Instagram posts (config instagram.gap_min, default 180)")
    ap.add_argument("--daily-max", type=int, default=cfg.get("daily_max", 6),
                    help="max posts per rolling 24 h (config instagram.daily_max, default 6)")
    ap.add_argument("--pick", choices=["best", "newest"], default=cfg.get("pick", "best"),
                    help="which waiting clip goes next: best = highest priority (review quality + jank/search bonus)")
    ap.add_argument("--min-priority", type=float, default=cfg.get("min_priority", 0),
                    help="best mode: never post clips below this priority (config instagram.min_priority)")
    ap.add_argument("--max-age", type=float, default=12, help="only clips YouTube posted in the last N hours (0 = any)")
    ap.add_argument("--delay", type=float, default=0, help="wait N min after the YouTube post before Instagram")
    ap.add_argument("--every", type=int, default=60, help="watch: seconds between checks")
    ap.add_argument("--max-secs", type=float, default=cfg.get("max_secs", 42),
                    help="skip clips longer than N s (config instagram.max_secs; uploads fail above ~43 s; 0 = no limit)")
    ap.add_argument("--no-overflow", dest="overflow", action="store_false",
                    help="only mirror YouTube's public posts (default: also approved clips waiting on YouTube's cap)")
    ap.add_argument("--overflow-age", type=float, default=36, help="overflow clips: made in the last N hours (0 = any)")
    ap.add_argument("--no-story", action="store_true", help="don't also post each Reel as a Story")
    ap.add_argument("--no-cover", action="store_true", help="post the clip as is, without the big-text cover frame")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--clipboard", action="store_true", help="auth: take the new-app token from the clipboard, no prompts")
    a = ap.parse_args()
    {"auth": cmd_auth, "check": cmd_check, "queue": cmd_queue, "run": cmd_run, "watch": cmd_watch}[a.cmd](a)


if __name__ == "__main__":
    main()
