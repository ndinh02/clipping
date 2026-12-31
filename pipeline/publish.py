#!/usr/bin/env python3
"""Auto-post finished clips to the YouTube channel @liveshorts_gamez000 (Shorts) with their thumbnails.

  .venv/bin/python pipeline/publish.py auth                 # one-time: sign in in the browser, checks the channel
  .venv/bin/python pipeline/publish.py queue                # what is waiting (approved / not yet approved)
  .venv/bin/python pipeline/publish.py approve all          # or: approve <clip.mp4> ... / approve --min-score 60
  .venv/bin/python pipeline/publish.py run                  # upload everything approved now (paced, see --gap)
  .venv/bin/python pipeline/publish.py watch                # loop forever: pick up new approved clips every 60 s
  .venv/bin/python pipeline/publish.py watch --auto --min-score 60   # no manual review (spoiler risk, see WORKFLOW §4)
  .venv/bin/python pipeline/publish.py watch --launch       # event mode: gap/cap change by time window (schedule.json)
  .venv/bin/python pipeline/publish.py mode sleep           # going to bed: auto-post only score ≥ 75, slower pace
  .venv/bin/python pipeline/publish.py mode awake           # back: approved clips only again
  .venv/bin/python pipeline/publish.py status --launch      # current window, cap used, next allowed upload, streak

Reads the clip logs that live.py and vod.py write (output/live/clips.jsonl, output/vod/clips.jsonl), skips
low-score/skipped clips, and takes title/description/tags from each clip's .txt sidecar (BANNER/CAPTION/TAGS).
After the upload it waits until YouTube has processed the video, then calls thumbnails.set with CLIP.thumb.jpg
from thumbs.py (made on the fly if missing, recompressed under 2 MB).
State: output/youtube/approved.txt (one clip path per line) and output/youtube/posted.jsonl (never posts twice).
Secrets: .secrets/youtube_client_secret.json (you download it from Google Cloud) + .secrets/youtube_token.json.
"""
import argparse, fcntl, json, os, random, re, subprocess, sys, time
from contextlib import contextmanager
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
PY = sys.executable
SECRETS = os.path.join(ROOT, ".secrets")
CLIENT = os.path.join(SECRETS, "youtube_client_secret.json")
TOKEN = os.path.join(SECRETS, "youtube_token.json")
STATE = os.path.join(ROOT, "output", "youtube")
APPROVED = os.path.join(STATE, "approved.txt")
POSTED = os.path.join(STATE, "posted.jsonl")
LOGS = [os.path.join(ROOT, "output", "live", "clips.jsonl"), os.path.join(ROOT, "output", "vod", "clips.jsonl"),
        os.path.join(ROOT, "output", "repost", "clips.jsonl"),   # repost.py: fixed-up second posts of dead Shorts
        os.path.join(ROOT, "output", "ranking", "clips.jsonl")]  # ranking.py: the 5-to-1 daily compilation (29 Nov)
try:   # every lane's clip log (lanes/*/lane.json "clip_logs"), so a new lane's clips are reviewed + posted too
    import lanes as _lanes
    LOGS += [p for p in _lanes.clip_logs() if p not in LOGS]
except Exception as e:   # a broken manifest must never stop posting
    print(f"publish: lane clip logs skipped ({e})", file=sys.stderr)
CHANNEL = "@liveshorts_gamez000"
SCOPES = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.readonly"]
GAMING = "20"
MAX_THUMB = 2 * 1024 * 1024
ROOT_STATE = STATE                               # shared by all accounts:
MODE = os.path.join(ROOT_STATE, "mode.txt")           # "awake" or "sleep" (publish.py mode sleep|awake)
SCHEDULE = os.path.join(ROOT_STATE, "schedule.json")  # launch windows, re-read every loop, edit it live
ACCOUNTS_FILE = os.path.join(ROOT_STATE, "accounts.json")
# One entry per channel. "channel" '' = locked to whatever channel you pick at the first `auth --account X`.
# "streamers": if set, auto/sleep mode only posts clips from these streamers (approved clips always qualify).
ACCOUNTS = {
    "en": {"channel": CHANNEL, "lang": "en", "streamers": []},
}
ACCOUNT = "en"
PACIFIC, CET = ZoneInfo("America/Los_Angeles"), ZoneInfo("Europe/Berlin")
SLEEP = {"auto": True, "min_score": 75, "gap": 35}  # hands-free while you sleep: strict score, slow pace
# Event schedule (first used for the GTA 6 launch), times in CET. A window sets gap (min), cap (uploads per YouTube quota day) and optionally
# auto/min_score. Outside every window the command-line --gap/--daily-max apply.
def _us_peak_days(first, days):
    """After launch day: post in step with the US audience (US = biggest Shorts market, CPM ~3x EU).
    US evening 18-23 ET = 00:00-05:00 CET, after school/work from 15:00 ET = 21:00 CET; weekends start ~12:00 ET.
    Caps are cumulative per YouTube quota day (resets 09:00 CET), so the day windows only use a small share."""
    from datetime import timedelta
    out, d0 = [], datetime.strptime(first, "%Y-%m-%d")
    for i in range(days):
        d, n = d0 + timedelta(days=i), d0 + timedelta(days=i + 1)
        wk = (d + timedelta(hours=15)).weekday() >= 5  # the US afternoon of this quota day falls on Sat/Sun
        f = lambda x, h: f"{x:%Y-%m-%d} {h}"
        peak0 = "18:00" if wk else "21:00"
        out += [
            {"name": "EU day / US asleep", "start": f(d, "09:00"), "end": f(d, "15:00"), "gap": 45, "cap": 3},
            {"name": "US morning + EU evening", "start": f(d, "15:00"), "end": f(d, peak0), "gap": 30, "cap": 7},
            {"name": "US PEAK (after school → evening ET)", "start": f(d, peak0), "end": f(n, "05:00"), "gap": 12, "cap": 20},
            {"name": "US West Coast late", "start": f(n, "05:00"), "end": f(n, "09:00"), "gap": 25, "cap": 24},
        ]
    return out


LAUNCH = [
    {"name": "pre-launch (keep budget for the peak)", "start": "2026-11-18 09:00", "end": "2026-11-19 01:30", "gap": 25, "cap": 10},
    {"name": "PEAK: Speed + US unlock", "start": "2026-11-19 01:30", "end": "2026-11-19 09:00", "gap": 10, "cap": 30},
    # launch day: everyone is posting GTA 6, so speed wins; keep budget for the first US evening with the game
    {"name": "launch day (EU)", "start": "2026-11-19 09:00", "end": "2026-11-19 21:00", "gap": 15, "cap": 12},
    {"name": "launch day US PEAK", "start": "2026-11-19 21:00", "end": "2026-11-20 05:00", "gap": 10, "cap": 26},
    {"name": "launch day US West Coast", "start": "2026-11-20 05:00", "end": "2026-11-20 09:00", "gap": 20, "cap": 30},
] + _us_peak_days("2026-11-20", 4)  # Fri 20 Nov → Tue 24 Nov 09:00 CET, then the Berlin clock below


def _berlin_clock(first, days):
    """24 Nov (research/VOD-POSTING-PLAN.md): our own views by post time (Berlin), 48 settled EN posts:
    12-18 best (avg 660 / 268), 00-03 good (348), 09-12 weak (32), 18-24 and 03-09 dead (0-2 on 22 posts).
    US streamers sleep ~11-21 Berlin, so 12-18 is the main window for VOD backlog clips; 00-03 is for live US clips.
    cap = cumulative uploads per quota day (resets 09:00). vod = VOD clips allowed inside this window."""
    from datetime import timedelta
    out, d0 = [], datetime.strptime(first, "%Y-%m-%d")
    for i in range(days):
        d, n = d0 + timedelta(days=i), d0 + timedelta(days=i + 1)
        f = lambda x, h: f"{x:%Y-%m-%d} {h}"
        out += [
            # 25 Nov VOD rollout (owner): live GTA 6 is winding down, VOD is the main source. No separate VOD budget
            # any more: VOD fills every free slot up to the window's cumulative cap; live still goes first (pick()).
            {"name": "EU morning (weak, tests)", "start": f(d, "09:00"), "end": f(d, "12:00"), "gap": 45, "cap": 3},
            {"name": "BEST: US morning + EU afternoon", "start": f(d, "12:00"), "end": f(d, "18:00"), "gap": 30, "cap": 11},
            {"name": "dead zone (1 test post)", "start": f(d, "18:00"), "end": f(n, "00:00"), "gap": 60, "cap": 13},
            {"name": "US evening (live first)", "start": f(n, "00:00"), "end": f(n, "03:00"), "gap": 20, "cap": 19},
            {"name": "US late night (dead)", "start": f(n, "03:00"), "end": f(n, "09:00"), "gap": 60, "cap": 20, "vod": 0},
        ]
    return out


LAUNCH += _berlin_clock("2026-11-24", 28)  # Tue 24 Nov 09:00 → 22 Dec


def log(*a):
    tag = f"[{ACCOUNT}]" if ACCOUNT != "en" else ""
    print(datetime.now().strftime("%H:%M:%S"), *((tag,) if tag else ()), *a, flush=True)


# ---------- accounts ----------

def load_accounts():
    os.makedirs(ROOT_STATE, exist_ok=True)
    if not os.path.exists(ACCOUNTS_FILE):
        with open(ACCOUNTS_FILE, "w") as fh:
            json.dump(ACCOUNTS, fh, indent=2)
    try:
        acc = json.load(open(ACCOUNTS_FILE, encoding="utf-8"))
    except ValueError as e:
        sys.exit(f"{ACCOUNTS_FILE} is not valid JSON: {e}")
    return {k: {**ACCOUNTS.get(k, {"channel": "", "lang": k, "streamers": []}), **v} for k, v in acc.items()}


def save_account(name, **kw):
    acc = load_accounts()
    acc[name].update(kw)
    with open(ACCOUNTS_FILE, "w") as fh:
        json.dump(acc, fh, indent=2)


def account_paths(name):
    """en keeps the original files; other accounts get output/youtube/<name>/ and their own token."""
    state = ROOT_STATE if name == "en" else os.path.join(ROOT_STATE, name)
    token = os.path.join(SECRETS, "youtube_token.json" if name == "en" else f"youtube_token_{name}.json")
    return state, token


def use_account(name):
    global ACCOUNT, STATE, APPROVED, POSTED, TOKEN
    acc = load_accounts()
    if name not in acc:
        sys.exit(f"unknown account {name!r}; known: {', '.join(acc)} (add more in {ACCOUNTS_FILE})")
    ACCOUNT = name
    STATE, TOKEN = account_paths(name)
    APPROVED, POSTED = os.path.join(STATE, "approved.txt"), os.path.join(STATE, "posted.jsonl")
    os.makedirs(STATE, exist_ok=True)
    return acc[name]


def posted_elsewhere():
    """Clip files already posted by any other account (same clip on two channels = duplicate-content spam)."""
    out = set()
    for name in load_accounts():
        if name == ACCOUNT:
            continue
        state, _ = account_paths(name)
        out |= {p["file"] for p in read_jsonl(os.path.join(state, "posted.jsonl")) if p.get("video_id")}
    return out


# ---------- clips + state ----------

@contextmanager
def locked(path):
    """Exclusive cross-process lock for a state file (review, panel, repost and the publish watchers all edit
    approved.txt; a thread lock only covered one process, so a rewrite could drop another process's append)."""
    with open(path + ".lock", "a") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(fh, fcntl.LOCK_UN)


def _lines(path):
    try:
        return [ln.strip() for ln in open(path, encoding="utf-8") if ln.strip()]
    except FileNotFoundError:
        return []


def add_lines(path, items):
    """Append the items not already in the file, under the lock. Returns the ones added."""
    with locked(path):
        have = set(_lines(path))
        new = [x for x in dict.fromkeys(items) if x not in have]
        if new:
            with open(path, "a", encoding="utf-8") as fh:
                fh.writelines(x + "\n" for x in new)
    return new


def remove_lines(path, drop):
    """Atomically rewrite the file without the lines for which drop(line) is true, under the lock. Returns them."""
    if not os.path.exists(path):
        return []
    with locked(path):
        lines = _lines(path)
        gone = [x for x in lines if drop(x)]
        if gone:
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                fh.writelines(x + "\n" for x in lines if not drop(x))
            os.replace(tmp, path)
    return gone


CORRUPT = {}  # path -> number of unreadable complete lines seen on the last read


def read_jsonl(p):
    """Records of a JSONL state file. A last line without its newline is a write still in progress and is skipped
    quietly; any other unreadable line is copied to <file>.bad, counted in CORRUPT and logged (25 Nov: it used to
    vanish silently, and a lost posted.jsonl record means the clip gets posted again)."""
    if not os.path.exists(p):
        return []
    out, bad = [], []
    with open(p, encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            if not ln.strip():
                continue
            try:
                out.append(json.loads(ln))
            except ValueError:
                if ln.endswith("\n"):
                    bad.append(ln)
    if bad:
        if CORRUPT.get(p) != len(bad):
            print(f"⚠️  {len(bad)} unreadable line(s) in {p}; copied to {p}.bad", file=sys.stderr, flush=True)
            seen = set(_lines(p + ".bad"))
            with open(p + ".bad", "a", encoding="utf-8") as fh:
                fh.writelines(ln for ln in bad if ln.strip() not in seen)
        CORRUPT[p] = len(bad)
    else:
        CORRUPT.pop(p, None)
    return out


def clips():
    """Rendered clips from the pipeline logs, newest first (one entry per file)."""
    seen, out = set(), []
    for p in LOGS:
        for c in read_jsonl(p):
            f = c.get("file")
            if not f or c.get("skipped") or f in seen or not os.path.exists(f):
                continue
            seen.add(f)
            out.append(c)
    return sorted(out, key=lambda c: c.get("ready") or os.path.getmtime(c["file"]), reverse=True)


def approved():
    return {ln.strip() for ln in open(APPROVED)} - {""} if os.path.exists(APPROVED) else set()


def posted():
    return {p["file"]: p for p in read_jsonl(POSTED) if p.get("video_id")}


def sidecar(f):
    meta = {}
    txt = os.path.splitext(f)[0] + ".txt"
    if os.path.exists(txt):
        for ln in open(txt, encoding="utf-8"):
            m = re.match(r"^([A-Z]+):\s*(.*)$", ln.strip())
            if m:
                meta[m.group(1)] = m.group(2)
            elif ln.strip():
                meta.setdefault("EXTRA", []).append(ln.strip())
    return meta


def tiktok_only(c):
    """True when a rendered clip is deliberately excluded from YouTube.

    Casual music moments are tagged both in their log row and with a tiny sidecar.
    The sidecar is authoritative: a render log is append-only, while a review repair
    can happen after the original row was written.
    """
    f = c.get("file") or ""
    return bool(c.get("tiktok_only")) or bool(f and os.path.exists(os.path.splitext(f)[0] + ".tiktok_only"))


def awaiting_lane_routing(c):
    """A casual render is invisible to publishers until music/platform routing is durable.

    vod.py writes its row before the casual lane can scan the final audio.  Holding
    that tiny handoff in the shared queue also makes an interrupted casual worker
    safe: its restart recovery completes the row before any platform can see it.
    """
    f = c.get("file") or ""
    return "/output/casual/" in f and not c.get("casual_routed")


def streamer_link(ch):
    """Full clickable link for clips rendered before .txt files had a LINK line (live.py logs yt:HANDLE for YouTube)."""
    if not ch or ch == "streamer":
        return ""
    return f"https://www.youtube.com/@{ch[3:]}" if ch.startswith("yt:") else f"https://www.twitch.tv/{ch}"


# 24 Nov: "I wouldn't fuck with an electrician" (ludwig, EN) came back AGE-RESTRICTED, which keeps a Short out of the
# feed (0 views). Strong swears in the TITLE / description get starred at upload; the video itself is untouched.
from profanity import SWEARS, clean_text  # noqa: E402  (shared with the banner + thumbnail, 24 Nov)
import ownergate  # noqa: E402  (panel: owner hold / reject / per-platform switch, 29 Nov)


SPOKEN = {"caseoh_": "caseoh", "agent00": "agent 00", "angryginge13": "angryginge", "ohnepixel": "ohnepixel"}


def search_words(c, m, streamer):
    """27 Nov (Studio + 7.6K autocomplete phrases): what people type that this clip answers.
    -> (hashtags to add, keyword tags for snippet.tags, one plain search line for the description)."""
    game = ""
    if re.search(r"#gta6\b|\bgta ?(6|vi)\b", " ".join([m.get("TAGS", ""), m.get("TITLE", ""), m.get("CAPTION", ""), c.get("category") or ""]), re.I):
        game = "gta 6"
    name = SPOKEN.get(streamer, streamer.rstrip("_"))
    mission = ""
    mj = os.path.splitext(c["file"])[0] + ".mission.json"
    try:
        mission = (json.load(open(mj)) or {}).get("term", "").lower() if os.path.exists(mj) else ""
    except Exception:
        pass
    text = (m.get("TITLE", "") + " " + m.get("CAPTION", "")).lower()
    hashtags, kw = [], []
    if game:
        hashtags = ["gta6", "gtavi", "gta6clips"]
        kw = [f"{name} gta 6", f"gta 6 {name}", f"{name} gta 6 reaction", "gta 6 funny moments", "gta 6 reaction"]
        if mission:
            kw = [f"gta 6 {mission}", f"gta 6 {mission} reaction", f"{mission} gta 6"] + kw
            hashtags.append(re.sub(r"\W", "", mission))
        # 30 Nov: a searched Easter egg / side quest / cameo named in our title or caption (config/search_terms.json
        # sidequests + characters with a search_boost: 'why is neon in gta 6', 'gta 6 alien easter egg', 'skunk ape')
        try:
            import searchname
            rules = searchname.egg_rules("Grand Theft Auto VI", loose=True)
        except Exception:
            rules = []
        hits = [(pts, keys, term) for keys, term, pts in rules
                if any(re.search(rf"\b{re.escape(k.strip())}\b", text) for k in keys)]
        if hits:
            pts, keys, term = max(hits)
            if term.lower() != mission:
                kw = [f"{term.lower()} in gta 6"] + [f"{k.strip()} gta 6" for k in keys[1:2]] + kw
        # 30 Nov search desk: the target's own phrases lead the keyword tags + description line
        tid = desk_target(c)
        if tid:
            try:
                import searchname
                t = next((x for x in searchname.desk("Grand Theft Auto VI").get("targets", []) if x["id"] == tid), None)
                if t:
                    kw = [p_ for p_ in searchname.desk_caption(t).split(" · ") if p_ not in kw] + kw
                    tag = re.sub(r"\W", "", t["term"].lower())
                    if tag not in hashtags:
                        hashtags.append(tag)
            except Exception:
                pass
    line = " · ".join(kw[:3])
    return hashtags, kw, line


def build_meta(c, lang):
    m = sidecar(c["file"])
    # TITLE = searchable "quote... - Streamer" (render_seam v5); older clips only have the BANNER
    hook = clean_text((m.get("TITLE") or m.get("BANNER") or c.get("hook") or "stream moment").strip())
    tags = re.findall(r"#(\w+)", m.get("TAGS", ""))
    add_tags, keywords, search_line = search_words(c, m, streamer_of(c)) if lang == "en" else ([], [], "")
    if add_tags and "gta6" in add_tags:
        # Strip off-topic Twitch category tags (e.g. #fortnite, #justchatting) that leaked onto GTA 6 clips
        tags = [t for t in tags if not re.match(r"^(fortnite|justchatting\w*|valorant|minecraft|irl)$", t, re.I)]
    have = {t.lower() for t in tags}
    tags += [t for t in add_tags if t.lower() not in have]
    if "shorts" not in [t.lower() for t in tags]:
        tags.append("shorts")
    title = hook if "#shorts" in hook.lower() else f"{hook} #shorts"
    if len(title) > 100:
        title = hook[: 100 - 9].rstrip() + "… #shorts"
    title = title.replace("<", "").replace(">", "")  # YouTube rejects angle brackets
    streamer = streamer_of(c)
    credit = " ".join(m.get("EXTRA", [])) or f"🎥 @{streamer}"
    # old VOD clips have no LINK line and live in output/vod/<video id>/: credit the source VOD itself
    link = m.get("LINK") or c.get("vod") or streamer_link(c.get("channel") or streamer)
    if link:
        credit += f"\nWatch the full stream: {link}"
    cap = clean_text(m.get("CAPTION", ""))
    if search_line and search_line.split(" · ")[0] in cap.lower():
        search_line = ""   # searchname.caption_tail already put the mission phrase in the caption
    desc = "\n\n".join(x for x in [cap, search_line, credit, " ".join("#" + t for t in tags[:8])] if x)
    kw_tags, total = [], 0
    for k in [t for t in tags if t.lower() != "shorts"] + keywords:   # YouTube caps snippet.tags at 500 chars
        if k.lower() not in {x.lower() for x in kw_tags} and total + len(k) + 3 <= 480:
            kw_tags.append(k)
            total += len(k) + 3
    return {
        "snippet": {"title": title, "description": desc[:4900].replace("<", "").replace(">", ""),
                    "tags": kw_tags, "categoryId": GAMING,
                    "defaultLanguage": lang, "defaultAudioLanguage": lang},
        "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False, "embeddable": True},
    }


def thumb_for(f):
    """CLIP.thumb.jpg from thumbs.py, made if missing, re-encoded until it is under YouTube's 2 MB cap."""
    t = os.path.splitext(f)[0] + ".thumb.jpg"
    if not os.path.exists(t):
        subprocess.run([PY, os.path.join(HERE, "thumbs.py"), f], capture_output=True)
    if not os.path.exists(t):
        return None
    if os.path.getsize(t) <= MAX_THUMB:
        return t
    small = os.path.splitext(f)[0] + ".thumb.yt.jpg"
    for q in (4, 7, 10, 14):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", t, "-q:v", str(q), small])
        if os.path.exists(small) and os.path.getsize(small) <= MAX_THUMB:
            return small
    return None


# ---------- YouTube ----------

def service(interactive=False):
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    creds = Credentials.from_authorized_user_file(TOKEN, SCOPES) if os.path.exists(TOKEN) else None
    if creds and creds.expired and creds.refresh_token:
        from google.auth.exceptions import RefreshError
        try:
            creds.refresh(Request())
        except RefreshError as e:
            # 25 Nov: a revoked/expired refresh token made `auth` crash here instead of opening the browser
            if not interactive:
                sys.exit(f"YouTube sign-in expired or revoked ({e.args[0] if e.args else e}). "
                         f"Run: .venv/bin/python pipeline/publish.py auth --account {ACCOUNT}")
            creds = None
    if not creds or not creds.valid:
        if not interactive:
            sys.exit("Not signed in. Run: .venv/bin/python pipeline/publish.py auth")
        if not os.path.exists(CLIENT):
            sys.exit(f"Missing {CLIENT}. See the setup steps in WORKFLOW.md (YouTube auto-posting).")
        from google_auth_oauthlib.flow import InstalledAppFlow
        creds = InstalledAppFlow.from_client_secrets_file(CLIENT, SCOPES).run_local_server(port=0, prompt="consent")
    os.makedirs(SECRETS, exist_ok=True)
    with open(TOKEN, "w") as fh:
        fh.write(creds.to_json())
    os.chmod(TOKEN, 0o600)
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def my_channel(yt):
    r = yt.channels().list(part="snippet", mine=True).execute()
    if not r.get("items"):
        sys.exit("This Google account has no YouTube channel.")
    s = r["items"][0]["snippet"]
    return r["items"][0]["id"], s.get("customUrl", ""), s.get("title", "")


def check_channel(yt, want):
    cid, handle, title = my_channel(yt)
    for name, acc in load_accounts().items():
        if name != ACCOUNT and acc.get("channel") and acc["channel"].lower() == handle.lower():
            sys.exit(f"Signed in to {handle}, which is the {name!r} account's channel. Delete {TOKEN} and run "
                     f"`publish.py auth --account {ACCOUNT}` again, picking the {ACCOUNT} channel.")
    if want and handle.lower() != want.lower():
        sys.exit(f"Signed in to {handle or title} ({cid}), not {want}. Run `publish.py auth` and pick the "
                 f"{want} channel (brand account) in the Google sign-in screen.")
    return cid, handle


def upload(yt, f, body):
    from googleapiclient.http import MediaFileUpload
    part = "snippet,status" + (",paidProductPlacementDetails" if "paidProductPlacementDetails" in body else "")
    req = yt.videos().insert(part=part, body=body,
                             media_body=MediaFileUpload(f, mimetype="video/mp4", chunksize=8 * 1024 * 1024, resumable=True))
    resp, tries = None, 0
    while resp is None:
        try:
            _, resp = req.next_chunk()
        except Exception as e:  # network blips: resumable upload continues where it stopped
            tries += 1
            if tries > 5 or "quotaExceeded" in str(e) or "uploadLimitExceeded" in str(e):
                raise
            time.sleep(5 * tries)
    return resp["id"]


def wait_processed(yt, vid, timeout=420):
    end = time.time() + timeout
    while time.time() < end:
        it = yt.videos().list(part="processingDetails,status", id=vid).execute().get("items", [])
        if it:
            st = it[0].get("processingDetails", {}).get("processingStatus")
            if st in ("succeeded", "failed", "terminated"):
                return st, it[0]["status"]
        time.sleep(15)
    return "timeout", {}


def set_thumb(yt, vid, t):
    from googleapiclient.http import MediaFileUpload
    from googleapiclient.errors import HttpError
    try:
        yt.thumbnails().set(videoId=vid, media_body=MediaFileUpload(t, mimetype="image/jpeg")).execute()
        return "ok"
    except HttpError as e:
        reason = re.search(r'"reason":\s*"(\w+)"', e.content.decode(errors="ignore") if e.content else "")
        return f"error {e.resp.status} {reason.group(1) if reason else ''}".strip()


def post_comment(vid, text):
    """Post the clip's sidecar PIN debate question as our top-level creator comment (uses repost.manage_service)."""
    text = clean_text(text)
    if not text or ACCOUNT != "en":
        return "skipped"
    try:
        import repost
        if not os.path.exists(repost.MANAGE_TOKEN):
            return "no_token"
        yt_m = repost.manage_service(False)
        yt_m.commentThreads().insert(
            part="snippet",
            body={"snippet": {"videoId": vid, "topLevelComment": {"snippet": {"textOriginal": text[:500]}}}},
        ).execute()
        return "ok"
    except Exception as e:
        return f"error {str(e)[:80]}"


# ---------- commands ----------

def cmd_auth(a):
    yt = service(interactive=True)
    cid, handle, title = my_channel(yt)
    log(f"signed in → {title} {handle} ({cid})")
    check_channel(yt, a.channel)  # exits if it's the wrong channel or another account's channel
    if not a.channel:
        save_account(ACCOUNT, channel=handle)
        log(f"account {ACCOUNT!r} is now locked to {handle}; it will refuse any other channel")


REVIEW_LOG = os.path.join(ROOT_STATE, "review.jsonl")   # pipeline/review.py (3-agent gate)
REVIEW_GATE = os.path.join(ROOT_STATE, "review_gate.txt")


def review_passed():
    """None if the gate is off, else the set of clips all three reviewers approved (last verdict wins)."""
    if not (os.path.exists(REVIEW_GATE) and open(REVIEW_GATE).read().strip() == "on"):
        return None
    last = {r["file"]: r.get("passed") for r in read_jsonl(REVIEW_LOG) if r.get("file")}
    return {f for f, ok in last.items() if ok}


def review_failed():
    """Clips whose LATEST review verdict is a FAIL. Never posted, manual approvals included (owner rule 18 Nov).
    19 Nov 11:21: a 1/3 Speed clip sat in approved.txt for the minutes before review.py's sync removed it and got
    uploaded in that window; this check closes the gap at the moment of posting."""
    last = {}
    for r in read_jsonl(REVIEW_LOG):
        if r.get("file") and not r.get("skipped"):
            last[r["file"]] = r
    # 20 Nov audit: a HOLD (no blocker; owner decides) is not a failure - the owner's manual approve posts it.
    # Every other non-passed verdict (reject, repair in flight, reviewer error, old records) still blocks posting.
    return {f for f, r in last.items() if r.get("passed") is False and r.get("disposition") != "hold"}


def is_gameplay(c):
    """A gta6-gameplay or casual lane clip (scored from viewer-clip views, so it has its own auto floor)."""
    f = c.get("file") or ""
    return "/output/gameplay/" in f or "/output/casual/" in f


def is_vod(c):
    """Backlog footage (VOD story / farm / vod.py catch-up, gameplay, casual lane), not a live or overflow clip."""
    f = c.get("file") or ""
    return "/output/vod/" in f or "/output/gameplay/" in f or "/output/casual/" in f


VOD_MAX_AGE_H = 60  # VOD clips wait in a buffer for their window (vodstory farm --buffer), live clips go stale in hours
DESK_MAX_AGE_H = 14 * 24   # 30 Nov: a search-desk clip answers a search that lasts for weeks (Breakfast Run: day 11)
_DESK = {}


def desk_target(c):
    """30 Nov search desk (lanes/search): the target id when this clip was rendered FOR a searched phrase and the
    titler grounded it and led the title with it (decision.json metadata.search_lead.ok), else ''."""
    f = c.get("file") or ""
    p = os.path.splitext(f)[0] + ".decision.json"
    try:
        key = (p, os.path.getmtime(p))
    except OSError:
        return ""
    if key not in _DESK:
        try:
            sl = (json.load(open(p)).get("metadata") or {}).get("search_lead") or {}
            _DESK[key] = sl.get("id") or "" if sl.get("ok") else ""
        except (OSError, ValueError, AttributeError):
            _DESK[key] = ""
    return _DESK[key]


def desk_slots():
    try:
        import searchname
        return int(searchname.desk("Grand Theft Auto VI").get("slots_per_day") or 0)
    except Exception:
        return 0


def desk_posts_today():
    start = quota_day_start()
    return sum(1 for p in posts() if p.get("at", 0) >= start and desk_target(p))


def vod_posts_in_window(w):
    if not w:
        return 0
    a = datetime.strptime(w["start"], "%Y-%m-%d %H:%M").replace(tzinfo=CET).timestamp()
    return sum(1 for p in posts() if p.get("at", 0) >= a and is_vod(p))


def pending(a):
    ok, done, other = approved(), posted(), posted_elsewhere()
    gate = review_passed()
    failed = review_failed()
    only = {x.lower().removeprefix("yt:") for x in getattr(a, "streamers", []) or []}
    # streamers another account claims are never auto-posted here (approve by hand)
    claimed = {x.lower().removeprefix("yt:") for k, v in load_accounts().items() if k != ACCOUNT
               for x in v.get("streamers", [])} - only
    out = []
    pcfg = posting_cfg() or {}
    try:  # repost.py: a repost waits for its window (best hours for this channel); missed ones are rolled by repost.py
        import repost
        sched = repost.schedule()
    except Exception:
        sched = {}
    for c in clips():
        if awaiting_lane_routing(c):
            continue
        if os.path.exists(os.path.splitext(c["file"])[0] + ".title_pending"):
            continue  # 2 Dec: outage placeholder title ('GTA 6 got X like 😭'): review.py re-titles it first
        if tiktok_only(c):
            continue  # music-cleared casual clips are intentionally TikTok-only
        if c["file"] in done:
            continue
        w = sched.get(c["file"])
        if w and not (w["not_before"] <= time.time() <= w["not_after"]):
            continue
        if c["file"] in other:
            continue  # already on another channel: never post it twice
        score = c.get("score")
        age_h = (time.time() - (c.get("ready") or os.path.getmtime(c["file"]))) / 3600
        # 28 Nov: gameplay clips are scored on a lower scale (viewer-clip views): their own floor, gate still applies
        floor = (min(a.min_score or 0, float(pcfg.get("gameplay_min_score", a.min_score or 0)))
                 if is_gameplay(c) else a.min_score)
        auto_ok = (a.auto and score is not None and score >= (floor or 0)
                   and (not getattr(a, "max_age", 0)
                        or age_h <= (DESK_MAX_AGE_H if desk_target(c) else VOD_MAX_AGE_H if is_vod(c) else a.max_age))
                   and (not only or streamer_of(c) in only) and streamer_of(c) not in claimed
                   and (gate is None or c["file"] in gate)  # review gate on: auto never skips the 3 reviewers
                   and probation_ok(c, pcfg))
        good = (c["file"] in ok or auto_ok) and c["file"] not in failed
        if good and not ownergate.allowed(c["file"], "youtube"):
            good = False  # owner gate (panel): held / rejected / YouTube switched off; never loosens a gate
        if good and gate is not None and "/output/repost/" in c["file"] and c["file"] not in gate:
            good = False  # PR #1 review: a repost has a new cut + title, so it waits for its own 3-agent pass
        if good:  # rights gate (rights.py): default deny, manual approvals included; cutscene/spoiler = manual hold
            r = rights_ok(c)
            good = r["ok"]
            if not good and RIGHTS_SEEN.get(c["file"]) != r["reason"]:
                RIGHTS_SEEN[c["file"]] = r["reason"]
                log(f"⛔ not posting {os.path.basename(c['file'])}: {r['reason']}")
        out.append((c, good))
    return out


def review_q(f):
    """The 3-agent review score (q, 0-10) saved in the clip's decision.json, or None."""
    try:
        with open(os.path.splitext(f)[0] + ".decision.json") as fh:
            r = json.load(fh).get("review") or {}
        return float(r["score"]) if isinstance(r, dict) and r.get("score") is not None else None
    except (OSError, ValueError, KeyError, TypeError):
        return None


def probation_ok(c, pcfg):
    """29 Nov: a streamer on probation (posting.probation) auto-posts only with review q >= min_review_q."""
    pr = (pcfg or {}).get("probation") or {}
    if streamer_of(c) not in {s.lower() for s in pr.get("streamers", [])}:
        return True
    q = review_q(c["file"])
    return q is not None and q >= float(pr.get("min_review_q", 6.0))


RIGHTS_SEEN = {}  # file -> last logged rights refusal (log once per reason, not every watch tick)


def rights_ok(c, record=False):
    import rights
    try:
        return rights.gate(c["file"], "youtube", streamer_of(c), record=record)
    except Exception as e:  # a broken check never lets a clip through
        return {"ok": False, "reason": f"rights check failed: {e}", "disclosure": {}}


def cmd_queue(a):
    done = posted()
    rows = pending(effective(a))
    for c, good in rows:
        m = sidecar(c["file"])
        print(f"{'✅ ready ' if good else '⏸  review'}  s{c.get('score', '–')!s:>3}  {os.path.relpath(c['file'], ROOT)}  "
              f"| {m.get('BANNER') or c.get('hook', '')}")
    print(f"\n{sum(g for _, g in rows)} ready, {sum(not g for _, g in rows)} need approval, {len(done)} already posted")


def cmd_approve(a):
    os.makedirs(STATE, exist_ok=True)
    have = approved()
    if a.files == ["all"] or a.min_score is not None and not a.files:
        add = [c["file"] for c, _ in pending(a) if a.min_score is None or (c.get("score") or 0) >= a.min_score]
    else:
        add = [os.path.abspath(f) for f in a.files]
    new = add_lines(APPROVED, [f for f in add if f not in have and os.path.exists(f)])
    log(f"approved {len(new)} clip(s)")


def post_one(yt, c, a):
    f = c["file"]
    body = build_meta(c, a.lang)
    up = c["file"]
    r = rights_ok({**c, "file": f}, record=not a.dry_run)  # re-checked at the moment of posting, audit trail written
    if not r["ok"]:
        log(f"⛔ refused {os.path.basename(f)}: {r['reason']}")
        return False
    import rights
    body["snippet"]["description"] = rights.disclose(body["snippet"]["description"], r, "youtube")[:4900]
    if r.get("disclosure", {}).get("ad"):
        body["paidProductPlacementDetails"] = {"hasPaidProductPlacement": True}  # YouTube's paid-promotion flag
    if a.dry_run:
        log(f"[dry-run] would upload {os.path.relpath(up, ROOT)}\n   title: {body['snippet']['title']}\n"
            f"   tags: {body['snippet']['tags']}\n   thumb: {thumb_for(up)}")
        return True
    log(f"⬆️  uploading {os.path.relpath(f, ROOT)} — {body['snippet']['title']}")
    vid = upload(yt, up, body)
    rec = {"file": f, "video_id": vid, "url": f"https://youtube.com/shorts/{vid}", "title": body["snippet"]["title"],
           "at": time.time(), "streamer": streamer_of(c), "uploaded": up,
           "slot": current_slot(posting_cfg())[0]}
    _jit["at"] = None  # next upload draws a new random delay
    with open(POSTED, "a") as fh:  # write first, so a crash below never causes a double post
        fh.write(json.dumps(rec) + "\n")
    proc, status = wait_processed(yt, vid)
    if status.get("privacyStatus") == "private":
        log("⚠️  YouTube kept this video PRIVATE. Usually that means the Google Cloud API project has not passed "
            "YouTube's API audit yet (see WORKFLOW.md). Uploads keep working but stay private until then.")
    t = thumb_for(up)
    th = set_thumb(yt, vid, t) if t and not a.no_thumb else "skipped"
    if th.startswith("error 403"):
        log("⚠️  thumbnail refused (403): the channel needs phone verification (youtube.com/verify), or custom "
            "Shorts thumbnails are not enabled for it yet. The video itself is live.")
    pin_txt = sidecar(f).get("PIN", "")
    cm = (post_comment(vid, pin_txt) if status.get("privacyStatus") == "public" and posting_cfg().get("auto_comment", True) and pin_txt
          else "skipped")
    rec.update({"processing": proc, "privacy": status.get("privacyStatus"), "thumb": th, "comment": cm, "event": "done"})
    with open(POSTED, "a") as fh:
        fh.write(json.dumps(rec) + "\n")
    log(f"✅ {rec['url']}  processing={proc}  privacy={status.get('privacyStatus')}  thumbnail={th}  comment={cm}")
    return th


def posts():
    """One record per posted file (first write wins), oldest first."""
    out = {}
    for p in read_jsonl(POSTED):
        if p.get("video_id") and p["file"] not in out:
            out[p["file"]] = p
    return sorted(out.values(), key=lambda p: p.get("at", 0))


def last_post_time():
    ps = posts()
    return ps[-1].get("at", 0) if ps else 0


def quota_day_start(now=None):
    """YouTube quota resets at midnight Pacific (09:00 CET, 08:00 for the week US/EU DST differ)."""
    now = datetime.fromtimestamp(now or time.time(), PACIFIC)
    return now.replace(hour=0, minute=0, second=0, microsecond=0).timestamp()


def posts_today():
    """Uploads since the last YouTube quota reset (not since local midnight)."""
    start = quota_day_start()
    return sum(1 for p in posts() if p.get("at", 0) >= start)


def is_repost_clip(c):
    return bool(re.search(r"\.rp\d+\.mp4$", (c.get("file") if isinstance(c, dict) else c) or ""))


def reposts_today():
    start = quota_day_start()
    return sum(1 for p in posts() if p.get("at", 0) >= start and is_repost_clip(p))


def streamer_of(c):
    ch = c.get("channel") or c.get("streamer")
    if not ch and c.get("file"):
        # VOD clips sit in output/vod/<video id>/, so take the name from the "🎥 @name" credit line instead
        at = re.search(r"🎥 @([\w.-]+)", " ".join(sidecar(c["file"]).get("EXTRA", [])))
        ch = at.group(1) if at else os.path.basename(os.path.dirname(c["file"]))
    ch = ch or "streamer"
    return (ch[3:] if ch.startswith("yt:") else ch).lower()


def streak():
    """(streamer, how many of the latest uploads in a row are from them)."""
    ps = posts()
    if not ps:
        return None, 0
    names = [streamer_of(p) for p in ps]
    n = 0
    for s in reversed(names):
        if s != names[-1]:
            break
        n += 1
    return names[-1], n


def get_mode():
    try:
        return open(MODE).read().strip() or "awake"
    except OSError:
        return "awake"


def load_schedule():
    if not os.path.exists(SCHEDULE):
        os.makedirs(STATE, exist_ok=True)
        with open(SCHEDULE, "w") as fh:
            json.dump(LAUNCH, fh, indent=2, ensure_ascii=False)
    try:
        return json.load(open(SCHEDULE, encoding="utf-8"))
    except ValueError as e:
        log(f"⚠️  {SCHEDULE} is not valid JSON ({e}); using the built-in launch schedule")
        return LAUNCH


def window(now=None):
    now = datetime.fromtimestamp(now or time.time(), CET)
    for w in load_schedule():
        start = datetime.strptime(w["start"], "%Y-%m-%d %H:%M").replace(tzinfo=CET)
        end = datetime.strptime(w["end"], "%Y-%m-%d %H:%M").replace(tzinfo=CET)
        if start <= now < end:
            return w
    return None


def effective(a):
    """Settings for right now: command line, then the launch window (--launch), then sleep mode on top."""
    e = argparse.Namespace(**vars(a))
    e.label = "manual"
    if a.launch:
        w = window()
        if w:
            e.label = w["name"]
            e.gap = w.get("gap", e.gap)
            e.daily_max = w.get("cap", e.daily_max)
            if "auto" in w:
                e.auto = w["auto"]
            if "min_score" in w:
                e.min_score = w["min_score"]
        else:
            e.label = "outside launch windows"
    if get_mode() == "sleep":
        e.label += " + SLEEP"
        e.auto = True
        e.min_score = max(SLEEP["min_score"], e.min_score or 0)
        e.gap = max(SLEEP["gap"], e.gap)
    cap_override = int(posting_cfg().get("daily_max") or 0)
    if cap_override > 0:
        e.daily_max = min(e.daily_max, cap_override)
    return e


# ---------------------------------------------------------------- posting time (borrowed from Clippy, 23 Nov)
# config/clipping.json "posting" (re-read every loop, CET):
#   window      "18:00-04:00": upload only inside it ("" = any time; the --launch schedule still sets gap/cap)
#   slots       ["19:00", "22:00", "01:00"]: SLOT TEST, each posting day (06:00-06:00) uses the next slot in turn,
#               for slot_min minutes; overrides window. posted.jsonl records the slot so analytics compares them.
#   jitter_min  a random 0..N min wait once a clip may go out, so uploads never land on a fixed clock.
# Fixes Clippy's own bugs: the random time is only drawn when a clip is ready, and it is dropped while the window
# or slot is closed (otherwise it runs out while idle and the first post lands on the minute the window opens).
_jit = {"at": None}


def posting_cfg():
    try:
        sys.path.insert(0, HERE)
        import clipcfg
        return clipcfg.get("posting")
    except Exception:
        return {}


def _hm(x):
    h, m = (int(v) for v in x.strip().split(":"))
    return h * 60 + m


def in_window(win, minute):
    a, b = win
    return a <= minute < b if a <= b else (minute >= a or minute < b)


def current_slot(cfg, now=None):
    """(slot label, (start, end) minutes) for today's posting day, or (None, None) without a slot test."""
    slots = cfg.get("slots") or []
    if not slots:
        return None, None
    day = (datetime.fromtimestamp(now or time.time(), CET) - timedelta(hours=6)).date().toordinal()
    slot = slots[day % len(slots)]
    a = _hm(slot)
    return slot, (a, int(a + float(cfg.get("slot_min", 240))) % 1440)


def posting_wait(now=None):
    """(seconds to wait, reason) before the next upload may start; (0, None) = go."""
    now = now or time.time()
    cfg = posting_cfg()
    minute = datetime.fromtimestamp(now, CET).hour * 60 + datetime.fromtimestamp(now, CET).minute
    slot, win = current_slot(cfg, now)
    wins = [win] if win else ([tuple(_hm(x) for x in part.split("-")) for part in str(cfg["window"]).split(",") if "-" in part]
                              if cfg.get("window") else [])
    if wins and not any(in_window(w, minute) for w in wins):
        _jit["at"] = None
        return 60, (f"outside today's test slot {slot}" if slot else f"outside posting window {cfg['window']}")
    if _jit["at"] is None:
        _jit["at"] = now + random.uniform(0, float(cfg.get("jitter_min", 0)) * 60)
    if now < _jit["at"]:
        return _jit["at"] - now, f"random delay until {datetime.fromtimestamp(_jit['at'], CET):%H:%M}"
    return 0, None


def _streamer_last_post():
    """{streamer: latest upload epoch} across recent posts."""
    last = {}
    for p in posts():
        s = streamer_of(p)
        if s:
            last[s] = max(last.get(s, 0), float(p.get("at", 0)))
    return last


def _clip_rank_key(c):
    """Sort key (highest first) within a tier: context-gate score, review score, moment score, recency."""
    f = c.get("file") or ""
    gate_s, rv_s = 0.0, 0.0
    p = os.path.splitext(f)[0] + ".decision.json"
    try:
        d = json.load(open(p))
        gate_s = float((d.get("gate") or {}).get("score") or 0)
        rv_s = float((d.get("review") or {}).get("score") or 0)
    except Exception:
        pass
    # 24 Dec: 21-23 Dec uploads were 5-15 days old while fresh clips of similar score waited (gate score ranked first,
    # recency last). Older clips lose posting.age_penalty_per_day gate points a day (max age_penalty_max), so a fresh
    # clip wins near-ties but a much better old one still goes first. Search-desk clips answer searches that last weeks.
    pen = 0.0
    try:
        pc = posting_cfg() or {}
        age_d = max(0.0, (time.time() - float(c.get("ready") or os.path.getmtime(f))) / 86400.0)
        if not desk_target(c):
            pen = min(float(pc.get("age_penalty_max", 3.0)), age_d * float(pc.get("age_penalty_per_day", 0.25)))
    except Exception:
        pass
    return (round(gate_s - pen, 1), round(rv_s, 1), float(c.get("score") or 0), float(c.get("ready") or 0))


def _repost_cfg():
    try:
        import clipcfg
        return clipcfg.get("repost") or {}
    except Exception:
        return {}


def pick(rows, a):
    """Best ready clip per tier, enforcing both --max-streak AND a per-streamer cooldown (default 6 h, so A->B->A never
    double-posts the same streamer inside 6 h). If only cooled-down streamers have clips ready, wait for the
    earliest cooldown to expire (at least twice the normal gap)."""
    ready = [c for c, good in rows if good]
    # 24 Dec: a repost (second chance for a dead Short) is capped at repost.max_per_quota_day a day and, with
    # repost.last_slot_only, only goes out as the day's LAST upload, so it never takes a fresh clip's slot
    # (23 Dec: a retitled 0-view clip took the 12:04 slot and got 0 views again). It waits (repost.py rolls its window).
    rc = _repost_cfg()
    if any(is_repost_clip(c) for c in ready):
        # the day's real cap (posting.daily_max), not the current window's: a schedule window can allow just 1 upload
        cap_day = int((posting_cfg() or {}).get("daily_max") or getattr(a, "daily_max", 0) or 0)
        early = rc.get("last_slot_only", True) and cap_day and posts_today() < cap_day - 1
        if early or reposts_today() >= int(rc.get("max_per_quota_day", 1)):
            ready = [c for c in ready if not is_repost_clip(c)]
    # 24 Nov: live clips first (time-sensitive), quality-ranked within each tier; VOD backlog only inside VOD budget
    w = window() if getattr(a, "launch", False) else None
    vod_ok = w is None or "vod" not in w or vod_posts_in_window(w) < w["vod"]
    last, n = streak()
    vod_streak_cap = max(1, int(getattr(a, "max_streak", 1) or 1))
    live_ready = sorted([c for c in ready if not is_vod(c)], key=_clip_rank_key, reverse=True)
    vod_ready = sorted([c for c in ready if is_vod(c) and vod_ok and not (streamer_of(c) == last and n >= vod_streak_cap)],
                       key=_clip_rank_key, reverse=True)
    ready = live_ready + vod_ready
    # 28 Nov (owner): right after a live/overflow upload, the next slot is a gameplay clip (live, gameplay, live...)
    prev = (posts() or [{}])[-1]
    if (posting_cfg() or {}).get("gameplay_after_live", True) and prev.get("file") and not is_vod(prev):
        ready = (sorted([c for c in ready if is_gameplay(c)], key=lambda c: -(c.get("score") or 0))   # best first
                 + [c for c in ready if not is_gameplay(c)])
    # 30 Nov (owner: search-first): search-desk clips take the first slots_per_day uploads of each quota day
    if ready and desk_posts_today() < desk_slots():
        ready = [c for c in ready if desk_target(c)] + [c for c in ready if not desk_target(c)]
    if not ready:
        return None, 0
    cooldown_s = float((posting_cfg() or {}).get("streamer_cooldown_h", 6.0)) * 3600.0
    if cooldown_s > 0:
        now = time.time()
        slast = _streamer_last_post()
        cool = [c for c in ready if now - slast.get(streamer_of(c), 0) >= cooldown_s]
        if cool:
            ready = cool
        else:
            # Every ready clip belongs to a streamer posted within cooldown_s: pick the one closest to expiring
            best = min(ready, key=lambda c: slast.get(streamer_of(c), 0))
            last_any = last_post_time()
            need_at = slast.get(streamer_of(best), 0) + cooldown_s
            need_gap = max(a.gap * 2, (need_at - last_any) / 60.0) if last_any else a.gap * 2
            return best, need_gap
    if a.max_streak and n >= a.max_streak:
        other = [c for c in ready if streamer_of(c) != last]
        if other:
            return other[0], a.gap
        return ready[0], a.gap * 2
    return ready[0], a.gap


def drain(yt, a):
    """Post ready clips, newest first, respecting gap, the quota-day cap and the streamer streak.
    Returns number posted, or -1 when YouTube says the quota/upload limit is hit."""
    n, done = 0, set()
    while True:
        e = effective(a)
        rows = [(c, g) for c, g in pending(e) if c["file"] not in done]
        c, gap = pick(rows, e)
        if not c:
            break
        if posts_today() + (n if a.dry_run else 0) >= e.daily_max:
            log(f"cap {e.daily_max} for this quota day reached [{e.label}], next reset "
                f"{datetime.fromtimestamp(quota_day_start() + 86400, CET):%a %H:%M} CET")
            break
        wait = last_post_time() + gap * 60 - time.time()
        if wait > 0 and not a.dry_run:
            if a.cmd == "run" and not a.wait:
                log(f"next post allowed in {wait/60:.0f} min (gap {gap:g} [{e.label}]); rerun later or add --wait")
                break
            if a.cmd == "watch":
                break  # the watch loop comes back
            time.sleep(wait)
        if not a.dry_run:
            pw, why = posting_wait()
            if pw > 0:
                if a.cmd == "watch":
                    if why != getattr(drain, "_last_why", None):
                        log(f"⏳ {why}")
                        drain._last_why = why
                    break
                if not a.wait:
                    log(f"⏳ {why}; rerun later or add --wait")
                    break
                time.sleep(pw)
        read_jsonl(POSTED)
        if CORRUPT.get(POSTED):
            log(f"🛑 not posting: {POSTED} has {CORRUPT[POSTED]} unreadable line(s), so it may not know what is "
                f"already live. Fix or remove them (copies in {POSTED}.bad), then the watcher carries on.")
            return -1
        done.add(c["file"])
        try:
            th = post_one(yt, c, e)
        except Exception as ex:
            msg = str(ex)
            log(f"❌ upload failed: {msg[:300]}")
            if "quotaExceeded" in msg or "uploadLimitExceeded" in msg:
                log("YouTube quota/upload limit hit — pausing until it resets (midnight Pacific = 09:00 CET).")
                return -1
            continue
        if th is False:  # refused by the rights gate at posting time: nothing uploaded
            continue
        if th and str(th).startswith("error 403"):
            a.no_thumb = True  # don't burn calls on every clip
        n += 1
        if a.cmd == "watch" or a.dry_run and n >= 5:
            break  # watch: one per loop so the gap is re-checked; dry-run: show the next few
    return n


def cmd_run(a):
    yt = None if a.dry_run else service()
    if yt:
        check_channel(yt, a.channel)
    log(f"posted {drain(yt, a)} clip(s)")


def cmd_mode(a):
    m = (a.files or [""])[0]
    if m not in ("sleep", "awake"):
        sys.exit(f"mode is {get_mode()}. Use: publish.py mode sleep | mode awake")
    os.makedirs(STATE, exist_ok=True)
    open(MODE, "w").write(m + "\n")
    gate = " that passed the 3-agent review" if review_passed() is not None else ""
    log(f"mode → {m}" + (f" (auto-post clips{gate} with score ≥ {SLEEP['min_score']}, ≥ {SLEEP['gap']} min apart)"
                         if m == "sleep" else " (only clips you approve, plus --auto if you set it)"))


def cmd_status(a):
    e = effective(a)
    print(f"account: {ACCOUNT} → {a.channel or '(not signed in yet)'}  lang {a.lang}"
          + (f"  streamers {', '.join(a.streamers)}" if a.streamers else ""))
    last, n = streak()
    nxt = max(0, last_post_time() + e.gap * 60 - time.time())
    print(f"window : {e.label}\nmode   : {get_mode()}\ngap    : {e.gap:g} min (next upload allowed in {nxt/60:.0f} min)\n"
          f"cap    : {posts_today()}/{e.daily_max} this quota day (resets "
          f"{datetime.fromtimestamp(quota_day_start() + 86400, CET):%a %H:%M} CET)\n"
          f"auto   : {'on, min score ' + str(e.min_score) if e.auto else 'off (approved clips only)'}\n"
          f"streak : {n} in a row from {last or '–'} (max {a.max_streak})")
    pc = posting_cfg()
    slot, _ = current_slot(pc)
    print(f"posting: window {pc.get('window') or 'any time'}, slot test {pc.get('slots') or 'off'}"
          f"{' (today ' + slot + ')' if slot else ''}, jitter 0-{pc.get('jitter_min', 0)} min")


def cmd_watch(a):
    yt = service()
    _, handle = check_channel(yt, a.channel)
    log(f"watching for clips [{ACCOUNT}] → {handle}" + (" with the launch schedule" if a.launch else ""))
    label = None
    while True:
        e = effective(a)
        if e.label != label:
            label = e.label
            log(f"▶ {label}: gap {e.gap:g} min, cap {e.daily_max}/quota day, "
                f"{'AUTO min-score ' + str(e.min_score) if e.auto else 'approved clips only'}")
        try:
            if drain(yt, a) == -1:
                time.sleep(1800)
        except Exception as ex:  # network drop, API 5xx, expired sign-in: never let the watcher die at peak
            msg = f"{type(ex).__name__}: {ex}"
            if "invalid_grant" in msg or "RefreshError" in msg:
                log(f"❌ YouTube sign-in expired/revoked → run `publish.py auth --account {ACCOUNT}` now. Retrying in 10 min.")
                time.sleep(600)
            else:
                log(f"⚠️  watch error ({msg[:160]}), retrying in 2 min")
                time.sleep(120)
            try:
                yt = service()
            except BaseException as ex2:  # service() calls sys.exit when signed out
                log(f"   still not signed in ({ex2})")
            continue
        time.sleep(a.every)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["auth", "queue", "approve", "run", "watch", "mode", "status"])
    ap.add_argument("files", nargs="*", help="approve: clip paths or 'all'; mode: sleep | awake")
    ap.add_argument("--account", default="en", help="account name from output/youtube/accounts.json (en)")
    ap.add_argument("--channel", default=None, help="refuse to post unless signed in to this handle "
                    "(default: the account's channel from accounts.json)")
    ap.add_argument("--auto", action="store_true", help="skip manual approval: post every clip with score ≥ --min-score")
    ap.add_argument("--min-score", type=int, default=None)
    ap.add_argument("--gap", type=float, default=120, help="minutes between uploads (default 120)")
    ap.add_argument("--daily-max", type=int, default=6, help="max uploads per day (default 6)")
    ap.add_argument("--launch", action="store_true",
                    help="use the event windows in output/youtube/schedule.json (gap + cap change by time)")
    ap.add_argument("--max-age", type=float, default=6, help="auto: only clips rendered in the last N hours (0 = any)")
    ap.add_argument("--max-streak", type=int, default=1,   # 11 Dec (owner): 2+ posts of one streamer within 6 h hit 8% vs 22-24%
                    help="max uploads in a row from one streamer (0 = off)")
    ap.add_argument("--every", type=int, default=60, help="watch: seconds between checks")
    ap.add_argument("--lang", default=None, help="default: the account's language")
    ap.add_argument("--wait", action="store_true", help="run: sleep through --gap instead of stopping")
    ap.add_argument("--no-thumb", action="store_true", help="don't set custom thumbnails")
    ap.add_argument("--dry-run", action="store_true", help="show what would be posted, no sign-in, no upload")
    a = ap.parse_args()
    if a.auto and a.min_score is None:
        a.min_score = 60
    acc = use_account(a.account)
    a.channel = acc.get("channel", "") if a.channel is None else a.channel
    a.lang = a.lang or acc.get("lang", a.account)
    a.streamers = acc.get("streamers", [])
    if a.cmd in ("run", "watch") and not a.dry_run and not a.channel:
        sys.exit(f"account {a.account!r} has no channel yet. Run: publish.py auth --account {a.account}")
    {"auth": cmd_auth, "queue": cmd_queue, "approve": cmd_approve, "run": cmd_run, "watch": cmd_watch,
     "mode": cmd_mode, "status": cmd_status}[a.cmd](a)


if __name__ == "__main__":
    main()
