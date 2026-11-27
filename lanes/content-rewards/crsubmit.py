#!/usr/bin/env python3
"""Content Rewards 30-minute submit desk.

Content Rewards only accepts a post if its URL is submitted within 30 minutes of publishing (terms §7.12), and it has
no public API for creators. So this does not submit for you. It makes sure you never miss the window:

  .venv/bin/python pipeline/crsubmit.py watch          # loop: every new public Short from a campaign streamer →
                                                       #   macOS alert + URL on the clipboard + campaign page opened,
                                                       #   reminder at 10 min left, marked MISSED at 30 min
  .venv/bin/python pipeline/crsubmit.py status         # open submissions with time left, last submitted/missed
  .venv/bin/python pipeline/crsubmit.py done <id|url>  # you submitted it (stops reminders); "done all" = every open one
  .venv/bin/python pipeline/crsubmit.py skip <id|url>  # not submitting this one
  .venv/bin/python pipeline/crsubmit.py next           # copy the most urgent URL + open its campaign again
  .venv/bin/python pipeline/crsubmit.py watch --once --dry-run --all-joined --replay 1440
                                                       # test: posts from the last 24 h count as just posted,
                                                       #   print instead of alerting, write nothing

Reads every account's posted.jsonl (publish.py writes it). A post counts once YouTube reports it processed and PUBLIC
(a private upload can't be submitted). The 30 min run from the upload time in posted.jsonl, which is a little before
the video goes live, so the countdown is on the safe side.

Views gate (min_views): Content Rewards only accepts a URL within 30 min of publishing, so you cannot wait days to see
which clip goes viral. Instead each campaign can set "min_views": N. The desk then stays quiet for the first
"check_after_min" minutes, reads the Reel's views (Instagram insights; YouTube Shorts via the Data API for the en
account) about once a minute, and alerts the moment a clip reaches N views inside the window. A clip still under N
when 2 min are left is marked "below" and never alerts. min_views 0 = alert on every post.

Config: output/contentrewards/campaigns.json (made on first run). Map streamer → campaign and set "joined": true only
for campaigns you have joined; nothing alerts until then. One post can go to ONE campaign only (terms §7.11), so a
streamer maps to a single campaign. State: output/contentrewards/submissions.jsonl (append-only, last line per video wins).
"""
import argparse, json, os, re, subprocess, sys, time

LANE_DIR = os.path.dirname(os.path.abspath(__file__))
HERE = os.path.join(os.path.dirname(os.path.dirname(LANE_DIR)), "pipeline")   # shared engine: render_seam.py, fonts, models
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
YT = os.path.join(ROOT, "output", "youtube")
STATE = os.path.join(ROOT, "output", "contentrewards")
CONFIG = os.path.join(STATE, "campaigns.json")
SUBS = os.path.join(STATE, "submissions.jsonl")
WINDOW = 30 * 60
REMIND_AT = 10 * 60  # seconds left when the second alert fires

# 24 Nov: Kai (and xQc) moved off GTA 6, but a game-specific campaign only pays for clips of that game. A campaign's
# optional "game" is a regex over the clip's GAME: line (the Twitch category it was recorded in); clips from any
# other category are marked off_topic and never alerted.
GTA6 = r"grand theft auto vi\b|\bgta ?(6|vi)\b"

DEFAULT_CONFIG = {
    "_help": "streamer (as in posted.jsonl) -> campaign. Set joined: true after you join it on contentrewards.com. "
             "open_browser: open the campaign page with each alert. accounts: which YouTube accounts' posts count.",
    "open_browser": True,
    "accounts": ["instagram"],
    "check_after_min": 8,
    "campaigns": {
        "kaicenat": {"name": "Kai Cenat - $10,000 GTA 6 Pool Campaign", "type": "pool", "joined": False,
                     "min_views": 1000, "game": GTA6,
                     "url": "https://contentrewards.com/c/campaigns/1d2bcb00-c904-415f-aa82-f95b96baad86"},
        "lacy": {"name": "$40,000+ LACY CLIPPING CAMPAIGN (check it is the GTA one before joining)", "type": "?",
                 "joined": False,
                 "url": "https://contentrewards.com/c/campaigns/4479e5e2-9a00-489e-8b0c-345834f37cc7"},
    },
}


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def read_jsonl(p):
    out = []
    if os.path.exists(p):
        with open(p) as fh:
            for line in fh:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    pass
    return out


def load_config():
    os.makedirs(STATE, exist_ok=True)
    if not os.path.exists(CONFIG):
        with open(CONFIG, "w") as fh:
            json.dump(DEFAULT_CONFIG, fh, indent=2)
        log(f"wrote {os.path.relpath(CONFIG, ROOT)}: set \"joined\": true for the campaigns you join")
    with open(CONFIG) as fh:
        return json.load(fh)


def posted_files(cfg):
    for acc in cfg.get("accounts", ["en"]):   # "instagram" = Reels from publish_ig.py
        if acc == "instagram":
            yield acc, os.path.join(ROOT, "output", "instagram", "posted.jsonl")
        else:
            yield acc, os.path.join(YT if acc == "en" else os.path.join(YT, acc), "posted.jsonl")


def live_posts(cfg):
    """video_id -> merged record, only posts YouTube reports processed + public."""
    out = {}
    for acc, p in posted_files(cfg):
        first = {}
        for r in read_jsonl(p):
            vid = r.get("video_id")
            if not vid:
                continue
            first.setdefault(vid, r["at"])   # the upload time from the first line
            if r.get("event") == "done":
                out[vid] = {**r, "at": first[vid], "account": acc}
    return out


def subs():
    """video_id -> latest state record."""
    out = {}
    for r in read_jsonl(SUBS):
        out[r["video_id"]] = r
    return out


def write_sub(rec, dry):
    rec = {**rec, "t": time.time()}
    if dry:
        return rec
    with open(SUBS, "a") as fh:
        fh.write(json.dumps(rec) + "\n")
    return rec


_YT = {}
_LAST_CHECK = {}


def views_of(rec):
    """Current view count of a post, or None when it can't be read (then the desk alerts anyway, never silently drops)."""
    try:
        if rec["account"] == "instagram":
            import publish_ig as ig
            s = ig.secret()
            d = ig.api("GET", f"{rec['media_id']}/insights", s["token"], metric="views")["data"][0]
            return int(d["values"][0]["value"])
        if rec["account"] == "en":
            if "yt" not in _YT:
                import publish as P
                _YT["yt"] = P.service()
            items = _YT["yt"].videos().list(part="statistics", id=rec["video_id"]).execute().get("items", [])
            return int(items[0]["statistics"]["viewCount"]) if items else None
    except BaseException as ex:   # publish.service() sys.exit()s when signed out
        log(f"⚠️  can't read views for {rec['video_id']}: {type(ex).__name__}: {str(ex)[:120]}")
    return None


def notify(title, msg, sound=True):
    script = f'display notification {json.dumps(msg)} with title {json.dumps(title)}'
    if sound:
        script += ' sound name "Glass"'
    subprocess.run(["osascript", "-e", script], capture_output=True)


def to_clipboard(text):
    subprocess.run(["pbcopy"], input=text.encode(), check=False)


def alert(rec, camp, cfg, left, dry, reminder=False, views=None):
    mins = max(0, int(left // 60))
    vtxt = f" · {views:,} views" if views is not None else ""
    head = f"{'⏰ ' if reminder else ''}Submit to Content Rewards — {mins} min left{vtxt}"
    body = f"{rec['streamer']}: {rec['url']} (URL copied)"
    if dry:
        log(f"[dry-run] would alert: {head} | {body} | open {camp['url']}")
        return
    to_clipboard(rec["url"])
    notify(head, body)
    if cfg.get("open_browser", True) and not reminder:
        subprocess.run(["open", camp["url"]], check=False)
    log(f"{'' if reminder else '🔔 '}{head}: {rec['url']} → {camp['name']}")


def clip_game(f):
    """The clip's GAME: line from its .txt sidecar ('' when unknown)."""
    try:
        txt = open(os.path.splitext(f)[0] + ".txt", encoding="utf-8").read()
    except (OSError, TypeError):
        return ""
    m = re.search(r"^GAME:\s*(.*)$", txt, re.M)
    return m.group(1).strip() if m else ""


def on_topic(camp, f):
    """True when the campaign has no game filter or the clip's game matches it. Unknown game = not on topic."""
    if re.search(r"_(jk|go)(\.[a-z]{2})?\.mp4$", f or ""):  # jank / game-only: no streamer on screen, the campaigns need him
        return False
    pat = camp.get("game")
    return not pat or bool(re.search(pat, clip_game(f), re.I))


def tick(cfg, dry=False, replay=0, seen=None, all_joined=False):
    now = time.time()
    camps = {k.lower(): v for k, v in cfg.get("campaigns", {}).items() if v.get("joined") or all_joined}
    state = subs() if seen is None else seen
    for vid, r in sorted(live_posts(cfg).items(), key=lambda kv: kv[1]["at"]):
        camp = camps.get((r.get("streamer") or "").lower())
        if not camp:
            continue
        age = now - r["at"]
        if replay and age <= replay * 60:
            age = 0   # test mode: pretend it was just posted
        left = WINDOW - age
        cur = state.get(vid, {}).get("status")
        if cur in ("submitted", "skipped", "missed", "private", "below", "off_topic"):
            continue
        base = {"video_id": vid, "url": r["url"], "streamer": r["streamer"], "campaign": camp["name"],
                "campaign_url": camp["url"], "posted_at": r["at"], "account": r["account"], "file": r.get("file")}
        if not on_topic(camp, r.get("file")):
            state[vid] = write_sub({**base, "status": "off_topic", "game": clip_game(r.get("file"))}, dry)
            log(f"⏭  {vid} is {clip_game(r.get('file')) or 'an unknown game'}, not {camp['name']}: not submitted")
            continue
        import rights  # campaign record (campaign_id, dates, commercial use) required: default deny
        rg = rights.gate_safe(r.get("file") or "", "content_rewards", r.get("streamer") or "", record=False)
        if not rg["ok"]:  # re-checked every tick: a record added inside the 30 min still counts
            if cur != "no_rights":
                state[vid] = write_sub({**base, "status": "no_rights", "why": rg["reason"][:300]}, dry)
                log(f"⛔ {vid}: not submitting to {camp['name']}: {rg['reason']}")
            continue
        if rg.get("campaign_id") and rg["campaign_id"] not in (camp.get("url") or ""):
            if cur != "no_rights":
                state[vid] = write_sub({**base, "status": "no_rights", "why": f"record {rg['record']} is for campaign "
                                    f"{rg['campaign_id']}, not {camp.get('url')}"}, dry)
                log(f"⛔ {vid}: rights record {rg['record']} covers another campaign, not {camp['name']}")
            continue
        base["rights_record"] = rg["record"]
        if r.get("privacy") != "public":
            state[vid] = write_sub({**base, "status": "private"}, dry)
            log(f"⚠️  {vid} is {r.get('privacy')} on YouTube: can't be submitted ({r['streamer']})")
            continue
        gate = camp.get("min_views", cfg.get("min_views", 0)) or 0
        views = None
        if gate and cur is None and r.get("privacy") == "public":
            if left <= 120:
                state[vid] = write_sub({**base, "status": "below", "min_views": gate}, dry)
                log(f"📉 {r['url']} stayed under {gate:,} views: not submitting ({camp['name']})")
                continue
            if age < cfg.get("check_after_min", 8) * 60 or now - _LAST_CHECK.get(vid, 0) < 60:
                continue
            _LAST_CHECK[vid] = now
            views = views_of(r)
            if views is not None and views < gate:
                log(f"👀 {r['url']}: {views:,}/{gate:,} views, {int(left // 60)} min left")
                continue
        if left <= 0:
            state[vid] = write_sub({**base, "status": "missed"}, dry)
            if cur:   # only shout about ones we actually alerted on
                log(f"❌ MISSED the 30-min window: {r['url']} ({camp['name']})")
                if not dry:
                    notify("Content Rewards window missed", r["url"], sound=False)
            continue
        if cur is None:
            state[vid] = write_sub({**base, "status": "alerted", "views": views}, dry)
            alert(r, camp, cfg, left, dry, views=views)
        elif cur == "alerted" and left <= REMIND_AT and now - state[vid].get("t", 0) > 180:
            state[vid] = write_sub({**base, "status": "reminded"}, dry)
            alert(r, camp, cfg, left, dry, reminder=True)
    return state


def open_items():
    now = time.time()
    rows = [s for s in subs().values() if s["status"] in ("alerted", "reminded")]
    rows = [(WINDOW - (now - s["posted_at"]), s) for s in rows]
    return sorted([x for x in rows if x[0] > 0], key=lambda x: x[0])


def find(key):
    key = key.rstrip("/").split("/")[-1].split("?")[0]
    return subs().get(key)


def cmd_watch(a):
    cfg = load_config()
    joined = [k for k, v in cfg.get("campaigns", {}).items() if v.get("joined")]
    log(f"Content Rewards submit desk on · joined: {', '.join(joined) or 'NONE (edit ' + os.path.relpath(CONFIG, ROOT) + ')'}")
    seen = {} if a.dry_run else None
    first = True
    while True:
        try:
            cfg = load_config()
            seen = tick(cfg, dry=a.dry_run, replay=a.replay if first else 0, seen=seen,
                        all_joined=a.dry_run and a.all_joined)
        except Exception as ex:  # never let the watcher die mid-launch
            log(f"⚠️  {type(ex).__name__}: {ex}")
        first = False
        if a.once:
            return
        time.sleep(a.every)


def cmd_status(a):
    load_config()
    rows = open_items()
    print("── open (submit now)" if rows else "── nothing waiting")
    for left, s in rows:
        print(f"  {int(left // 60):2d}:{int(left % 60):02d} left  {s['url']}  {s['streamer']} → {s['campaign']}")
    done = [s for s in subs().values() if s["status"] in ("submitted", "missed", "skipped", "private", "below")]
    for s in sorted(done, key=lambda s: s["t"])[-8:]:
        print(f"  {s['status']:<9} {s['url']}  {s['streamer']}")


def mark(a, status):
    keys = a.ids
    if keys == ["all"]:
        keys = [s["video_id"] for _, s in open_items()]
    for k in keys:
        s = find(k)
        if not s:
            print(f"unknown: {k}")
            continue
        write_sub({**s, "status": status}, False)
        print(f"{status}: {s['url']}")


def cmd_next(a):
    rows = open_items()
    if not rows:
        print("nothing waiting")
        return
    left, s = rows[0]
    to_clipboard(s["url"])
    subprocess.run(["open", s["campaign_url"]], check=False)
    print(f"copied {s['url']} ({int(left // 60)} min left) → {s['campaign']}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["watch", "status", "done", "skip", "next"])
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--every", type=int, default=15, help="watch: seconds between checks")
    ap.add_argument("--once", action="store_true", help="watch: one pass, then exit")
    ap.add_argument("--dry-run", action="store_true", help="print alerts, write nothing")
    ap.add_argument("--replay", type=float, default=0, help="test: treat posts from the last N min as just posted")
    ap.add_argument("--all-joined", action="store_true", help="with --dry-run: act as if every campaign is joined")
    a = ap.parse_args()
    if a.cmd in ("done", "skip") and not a.ids:
        sys.exit(f"usage: crsubmit.py {a.cmd} <video_id|url> ... | all")
    {"watch": cmd_watch, "status": cmd_status, "next": cmd_next,
     "done": lambda a: mark(a, "submitted"), "skip": lambda a: mark(a, "skipped")}[a.cmd](a)


if __name__ == "__main__":
    main()
