#!/usr/bin/env python3
"""Second chance for dead Shorts (24 Nov): repost published EN clips with 0 / low views, fixed up, in the best window.

  .venv/bin/python pipeline/repost.py plan          # which posts qualify and what would be fixed (changes nothing)
  .venv/bin/python pipeline/repost.py run           # make today's reposts (render + retitle) and queue them
  .venv/bin/python pipeline/repost.py status        # queued / posted reposts
  .venv/bin/python pipeline/repost.py watch         # launch.sh service "repost": runs once a day at repost.run_at

Picks (config/clipping.json "repost", real numbers from perf.py):
  EN YouTube posts at least min_age_h old with <= max_views views, still public, not copyright-blocked, made from a
  clip scoring >= the perf score floor, by a streamer whose bar was NOT raised by a perf lesson (kaicenat-style
  "nobody is shown these" streamers stay out), never a repost of a repost, never twice, and the video file must still
  exist. Best pipeline score first, at most per_day a day.
Fixes (each one logged per repost):
  - trim: longer than 58 s -> the 56 s around the payoff (gate beat_at), so the tease still fits under 58 s
  - tease: 1.5 s cold open of the payoff (render_seam.plan_tease / apply_tease) when the audio has a clear impact
  - retitle: new TITLE / CAPTION / PIN / thumbnail by the current titler, shown this channel's winning titles as
    shape examples; swears are starred at upload (publish.py clean_text)
  - timing: queued for repost.window (CET; default 12:00-18:00 = 6-12 ET, the channel's best bucket), spaced
    gap_min apart. A slot that is missed rolls to the next day's window.
  The burned-in banner can't change (old clips' render kits are gone after the DE render).
The repost is a new file CLIP.rpN.mp4 next to the original, logged in output/repost/clips.jsonl (publish.py reads it)
and approved for EN. Instagram never gets a repost of a clip it already posted.
Originals stay public unless repost.hide_original is true (then the old video is set PRIVATE after the repost is live;
reversible in YouTube Studio).
"""
import argparse, json, os, re, shutil, subprocess, sys, time
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)
STATE_DIR = os.path.join(ROOT, "output", "repost")
LOG = os.path.join(STATE_DIR, "clips.jsonl")       # clip records publish.py reads (like output/live/clips.jsonl)
STATE = os.path.join(STATE_DIR, "state.json")      # repost file -> {of, video_id, not_before, not_after, fixes, ...}
CET = timezone(timedelta(hours=1))


def log(*a):
    print(time.strftime("%H:%M:%S"), "[repost]", *a, flush=True)


def cfg():
    import clipcfg
    return clipcfg.get("repost")


def jload(p, d):
    try:
        return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError):
        return d


def jsave(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tmp = p + ".tmp"
    json.dump(d, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def schedule():
    """file -> {not_before, not_after} for publish.py (reposts only)."""
    return {f: {"not_before": r["not_before"], "not_after": r["not_after"]} for f, r in jload(STATE, {}).items()
            if r.get("status") == "queued"}


def originals():
    """repost file -> original file (publish_ig.py: never mirror a repost of something Instagram already has)."""
    return {f: r["of"] for f, r in jload(STATE, {}).items()}


def is_repost(f):
    return bool(re.search(r"\.rp\d+\.mp4$", f or ""))


# ---------------------------------------------------------------- pick

def candidates():
    import perf, clipcfg
    c, pc = cfg(), clipcfg.get("perf")
    stats = perf.jload(perf.STATS, {})
    if not stats or time.time() - max((r.get("at", 0) for r in stats.values()), default=0) > 12 * 3600:
        stats = perf.collect()
    idx = perf.clip_index()
    done = {r["of_video"] for r in jload(STATE, {}).values()}
    now = time.time()
    out, skipped = [], {}

    def skip(why):
        skipped[why] = skipped.get(why, 0) + 1
    for r in stats.values():
        if r.get("platform") != "youtube" or r.get("acc") != "en":
            continue
        f = r.get("uploaded") or r.get("file")
        age_h = (now - r["posted"]) / 3600
        clip = idx.get(r.get("file")) or {}
        streamer = (r.get("streamer") or "").lower()
        if r["views"] > c["max_views"]:
            continue
        if r.get("privacy") != "public":
            skip("not public")
        elif age_h < c["min_age_h"]:
            skip(f"younger than {c['min_age_h']} h")
        elif age_h > c["max_age_days"] * 24:
            skip(f"older than {c['max_age_days']} days")
        elif r.get("blocked", 0) >= 50:
            skip("copyright-blocked")
        elif is_repost(r.get("file")) or r["id"] in done:
            skip("already reposted")
        elif not f or not os.path.exists(f):
            skip("video file cleaned up")
        elif pc["streamer_adjust"].get(streamer, 0) > 0:
            skip(f"bar raised for {streamer}")
        elif (clip.get("score") or 0) < max(pc.get("score_floor", 0), c.get("min_score", 0)):
            skip("pipeline score below the floor")
        else:
            out.append({"stat": r, "file": f, "clip": clip, "age_h": round(age_h)})
    out.sort(key=lambda x: -(x["clip"].get("score") or 0))
    return out, skipped


# ---------------------------------------------------------------- fix up

def dur(f):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f],
                         capture_output=True, text=True).stdout.strip()
    return float(out or 0)


def payoff(base, length):
    """(moment, beat) on the published clip's clock from decision.json, or (None, None)."""
    d = jload(base + ".decision.json", {})
    fin, gate = d.get("final") or {}, d.get("gate") or {}
    start = (fin.get("window") or [None])[0]
    beat = gate.get("beat_at") - start if gate.get("beat_at") is not None and start is not None else None
    pm = fin.get("moment_in_clip")
    ok = lambda t: t is not None and 0 < t < length
    return (pm if ok(pm) else None), (beat if ok(beat) else None)


def trim(src, out, a, b):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-i", src, "-t", f"{b - a:.3f}",
                    "-c:v", "h264_videotoolbox", "-b:v", "10M", "-profile:v", "high", "-c:a", "aac", "-b:a", "192k",
                    "-ar", "48000", "-movflags", "+faststart", out], check=True, timeout=600)


def make(cand, n, dry=False):
    """Build CLIP.rpN.mp4 (+ .txt / .review.json / thumbnail). Returns (file, fixes)."""
    import render_seam
    src = cand["file"]
    base = os.path.splitext(src)[0]
    new_base = f"{base}.rp{n}"
    new = new_base + ".mp4"
    fixes = []
    length = dur(src)
    pm, beat = payoff(base, length)
    a, b = 0.0, length
    if length > 58.5:
        anchor = beat if beat is not None else pm if pm is not None else length - 20
        a = max(0.0, min(anchor - 34.0, length - 56.0))
        b = min(length, a + 56.0)
        fixes.append(f"trim {length:.0f}s -> 56s ({a:.0f}-{b:.0f}s, payoff at {anchor:.0f}s)")
    clip = cand["clip"]
    meta = (jload(base + ".review.json", {}).get("meta") or {})
    tease = None
    d = jload(base + ".decision.json", {})
    already = bool((d.get("final") or {}).get("tease") or d.get("tease") or meta.get("tease"))
    if not already:
        env = render_seam.audio_rms(src, 0, length)
        tease, why = render_seam.plan_tease(env, length, pm if pm is not None else length / 2,
                                            beat=beat, kind=clip.get("type") or meta.get("type"), brief=meta.get("brief"))
        if tease:
            tease = render_seam.shift_tease(tease, a, b, float(render_seam._tease_cfg().get("min_payoff_s", 8.0)))
            why = why if tease else "tease falls outside the trimmed part"
        fixes.append(f"cold-open tease {tease['len']:.1f}s of the payoff at {tease['impact']:.0f}s" if tease
                     else f"no tease ({why})")
    if dry:
        return new, fixes + ["retitle (new title / caption / pin / thumbnail)", "post in the best window"]
    if a > 0 or b < length:
        trim(src, new, a, b)
    else:
        shutil.copy(src, new)
    if tease:
        render_seam.apply_tease(new, tease)
    for ext in (".txt", ".review.json", ".decision.json", ".ig.txt", ".tiktok.txt", ".thumb.jpg", ".thumb.json"):
        if os.path.exists(base + ext):
            shutil.copy(base + ext, new_base + ext)
    old_title = re.sub(r"\s*#shorts?\b", "", cand["stat"]["title"], flags=re.I).strip()
    import retitle
    os.environ["PERF_TITLE_EXAMPLES"] = "1"   # titler: show this channel's winning titles (shape only)
    try:
        res = retitle.retitle(new, False)
    except Exception as ex:
        res = f"failed ({type(ex).__name__}: {str(ex)[:120]})"
    new_title = render_seam_title(new_base)
    if res == "ok" and new_title and new_title != old_title:
        fixes.append(f"retitle: \"{old_title[:60]}\" -> \"{new_title[:60]}\"")
    else:
        fixes.append(f"title kept ({res})")
    return new, fixes


def render_seam_title(base):
    try:
        m = re.search(r"^TITLE:\s*(.+)$", open(base + ".txt", encoding="utf-8").read(), re.M)
        return m.group(1).strip() if m else ""
    except OSError:
        return ""


# ---------------------------------------------------------------- schedule + queue

def window_today(day):
    lo, hi = cfg()["window"].split("-")
    h0, m0 = map(int, lo.split(":"))
    h1, m1 = map(int, hi.split(":"))
    a = day.replace(hour=h0, minute=m0, second=0, microsecond=0)
    b = day.replace(hour=h1, minute=m1, second=0, microsecond=0)
    if b <= a:
        b += timedelta(days=1)
    return a, b


def slots(k):
    """k start times inside the next repost window still ahead (today if it has room, else tomorrow)."""
    c = cfg()
    now = datetime.now(CET)
    a, b = window_today(now)
    if now > b - timedelta(minutes=c["gap_min"]):
        a, b = window_today(now + timedelta(days=1))
    start = max(a, now + timedelta(minutes=10))
    out = [start + timedelta(minutes=i * c["gap_min"]) for i in range(k)]
    return [(t.timestamp(), b.timestamp()) for t in out if t < b]


def roll_missed():
    """Queued reposts whose window passed without an upload: move them into the next window."""
    st = jload(STATE, {})
    import publish as P
    P.use_account("en")
    done = P.posted()
    late = []
    for f, r in st.items():
        if r.get("status") != "queued":
            continue
        if f not in done and not os.path.exists(f):  # the review gate rejected + purged the repost
            r["status"] = "dropped"
            log(f"dropped (file gone, review gate rejected it): {os.path.relpath(f, ROOT)}")
            continue
        if f in done:   # an upload receipt only; confirm_live() checks YouTube before the original is touched
            r["status"], r["video_id"], r["posted_at"] = "uploaded", done[f].get("video_id"), done[f].get("at")
        elif time.time() > r["not_after"]:
            late.append(f)
    for f, (nb, na) in zip(late, slots(len(late))):
        st[f].update(not_before=nb, not_after=na)
        log(f"rolled to {datetime.fromtimestamp(nb, CET):%a %H:%M}: {os.path.relpath(f, ROOT)}")
    jsave(STATE, st)
    return st


MANAGE_TOKEN = os.path.join(ROOT, ".secrets", "youtube_token_manage.json")
MANAGE_SCOPES = ["https://www.googleapis.com/auth/youtube.force-ssl"]   # upload+readonly can't change privacy


def manage_service(interactive=False):
    """Separate EN sign-in that may edit video privacy (publish.py's token stays upload+readonly)."""
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    import publish as P
    creds = Credentials.from_authorized_user_file(MANAGE_TOKEN, MANAGE_SCOPES) if os.path.exists(MANAGE_TOKEN) else None
    if creds and creds.expired and creds.refresh_token:
        creds.refresh(Request())
    if not creds or not creds.valid:
        if not interactive:
            return None
        from google_auth_oauthlib.flow import InstalledAppFlow
        creds = InstalledAppFlow.from_client_secrets_file(P.CLIENT, MANAGE_SCOPES).run_local_server(port=0, prompt="consent")
    with open(MANAGE_TOKEN, "w") as fh:
        fh.write(creds.to_json())
    os.chmod(MANAGE_TOKEN, 0o600)
    return build("youtube", "v3", credentials=creds, cache_discovery=False)


def auth():
    yt = manage_service(interactive=True)
    ch = yt.channels().list(part="snippet", mine=True).execute().get("items", [])
    name = ch[0]["snippet"].get("customUrl", ch[0]["snippet"]["title"]) if ch else "?"
    import publish as P
    if name.lower() != P.CHANNEL.lower():
        os.remove(MANAGE_TOKEN)
        sys.exit(f"Signed in as {name}, not {P.CHANNEL}. Run auth again and pick the {P.CHANNEL} channel.")
    log(f"manage sign-in OK for {name}: originals can now be set private")


DELETED = os.path.join(STATE_DIR, "deleted.jsonl")


def delete_video(vid, why, yt=None):
    """Permanently delete one of OUR EN videos (manage sign-in). Logged to output/repost/deleted.jsonl."""
    yt = yt or manage_service()
    if not yt:
        raise SystemExit("no manage sign-in: run .venv/bin/python pipeline/repost.py auth")
    yt.videos().delete(id=vid).execute()
    os.makedirs(STATE_DIR, exist_ok=True)
    with open(DELETED, "a") as fh:
        fh.write(json.dumps({"video_id": vid, "at": time.time(), "why": why}, ensure_ascii=False) + "\n")
    log(f"deleted {vid}: {why}")


def confirm_live():
    """Uploaded reposts -> 'posted' only once YouTube reports them processed, PUBLIC and not blocked anywhere.
    Rejected / failed / removed uploads become 'upload_failed' and their original is never hidden or deleted."""
    st = jload(STATE, {})
    todo = {r["video_id"]: r for r in st.values()
            if r.get("status") in ("uploaded", "posted") and not r.get("live_ok") and r.get("video_id")}
    if not todo:
        return st
    try:
        import publish as P
        P.use_account("en")
        items = P.service().videos().list(part="status,contentDetails", id=",".join(list(todo)[:50])).execute()
    except BaseException as ex:   # publish.service() sys.exit()s when signed out: never act on unverified uploads
        log(f"can't confirm reposts are live yet: {type(ex).__name__}: {str(ex)[:120]}")
        return st
    seen = set()
    for it in items.get("items", []):
        vid, s = it["id"], it.get("status", {})
        if vid not in todo:
            continue
        seen.add(vid)
        r = todo[vid]
        blocked = ((it.get("contentDetails") or {}).get("regionRestriction") or {}).get("blocked")
        if s.get("uploadStatus") in ("rejected", "failed", "deleted") or blocked:
            r["status"] = "upload_failed"
            r["fail"] = s.get("rejectionReason") or s.get("failureReason") or ("blocked" if blocked else s.get("uploadStatus"))
            log(f"repost {vid} not live ({r['fail']}): original {r.get('of_video')} left untouched")
        elif s.get("uploadStatus") == "processed" and s.get("privacyStatus") == "public":
            r["status"], r["live_ok"] = "posted", time.time()
    for vid in set(todo) - seen:   # gone from YouTube
        todo[vid]["status"], todo[vid]["fail"] = "upload_failed", "not found on YouTube"
    jsave(STATE, st)
    return st


def delete_rescued():
    """Rescued (copyright-trimmed) reposts: once the new upload is live, the blocked original is DELETED (owner 24 Nov)."""
    st = confirm_live()
    todo = [r for r in st.values() if r.get("status") == "posted" and r.get("live_ok") and r.get("delete_original")
            and not r.get("original_deleted")]
    if not todo:
        return
    yt = manage_service()
    if not yt:
        log(f"{len(todo)} blocked original(s) to delete, but no manage sign-in. Run: .venv/bin/python pipeline/repost.py auth")
        return
    for r in todo:
        try:
            delete_video(r["of_video"], f"blocked original of rescued repost ({r.get('why', '')})", yt)
            r["original_deleted"] = time.time()
        except Exception as ex:
            log(f"could not delete {r['of_video']}: {str(ex)[:150]}")
    jsave(STATE, st)


def rescue(src, vid, a, b, why, title_hint="", dry=False):
    """Copyright-blocked Short -> CLIP.rpN.mp4 = only the part [a, b] s without the claimed song, queued after the
    day's other reposts; the blocked original is deleted once the new upload is live (delete_rescued)."""
    import musicdetect
    base = os.path.splitext(src)[0]
    st = jload(STATE, {})
    n = 1 + sum(1 for f in st if f.startswith(base + ".rp"))
    new_base = f"{base}.rp{n}"
    new = new_base + ".mp4"
    b = min(b, dur(src))
    if dry:
        return new
    trim(src, new, a, b)
    for ext in (".txt", ".review.json", ".decision.json", ".ig.txt", ".tiktok.txt", ".thumb.jpg", ".thumb.json"):
        if os.path.exists(base + ext):
            shutil.copy(base + ext, new_base + ext)
    mr = musicdetect.scan(new)
    log(f"rescue {os.path.relpath(new, ROOT)}: {b - a:.0f}s ({a:.0f}-{b:.0f}s of the original) · {musicdetect.summary(mr)}")
    queued = [r["not_before"] for r in st.values() if r.get("status") == "queued"]
    nb_all = slots(1)
    nb, na = nb_all[0] if nb_all else (time.time() + 3600, time.time() + 6 * 3600)
    if queued:
        nb = max(nb, max(queued) + cfg()["gap_min"] * 60)
        na = max(na, nb + 3600)
    clip = {}
    for p in (os.path.join(ROOT, "output", "live", "clips.jsonl"), os.path.join(ROOT, "output", "vod", "clips.jsonl")):
        for ln in open(p) if os.path.exists(p) else []:
            try:
                r = json.loads(ln)
            except ValueError:
                continue
            if r.get("file") == src:
                clip = r
    rec = dict(clip, file=new, ready=time.time(), repost_of=vid)
    rec.pop("skipped", None)
    os.makedirs(STATE_DIR, exist_ok=True)
    with open(LOG, "a") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    st[new] = {"of": src, "of_video": vid, "of_views": 0, "of_title": title_hint, "day": datetime.now(CET).date().isoformat(),
               "made": time.time(), "not_before": nb, "not_after": na, "status": "queued", "delete_original": True,
               "why": why, "fixes": [f"cut to {a:.0f}-{b:.0f}s without the claimed song", f"music after cut: {mr['music_s']} s"]}
    jsave(STATE, st)
    import publish as P
    P.use_account("en")
    P.add_lines(P.APPROVED, [new])
    log(f"   → queued for {datetime.fromtimestamp(nb, CET):%a %H:%M} CET; original {vid} deleted after it is live")
    return new


def hide_originals():
    """repost.hide_original: once a repost is live, the old dead video goes PRIVATE (reversible in Studio)."""
    if not cfg().get("hide_original"):
        return
    st = confirm_live()
    todo = [r for r in st.values() if r.get("status") == "posted" and r.get("live_ok") and not r.get("original_hidden")
            and not r.get("delete_original")]
    if not todo:
        return
    yt = manage_service()
    if not yt:
        log(f"{len(todo)} original(s) to hide, but no manage sign-in yet. Run: .venv/bin/python pipeline/repost.py auth")
        return
    for r in todo:
        try:
            yt.videos().update(part="status", body={"id": r["of_video"], "status": {
                "privacyStatus": "private", "selfDeclaredMadeForKids": False}}).execute()
            r["original_hidden"] = time.time()
            log(f"original set private: {r['of_video']}")
        except Exception as ex:
            log(f"could not hide {r['of_video']}: {str(ex)[:150]}")
    jsave(STATE, st)


def run(dry=False):
    c = cfg()
    st = roll_missed()
    hide_originals()
    delete_rescued()
    today = datetime.now(CET).date().isoformat()
    made_today = sum(1 for r in st.values() if r.get("day") == today)
    room = max(0, c["per_day"] - made_today)
    waiting = sum(1 for r in st.values() if r.get("status") == "queued")
    if waiting >= int(c.get("max_queued", 3)):  # 24 Dec: 14 were queued while publish.py posts at most 1 a day
        log(f"{waiting} reposts already queued (repost.max_queued {c.get('max_queued', 3)}): making no new ones")
        return []
    cands, skipped = candidates()
    log(f"{len(cands)} candidates (≤{c['max_views']} views) · skipped: " +
        ", ".join(f"{k} {v}" for k, v in sorted(skipped.items(), key=lambda kv: -kv[1])) +
        f" · room today: {room}")
    if not room or not cands:
        return []
    picks = cands[:room]
    times = slots(len(picks))
    out = []
    for cand, (nb, na) in zip(picks, times):
        r = cand["stat"]
        n = 1 + sum(1 for f in st if f.startswith(os.path.splitext(cand["file"])[0] + ".rp"))
        log(f"{'[dry] ' if dry else ''}{r['views']} views · {r.get('streamer')} · {r['title'][:60]}")
        try:
            new, fixes = make(cand, n, dry)
        except Exception as ex:
            log(f"  ❌ {type(ex).__name__}: {str(ex)[:200]}")
            continue
        for x in fixes:
            log("   ·", x)
        log(f"   → {'would post' if dry else 'queued for'} {datetime.fromtimestamp(nb, CET):%a %H:%M} CET")
        out.append({"file": new, "fixes": fixes, "not_before": nb})
        if dry:
            continue
        rec = dict(cand["clip"], file=new, ready=time.time(), repost_of=r["id"], hook=cand["clip"].get("hook", ""))
        rec.pop("skipped", None)
        os.makedirs(STATE_DIR, exist_ok=True)
        with open(LOG, "a") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
        st[new] = {"of": cand["file"], "of_video": r["id"], "of_views": r["views"], "of_title": r["title"],
                   "day": today, "made": time.time(), "not_before": nb, "not_after": na, "fixes": fixes,
                   "status": "queued"}
        jsave(STATE, st)
        import publish as P   # approve for EN: the original already passed the review gate
        P.use_account("en")
        P.add_lines(P.APPROVED, [new])
    return out


def status():
    st = roll_missed()
    if not st:
        print("no reposts yet")
    for f, r in sorted(st.items(), key=lambda kv: kv[1]["not_before"]):
        print(f"{r['status']:<7} {datetime.fromtimestamp(r['not_before'], CET):%a %d %H:%M}  was {r['of_views']} views · "
              f"{os.path.relpath(f, ROOT)}")
        for x in r["fixes"]:
            print("          ·", x)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["plan", "run", "status", "watch", "auth", "rescue", "delete"])
    ap.add_argument("args", nargs="*", help="rescue: FILE VIDEO_ID START END WHY · delete: VIDEO_ID WHY")
    a = ap.parse_args()
    if a.cmd == "plan":
        run(dry=True)
    elif a.cmd == "run":
        run()
    elif a.cmd == "status":
        status()
    elif a.cmd == "auth":
        auth()
    elif a.cmd == "rescue":
        f, vid, s0, s1 = a.args[:4]
        rescue(os.path.abspath(f), vid, float(s0), float(s1), " ".join(a.args[4:]) or "copyright block")
    elif a.cmd == "delete":
        delete_video(a.args[0], " ".join(a.args[1:]) or "owner request")
    elif a.cmd == "watch":
        last = None
        while True:
            c = cfg()
            now = datetime.now(CET)
            h, m = map(int, c["run_at"].split(":"))
            try:
                if c.get("enabled", True) and now.date() != last and (now.hour, now.minute) >= (h, m):
                    run()
                    last = now.date()
                else:
                    roll_missed()
                    hide_originals()
                    delete_rescued()
                try:
                    import clipcfg
                    clipcfg.notify_due()
                except Exception:
                    pass
            except Exception as ex:
                log(f"⚠️ {type(ex).__name__}: {str(ex)[:200]}")
            time.sleep(600)


if __name__ == "__main__":
    main()
