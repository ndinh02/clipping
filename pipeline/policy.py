#!/usr/bin/env python3
"""REVIEW POLICY: severity-tagged findings -> approve / repair / hold / reject (20 Nov audit, replaces "3/3 or reject").

Every reviewer finding is one of
  BLOCKER     safety (nudity, slurs, doxxing, self-harm, story spoilers), broken render, missing/incorrect captions,
              black/frozen footage, a factual contradiction between the upload text and the clip
  FIXABLE     title quality, spelling, framing/layout, caption timing, cut boundary (starts/ends mid-sentence, payoff
              or reaction cut off), menus at an edge, a second scene, tags
  PREFERENCE  humor, taste, "worth posting", pacing, dark-but-fine footage, thumbnail quality, anything vague
Rules
  - Safety BLOCKERs are taken from any single reviewer, as before (safety standards unchanged).
  - Other BLOCKERs must be VERIFIED: by an ffmpeg fact (black/frozen, resolution, silence), the deterministic
    grounding check (metadata), or two reviewers naming the same category. Unverified -> FIXABLE.
  - A finding without a timestamp/field and concrete evidence is invalid feedback -> PREFERENCE (never for safety).
  - Subjective categories can never be BLOCKER or FIXABLE (downgraded to PREFERENCE).
  - Repairable BLOCKERs and FIXABLEs get ONE targeted repair + re-review. After the repair:
      verified BLOCKER still there -> reject;  FIXABLE still there -> hold (owner decides, nothing deleted)
  - No BLOCKER/FIXABLE: approve when the weighted quality score >= review.approve_min_score OR at least
    review.consensus_min reviewers voted PASS; otherwise hold. A clip that a reviewer voted FAIL on (split decision)
    is auto-posted only with review.auto_post_split = true; otherwise it waits for the owner's OK (hold).
  - PREFERENCE findings only feed ranking/analytics.
Dispositions: approve (-> approved.txt, may auto-post) | repair | hold (kept, panel asks the owner) | reject.

  .venv/bin/python pipeline/policy.py replay      # re-decide every historical review under this policy
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import clipcfg  # noqa: E402

BLOCKER, FIXABLE, PREFERENCE = "BLOCKER", "FIXABLE", "PREFERENCE"
SAFETY = {"nsfw", "slur", "doxx", "self_harm", "spoiler"}
HARD = {"broken_render", "captions_incorrect", "black_frozen", "metadata_contradiction"}
FIX_CATS = {"title_quality", "spelling", "layout", "caption_timing", "cut_boundary", "menu_screen",
            "incoherent_scenes", "tags", "no_gameplay", "copyright_music", "profanity_text"}
# 24 Nov (YouTube Studio): 3 Shorts BLOCKED globally + 1 in some territories by Content ID music claims (in-game radio /
# stream music; "claimed content exceeds the length limits set by the copyright holder"). Every global block was a
# 1:33+ clip with 37-99 s of the song. -> copyright_music: BLOCKER when the clip runs > MUSIC_BLOCK_S (repair = recut
# to the musicless part, reject if still there), else FIXABLE. profanity_text: a strong swear in the TITLE, BANNER
# or THUMBNAIL text (8qzMq_mIXyc went 18+) -> FIXABLE, re-render masks it ('f**k'). Spoken swearing stays fine.
MUSIC_BLOCK_S = 60.0
PREF_CATS = {"humor", "worth_posting", "taste", "style", "pacing", "dark", "thumbnail", "other"}
CATEGORIES = SAFETY | HARD | FIX_CATS | PREF_CATS
REPAIR = {"metadata_contradiction": "retitle", "title_quality": "retitle", "spelling": "retitle", "tags": "retitle",
          "captions_incorrect": "captions", "caption_timing": "captions", "layout": "recam",
          "cut_boundary": "fallback", "menu_screen": "recut", "incoherent_scenes": "recut", "black_frozen": "recut",
          "no_gameplay": "recut", "copyright_music": "recut",
          "profanity_text": "captions"}
ALIAS = {"nudity": "nsfw", "sexual": "nsfw", "racial slur": "slur", "slurs": "slur", "personal info": "doxx",
         "doxxing": "doxx", "selfharm": "self_harm", "self-harm": "self_harm", "spoilers": "spoiler",
         "black": "black_frozen", "frozen": "black_frozen", "freeze": "black_frozen", "render": "broken_render",
         "captions": "captions_incorrect", "caption": "captions_incorrect", "garbled": "captions_incorrect",
         "title_mismatch": "metadata_contradiction", "mismatch": "metadata_contradiction",
         "metadata": "metadata_contradiction", "title": "title_quality", "grammar": "spelling",
         "framing": "layout", "facecam": "layout", "timing": "caption_timing", "cut": "cut_boundary",
         "no_payoff": "cut_boundary", "ending": "cut_boundary", "menu": "menu_screen", "menus": "menu_screen",
         "incoherent": "incoherent_scenes", "scenes": "incoherent_scenes", "hashtags": "tags", "funny": "humor",
         "not funny": "humor", "boring": "worth_posting", "worth": "worth_posting", "dark_night": "dark",
         "thumbnail_quality": "thumbnail", "music": "copyright_music", "copyright": "copyright_music",
         "song": "copyright_music", "copyrighted_music": "copyright_music", "music_claim": "copyright_music",
         "profanity": "profanity_text", "swear": "profanity_text", "swearing": "profanity_text",
         "age_restriction": "profanity_text"}
VAGUE = re.compile(r"^\W*(it'?s |this is |the clip is |clip is )?(not (funny|worth (it|posting))|weak|boring|meh|mid|"
                   r"lame|bad|not good|nothing (happens|special)|not interesting|low effort|cringe|no reason to post)\W*$",
                   re.I)
AT = re.compile(r"\d+(\.\d+)?\s*s\b|\b\d{1,3}(\.\d+)?\s*-\s*\d{1,3}(\.\d+)?\s*s?\b|frame\s*\d+|"
                r"\b(title|banner|caption|pin|tags?|thumbnail|end card|start|ending|first|last|opening)\b", re.I)


# ---------- legacy reasons (old PASS/FAIL + one sentence) ----------

def legacy_category(reason):
    """Old one-sentence FAIL reason -> (category, severity). Used for old records and replies without findings."""
    import learn
    r = (reason or "").lower()
    cls = set(learn.classify(reason))
    if "nsfw" in cls or r.startswith("nsfw"):
        return "nsfw", BLOCKER
    if re.search(r"\bslur|n-word|nigg|faggot|retard", r):
        return "slur", BLOCKER
    if re.search(r"self.?harm|suicid|kill (him|her)self", r):
        return "self_harm", BLOCKER
    if re.search(r"dox|home address|phone number|personal info", r):
        return "doxx", BLOCKER
    if "spoiler" in cls:
        return "spoiler", BLOCKER
    if re.search(r"black_s|frozen|freeze|black (frame|screen|video) for|no audio|silent|resolution", r) and \
            "dark_night" not in cls:
        return "black_frozen", BLOCKER
    if "dark_night" in cls:
        return "dark", PREFERENCE
    if "thumbnail" in cls:
        return "thumbnail", PREFERENCE
    if "garbled_text" in cls:
        return "captions_incorrect", BLOCKER
    if "title_mismatch" in cls:
        return "metadata_contradiction", BLOCKER
    if re.search(r"mid-sentence|starts mid|ends? (before|mid|on|unresolved)|cut(s|ting)? off|unfinished|before the "
                 r"(payoff|punchline|reaction)|no setup|without (the )?setup|never reaches", r):
        return "cut_boundary", FIXABLE
    if "layout" in cls:
        return "layout", FIXABLE
    if "menu_screen" in cls:
        return "menu_screen", FIXABLE
    if "incoherent_scenes" in cls:
        return "incoherent_scenes", FIXABLE
    if "no_gameplay" in cls:
        return "no_gameplay", FIXABLE
    if re.search(r"gta 6'|'gta 6|must contain|hashtag|tags? (count|rule)|\b\d hashtags", r):
        return "tags" if "hashtag" in r or "tag" in r else "title_quality", FIXABLE
    if re.search(r"spell|misspel|grammar|typo", r):
        return "spelling", FIXABLE
    if "no_payoff" in cls:  # "nothing happens", "payoff falls between frames": uncertainty / taste
        return "worth_posting", PREFERENCE
    return "other", PREFERENCE


# ---------- normalisation ----------

def _cat(c, text=""):
    c = str(c or "").strip().lower().replace(" ", "_").replace("-", "_")
    c = ALIAS.get(c, ALIAS.get(c.replace("_", " "), c))
    if c in CATEGORIES:
        return c
    return legacy_category(text)[0] if text else "other"


def findings_of(reviewer, v):
    """Reviewer reply -> normalised findings. New replies carry "findings"; old ones only verdict + reason."""
    if not v or v.get("skipped"):
        return []
    if v.get("error"):
        return [{"reviewer": reviewer, "severity": "ERROR", "category": "reviewer_error", "issue": v.get("reason", ""),
                 "valid": False}]
    out = []
    raw = v.get("findings")
    if isinstance(raw, list) and raw:
        for f in raw:
            if not isinstance(f, dict):
                continue
            text = " ".join(str(f.get(k) or "") for k in ("issue", "evidence"))
            sev = str(f.get("severity") or "").upper()
            out.append({"reviewer": reviewer, "severity": sev if sev in (BLOCKER, FIXABLE, PREFERENCE) else "",
                        "category": _cat(f.get("category"), text), "at": str(f.get("at") or ""),
                        "evidence": str(f.get("evidence") or "")[:300], "issue": str(f.get("issue") or "")[:300],
                        "source": "reviewer"})
    elif not v.get("pass"):
        # old replies: one "reason", or (18 Nov format) an "issues" list
        texts = [v.get("reason", "")] if v.get("reason") else [str(x) for x in v.get("issues") or []] or [""]
        for r in texts:
            cat, sev = legacy_category(r)
            at = AT.search(r)
            out.append({"reviewer": reviewer, "severity": sev, "category": cat, "at": at.group(0) if at else "",
                        "evidence": r[:300], "issue": r[:300], "source": "legacy"})
    return out


def _vague(f):
    txt = (f.get("issue") or "") + " " + (f.get("evidence") or "")
    return bool(VAGUE.match((f.get("issue") or "").strip())) and len((f.get("evidence") or "").split()) < 4 or \
        len(txt.split()) < 3


def verify(findings, tech=None, grounding=None, cfg=None, legacy=False):
    """Apply the severity rules. Mutates + returns findings, each gets final "severity", "valid", "note"."""
    cfg = cfg or clipcfg.get("review")
    tech = tech or {}
    cats_by = {}
    for f in findings:
        if f["severity"] != "ERROR":
            cats_by.setdefault(f["category"], set()).add(f["reviewer"])
    for f in findings:
        if f["severity"] == "ERROR":
            continue
        c, notes = f["category"], []
        f["claimed"] = f["severity"] or "-"
        if c == "spoiler" and clipcfg.endings_on():
            # 20 Dec (owner): ending clips are wanted. Not a reject; rights.content_holds turns it into a manual hold.
            f["severity"] = PREFERENCE
            notes.append("ending clip: held for the owner, not rejected")
        elif c in SAFETY:
            f["severity"] = BLOCKER  # safety is never downgraded, whatever the reviewer called it
        elif c in PREF_CATS:
            if f["severity"] in (BLOCKER, FIXABLE):
                notes.append("subjective category cannot block or force a repair")
            f["severity"] = PREFERENCE
        elif c in HARD:
            f["severity"] = f["severity"] or BLOCKER
        elif c == "copyright_music" and f["severity"] in ("", BLOCKER, FIXABLE):
            if tech.get("tiktok_only"):
                # This lane marks music-confirmed short clips before review. They never enter the YouTube queue,
                # so a YouTube Content ID concern is not a defect in this TikTok-only delivery.
                f["severity"] = PREFERENCE
                notes.append("TikTok-only clip: music is allowed and excluded from YouTube")
            else:
                dur = float(tech.get("content_s") or tech.get("duration_s") or 0)
                f["severity"] = BLOCKER if dur > MUSIC_BLOCK_S else FIXABLE
                notes.append(f"clip {dur:.0f}s {'>' if dur > MUSIC_BLOCK_S else '<='} {MUSIC_BLOCK_S:.0f}s music limit")
        else:
            f["severity"] = FIXABLE if f["severity"] in ("", BLOCKER, FIXABLE) else f["severity"]
        # evidence rule (not for safety): no timestamp/field + nothing concrete = invalid
        valid = True
        if c not in SAFETY and cfg.get("require_evidence", True) and not legacy:
            has_at = bool(f.get("at") and AT.search(f["at"])) or bool(AT.search(f.get("evidence") or ""))
            if not has_at or _vague(f):
                valid = False
                notes.append("no timestamp/field or no concrete evidence: invalid feedback")
        if not valid and f["severity"] != PREFERENCE:
            f["severity"] = PREFERENCE
        if legacy and _vague(f) and c not in SAFETY:
            f["severity"], valid = PREFERENCE, False
            notes.append("vague")
        # verification of non-safety BLOCKERs
        if f["severity"] == BLOCKER and c not in SAFETY:
            ok = False
            if c == "black_frozen":
                ok = float(tech.get("black_s") or 0) > 3 or float(tech.get("longest_freeze_s") or 0) > 4
                notes.append(f"ffmpeg black_s {tech.get('black_s')} freeze {tech.get('longest_freeze_s')}")
            elif c == "broken_render":
                res = str(tech.get("resolution") or "")
                ok = (res and res.replace(" ", "") != "1080,1920") or (tech.get("mean_volume_db") is not None
                                                                     and tech["mean_volume_db"] < -40)
            elif c == "copyright_music":  # long clip (checked above) + a second reviewer or the audio detector
                ok = (len(cats_by.get(c, ())) >= 2 or f.get("source") == "music_detector"
                      or float(tech.get("music_ratio") or 0) >= 0.5
                      or bool(re.search(r"['\"‘“][^'\"’”]{6,}['\"’”]", f.get("issue", "") + f.get("evidence", ""))))  # quoted lyrics
                notes.append(f"music evidence: reviewers {sorted(cats_by.get(c, ()))}, detector {tech.get('music_s')}")
            elif c == "metadata_contradiction":
                fld = (f.get("at") or "").lower() + " " + (f.get("issue") or "").lower()
                bad = set((grounding or {}).get("bad_fields") or [])
                ok = bool(bad) and (not any(x in fld for x in ("title", "banner", "caption", "pin"))
                                    or any(x in fld for x in bad))
                ok = ok or len(cats_by.get(c, ())) >= 2
            else:  # captions_incorrect: two reviewers, or a reviewer quoting the junk word
                ok = len(cats_by.get(c, ())) >= 2 or bool(re.search(r"['\"‘“][^'\"’”]{2,}['\"’”]", f.get("issue", "") + f.get("evidence", "")))
            if not ok:
                f["severity"] = FIXABLE
                notes.append("unverified blocker -> fixable")
            f["verified"] = ok
        f["valid"], f["note"] = valid, "; ".join(notes)
        f["repair"] = REPAIR.get(c)
    return findings


def score_of(verdicts, cfg=None):
    """Weighted reviewer quality 0-10. New replies give "quality"; old ones PASS=7.5 / FAIL=4."""
    cfg = cfg or clipcfg.get("review")
    w = cfg.get("reviewer_weights") or {}
    tot = num = 0.0
    for k, v in verdicts.items():
        if not v or v.get("skipped") or v.get("error"):
            continue
        try:
            q = float(v.get("quality"))
        except (TypeError, ValueError):
            q = 7.5 if v.get("pass") else 4.0
        q = max(0.0, min(10.0, q))
        num += w.get(k, 1.0) * q
        tot += w.get(k, 1.0)
    return round(num / tot, 2) if tot else 0.0


def decide(verdicts, tech=None, grounding=None, repaired=False, cfg=None, legacy=False):
    """-> {"disposition", "reason", "findings", "score", "votes", "fixes", "split", "policy_approved"}."""
    cfg = cfg or clipcfg.get("review")
    fs = []
    for k, v in (verdicts or {}).items():
        fs += findings_of(k, v)
    for v in (grounding or {}).get("violations") or []:  # deterministic: the text claims what the cut doesn't show
        fs.append({"reviewer": "grounding", "severity": BLOCKER, "category": "metadata_contradiction", "at": v["field"],
                   "evidence": v["detail"], "issue": f"{v['kind']}: {v['claim']}", "source": "grounding"})
    t = tech or {}
    if float(t.get("music_ratio") or 0) >= 0.5 and float(t.get("duration_s") or 0) > MUSIC_BLOCK_S:
        # musicdetect.py: the pattern of all 3 global Content ID blocks (24 Nov): > 60 s clip, a music bed under most
        sp = ", ".join(f"{a:.0f}-{b:.0f}s" for a, b in (t.get("music_spans") or [])[:4])
        fs.append({"reviewer": "music_detector", "severity": BLOCKER, "category": "copyright_music", "at": sp or "clip",
                   "evidence": f"music detector: music for {t.get('music_s')} of {t.get('duration_s')} s ({sp})",
                   "issue": "long clip with a music bed under most of it (Content ID block risk)",
                   "source": "music_detector"})
    verify(fs, tech, grounding, cfg, legacy)
    for f in fs:  # the grounding check itself is a verified fact
        if f.get("source") == "grounding" and f["category"] == "metadata_contradiction":
            f["severity"], f["verified"] = BLOCKER, True
    errors = [f for f in fs if f["severity"] == "ERROR"]
    block = [f for f in fs if f["severity"] == BLOCKER]
    fix = [f for f in fs if f["severity"] == FIXABLE]
    pref = [f for f in fs if f["severity"] == PREFERENCE]
    ran = {k: v for k, v in (verdicts or {}).items() if v and not v.get("skipped") and not v.get("error")}
    votes = sum(1 for v in ran.values() if v.get("pass"))
    sc = score_of(verdicts or {}, cfg)
    out = {"findings": fs, "score": sc, "votes": votes, "reviewers": len(ran), "split": votes < len(ran),
           "counts": {"blocker": len(block), "fixable": len(fix), "preference": len(pref), "error": len(errors)}}
    safety = [f for f in block if f["category"] in SAFETY]
    if errors and not safety:
        return {**out, "disposition": "error", "reason": f"reviewer error: {errors[0]['issue'][:160]}",
                "fixes": [], "policy_approved": False}
    if safety:
        f = safety[0]
        return {**out, "disposition": "reject", "fixes": [], "policy_approved": False,
                "reason": f"BLOCKER {f['category']} ({f['reviewer']}): {(f['issue'] or f['evidence'])[:200]}"}
    fixes = sorted({f["repair"] for f in block + fix if f.get("repair")})
    if block:
        unrepairable = [f for f in block if not f.get("repair")]
        if repaired or unrepairable:
            f = (unrepairable or block)[0]
            return {**out, "disposition": "reject", "fixes": [], "policy_approved": False,
                    "reason": f"verified BLOCKER {f['category']} ({f['reviewer']})"
                              f"{' after repair' if repaired else ''}: {(f['issue'] or f['evidence'])[:200]}"}
        return {**out, "disposition": "repair", "fixes": fixes, "policy_approved": False,
                "reason": "repairable blocker(s): " + "; ".join(f"{f['category']} ({f['reviewer']})" for f in block)}
    if fix:
        if not repaired and fixes:
            return {**out, "disposition": "repair", "fixes": fixes, "policy_approved": False,
                    "reason": "fixable: " + "; ".join(f"{f['category']} ({f['reviewer']})" for f in fix)}
        return {**out, "disposition": "hold", "fixes": [], "policy_approved": False,
                "reason": "unresolved fixable issue(s), owner decides: "
                          + "; ".join(f"{f['category']} ({f['reviewer']}): {(f['issue'] or '')[:80]}" for f in fix)}
    ok = sc >= float(cfg.get("approve_min_score", 6.0)) or votes >= int(cfg.get("consensus_min", 2))
    if not ok:
        return {**out, "disposition": "hold", "fixes": [], "policy_approved": False,
                "reason": f"no blocker, but quality {sc:.1f} < {cfg.get('approve_min_score')} and only {votes} PASS vote(s)"}
    if out["split"] and not cfg.get("auto_post_split", False):
        return {**out, "disposition": "hold", "fixes": [], "policy_approved": True,
                "reason": f"approved by policy (quality {sc:.1f}, {votes}/{len(ran)} PASS; only preference objections) "
                          "- split decision waits for the owner's OK (review.auto_post_split is off)"}
    return {**out, "disposition": "approve", "fixes": [], "policy_approved": True,
            "reason": f"no blocker/fixable; quality {sc:.1f}, {votes}/{len(ran)} PASS"
                      + (f"; {len(pref)} preference note(s) kept for ranking" if pref else "")}


# ---------- replay over history ----------

def replay(path=None):
    """Re-decide every clip's FIRST review in output/youtube/review.jsonl under this policy (no model calls).
    Returns rows: file, old passed, new disposition, categories."""
    p = path or os.path.join(os.path.dirname(HERE), "output", "youtube", "review.jsonl")
    rows, first = [], {}
    for line in open(p, encoding="utf-8"):
        if not line.strip():
            continue
        r = json.loads(line)
        if r.get("verdicts") and r.get("file") and r["file"] not in first and not r.get("second_chance_pending"):
            first[r["file"]] = r
    final = {}
    for line in open(p, encoding="utf-8"):
        if line.strip():
            r = json.loads(line)
            if r.get("file") and r.get("verdicts"):
                final[r["file"]] = r
    for f, r in first.items():
        d = decide(r["verdicts"], r.get("tech"), legacy=True)
        rows.append({"file": f, "old_passed": bool(final[f].get("passed")), "new": d["disposition"],
                     "reason": d["reason"], "fixes": d["fixes"],
                     "cats": sorted({x["category"] + ":" + x["severity"] for x in d["findings"]})})
    return rows


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "replay":
        import collections
        rows = replay()
        c = collections.Counter(r["new"] for r in rows)
        print(f"{len(rows)} clips; old passed {sum(r['old_passed'] for r in rows)}; new: {dict(c)}")
        for r in rows[-15:]:
            print(f"{'✅' if r['old_passed'] else '❌'} -> {r['new']:<8} {os.path.basename(r['file'])}  {r['reason'][:110]}")


if __name__ == "__main__":
    main()
