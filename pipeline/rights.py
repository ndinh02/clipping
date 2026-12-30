#!/usr/bin/env python3
"""RIGHTS GATE (25 Nov compliance audit): default-deny. A clip is posted or submitted only when config/rights.json holds
a valid, human-approved record for its streamer on that platform. Credit and editing are not permission (RULES.md §1).

Two checks, both enforced by the publishers (publish.py, publish_tiktok.py, publish_ig.py, crsubmit.py):
  1. rights   - a record matches streamer + platform + date + territory + game (+ commercial use where monetized).
  2. content  - clips the gates marked as a cutscene / suspected story spoiler are a MANUAL HOLD: never auto-posted,
                posted only after `rights.py clear CLIP` (owner, logged with name + time in CLIP.decision.json).
Every check result is written to CLIP.decision.json ("rights" section) so each post can be traced to its record.

  .venv/bin/python pipeline/rights.py status                    # records, what is valid today, what has expired
  .venv/bin/python pipeline/rights.py check kaicenat youtube --game "GTA 6"
  .venv/bin/python pipeline/rights.py clip CLIP.mp4             # rights per platform + content hold for one clip
  .venv/bin/python pipeline/rights.py holds                     # clips waiting for the owner (cutscene/spoiler)
  .venv/bin/python pipeline/rights.py clear CLIP.mp4 --by NAME  # owner clears a content hold (cutscene/spoiler)
  29 Nov: clear allows at most cutscene_reactions.max_clears_per_7d (config/clipping.json) so a Rockstar takedown
  wave can never stack 3 strikes in 90 days; spoiler holds (ending/reveal) are refused. --force overrides both.

Record fields (config/rights.json "records"): id, streamer, basis (licence | campaign | accepted_risk), campaign_id,
evidence (URL or file), valid_from, valid_until (YYYY-MM-DD, inclusive), platforms, territories ("*" = any),
commercial (bool), disclosure {ad, hashtags, cta}, games_allowed / games_denied (regex on the clip's GAME line),
approver, reviewed_at. "accepted_risk" is a documented owner decision to post WITHOUT permission (RULES.md §8) and
only counts while the top-level "allow_accepted_risk" is true; it never covers Content Rewards (that needs a campaign).
"""
import argparse, json, os, re, sys, time
from datetime import date, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CONFIG = os.environ.get("RIGHTS_CONFIG") or os.path.join(ROOT, "config", "rights.json")
sys.path.insert(0, HERE)
import decision  # noqa: E402

PLATFORMS = ("youtube", "tiktok", "instagram", "content_rewards")
BASES = ("licence", "campaign", "accepted_risk")
REQUIRED = ("id", "streamer", "basis", "evidence", "valid_from", "valid_until", "platforms", "territories",
            "approver", "reviewed_at")
AD_TAGS = ("#ad", "#Werbung")
# suspected story spoiler in the clip's text (Rockstar's takedown targets: endings, plot reveals, cutscene cuts)
SPOILER_RX = re.compile(r"\b(ending|endings|final mission|last mission|plot twist|twist ending|story reveal|"
                        r"post[- ]credits?|credits scene|full movie|all cutscenes|spoilers?)\b", re.I)
_cache = {}
CLEARS = os.path.join(ROOT, "output", "rights", "content_clears.jsonl")  # one line per owner clear (weekly cap)


def load(path=None):
    """The rights config (cached by mtime). A missing or unreadable file = no records = nothing may be posted."""
    p = path or CONFIG
    try:
        mt = os.path.getmtime(p)
        if _cache.get(p, (None,))[0] != mt:
            with open(p, encoding="utf-8") as fh:
                _cache[p] = (mt, json.load(fh))
        return _cache[p][1]
    except (OSError, ValueError) as e:
        return {"records": [], "_error": f"{os.path.basename(p)} unreadable: {e}"}


def _day(s):
    try:
        return datetime.strptime(str(s)[:10], "%Y-%m-%d").date()
    except ValueError:
        return None


def _norm(name):
    return str(name or "").lower().removeprefix("yt:").removeprefix("@").strip()


def problems(rec):
    """Why a record is malformed ([] = well-formed). Malformed records never match."""
    out = [f"missing {k}" for k in REQUIRED if not rec.get(k)]
    if rec.get("basis") not in BASES:
        out.append(f"basis must be one of {', '.join(BASES)}")
    if rec.get("basis") == "campaign" and not rec.get("campaign_id"):
        out.append("campaign record without campaign_id")
    for k in ("valid_from", "valid_until", "reviewed_at"):
        if rec.get(k) and not _day(rec[k]):
            out.append(f"{k} is not YYYY-MM-DD")
    bad = [p for p in rec.get("platforms") or [] if p not in PLATFORMS]
    if bad:
        out.append(f"unknown platform(s) {bad}")
    for k in ("games_allowed", "games_denied"):
        if rec.get(k):
            try:  # a bad regex must make the record malformed, never crash check()/the publishers
                re.compile(rec[k])
            except re.error as e:
                out.append(f"{k} is not a valid regex: {e}")
    return out


def check(streamer, platform, game="", now=None, cfg=None):
    """-> {"ok", "reason", "record", "basis", "disclosure", "checked_at"}. Default deny."""
    cfg = cfg if cfg is not None else load()
    today = now or date.today()
    who, out = _norm(streamer), {"ok": False, "record": None, "basis": None, "disclosure": {},
                                 "platform": platform, "streamer": _norm(streamer), "checked_at": time.time()}
    if cfg.get("enforce") is False:  # explicit, logged opt-out; the shipped config enforces
        return {**out, "ok": True, "reason": "rights gate disabled (enforce: false in rights.json)"}
    terr = str(cfg.get("territory") or "DE").upper()
    monetized = set(cfg.get("monetized_platforms") or PLATFORMS)
    why = []
    for rec in cfg.get("records") or []:
        if _norm(rec.get("streamer")) != who:
            continue
        rid = rec.get("id") or "?"
        bad = problems(rec)
        if bad:
            why.append(f"{rid}: {'; '.join(bad)}")
            continue
        if platform not in rec["platforms"]:
            why.append(f"{rid}: not for {platform}")
            continue
        a, b = _day(rec["valid_from"]), _day(rec["valid_until"])
        if not (a <= today <= b):
            why.append(f"{rid}: valid {a}..{b}, today {today}")
            continue
        ts = [str(t).upper() for t in rec["territories"]]
        if "*" not in ts and terr not in ts:
            why.append(f"{rid}: territory {terr} not in {ts}")
            continue
        if rec["basis"] == "accepted_risk" and not cfg.get("allow_accepted_risk"):
            why.append(f"{rid}: accepted_risk records are off (allow_accepted_risk false)")
            continue
        if rec["basis"] == "accepted_risk" and platform == "content_rewards":
            why.append(f"{rid}: Content Rewards needs a campaign record, not accepted_risk")
            continue
        if platform in monetized and rec["basis"] != "accepted_risk" and not rec.get("commercial"):
            why.append(f"{rid}: {platform} is monetized and the record does not allow commercial use")
            continue
        if rec.get("games_allowed") and not re.search(rec["games_allowed"], game or "", re.I):
            why.append(f"{rid}: game {game or '(unknown)'!r} not in {rec['games_allowed']!r}")
            continue
        if rec.get("games_denied") and re.search(rec["games_denied"], game or "", re.I):
            why.append(f"{rid}: game {game!r} excluded")
            continue
        disc = dict(rec.get("disclosure") or {})
        if rec["basis"] == "campaign" and disc.get("ad") is None:
            disc["ad"] = True  # a paid campaign clip is advertising (UWG §5a, RULES.md §7) unless the record says no
        return {**out, "ok": True, "record": rid, "basis": rec["basis"], "disclosure": disc,
                "campaign_id": rec.get("campaign_id"), "evidence": rec.get("evidence"),
                "approver": rec.get("approver"), "reviewed_at": rec.get("reviewed_at"),
                "reason": f"{rec['basis']} record {rid} ({rec['approver']}, reviewed {rec['reviewed_at']})"}
    if cfg.get("_error"):
        why.insert(0, cfg["_error"])
    return {**out, "reason": "no valid rights record for @%s on %s%s" % (who, platform,
                                                                          (": " + " | ".join(why)) if why else "")}


def clip_game(f):
    try:
        m = re.search(r"^GAME:\s*(.*)$", open(os.path.splitext(f)[0] + ".txt", encoding="utf-8").read(), re.M)
        return m.group(1).strip() if m else ""
    except (OSError, TypeError):
        return ""


def content_holds(f, text=None):
    """Reasons this clip must never auto-post (cutscene-led / suspected story spoiler). [] = none."""
    rec = decision.read(f)
    g = rec.get("gate") or {}
    out = []
    if g.get("cutscene") is True and g.get("streamer_caused") is not True:
        out.append("cutscene: the beat is inside a scripted cutscene he did not cause")
    if g.get("hold") == "cutscene" and not out:
        out.append("cutscene: held by the context gate (moment.py)")
    if g.get("kind") == "cutscene" and g.get("streamer_caused") is not True and not out:
        out.append("cutscene: the context gate classed the beat as a cutscene")
    if g.get("hold") == "spoiler" or g.get("spoiler") is True or rec.get("ending"):
        out.append("suspected story spoiler: ending / big reveal")
    if text is None:
        md = rec.get("metadata") or {}
        text = " ".join(str(md.get(k) or "") for k in ("title", "banner", "caption", "pin"))
        try:
            text += " " + open(os.path.splitext(f)[0] + ".txt", encoding="utf-8").read()
        except OSError:
            pass
    m = SPOILER_RX.search(text or "")
    if m:
        out.append(f"suspected story spoiler: the clip's text says {m.group(0)!r}")
    for x in (rec.get("review") or {}).get("findings") or []:
        if x.get("category") == "spoiler":
            out.append(f"spoiler finding by {x.get('reviewer')}: {(x.get('issue') or x.get('evidence') or '')[:80]}")
            break
    return out


def content_cleared(f):
    h = decision.read(f).get("content_hold") or {}
    return bool(h.get("cleared_by") and h.get("cleared_at"))


def check_clip(f, platform, streamer, game=None):
    """check() for one clip. A compilation (CLIP.decision.json compilation.streamers, ranking.py) needs a valid record
    for EVERY credited streamer: the first failing one decides, else the first record stands for all (29 Nov)."""
    game = clip_game(f) if game is None else game
    who = []
    try:
        who = (decision.read(f).get("compilation") or {}).get("streamers") or [] if f else []
    except Exception:
        who = []
    if not who:
        return check(streamer, platform, game)
    res = [check(w, platform, game) for w in who]
    bad = next((r for r in res if not r.get("ok")), None)
    if bad:
        return {**bad, "reason": f"compilation: {bad.get('reason', '')}"}
    return {**res[0], "compilation": {w: r.get("record") for w, r in zip(who, res)}}


def gate(f, platform, streamer, record=True):
    """The publisher's check for one clip on one platform: rights record + content hold. Writes the audit trail."""
    res = check_clip(f, platform, streamer)
    holds = content_holds(f)
    if holds and not content_cleared(f):
        res = {**res, "ok": False, "content_hold": holds,
               "reason": f"manual hold (never auto-posted): {holds[0]}; owner clears with rights.py clear"}
    elif holds:
        res["content_hold_cleared"] = decision.read(f).get("content_hold")
    if record and f:
        decision.update(f, {"rights": {platform: res}})
    return res


def gate_safe(f, platform, streamer, record=True):
    """gate() that never raises: a broken check must never let a clip through (nor kill a service tick)."""
    try:
        return gate(f, platform, streamer, record)
    except Exception as e:
        return {"ok": False, "reason": f"rights check failed: {e}", "disclosure": {}}


def disclose(text, res, platform=""):
    """Caption/description with the record's required disclosure (ad label first, then required hashtags)."""
    d = (res or {}).get("disclosure") or {}
    text = text or ""
    have = {t.lower() for t in re.findall(r"#\w+", text)}
    lead = [t for t in (AD_TAGS if d.get("ad") else ()) if t.lower() not in have]
    tail = [t if t.startswith("#") else f"#{t}" for t in d.get("hashtags") or []]
    tail = [t for t in tail if t.lower() not in have and t not in lead]
    if lead:
        text = " ".join(lead) + ("\n" + text if text else "")
    if tail:
        text = text.rstrip() + ("\n" if text else "") + " ".join(tail)
    if d.get("cta") and d["cta"] not in text:
        text = text.rstrip() + "\n" + d["cta"]
    return text


# ---------- CLI ----------

def cmd_status(a):
    cfg = load()
    print(f"{CONFIG}  enforce={cfg.get('enforce', True)}  territory={cfg.get('territory', 'DE')}  "
          f"allow_accepted_risk={bool(cfg.get('allow_accepted_risk'))}")
    if cfg.get("_error"):
        print("⚠️ ", cfg["_error"])
    recs = cfg.get("records") or []
    if not recs:
        print("no records: NOTHING will be posted or submitted (default deny)")
    for r in recs:
        bad = problems(r)
        a_, b_ = _day(r.get("valid_from") or ""), _day(r.get("valid_until") or "")
        live = not bad and a_ and b_ and a_ <= date.today() <= b_
        print(f"{'✅' if live else '❌'} {r.get('id')}: @{_norm(r.get('streamer'))} {r.get('basis')} "
              f"{','.join(r.get('platforms') or [])} {a_}..{b_}" + (f"  ({'; '.join(bad)})" if bad else ""))


def cmd_check(a):
    print(json.dumps(check(a.streamer, a.platform, a.game or ""), indent=1, default=str))


def cmd_clip(a):
    import publish as P
    f = os.path.abspath(a.clip)
    who = P.streamer_of({"file": f})
    for p in PLATFORMS:
        r = gate(f, p, who, record=False)
        print(f"{'✅' if r['ok'] else '⛔'} {p:16} {r['reason']}")


def cutscene_cfg():
    try:
        import clipcfg
        return clipcfg.get("cutscene_reactions") or {}
    except Exception:
        return {}


def recent_clears(days=7, now=None):
    now = now or time.time()
    out = []
    try:
        for line in open(CLEARS, encoding="utf-8"):
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if now - float(r.get("ts") or 0) < days * 86400:
                out.append(r)
    except OSError:
        pass
    return out


def clear_allowed(holds, now=None):
    """(ok, why). Spoilers are never cleared; cutscene clears are capped per 7 days."""
    if any(h.startswith(("suspected story spoiler", "spoiler finding")) for h in holds):
        return False, "story spoiler (ending / reveal): Rockstar takes these down (strike risk); post only with --force"
    cap = int(cutscene_cfg().get("max_clears_per_7d", 1))
    n = len(recent_clears(7, now))
    if n >= cap:
        return False, f"{n} content hold(s) already cleared in the last 7 days (cap {cap}, config cutscene_reactions)"
    return True, ""


def held_clips(root=None):
    """Every rendered clip with an uncleared content hold, newest first."""
    rows, posted = [], set()
    try:  # already uploaded anywhere (perf.py stats) = nothing left to decide
        posted = {v.get("file") for v in json.load(open(os.path.join(ROOT, "output", "perf", "stats.json"))).values()}
    except (OSError, ValueError, AttributeError):
        pass
    for dp, _, fs in os.walk(root or os.path.join(ROOT, "output")):
        if "/dropped" in dp or "/low" in dp:
            continue
        for n in fs:
            if not n.endswith(".decision.json"):
                continue
            f = os.path.join(dp, n[:-len(".decision.json")] + ".mp4")
            if not os.path.exists(f) or f in posted or content_cleared(f):
                continue
            holds = content_holds(f)
            if holds:
                rec = decision.read(f)
                rows.append({"file": f, "holds": holds, "mtime": os.path.getmtime(f),
                             "nostalgia": bool((rec.get("gate") or {}).get("nostalgia")),
                             "score": (rec.get("review") or {}).get("score"),
                             "title": (rec.get("metadata") or {}).get("title", "")})
    return sorted(rows, key=lambda r: -r["mtime"])


def cmd_holds(a):
    rows = held_clips()
    cap = int(cutscene_cfg().get("max_clears_per_7d", 1))
    left = max(0, cap - len(recent_clears()))
    print(f"{len(rows)} held clip(s); clears left this week: {left}/{cap}"
          f" (cutscene_reactions.enabled={bool(cutscene_cfg().get('enabled'))})")
    for r in rows[:a.n]:
        tag = "🎬 trailer" if r["nostalgia"] else "  "
        print(f"{tag} q={r['score'] if r['score'] is not None else '-'}  {os.path.relpath(r['file'], ROOT)}\n"
              f"      {r['title'][:90]}\n      hold: {r['holds'][0][:110]}")


def cmd_clear(a):
    f = os.path.abspath(a.clip)
    if not os.path.exists(f):
        print(f"⛔ no such clip: {a.clip} (copy a path from `rights.py holds`)")
        sys.exit(2)
    holds = content_holds(f)
    if not holds:
        print("no content hold on this clip")
        return
    ok, why = clear_allowed(holds)
    if not ok and not a.force:
        print(f"⛔ not cleared: {why}. Use --force only if you accept the strike risk.")
        sys.exit(2)
    os.makedirs(os.path.dirname(CLEARS), exist_ok=True)
    with open(CLEARS, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"ts": time.time(), "file": f, "by": a.by, "holds": holds, "forced": bool(a.force and not ok)},
                            ensure_ascii=False) + "\n")
    decision.update(f, {"content_hold": {"reasons": holds, "cleared_by": a.by, "cleared_at": time.time(),
                                         "note": a.note or ""}})
    print(f"cleared by {a.by}: {'; '.join(holds)} (the rights record is still required)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    sp.add_parser("status").set_defaults(fn=cmd_status)
    c = sp.add_parser("check")
    c.add_argument("streamer")
    c.add_argument("platform", choices=PLATFORMS)
    c.add_argument("--game")
    c.set_defaults(fn=cmd_check)
    c = sp.add_parser("clip")
    c.add_argument("clip")
    c.set_defaults(fn=cmd_clip)
    c = sp.add_parser("clear")
    c.add_argument("clip")
    c.add_argument("--by", required=True, help="who takes the decision (logged)")
    c.add_argument("--note")
    c.add_argument("--force", action="store_true", help="override the weekly cap / spoiler refusal (logged)")
    c.set_defaults(fn=cmd_clear)
    c = sp.add_parser("holds")
    c.add_argument("-n", type=int, default=30)
    c.set_defaults(fn=cmd_holds)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
