#!/usr/bin/env python3
"""WATCHER COMMENTS (29 Nov, panel phase 4): read the comments on our posts, spot clip requests, draft replies.

  sync      YouTube: commentThreads.list on EN Shorts that have comments or were posted in the last 3 days
            (1 quota unit per video). Instagram: {media}/comments when the token allows it.
            Uses repost.py's manage sign-in (youtube.force-ssl), the only token that may also reply.
  classify  regex, no model: request / question / praise / critique / spam / other. A request gets a search query
            (a mission name, a streamer, or the words after "clip / do / more ..."), so the panel's Produce tab can
            look for that moment in the VODs.
  draft     a short reply written by the cheap text model (llm.py). Nothing is sent by a draft.
  reply     posts exactly the text the owner saw and pressed Send on. YouTube's API cannot pin comments.

State: output/comments/comments.json (one record per comment), replies in output/comments/replies.jsonl.

  .venv/bin/python pipeline/comments.py sync
  .venv/bin/python pipeline/comments.py list
"""
import argparse, json, os, re, sys, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
STATE = os.path.join(ROOT, "output", "comments")
DB = os.path.join(STATE, "comments.json")
REPLIES = os.path.join(STATE, "replies.jsonl")
SYNC_EVERY = 30 * 60
_SYNC = threading.Lock()


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


def _jload(p, default):
    try:
        with open(p, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return default


def load():
    return _jload(DB, {"comments": {}, "synced": 0, "errors": {}})


def _save(d):
    os.makedirs(STATE, exist_ok=True)
    tmp = DB + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, DB)


# ---------------------------------------------------------------- classify

REQ = re.compile(r"\b(clip|clips|clipped|do (?:one|a|the)|make (?:one|a)|post|upload|more (?:of|from)?|part ?2|pt ?2|"
                 r"full (?:vid|video|clip)|next (?:one|ep)|when (?:he|she|they)|can you|could you|pls|please)\b", re.I)
QUESTION = re.compile(r"\?\s*$|^(who|what|where|when|why|how|which|is|does|did|can)\b", re.I)
PRAISE = re.compile(r"\b(lol|lmao|haha|funny|goat|w clip|w vid|love|fire|🔥|😂|💀|crazy|insane|best)\b", re.I)
CRITIQUE = re.compile(r"\b(clickbait|fake|stolen|repost|boring|(?<![\w-])mid(?![\w-])|trash|cringe|wrong|misleading|not what|didn'?t happen)\b", re.I)
SPAM = re.compile(r"(https?://|www\.|t\.me/|whatsapp|telegram|dm me|check my|sub to me|subscribe to my|free v-?bucks|crypto)", re.I)
STOP = set("the a an of from in on at to and or for with this that his her their he she they it is was be can you could "
           "please pls do one make more clip clips post upload part pt full vid video next when gta 6 vi".split())


def names():
    """Streamer handles we know (watchlist + rights records), lower-case."""
    out = set()
    try:
        out |= {x.lower().removeprefix("yt:") for x in json.load(open(os.path.join(ROOT, "lanes", "streamer", "lane.json")))
                ["inputs"]["watchlist"]}
    except Exception:
        pass
    try:
        out |= {r["streamer"].lower() for r in json.load(open(os.path.join(ROOT, "config", "rights.json")))["records"]}
    except Exception:
        pass
    return out


ALIASES = {"kai": "kaicenat", "speed": "ishowspeed", "jason": "jasontheween", "caseoh": "caseoh_", "case": "caseoh_",
           "pixel": "ohnepixel", "ohne": "ohnepixel", "x": "xqc", "peanut": "theburntpeanut", "ginge": "angryginge13",
           "dark": "darkviperau", "nick": "nickmercs"}


def missions():
    try:
        g6 = json.load(open(os.path.join(ROOT, "config", "search_terms.json")))["gta6"]
    except Exception:
        return []
    out = []
    for k in ("missions", "places", "sidequests"):
        out += [x if isinstance(x, str) else x.get("term") for x in g6.get(k) or []]
    blocked = set(g6.get("endings") or [])
    return sorted({x for x in out if x and x not in blocked}, key=len, reverse=True)


def classify(text, video_streamer="", video_title=""):
    out = _classify(text, video_streamer, video_title)
    out.setdefault("request", None)
    return out


def _classify(text, video_streamer="", video_title=""):
    t = text or ""
    low = " " + re.sub(r"[^\w' ]+", " ", t.lower()) + " "
    if SPAM.search(t):
        return {"category": "spam"}
    who = next((n for n in sorted(names(), key=len, reverse=True) if f" {n.rstrip('_')} " in low), None) or \
        next((v for k, v in ALIASES.items() if f" {k} " in low), None)
    mission = next((m for m in missions() if f" {m.lower()} " in low), None)
    if REQ.search(t) and (who or mission or re.search(r"\b(clip|part ?2|pt ?2|more|full)\b", t, re.I)):
        skip = STOP | set(ALIASES) | names() | {(who or "").rstrip("_")}
        words = [w for w in re.findall(r"[a-z0-9']+", low) if w not in skip and len(w) > 2]
        if not words and not mission and video_title:   # "part 2" / "more!": the moment after this clip's own topic
            words = [w for w in re.findall(r"[a-z0-9']+", video_title.lower()) if w not in skip and len(w) > 3][:3]
        q = mission or " ".join(words[:4])
        return {"category": "request", "request": {"query": q, "streamer": who or video_streamer or "",
                                                   "mission": mission}}
    if CRITIQUE.search(t):
        return {"category": "critique"}
    if QUESTION.search(t.strip()):
        return {"category": "question"}
    if PRAISE.search(t):
        return {"category": "praise"}
    return {"category": "other"}


# ---------------------------------------------------------------- sync

def _videos():
    """EN YouTube posts worth reading: comments > 0 in the last perf collect, or posted in the last 3 days."""
    stats = _jload(os.path.join(ROOT, "output", "perf", "stats.json"), {})
    now = time.time()
    return [r for r in stats.values() if r.get("platform") == "youtube" and r.get("acc") == "en"
            and r.get("privacy") != "gone" and ((r.get("comments") or 0) > 0 or now - (r.get("posted") or 0) < 3 * 86400)]


def sync(force=False):
    """Pull new comments. Returns (new, total, errors). One sync at a time; skipped if the last one is fresh."""
    if not _SYNC.acquire(blocking=False):
        return 0, 0, {"sync": "already running"}
    try:
        d = load()
        if not force and time.time() - d.get("synced", 0) < SYNC_EVERY:
            return 0, len(d["comments"]), d.get("errors") or {}
        cs, errs, new = d["comments"], {}, 0
        try:
            import repost
            yt = repost.manage_service(False)
            if not yt:
                raise RuntimeError("no manage sign-in: run .venv/bin/python pipeline/repost.py auth")
            me = yt.channels().list(part="id", mine=True).execute()["items"][0]["id"]
            for v in _videos():
                try:
                    items = yt.commentThreads().list(part="snippet,replies", videoId=v["id"], maxResults=50,
                                                     textFormat="plainText", order="time").execute().get("items", [])
                except Exception as ex:
                    errs[f"yt:{v['id']}"] = str(ex)[:160]
                    continue
                for it in items:
                    top = it["snippet"]["topLevelComment"]
                    sn = top["snippet"]
                    if (sn.get("authorChannelId") or {}).get("value") == me:
                        continue   # our own comment
                    k = f"yt:{top['id']}"
                    ours = [r for r in (it.get("replies") or {}).get("comments", [])
                            if (r["snippet"].get("authorChannelId") or {}).get("value") == me]
                    rec = cs.get(k) or {"status": "new", "first_seen": time.time()}
                    if k not in cs:
                        new += 1
                    rec.update(id=k, platform="youtube", comment_id=top["id"], video_id=v["id"],
                               video_title=v.get("title"), video_url=v.get("url"), file=v.get("file"),
                               streamer=v.get("streamer"), author=sn.get("authorDisplayName"), text=sn.get("textDisplay"),
                               likes=sn.get("likeCount", 0), published=sn.get("publishedAt"),
                               replies=it["snippet"].get("totalReplyCount", 0), **classify(sn.get("textDisplay"), v.get("streamer") or "", v.get("title") or ""))
                    if ours and rec["status"] != "replied":
                        rec.update(status="replied", sent=ours[-1]["snippet"].get("textDisplay"))
                    cs[k] = rec
        except Exception as ex:
            errs["youtube"] = f"{type(ex).__name__}: {str(ex)[:200]}"
        new += _sync_instagram(cs, errs)
        d.update(comments=cs, synced=time.time(), errors=errs)
        _save(d)
        return new, len(cs), errs
    finally:
        _SYNC.release()


def _sync_instagram(cs, errs):
    try:
        import publish_ig as IG
        if not os.path.exists(IG.SECRET):
            return 0
        tok = json.load(open(IG.SECRET))["token"]
        stats = _jload(os.path.join(ROOT, "output", "perf", "stats.json"), {})
        new = 0
        for r in stats.values():
            if r.get("platform") != "instagram" or not (r.get("comments") or 0):
                continue
            try:
                data = IG.api("GET", f"{r['id']}/comments", tok, fields="id,text,username,timestamp,like_count").get("data", [])
            except Exception as ex:
                errs[f"ig:{r['id']}"] = str(ex)[:160]
                continue
            for c in data:
                k = f"ig:{c['id']}"
                rec = cs.get(k) or {"status": "new", "first_seen": time.time()}
                new += k not in cs
                rec.update(id=k, platform="instagram", comment_id=c["id"], video_id=r["id"], video_title=r.get("title"),
                           video_url=r.get("url"), file=r.get("file"), streamer=r.get("streamer"),
                           author=c.get("username"), text=c.get("text"), likes=c.get("like_count", 0),
                           published=c.get("timestamp"), **classify(c.get("text"), r.get("streamer") or "", r.get("title") or ""))
                cs[k] = rec
        return new
    except Exception as ex:
        errs["instagram"] = f"{type(ex).__name__}: {str(ex)[:200]}"
        return 0


def _edit(cid, **kw):
    import publish as P
    os.makedirs(STATE, exist_ok=True)
    with P.locked(DB):
        d = load()
        if cid not in d["comments"]:
            raise KeyError("unknown comment")
        d["comments"][cid].update(kw)
        _save(d)
        return d["comments"][cid]


# ---------------------------------------------------------------- draft / reply

def draft(cid):
    c = load()["comments"].get(cid)
    if not c:
        raise KeyError("unknown comment")
    import llm
    kind = c.get("category")
    goal = {"request": "they asked for a clip: thank them and say we'll look for that moment (no promise of a date)",
            "question": "answer only if the clip title answers it; otherwise say what happens in the clip in a few words",
            "critique": "stay calm, thank them for the note, no arguing, no excuses",
            "praise": "short thanks with a light joke about the moment"}.get(kind, "short friendly reply")
    prompt = (f"You run a YouTube Shorts channel that posts streamer clips (GTA 6 mostly). Write ONE reply to this viewer "
              f"comment.\nClip title: {c.get('video_title')}\nStreamer: {c.get('streamer')}\nComment by {c.get('author')}: "
              f"{c.get('text')}\nGoal: {goal}.\nRules: English, max 120 characters, sounds like a person, at most one emoji, "
              f"no links, no hashtags, no swearing, never claim to be the streamer, no em dashes.\nReply with the text only.")
    out = llm.ask(prompt, timeout=60)[0].strip().strip('"').replace("—", ",")
    out = re.sub(r"https?://\S+|#\w+", "", out).strip()[:200]
    if not out:
        raise RuntimeError("the text model returned nothing")
    return _edit(cid, draft=out, drafted=time.time())


def reply(cid, text):
    """Send exactly `text` as our reply. Called only from the panel's Send button."""
    text = " ".join(str(text or "").split())
    if not 1 <= len(text) <= 500:
        raise ValueError("reply must be 1-500 characters")
    c = load()["comments"].get(cid)
    if not c:
        raise KeyError("unknown comment")
    if c.get("status") == "replied":
        raise ValueError("already replied")
    if c["platform"] == "youtube":
        import repost
        yt = repost.manage_service(False)
        if not yt:
            raise RuntimeError("no manage sign-in: run .venv/bin/python pipeline/repost.py auth")
        r = yt.comments().insert(part="snippet", body={"snippet": {"parentId": c["comment_id"], "textOriginal": text}}).execute()
        rid = r.get("id")
    elif c["platform"] == "instagram":
        import publish_ig as IG
        tok = json.load(open(IG.SECRET))["token"]
        rid = IG.api("POST", f"{c['comment_id']}/replies", tok, message=text).get("id")
    else:
        raise ValueError("unknown platform")
    os.makedirs(STATE, exist_ok=True)
    with open(REPLIES, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"ts": time.time(), "comment": cid, "reply_id": rid, "text": text}, ensure_ascii=False) + "\n")
    return _edit(cid, status="replied", sent=text, sent_at=time.time(), reply_id=rid)


def set_status(cid, status):
    if status not in ("new", "dismissed"):
        raise ValueError("bad status")
    return _edit(cid, status=status)


def demands():
    """Open clip requests, most-liked first (the Review banner + Produce tab)."""
    cs = [c for c in load()["comments"].values() if c.get("category") == "request" and c.get("status") == "new"]
    return sorted(cs, key=lambda c: (-(c.get("likes") or 0), c.get("published") or ""))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["sync", "list", "classify"])
    ap.add_argument("text", nargs="?", default="")
    a = ap.parse_args()
    if a.cmd == "sync":
        new, tot, errs = sync(force=True)
        log(f"{new} new, {tot} total", f"errors: {errs}" if errs else "")
    elif a.cmd == "classify":
        print(classify(a.text))
    else:
        for c in sorted(load()["comments"].values(), key=lambda c: c.get("published") or ""):
            print(f"[{c['platform'][:2]}] {c.get('category'):<9} {c.get('status'):<9} {c.get('author')}: {(c.get('text') or '')[:80]}"
                  + (f"  -> search '{c['request']['query']}' {c['request']['streamer']}" if c.get("request") else ""))


if __name__ == "__main__":
    main()
