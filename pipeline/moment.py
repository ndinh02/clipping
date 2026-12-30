#!/usr/bin/env python3
"""CONTEXT GATE: understand the moment BEFORE rendering it (owner, 18 Nov 23:40: "55 of 56 clips rejected, the
context and WHY it could be funny must be taken into consideration").

Why it exists: the title/cut writer in render_seam.claude_meta only gets transcript + chat and can't see the video.
Chat spikes fire on things that are not a moment (CAP calls, directions, donations, a strip club), so the old flow
rendered them anyway, invented a title, and the reviewers rejected them: title_mismatch 34x, nsfw 24x, menus 17x,
no_payoff 16x in the first 83 rejections.

Now one cheap vision call (Claude Haiku via `claude -p`, ~10 frames of the source window + the WHOLE transcript and
chat) has to answer, like a human editor would, before a single frame is rendered:
  SETUP  what situation a stranger needs to know      BEAT  what happens (seen or plainly said)
  WHY    why a stranger would laugh / react / argue    CHAT  what chat is actually reacting to
and gives a 0-10 score. No clear WHY, the beat isn't visible or said, mostly menus, or nudity -> SKIP, nothing is
rendered (render_seam exits 3, logged to output/youtube/skipped.jsonl). A CLIP brief becomes the ground truth for the
title/banner/cut writer and is shown to the reviewers as "the editor's claim" to verify.

  .venv/bin/python pipeline/moment.py SRC [--start S --len L --spike T --chat chat.json]   # dry run, prints the brief
Env: MOMENT_MODEL (haiku), MOMENT_MIN (6 = lowest score that renders), MOMENT_GATE=0 turns the gate off.
"""
import json, os, re, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SKIPPED = os.path.join(ROOT, "output", "youtube", "skipped.jsonl")
MODEL = os.environ.get("MOMENT_MODEL", "haiku")
SKIP_EXIT = 3  # render_seam exit code for "understood, not worth a clip" (live/overflow/vod log it as a skip)

FUNNY = (
    "What makes a stream moment work for strangers on Shorts (games, Just Chatting, IRL; use this to judge WHY):\n"
    "- a clear CONTRAST between what he expected/said and what happened (says 'I got this' -> instantly crashes; "
    "calls the cops friendly -> gets shot)\n"
    "- the game doing something absurd (NPC logic, physics, ragdoll, a glitch, an NPC line that roasts him), or on "
    "IRL / Just Chatting streams the world doing it (a stranger, a guest, a fall, a reveal, a video he reacts to)\n"
    "- a big overreaction to something small, or zero reaction to something huge\n"
    "- a fail he caused himself, a rage moment, a scream/jump scare with its cause visible\n"
    "- a hot take or story with a punchline he actually delivers inside the window\n"
    "- a SPOKEN moment (fix 2, 19 Nov): a roast, rant, scream, hot take or one-liner he SAYS while his facecam shows "
    "the reaction IS a beat, even if the gameplay/scene frames show nothing special. Our Shorts put his face on top, so "
    "his reaction is half of every clip. Score it like any other beat.\n"
    "- the speech-to-text is ROUGH (shouting, music, German): judge the gist, never skip just because some words "
    "are garbled; the final captions are transcribed again with a better model.\n"
    "A self-explaining beat (a crash, fail, NPC madness, physics) does NOT need the mission backstory: a stranger "
    "gets 'he was bragging, then crashed' without knowing the mission. Don't mark those down for missing lore.\n"
    "NOT a moment (SKIP): chat spamming CAP / L / W / directions / emotes / a donation or sub train / an inside joke "
    "nobody outside the stream gets; calm driving/walking, browsing menus or the map, a loading/NO SIGNAL screen, him reading "
    "chat or talking about nothing; the payoff happening after the window ends; ANY visible nudity, strip club, lap/pole dance or sex scene in the frames.\n")


def frames(src, start, lo, hi, moment, tmp, even=False):
    """15 frames tiled 5x3 + their times: 4 for the setup, 11 dense around the beat (moment-5 .. moment+12), so the
    impact itself is on the sheet (10 frames missed impacts "between sampled frames", 18-19 Nov). None if ffmpeg fails."""
    a, b = max(lo, moment - 5), min(hi, moment + 12)
    ts = [lo + (a - lo) * (i + 0.5) / 4 for i in range(4)] + [a + (b - a) * i / 7 for i in range(8)]
    ts += [b + (hi - b) * (i + 1) / 3 for i in range(3)] if hi > b + 3 else [a + (b - a) * (i + 0.5) / 7 for i in range(3)]
    ts = sorted(ts)  # 20 Nov: 4 setup + 8 dense around the beat + 3 for the aftermath (late payoff / reaction)
    if even:  # second look: 15 frames evenly over [lo, hi]
        ts = [lo + (hi - lo) * i / 14 for i in range(15)]
    out = os.path.join(tmp, "moment_sheet.jpg")
    pics = []
    for i, t in enumerate(ts):
        p = os.path.join(tmp, f"mf{i:02d}.jpg")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{start + t:.2f}", "-i", src, "-frames:v", "1",
                        "-vf", "scale=384:216:force_original_aspect_ratio=decrease,pad=384:216:-1:-1", "-q:v", "4", p],
                       capture_output=True)
        if os.path.exists(p):
            pics.append(p)
    if len(pics) < 8:
        return None, ts
    while len(pics) < 15:
        pics.append(pics[-1])
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(tmp, "mf%02d.jpg"), "-vf", "tile=5x3",
                        "-frames:v", "1", "-q:v", "4", out], capture_output=True)
    for p in pics:
        try:
            os.remove(p)
        except OSError:
            pass
    return (out, ts) if r.returncode == 0 and os.path.exists(out) else (None, ts)


def _parse(out):
    m = re.search(r"\{.*\}", out or "", re.S)
    if not m:
        raise ValueError(f"no JSON in {out[:120]!r}")
    return json.loads(m.group(0))


def _claude(prompt, cwd, timeout=150):
    sys.path.insert(0, HERE)
    from llm import claude_lean  # lean claude -p: no Claude Code system prompt/MCP/skills (~8x cheaper, 18 Nov)
    return claude_lean(prompt, MODEL, cwd=cwd, timeout=timeout)


def understand(src, start, length, words, chat, spike, moment, streamer, tmp, context="", rules="", category=""):
    """The brief dict (see module doc). Never raises: on model failure returns {"verdict": "CLIP", "error": ...} so a
    model outage falls back to the old flow (the review gate after it is fail-closed anyway)."""
    lo, hi = max(0.0, moment - 40), min(length, moment + 60)  # 20 Nov: candidates reach far past the spike
    sheet, ts = frames(src, start, lo, hi, moment, tmp)
    tr = " ".join(f"[{w['s']:.0f}s] {w['w']}" if i % 6 == 0 else w["w"] for i, w in enumerate(words))[:4000]
    ch = " | ".join(f"[{m[0]:.0f}s] {m[3]}" for m in chat)[-2200:]
    look = (f"Use the Read tool to look at {sheet}: 15 frames of the stream (full stream picture: gameplay or scene + facecam), "
            f"left->right, top row first, taken at seconds {', '.join(f'{t:.0f}' for t in ts)} (dense "
            "around the beat, the last ones show the aftermath). They are SAMPLES: a crash or hit can fall between two frames; if the frames before/after "
            "plus his words or chat clearly confirm it, count it as visible.\n" if sheet else
            "(no frames available: judge from transcript and chat only, and say visible=false unless the beat is said plainly)\n")
    prompt = (
        "You are the senior editor of a livestream Shorts channel (any game, Just Chatting, IRL). "
        "Your job: UNDERSTAND this moment like a human before we spend anything on it, and judge it strictly on the "
        "rubric below: posting trash hurts, and skipping a real moment hurts just as much. Reviewers check the "
        "rendered clip after you.\n\n"
        + (f"Stream category: {category}.\n" if category else "") +
        f"Streamer: {streamer or '?'}. Window: 0-{length:.0f}s. The loudest beat is ~{moment:.0f}s, chat spiked at "
        f"{spike if spike is not None else moment:.0f}s (chat reacts 2-15 s late).\n"
        + _pronouns(streamer)
        + _ending_note()
        + (f"Extra context: {context}\n" if context else "")
        + look +
        f"Streamer transcript (speech-to-text, rough):\n\"{tr}\"\n\nLive chat:\n\"{ch or '(none)'}\"\n\n" + FUNNY
        + (f"\nRules learned from earlier rejections:\n{rules[:1800]}\n" if rules else "") +
        "\nAnswer for a STRANGER who never watched this streamer:\n"
        "- setup: what situation he is in and what he is trying to do (1 sentence, only what frames/words show)\n"
        "- beat: what exactly happens at the moment (1 sentence). Only things you SEE in the frames or he plainly SAYS.\n"
        "- why: why a stranger would laugh, react or argue (1 sentence naming the contrast/absurdity/fail). If you can't "
        "name it in concrete words, it is not a moment.\n"
        "- chat_about: what chat is actually reacting to (and whether that is visible in the clip)\n"
        "- visible: true if the beat is visible in the frames OR he says/screams it (a spoken punchline or reaction "
        "counts; his face is on screen)\n"
        "- menus: true if most frames are a menu/map/pause/loading/NO SIGNAL/black screen\n"
        "- nsfw: true if ANY frame shows nudity, a strip club, pole/lap dance or a sex/bed scene\n"
        "- score: 0-10, how well this works as a standalone Short (7+ = clearly funny/wild and understandable; "
        "4-6 = meh; 0-3 = nothing happens)\n"
        "- beat_at: the second (window clock) where the beat lands: the FIRST frame of contact/impact/hit/scream, "
        "not the approach and not the aftermath (the hook tease ends right before it)\n"
        "- payoff_pts, stakes, legible, surprise: 0-10 each. payoff_pts = how big and clear the on-screen/spoken event "
        "is; stakes = what he risks or loses, a first time, a mistake he caused; legible = a stranger gets what happened "
        "in 3 s with the sound OFF (10) vs needs audio/lore (0); surprise = unexpected/weird (10) vs routine (0)\n"
        "- kind: one of crash_fail, stunt, weird_world, rage, scare, roast_take, story, first_time, action, cutscene, "
        "talk, idle\n"
        "- cutscene: true if the beat happens inside a scripted story cutscene/dialogue; streamer_caused: true if HE "
        "caused the chaos (his input, his mistake, him shooting mid-scene)\n"
        "- trailer_callback: true if he RECOGNIZES a scene/place/line from the GTA 6 trailers or an older GTA and "
        "reacts to that (nostalgia, 'it's the trailer!', chills, hype); his face/voice reaction is the content\n"
        "- spoiler: true ONLY if the window shows or names the game's ENDING / credits / final mission, a named story "
        "character dying in the plot, or a major plot reveal/twist. NOT a spoiler (false): a WASTED/BUSTED/death "
        "screen, a failed mission, a crash, a shootout, an NPC or the player's own character dying, ordinary mission "
        "gameplay and its dialogue (23 Dec: 14 ordinary clips were held as spoilers)\n"
        "- start/end: the best cut in window seconds: start where the setup begins (never mid-sentence), end after "
        "the payoff AND the full reaction on a finished sentence (if a second payoff or a replay follows, include it); "
        "20-120 s, longer is fine when the story needs it\n"
        "- verdict: CLIP or SKIP, reason: one sentence\n"
        "Reply with ONLY this JSON:\n"
        '{"setup": "...", "beat": "...", "why": "...", "chat_about": "...", "visible": true, "menus": false, '
        '"nsfw": false, "score": 0, "beat_at": 0, "payoff_pts": 0, "stakes": 0, "legible": 0, "surprise": 0, '
        '"kind": "...", "cutscene": false, "streamer_caused": false, "trailer_callback": false, "spoiler": false, "start": 0, "end": 0, "verdict": "CLIP|SKIP", '
        '"reason": "..."}')
    t0 = time.time()
    try:
        try:
            if not sheet:
                raise RuntimeError("no frames")
            d, how = _parse(_claude(prompt, tmp)), MODEL
        except Exception as e:  # Claude quota/outage or no frames: text-only on z.ai GLM (llm.py)
            sys.path.insert(0, HERE)
            from llm import ask
            out, how = ask(prompt.replace(look, "(no frames available: judge from transcript and chat only, and say "
                                                "visible=false unless the beat is said plainly)\n"), 90,
                           ok=lambda o: '"verdict"' in (o or ""))
            d = _parse(out)
            how += f" (text-only: {str(e)[:60]})"
    except Exception as e:
        return {"verdict": "CLIP", "error": str(e)[:200], "secs": round(time.time() - t0, 1)}
    d["model"], d["secs"] = how, round(time.time() - t0, 1)
    judge(d)
    # SECOND LOOK (18 Nov: the same CaseOh crash scored 6, then 5 "impact unsampled"): a near miss with a named beat
    # second gets 10 frames right around that beat and one more judgement. Only for near misses, so it stays cheap.
    try:
        bt = float(d.get("beat_at") or -1)
    except (TypeError, ValueError):
        bt = -1
    if (d.get("skip") and hard_min() - 2 <= d["score"] < hard_min() and 0 <= bt <= length and sheet
            and not d.get("nsfw") and not d.get("menus") and "text-only" not in how):
        s2, ts2 = frames(src, start, max(0.0, bt - 4), min(length, bt + 7), bt, tmp, even=True)
        if s2:
            p2 = prompt.replace(look, f"SECOND LOOK. Use the Read tool to look at {s2}: 15 frames taken at seconds "
                                f"{', '.join(f'{t:.1f}' for t in ts2)}, dense around the beat you named at {bt:.0f}s.\n")
            p2 += ("\nYour first answer (from 10 frames spread over the window) was:\n" +
                   json.dumps({k: d.get(k) for k in ("setup", "beat", "why", "score", "reason")}, ensure_ascii=False) +
                   "\nNow that you can see the beat itself, answer again with the full JSON. Raise the score only if "
                   "the frames show the beat landing; lower it if they don't.")
            try:
                d2 = _parse(_claude(p2, tmp))
                d2["model"] = f"{MODEL} x2"
                d2["secs"] = round(time.time() - t0, 1)
                d2["first_look"] = {"score": d["score"], "skip": d["skip"]}
                d = judge(d2)
            except Exception as e:
                d["second_look_error"] = str(e)[:120]
    return d


SUBSCORES = ("payoff_pts", "stakes", "legible", "surprise")
KINDS = ("crash_fail", "stunt", "weird_world", "rage", "scare", "roast_take", "story", "first_time", "action",
         "cutscene", "talk", "idle")
CUTSCENE_CAP = 5.5  # below hard_min (6.0): skips non-nostalgia cutscenes BEFORE wasting render + titler + review compute.
# 25 Nov compliance audit: the cap is ranking only. A cutscene beat he did not cause is also a MANUAL HOLD: the
# decision record's gate.cutscene makes review.py hold it and every publisher refuse it until the owner clears it
# (rights.py content_holds / clear). Rockstar targets isolated cutscenes, plot dialogue and endings (RULES.md §6).


def hard_min():
    """Lowest editor score that still renders (config moment.hard_min, env MOMENT_MIN overrides)."""
    if os.environ.get("MOMENT_MIN"):
        return float(os.environ["MOMENT_MIN"])
    try:
        sys.path.insert(0, HERE)
        import clipcfg
        return float(clipcfg.get("moment").get("hard_min", 4.0))
    except Exception:
        return 4.0


def _pronouns(streamer):
    try:
        sys.path.insert(0, HERE)
        import clipcfg
        return clipcfg.pronoun_note(streamer)
    except Exception:
        return ""


def endings_on():
    try:
        sys.path.insert(0, HERE)
        import clipcfg
        return clipcfg.endings_on()
    except Exception:
        return False


def _ending_note():
    return ("The channel WANTS reactions to the game's ending and final missions (players just got there): judge "
            "his reaction as the content, and still set spoiler=true for them.\n") if endings_on() else ""


def cutscene_reactions_on():
    """config cutscene_reactions.enabled (owner, 29 Nov). Turn it off the moment a Rockstar notice arrives."""
    try:
        sys.path.insert(0, HERE)
        import clipcfg
        return bool((clipcfg.get("cutscene_reactions") or {}).get("enabled", False))
    except Exception:
        return False


def judge(d):
    """RANKING + BOUNDARY HINT, not a binary gate (20 Nov audit). Sets d["skip"] only for HARD reasons: visible
    nudity, a window that is mostly menus/loading, or 'nothing happens' (score below moment.hard_min). Everything the
    old gate skipped for taste (vague why, beat not visible, editor said SKIP on a middling score) is a SOFT concern:
    recorded in d["soft"], the clip still renders and the boundary selector / reviewers decide. Returns d."""
    try:
        d["score"] = float(d.get("score") or 0)
    except (TypeError, ValueError):
        d["score"] = 0.0
    d.pop("skip", None)
    floor = hard_min()
    # Borrowed from Clippy judge v2 (its owner's review of 79 clips, 21 Nov: 7/35 cutscenes vs 19/31 gameplay
    # approved): a scripted cutscene strangers can't follow ranks at most CUTSCENE_CAP unless he caused the chaos.
    # 29 Nov (owner): mid-story cutscenes that he recognizes from the trailers (nostalgia reactions, the Breakfast
    # Run kind) are farmed: no rank cap, they still go to the manual hold below (rights.py clear, max 1 per 7 days).
    # Endings / big reveals (Rockstar's first takedown example, RULES.md section 6): skipped unless config
    # story_focus.endings (20 Dec, owner), and then they are rendered but held for the owner (rights.py).
    ending = d.get("spoiler") is True
    if ending and not endings_on():
        d["skip"] = "story spoiler (ending / death / big reveal): never posted"
        d["soft"] = []
        return d
    nostalgia = (d.get("cutscene") is True and d.get("trailer_callback") is True and cutscene_reactions_on())
    if nostalgia:
        d["nostalgia"] = True
        d.setdefault("notes", []).append("trailer-callback cutscene reaction: not capped, manual hold")
    if (d.get("cutscene") is True and d.get("streamer_caused") is not True and d["score"] > CUTSCENE_CAP
            and not nostalgia and not ending):
        d["score_raw"], d["score"] = d["score"], CUTSCENE_CAP
        d.setdefault("notes", []).append(f"cutscene capped at {CUTSCENE_CAP:g}")
    if d.get("cutscene") is True and d.get("streamer_caused") is not True:
        d["hold"] = "cutscene"  # never auto-posted (rights.content_holds), whatever the score
    if ending:
        d["hold"] = "spoiler"
    for k in SUBSCORES:
        try:
            d[k] = max(0.0, min(10.0, float(d[k]))) if d.get(k) is not None else None
        except (TypeError, ValueError):
            d[k] = None
    if d.get("kind") not in KINDS:
        d["kind"] = None
    why = str(d.get("why") or "").strip().lower()
    vague = not why or why in ("none", "n/a", "-") or len(why) < 12
    soft = []
    if d.get("nsfw") is True:
        d["skip"] = "NSFW in the frames"
    elif d.get("menus") is True:
        d["skip"] = "mostly menus/map/loading"
    elif d["score"] < floor:
        d["skip"] = f"nothing happens: score {d['score']:.0f} < {floor:.0f}" + (
            f" ({d.get('reason')})" if d.get("reason") else "")
    elif d.get("legible") is not None and d["legible"] <= 3:
        d["skip"] = f"not legible to a stranger (legible {d['legible']:.0f}/10)"
    else:
        if str(d.get("verdict", "")).upper() != "CLIP":
            soft.append(f"editor leaned SKIP: {d.get('reason') or '-'}")
        if d.get("visible") is False:
            soft.append("beat not clearly visible or said in the sampled frames")
        if vague:
            soft.append("no concrete 'why' named")
    d["soft"] = soft
    return d


def brief_text(b):
    """The brief as prompt text for the meta writer / reviewers. '' when there is none."""
    if not b or b.get("error") or not b.get("why"):
        return ""
    return (f"SETUP: {b.get('setup', '')}\nBEAT: {b.get('beat', '')}\nWHY IT WORKS: {b.get('why', '')}\n"
            f"CHAT IS REACTING TO: {b.get('chat_about', '')}\n")


def log_skip(out, streamer, b):
    try:
        os.makedirs(os.path.dirname(SKIPPED), exist_ok=True)
        with open(SKIPPED, "a") as fh:
            fh.write(json.dumps({"ts": time.time(), "file": out, "streamer": streamer, **b}, ensure_ascii=False) + "\n")
    except Exception:
        pass


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("src"); ap.add_argument("--start", type=float, default=0.0); ap.add_argument("--len", type=float)
    ap.add_argument("--spike", type=float); ap.add_argument("--chat"); ap.add_argument("--streamer", default="")
    ap.add_argument("--context", default="")
    a = ap.parse_args()
    sys.path.insert(0, HERE)
    import render_seam as rs
    total = float(rs.sh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a.src]))
    length = min(a.len or total, total - a.start)
    tmp = tempfile.mkdtemp(prefix="moment_")
    chat = sorted(json.load(open(a.chat))) if a.chat else []
    words = rs.transcribe(a.src, a.start, length, tmp)
    moment = rs.find_moment(rs.audio_rms(a.src, a.start, length), a.spike, length)
    b = understand(a.src, a.start, length, words, chat, a.spike, moment, a.streamer, tmp, a.context, rs.learned())
    print(json.dumps(b, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
