#!/usr/bin/env python3
"""POST-MORTEM: after every batch of finally-rejected clips, study ALL the reviewer verdicts together and change the
pipeline (owner, 18 Nov 23:50: "after 5-10 videos got rejected, collect everything the reviewers said - 2 reviews x 10
videos = 20 reviews - learn from it and update the editing, or even how you record the streamers").

learn.py already turns each single FAIL reason into a rule. This is the slower, bigger loop: one strong model call
(Claude Sonnet, z.ai GLM backup) sees the whole batch at once - per clip the first review AND the second-chance
review (all 3 reviewers each), what the visual reviewer saw, the context gate's brief, the title/banner, streamer,
source (live / overflow / vod) - plus the context gate's skips and the current settings. It names the root causes
per pipeline stage and applies bounded changes on its own:

  research/POSTMORTEM.md   max 8 stage-tagged rules [RECORD] [SELECT] [CUT] [EDIT] [CAPTIONS] [TITLE] [THUMB]
                           [FACECAM]; read by render_seam.learned() -> the cut/title writer, the context gate and
                           all 3 reviewers. Each run may replace at most 4 of them.
  output/live/post.json    pre / game / talk seconds recorded around a spike (live.py reads it per clip)
                           pre 40-90, game 12-30, talk 18-40, at most +-10 / +-4 / +-4 per run
  output/live/tuning.json  moment_min (context gate bar, 5-8, +-1 per run); pause: {streamer: until_ts} (max 6 h)
                           live.py and overflow.py skip paused streamers (e.g. one that only produces NSFW clips)
  research/POSTMORTEM-LOG.md  every run: the batch, root causes, what was applied, code fixes needed (notes only)

Trigger: review.py's watch loop calls maybe_run() each pass. Runs when EVERY (default 10, env POSTMORTEM_EVERY)
clips were finally rejected since the last post-mortem, or STREAK (6) rejected in a row with no pass. Backups first.
  .venv/bin/python pipeline/postmortem.py status | run [--force] [--dry-run]
"""
import json, os, re, shutil, sys, threading, time
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
REVIEW_LOG = os.path.join(ROOT, "output", "youtube", "review.jsonl")
SKIPPED = os.path.join(ROOT, "output", "youtube", "skipped.jsonl")
STATE = os.path.join(ROOT, "output", "youtube", "postmortem.json")
RULES_MD = os.path.join(ROOT, "research", "POSTMORTEM.md")
LOG_MD = os.path.join(ROOT, "research", "POSTMORTEM-LOG.md")
POST = os.path.join(ROOT, "output", "live", "post.json")
TUNING = os.path.join(ROOT, "output", "live", "tuning.json")
BACKUPS = os.path.join(ROOT, "backups")
EVERY = int(os.environ.get("POSTMORTEM_EVERY", "10"))
STREAK = int(os.environ.get("POSTMORTEM_STREAK", "6"))
STAGES = ("RECORD", "SELECT", "CUT", "EDIT", "CAPTIONS", "TITLE", "THUMB", "FACECAM")
# 20 Nov audit: live.py only lets post.json LENGTHEN the capture window (config/clipping.json capture is the floor),
# so a batch of rejections can no longer shrink the windows; bounds follow the new anchor windows.
BOUNDS = {"pre": (40, 100, 10), "game": (45, 130, 10), "talk": (45, 130, 10)}
_lock = threading.Lock()


def _rows(p):
    try:
        return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]
    except OSError:
        return []


def _load(p, default):
    try:
        return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError):
        return default


def _save(p, d):
    tmp = p + ".tmp"
    json.dump(d, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def _backup(p):
    if os.path.exists(p):
        os.makedirs(BACKUPS, exist_ok=True)
        b, e = os.path.splitext(os.path.basename(p))
        shutil.copy2(p, os.path.join(BACKUPS, f"{b}-pm-{datetime.now():%Y%m%d-%H%M}{e}"))


def finals(since=0.0):
    """{file: [all review records]} for clips whose LATEST record is a final verdict newer than `since`."""
    by = {}
    for r in _rows(REVIEW_LOG):
        if r.get("file"):
            by.setdefault(r["file"], []).append(r)
    out = {}
    for f, rs in by.items():
        last = rs[-1]
        if last.get("second_chance_pending") or last.get("ts", 0) <= since or "passed" not in last:
            continue
        out[f] = rs
    return out


def status():
    st = _load(STATE, {"last": 0, "runs": 0})
    fin = finals(st["last"])
    order = sorted(fin.items(), key=lambda kv: kv[1][-1]["ts"])
    rej = [f for f, rs in order if not rs[-1]["passed"]]
    streak = 0
    for f, rs in reversed(order):
        if rs[-1]["passed"]:
            break
        streak += 1
    return st, rej, streak, len(order) - len(rej)


def due():
    st, rej, streak, ok = status()
    return len(rej) >= EVERY or streak >= STREAK, st, rej


def clip_summary(f, rs):
    """One compact block per clip: source, title, brief, every reviewer verdict of every review round."""
    base = os.path.splitext(f)[0]
    txt = ""
    try:
        txt = "\n".join(l for l in open(base + ".txt", encoding="utf-8").read().splitlines()
                        if l.startswith(("TITLE:", "BANNER:", "TYPE:")))
    except OSError:
        pass
    brief = {}
    try:
        brief = (json.load(open(base + ".review.json")).get("meta") or {}).get("brief") or {}
    except Exception:
        pass
    src = "overflow (viewers' Twitch clip)" if "/overflow/" in f else "vod" if "/vod/" in f else "live recording"
    parts = [f"## {os.path.relpath(f, ROOT)}  [{src}]  final: {'PASS' if rs[-1]['passed'] else 'REJECTED'}"]
    if txt:
        parts.append(txt)
    if brief:
        parts.append(f"context-gate brief: why={brief.get('why')} | beat={brief.get('beat')} | score={brief.get('score')}")
    t = rs[-1].get("tech") or {}
    if t:
        parts.append(f"tech: dur {t.get('duration_s')}s, face frames {t.get('top_face_frames')}, top sharpness "
                     f"{t.get('top_sharpness')}, black {t.get('black_s')}s, frozen {t.get('frozen_s')}s")
    for i, r in enumerate(rs[-3:], 1):
        v = r.get("verdicts") or {}
        sc = r.get("second_chance")
        tag = f"review {i}" + (f" (after 2nd-chance fixes {sc.get('fixes')})" if sc and i == len(rs[-3:]) else "")
        parts.append(f"{tag}: votes {r.get('votes')}/3")
        for k in ("visual", "text", "sense"):
            if k in v:
                parts.append(f"  {k}: {v[k].get('verdict')} - {v[k].get('reason', '')[:260]}")
        if v.get("visual", {}).get("what_happens"):
            parts.append(f"  seen: {v['visual']['what_happens'][:300]}")
    return "\n".join(parts)


def current_settings():
    post = _load(POST, {})
    tun = _load(TUNING, {})
    rules = ""
    try:
        rules = "\n".join(l for l in open(RULES_MD, encoding="utf-8").read().splitlines() if l.startswith("- "))
    except OSError:
        pass
    return post, tun, rules


def prompt_for(blocks, skips, post, tun, rules):
    sk = "\n".join(f"- {s.get('streamer')}: {str(s.get('skip', ''))[:160]}" for s in skips[-15:]) or "(none)"
    return (
        "You are the head of post-production for a livestream-clipping pipeline (any game, Just Chatting, IRL; YouTube Shorts). Clips are "
        "triggered by chat spikes or streamer screams in live recordings (or are viewers' top Twitch clips = "
        "'overflow'), checked by a context gate (a model looks at 10 frames + transcript and must name why it's funny), "
        "cut + titled by a text model, rendered as a 50/50 stack (streamer facecam top, gameplay bottom, one-word "
        "captions), a thumbnail is picked from a frame, then 3 strict reviewers (visual / text / sense) must all PASS. "
        "A FAIL gets one 'second chance' (retitle, re-cut inside the clip, captions fix or no-facecam layout), then a "
        "final review.\n\nThis batch of clips was REJECTED anyway. Read every reviewer verdict below, find the "
        "ROOT CAUSES (what keeps going wrong, at which stage), and change the pipeline so the next clips pass.\n\n"
        "Pipeline stages: RECORD (how much we record before/after a spike, which streamers), SELECT (which moments "
        "become clips: triggers, context gate), CUT (start/end), EDIT (layout, shots, flashes), CAPTIONS, TITLE "
        "(title/banner/description/pin), THUMB (the cover frame), FACECAM (finding the streamer's camera).\n\n"
        f"CURRENT SETTINGS: post.json {json.dumps(post)} (pre = seconds recorded before the spike, game/talk = after); "
        f"tuning.json {json.dumps(tun)} (moment_min = context gate bar 0-10, default 6; pause = streamers skipped "
        f"until a time).\nCURRENT POST-MORTEM RULES:\n{rules or '(none yet)'}\n\n"
        f"Context gate skips since the last post-mortem (moments we did NOT render):\n{sk}\n\n"
        "THE REJECTED BATCH (each clip with every review round):\n\n" + "\n\n".join(blocks)[:24000] + "\n\n"
        "Reply with ONLY this JSON:\n"
        "{\n"
        ' "root_causes": [{"stage": "CUT", "pattern": "what keeps failing, with counts", "clips": 4}],\n'
        ' "rules": [{"stage": "TITLE", "rule": "one imperative sentence the editors/reviewers must follow, concrete, '
        'max 35 words"}],\n'
        ' "replace": ["exact text of an existing post-mortem rule to drop because it is wrong or done"],\n'
        ' "post": {"pre": 70, "game": 29, "talk": 36},\n'
        ' "moment_min": 6,\n'
        ' "pause": {"streamer_login": "reason (only if most of THEIR clips fail for a reason no edit can fix, '
        'e.g. constant NSFW scenes or no facecam)"},\n'
        ' "code_fixes": ["a change that needs code (facecam detector, thumbnail picker, recorder...), as a note for '
        'the owner"],\n'
        ' "summary": "2 sentences for the owner"\n'
        "}\n"
        "Limits: at most 4 new rules, each tagged with ONE stage from the list; don't repeat a current rule; never "
        "weaken the NSFW / coherence / truth / spoiler rules; change post.json and moment_min only if the verdicts "
        "clearly show clips start/end too early/late or too many weak moments get through; keep the current value "
        "otherwise.")


def ask(prompt):
    try:
        import llm  # lean claude -p: no Claude Code system prompt/MCP/skills, no tools (cost cut, 19 Nov)
        out = llm.claude_lean(prompt, os.environ.get("POSTMORTEM_MODEL", "sonnet"), cwd=ROOT, timeout=400, tools="")
        return out, "claude-sonnet"
    except Exception as e:
        import llm
        out, b = llm.ask(prompt, 180, ok=lambda o: '"rules"' in (o or ""))
        return out, f"{b} (sonnet failed: {str(e)[:60]})"


def _clamp(new, old, lo, hi, step):
    try:
        new = float(new)
    except (TypeError, ValueError):
        return old
    new = max(new, old - step) if new < old else min(new, old + step)
    return int(round(max(lo, min(hi, new))))


def apply(d, dry=False):
    """Apply the model's answer inside the bounds. Returns a list of human-readable changes."""
    changes = []
    # rules: keep max 8, replace at most 4
    cur = []
    try:
        cur = [l[2:].strip() for l in open(RULES_MD, encoding="utf-8").read().splitlines() if l.startswith("- ")]
    except OSError:
        pass
    drop = {x.strip().lstrip("- ").strip() for x in (d.get("replace") or [])}
    kept = [r for r in cur if r not in drop]
    new = []
    for r in (d.get("rules") or [])[:4]:
        st = str(r.get("stage", "")).upper().strip("[] ")
        txt = re.sub(r"\s+", " ", str(r.get("rule", ""))).strip()
        if st in STAGES and 10 < len(txt) < 300 and not any(txt.lower() in k.lower() for k in kept):
            new.append(f"[{st}] {txt}")
    # 20 Nov audit (safe learning): new post-mortem rules are PROPOSALS with the batch as evidence (learn.py),
    # injected nowhere until enabled; only the owner's `learn.py disable` removes an active one.
    if new:
        changes += [f"rule PROPOSED (not active) {r}" for r in new]
        if not dry:
            import learn
            st = learn._new_rules()
            for r in new:
                if not learn._dupe(r, st.get("proposals", []) + st.get("rules", [])):
                    learn.propose(st, r, "postmortem", [{"reason": str(d.get("summary", ""))[:300]}])
            json.dump(st, open(learn.NEW_RULES, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            learn.write_rules()
    # post.json
    post = _load(POST, {"pre": 70, "game": 29, "talk": 36})
    want = d.get("post") or {}
    newpost = dict(post)
    for k, (lo, hi, step) in BOUNDS.items():
        if k in want:
            newpost[k] = _clamp(want[k], post.get(k, (lo + hi) // 2), lo, hi, step)
    if newpost != post:
        changes.append(f"post.json {post} -> {newpost}")
        if not dry:
            _backup(POST)
            _save(POST, newpost)
    # tuning.json
    tun = _load(TUNING, {})
    newt = dict(tun)
    if d.get("moment_min") is not None:
        newt["moment_min"] = _clamp(d["moment_min"], tun.get("moment_min", 5), 4, 6, 1)  # fix 2 (19 Nov): 7 skipped 143 of 145 moments
    pause = {k: v for k, v in (tun.get("pause") or {}).items() if v.get("until", 0) > time.time()}
    for s, why in list((d.get("pause") or {}).items())[:3]:
        if re.fullmatch(r"[A-Za-z0-9_]{2,40}", s or ""):
            pause[s.lower()] = {"until": time.time() + 6 * 3600, "why": str(why)[:160]}
    newt["pause"] = pause
    if newt != tun:
        changes.append(f"tuning.json moment_min {tun.get('moment_min', 6)} -> {newt.get('moment_min', 6)}; paused: "
                       + (", ".join(f"{k} ({v['why'][:60]})" for k, v in pause.items()) or "none"))
        if not dry:
            _backup(TUNING)
            _save(TUNING, newt)
    return changes


def run(force=False, dry=False):
    with _lock:
        ok, st, rej = due()
        if not ok and not force:
            print(f"not due: {len(rej)}/{EVERY} rejected since last post-mortem")
            return None
        fin = finals(st["last"] if not force else 0)
        rejected = [(f, rs) for f, rs in sorted(fin.items(), key=lambda kv: kv[1][-1]["ts"]) if not rs[-1]["passed"]]
        rejected = rejected[-max(EVERY, 10):]
        if not rejected:
            print("nothing rejected to study")
            return None
        blocks = [clip_summary(f, rs) for f, rs in rejected]
        skips = [s for s in _rows(SKIPPED) if s.get("ts", 0) > (0 if force else st["last"])]
        post, tun, rules = current_settings()
        t0 = time.time()
        out, how = ask(prompt_for(blocks, skips, post, tun, rules))
        d = json.loads(re.search(r"\{.*\}", out, re.S).group(0))
        changes = apply(d, dry)
        n_rev = sum(len([r for r in rs if r.get("verdicts")]) for _, rs in rejected)
        entry = (f"\n## {datetime.now():%d %b %H:%M} post-mortem #{st.get('runs', 0) + 1} ({how}, "
                 f"{time.time() - t0:.0f}s){' DRY RUN' if dry else ''}\n"
                 f"Batch: {len(rejected)} rejected clips, {n_rev} review rounds x 3 reviewers, {len(skips)} gate skips.\n"
                 f"Summary: {d.get('summary', '')}\n\nRoot causes:\n"
                 + "".join(f"- [{c.get('stage')}] {c.get('pattern')} ({c.get('clips', '?')} clips)\n"
                           for c in d.get("root_causes") or [])
                 + "\nApplied:\n" + ("".join(f"- {c}\n" for c in changes) or "- nothing (settings already fit)\n")
                 + "\nCode fixes needed (owner / a coding session):\n"
                 + ("".join(f"- {c}\n" for c in d.get("code_fixes") or []) or "- none\n"))
        if not dry:
            os.makedirs(os.path.dirname(LOG_MD), exist_ok=True)
            with open(LOG_MD, "a", encoding="utf-8") as fh:
                fh.write(entry)
            _save(STATE, {"last": max(rs[-1]["ts"] for _, rs in rejected), "runs": st.get("runs", 0) + 1,
                          "at": time.time(), "changes": changes})
        print(entry)
        return changes


def maybe_run(log=print):
    """Called from review.py's watch loop. Runs in a thread so reviews never wait for it."""
    try:
        ok, _, rej = due()
    except Exception as e:
        log(f"post-mortem check failed: {e}")
        return
    if not ok or _lock.locked():
        return

    def go():
        try:
            log(f"🔬 post-mortem: {len(rej)} rejected clips since the last one → studying all reviewer verdicts")
            ch = run()
            log(f"🔬 post-mortem done: {len(ch or [])} change(s): " + "; ".join(ch or [])[:400])
        except Exception as e:
            log(f"🔬 post-mortem failed: {e}")
    threading.Thread(target=go, daemon=True).start()


def tuning():
    """tuning.json for other scripts: {"moment_min": 6, "pause": {login: {"until", "why"}}} with expired pauses dropped."""
    t = _load(TUNING, {})
    t["pause"] = {k: v for k, v in (t.get("pause") or {}).items() if v.get("until", 0) > time.time()}
    return t


def paused(streamer):
    return (streamer or "").lower().removeprefix("yt:") in tuning()["pause"]


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["status", "run"])
    ap.add_argument("--force", action="store_true", help="run now on the last 10 rejected clips")
    ap.add_argument("--dry-run", action="store_true", help="show what it would change, write nothing")
    a = ap.parse_args()
    if a.cmd == "status":
        st, rej, streak, ok = status()
        print(f"runs {st.get('runs', 0)}, last {datetime.fromtimestamp(st['last']):%H:%M} " if st.get("last") else "no run yet, ",
              end="")
        print(f"since then: {len(rej)} rejected (runs at {EVERY}), {ok} passed, current reject streak {streak} "
              f"(runs at {STREAK})")
        print("tuning:", json.dumps(tuning()))
    else:
        run(force=a.force, dry=a.dry_run)


if __name__ == "__main__":
    main()
