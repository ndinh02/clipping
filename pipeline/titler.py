#!/usr/bin/env python3
"""TITLER: writes TITLE / BANNER / CAPTION / PIN LAST, from the FINAL CUT (owner 19 Nov 01:40: "title keep mismatching,
clean out old workflow, fix the title with more effort, adding context").

Why the old flow kept mismatching (title_mismatch = 43 of 114 rejections, the #1 class):
  1. claude_meta wrote the title BEFORE the cut was chosen, from the whole 60-120 s source window. Setup lines and chat
     guesses from outside the final cut ended up in the title ("first mission", "chasing a helicopter", "4 stars").
  2. The writer is blind (transcript + chat only). Chat guesses ("SHARK", "LOOK UP") became title facts.
  3. titlecheck verified against the same whole-window transcript, so it passed those claims.
  4. review.py retitle was a separate prompt with different rules: two title writers that disagree.

Now ONE writer, used by render_seam (after cut.mp4 exists, before captions are burned) and by review.py's retitle:
  evidence = 12 frames of the FINAL cut (what the viewer sees) + transcript of the final cut only (same clock)
  context  = the editor's brief (setup/beat/why), Twitch viewer-clip title / VOD story, the writer's draft,
             chat inside the cut (slang only, never facts), reviewer rejection reasons (retitle)
  step 1   = the model writes WHAT_HAPPENS frame by frame + the ONE main event + on-screen text it can read
  step 2   = TITLE/BANNER/CAPTION/PIN anchored on that main event
  step 3   = titlecheck.verify against the same cut-only evidence (seen = step 1)
Fails open to the draft (still verified on cut-only evidence). Off switch: TITLER=0 (falls back to the draft).

  .venv/bin/python pipeline/titler.py CLIP.mp4      # dry run on a finished clip (uses CLIP.kit/cut.mp4 if present)
"""
import json, os, re, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
MODEL = os.environ.get("TITLER_MODEL", "haiku")
FIELDS = ("title", "banner", "caption", "pin")
BIG = ("kai", "cenat", "speed", "ishowspeed", "caseoh")  # fan bases big enough to lead with the name
DISPLAY = {"kaicenat": "Kai Cenat", "ishowspeed": "IShowSpeed", "caseoh": "CaseOh", "caseoh_": "CaseOh", "xqc": "xQc",
           "ludwig": "Ludwig", "jynxzi": "Jynxzi", "zackrawrr": "Asmongold", "plaqueboymax": "PlaqueBoyMax",
           "jasontheween": "JasonTheWeen", "lacy": "Lacy", "darkviperau": "DarkViperAU", "theburntpeanut": "TheBurntPeanut",
           "nickmercs": "NICKMERCS", "tfue": "Tfue", "ohnepixel": "ohnePixel", "cohhcarnage": "CohhCarnage",
           "angryginge13": "AngryGinge", "agent00": "Agent 00", "zerkaa": "Zerkaa", "hutchmf": "Hutch",
           "quin69": "Quin69", "joe_bartolozzi": "Joe Bartolozzi", "typicalgamer": "Typical Gamer",
           # 29 Nov: the women streamers (titles used the raw logins 'brookeab', 'sweet_anita')
           "tenderlybae": "TenderlyBae", "lilypichu": "LilyPichu", "ironmouse": "Ironmouse", "vanillamace": "Vanillamace",
           "sweet_anita": "Sweet Anita", "loserfruit": "Loserfruit", "cinna": "Cinna", "emiru": "Emiru", "fuslie": "Fuslie",
           "valkyrae": "Valkyrae", "extraemily": "ExtraEmily", "brookeab": "BrookeAB"}  # folder name -> how a title writes it


def display_names(text, streamer):
    """Swap a raw Twitch login for its display name ('sweet_anita' -> 'Sweet Anita'), whole word, any case."""
    who = DISPLAY.get((streamer or "").lower())
    if not who or not text:
        return text
    return re.sub(r"(?<![\w@])" + re.escape(streamer) + r"(?![\w])", who, text, flags=re.I)


def duration(f):
    try:
        return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f],
                                    capture_output=True, text=True).stdout.strip())
    except ValueError:
        return 0.0


def sheet(cut, dur, tmp, n=12):
    """12 frames evenly over the final cut, tiled 4x3, + their times. (None, ts) when ffmpeg fails."""
    ts = [dur * (i + 0.5) / n for i in range(n)]
    pics = []
    for i, t in enumerate(ts):
        p = os.path.join(tmp, f"tf{i:02d}.jpg")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", cut, "-frames:v", "1", "-vf",
                        "scale=480:270:force_original_aspect_ratio=decrease,pad=480:270:-1:-1", "-q:v", "4", p],
                       capture_output=True)
        if os.path.exists(p):
            pics.append(p)
    if len(pics) < 8:
        return None, ts
    while len(pics) < n:
        pics.append(pics[-1])
    out = os.path.join(tmp, "titler_sheet.jpg")
    r = subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(tmp, "tf%02d.jpg"), "-vf", "tile=4x3",
                        "-frames:v", "1", "-q:v", "4", out], capture_output=True)
    for p in pics:
        try:
            os.remove(p)
        except OSError:
            pass
    return (out, ts) if r.returncode == 0 and os.path.exists(out) else (None, ts)


def _transcript(words, dur):
    return " ".join(f"[{w['s']:.0f}s] {w['w']}" if i % 5 == 0 else w["w"]
                    for i, w in enumerate(words) if -0.5 <= float(w["s"]) <= dur + 0.5)[:3000]


def _chat(chat, dur):
    return " | ".join(str(m[3]) for m in chat if 0 <= float(m[0]) <= dur + 3)[-900:]


def _rules():
    try:
        import render_seam
        # Keep LEARNED.md bounded so POSTMORTEM.md and REJECTIONS.md are never truncated away
        out = render_seam.learned(limit=1400)[:4500]
    except Exception:
        out = ""
    try:  # 24 Nov perf.py lesson "titles" (owner-enabled): this channel's own titles that earned real views
        import clipcfg, perf
        if clipcfg.get("perf").get("title_examples") or os.environ.get("PERF_TITLE_EXAMPLES"):  # repost.py sets it
            ws = perf.winning_titles()
            if ws:
                out += ("\nTITLES THAT EARNED VIEWS ON THIS CHANNEL (real YouTube views; copy their SHAPE: concrete event, "
                        "who, the twist; never their words or claims):\n" + "\n".join(f"  {v} views: {t}" for v, t in ws))
    except Exception:
        pass
    return out


JANK_TITLE = (
    "- title: max 70 chars, max 1 emoji, it MUST contain 'GTA 6'. JANK FORMAT: the GAME is the subject, never the "
    "streamer (no name, no 'he', no reaction). Mock GTA 6 / Rockstar affectionately ('13 years for this', 'GTA 6 NPCs "
    "are built different', 'GTA 6 physics are something else', 'nobody warned the beach about this truck in GTA 6'), "
    "naming ONE concrete thing the frames show (the truck, the NPC, the car, the boat). Include one search word "
    "people type: glitch, NPC, physics, ragdoll, bug or funny. Only what the scan shows; no profanity.\n"
    "- banner: the meme line burned on top of the video. lowercase, 2-7 words, max 1 emoji, a joke about the situation, "
    "not a description ('we warned them gng', 'talk about bad luck 😭', 'morning pump in vice city'). Or a 2-part "
    "template 'setup / punchline' (the punchline appears when the weird thing happens): 'main story can wait i got "
    "things to do / the things:'.\n")
JANK_FALLBACK = ["GTA 6 Physics Are Something Else 😭", "13 Years Of Development For This GTA 6 Moment 💀",
                 "GTA 6 NPCs Are Built Different 😭", "Rockstar Had 13 Years For This GTA 6 Glitch 🥀"]


def jank_fallback(seed=""):
    return JANK_FALLBACK[sum(map(ord, seed)) % len(JANK_FALLBACK)]


# 30 Nov: format easter_egg (title_mode game_only): gameplay only, no facecam, no speech captions. The Easter egg /
# secret / side quest is the subject; the streamer is credited in the description only.
EGG_TITLE = (
    "- title: max 70 chars, max 1 emoji, it MUST contain 'GTA 6'. EASTER EGG FORMAT: the GAME is the subject, never "
    "the streamer (no name, no 'he', no reaction). Lead with what the player finds: the Easter egg, secret, side "
    "quest or hidden detail by its name when the scan/search name gives one ('GTA 6 Has A Hidden Bigfoot Hunt', "
    "'The GTA 6 UFO Easter Egg Is Real'), then one concrete detail the frames show. Words people search: easter egg, "
    "secret, hidden, side quest. Only what the scan shows; no profanity, no story endings.\n"
    "- banner: 2-6 words naming the thing for the first 3 seconds (not a joke, not the result), Title Case, no emoji.\n")
EGG_FALLBACK = ["This GTA 6 Easter Egg Is Real", "GTA 6 Hid This In Plain Sight", "The GTA 6 Secret Nobody Talks About"]


def build_prompt(look, tr, ch, streamer, brief, context, draft, rejected, category="", recent=None, search=None, fmt=""):
    import titlestyle, searchname
    recent = titlestyle.recent_titles() if recent is None else recent
    name = streamer or "streamer"
    big = any(b in name.lower() for b in BIG)
    name = DISPLAY.get(name.lower(), name)   # 'kaicenat' -> 'Kai Cenat' (the folder name is lowercase)
    b = ""
    if brief and brief.get("why"):
        b = ("EDITOR'S BRIEF (written from the wider source window BEFORE the cut; use it to understand the joke, but "
             "only claim what is ALSO in the frames or the transcript below; a VISIBLE event in the frames is enough, "
             "he does not have to say it):\n"
             f"  SETUP: {brief.get('setup', '')}\n  BEAT: {brief.get('beat', '')}\n  WHY IT WORKS: {brief.get('why', '')}\n")
    import topic
    lb = topic.label(category)
    gm = lb and topic.is_game(category)   # game stream: the game name belongs in the title
    return (
        f"You write the upload text for a Short from {topic.what(category)}. Our #1 rejection is TITLE MISMATCH: "
        "titles that promise something the clip never shows or says (a 'first mission', a chase, a boss kill, "
        "a stranger's reaction that never happens). Reviewers watch the clip and read the transcript, then compare. "
        "Your text must survive that check AND make a stranger want to watch.\n\n"
        f"Streamer: {name}.\n" + look +
        f"TRANSCRIPT OF THE FINAL CLIP (same clock as the frames; speech-to-text, rough):\n\"{tr or '(no speech)'}\"\n\n"
        + b
        + (f"EXTRA CONTEXT (what viewers/editors called this moment; a hint, not proof): {context[:600]}\n" if context else "")
        + (f"CHAT DURING THE CLIP (guesses and spam, NEVER evidence; only borrow a funny nickname/phrase): \"{ch}\"\n" if ch else "")
        + (f"DRAFT TEXT from the blind writer (keep any line whose claims you can confirm, rewrite the rest):\n{draft}\n" if draft else "")
        + (f"WHY THE LAST VERSION WAS REJECTED (fix exactly this):\n{rejected}\n" if rejected else "")
        + ("\n" + _rules() + "\n" if _rules() else "") +
        "\nWrite the TITLE, BANNER and PIN from the STORY and the POST DESCRIPTION above. The story is the ground truth "
        "(built from the video scan first, then his words). Every noun, action and detail (colors, vehicles, places) "
        "must be in the VIDEO SCAN / STORY / transcript, worded the same way; never from chat or the brief alone; never "
        "'until this happened' / 'wait for it' payoffs. Leave out details you don't need (a color is only worth "
        "naming when it IS the joke):\n"
        + titlestyle.VOICE
        + (JANK_TITLE + searchname.prompt_block(search) if fmt == "jank" else
           EGG_TITLE + searchname.prompt_block(search) if fmt == "game_only" else (
        "- title: max 70 chars, max 1 emoji" + (f", and it MUST contain the exact phrase '{lb}'" if gm else "")
        + ". It has to be about " + name + " himself: what HE says, does or gets wrong (his own line, his reaction, "
        "his mistake, his claim). A generic event that could sit on any streamer's clip ('car crashes off the "
        "highway') is WRONG: "
        "it hides who this is and why it is funny (owner 20 Nov: 'not Kai related, too generic, focus on what Kai did "
        "or said'). Name the person and the human beat, then the game/topic thing only if it fits. NEVER put profanity, "
        "slurs or insults in the title (a quoted f-word is still on the cover): pick a clean line he said, or describe "
        "what he did instead of quoting him. Only claims that are in "
        "what_happens / the transcript. "
        + "\n" + searchname.prompt_block(search)
        + titlestyle.prompt_block(name, lb if gm else "", recent)
        + "If you are not sure WHAT the event is, title his reaction ('" + fallback_title(name, big, category)
        + "') - a vague true title beats a specific false one.\n"
        "- banner: 3-6 words max, lowercase, pure setup/tension/curiosity about what he is trying to do — NEVER reveal "
        "the outcome, punchline, or final verb (if the viewer reads the banner and already knows how it ends, they swipe "
        "away; e.g. 'he really trusted that shortcut' not 'he drove into the water'), max 1 emoji at end.\n"))
        + "- pin: max 12 words, a " + titlestyle.PIN_RULE + ".\n"
        "- confidence: 0-10 how sure you are that every claim in title+banner is in the scan/story or said.\n"
        "Reply with ONLY this JSON:\n"
        '{"title": "...", "banner": "...", "pin": "...", "confidence": 0}')


# ---------- SCAN-FIRST (owner 20 Nov 14:15): "scan the video first, then the description of the video, combined with
# the script, then the post description, then the title". One neutral video scan is THE description every later step
# (story, caption, title, claim check, all 3 reviewers) works from, so they stop disagreeing (xqc 201407: editor+writer
# said 'pink car', visual reviewer 'purple', blind text reviewer 'white' from his blanket -> rejected).

def scan_prompt(pic, ts, dur, seen="", category=""):
    import topic
    main = (f"the GAME ({topic.label(category)} gameplay)" if topic.is_game(category) and topic.label(category) else
            "the GAME or MAIN VIEW (gameplay, or on IRL / Just Chatting streams the street, guests or the video he "
            "watches)")
    return (
        f"Use the Read tool to look at {pic}: 12 frames of a Short from {topic.what(category)}, left->right, top row "
        f"first, at seconds {', '.join(f'{t:.0f}' for t in ts)} of {dur:.0f}s. You only DESCRIBE, you write no titles.\n"
        f"The video is a vertical stack or a layout with the streamer's FACECAM (a real person in a room) and {main}. "
        "Keep them apart: the person's clothes, blanket, room or lights are FACECAM, never the game. (On an IRL stream "
        "the whole frame may be the camera: then describe the scene.)\n"
        + (f"A reviewer who also watched it said (trust it where your frames are unclear): {seen}\n" if seen else "") +
        "Rules: only what is visible; name a color only when it is unmistakable, otherwise say the object without a "
        "color; no guesses about what happens between frames; if something is unclear say 'unclear'.\n"
        "Reply with ONLY this JSON:\n"
        '{"timeline": ["0s: ...", "...one short line per frame, game first, then the facecam if it changes"], '
        '"facecam": "the streamer: look, clothes, reaction", '
        '"game_setting": "where in the game, day/night, on foot/vehicle", '
        '"game_objects": "main vehicles/characters/items, with color only if unmistakable", '
        '"game_events": "what visibly happens in the game, in order", '
        '"on_screen": "readable HUD/mission/subtitle text or none", '
        '"main_visual_event": "the one visible thing a stranger remembers, or none"}')


def scan_text(s):
    """The scan dict as one plain block (what every later step and reviewer reads)."""
    if not s:
        return ""
    tl = s.get("timeline") or []
    tl = " | ".join(map(str, tl)) if isinstance(tl, list) else str(tl)
    return (f"GAME: {s.get('game_setting', '')}. Objects: {s.get('game_objects', '')}. Events: {s.get('game_events', '')}. "
            f"Main visible event: {s.get('main_visual_event', '')}. On screen: {s.get('on_screen', '')}. "
            f"FACECAM (the streamer, not the game): {s.get('facecam', '')}. TIMELINE: {tl}")[:2400]


def _pronoun_line(streamer):
    try:
        import clipcfg
        pn = clipcfg.pronoun_note(streamer)
        return f"PRONOUNS: {pn}\n" if pn else ""
    except Exception:
        return ""


def story_prompt(scan, tr, name, brief, context, seen="", owner="", category="", streamer=""):
    b = (f"EDITOR'S NOTE (from before the cut, a hint only): {brief.get('setup', '')} {brief.get('beat', '')} "
         f"{brief.get('why', '')}\n" if brief and brief.get("why") else "")
    pn = _pronoun_line(streamer or name)
    return (
        f"Combine what the video SHOWS with what {name} SAYS into the story of this Short ({_topic_what(category)}).\n" + pn + "\n" + (f"OWNER'S NOTE (the channel owner watched this clip; top priority, follow it exactly, it overrides the scan and every rule below except never inventing events): {owner}\n\n" if owner else "") +
        f"VIDEO SCAN (ground truth for everything visible; made first, from the frames):\n{scan or '(no scan)'}\n\n"
        + (f"WHAT THE REVIEWER SAW (ground truth too): {seen}\n\n" if seen else "")
        + f"WHAT {name.upper()} SAYS (transcript, same clock, rough speech-to-text):\n\"{tr or '(no speech)'}\"\n\n" + b
        + (f"EXTRA CONTEXT (hint, not proof): {context[:500]}\n" if context else "") +
        "Rules: visible events come from the scan (the streamer does not have to say them); their lines come from the transcript; "
        "keep the scan's wording for objects and colors; never add anything that is in neither. Streamers often "
        "talk about something else while the game event happens: that is normal, tell both.\n"
        "Reply with ONLY this JSON:\n"
        '{"story": "3-4 plain sentences, chronological: setup, what visibly happens, what the streamer says/does about it", '
        '"main_event": "the ONE thing a stranger remembers (a visible event or a line said)", '
        '"human_beat": "what the streamer does or says that makes it funny/relatable", '
        '"best_line": "their single best clean line, verbatim from the transcript, or none"}')


def _voice():
    try:
        import titlestyle
        return titlestyle.VOICE
    except Exception:
        return ""


def caption_prompt(story, name, owner="", category="", streamer=""):
    pn = _pronoun_line(streamer or name)
    return (
        f"Write the POST DESCRIPTION (YouTube/TikTok caption) for this Short of {name} ({_topic_what(category)}).\n" + pn + "\n" + (f"OWNER'S NOTE (the channel owner watched this clip; top priority, follow it exactly, it overrides the scan and every rule below except never inventing events): {owner}\n\n" if owner else "") +
        "STORY (ground truth):\n"
        f"{story}\n\nOne SHORT lowercase line about the main moment (max 15 words, natural viewer voice, not a retelling) + "
        "one short, clip-specific question to invite comments (never reuse stock formulas like 'genius or broken' or 'who is at fault'), "
        "0-1 emoji, max 160 characters in total. " + _voice() +
        "Only facts from the story, same wording for objects/colors; no 'wait for it' payoffs.\n"
        'Reply with ONLY this JSON: {"caption": "..."}')


def _ask_json(prompt, key, timeout=90):
    import llm
    o, how = llm.ask(prompt, timeout, ok=lambda o: f'"{key}"' in (o or ""))
    return _parse(o), how


def _parse(out):
    m = re.search(r"\{.*\}", out or "", re.S)
    if not m:
        raise ValueError(f"no JSON in {(out or '')[:120]!r}")
    return json.loads(m.group(0))


def _usable(d, streamer):
    t = str(d.get("title") or "").strip()
    return bool(t) and len(t) <= 80


def _topic_what(category):
    import topic
    return topic.what(category)


def _game(category):
    import topic
    return topic.title_label(category) if topic.is_game(category) else ""


def fallback_title(name, big, category=""):
    """The safe 'his reaction' title when nothing better can be verified."""
    import topic
    lb = topic.title_label(category)
    # name first, no '- Name' tail, no 'had him' (titlestyle.py, 24 Nov); the emoji rotates so fallbacks don't repeat
    import zlib
    e = ["😭", "💀", "🥀", "😳"][zlib.crc32(name.encode()) % 4]
    # 29 Nov: not 'Was Left Speechless' (reviewers fail it whenever the streamer is talking); this one is always true
    return f"{name} Couldn't Believe This in {lb} {e}" if lb else f"{name} Couldn't Believe This {e}"


def facts_block(name, category, source, dur, words):
    """FACTS YOU MAY CLAIM (20 Nov audit): who/what/where is fixed metadata, the rest must come from the final cut."""
    import topic
    import clipcfg
    lines = [f"- streamer: {name}" + (f" ({clipcfg.pronoun_note(name).strip()})" if clipcfg.pronoun_note(name) else ""), f"- stream: {topic.what(category)}" + (f" (category '{category}')" if category else "")]
    if source:
        lines.append(f"- source: {source}")
    lines.append(f"- clip length: {dur:.0f}s; everything below is on the FINAL clip's clock")
    said = [f"[{w['s']:.1f}s] {w['w']}" for w in words if w.get("w")][:400]
    lines.append("- what he says, word by word with times (quotes must come from here): " + " ".join(said)[:2400])
    return ("FACTS YOU MAY CLAIM (anything else must be visible in the VIDEO SCAN of this final clip; footage outside "
            "the final clip does not count):\n" + "\n".join(lines) + "\n\n")


def _saved_mission(cut, streamer, category):
    """Mission card for a re-title (review.py / retitle.py): render_seam saved <clip>.mission.json; a live clip can
    also ask the missions log directly. {} when unknown."""
    try:
        import missionwatch
        p = os.path.abspath(cut or "")
        base = re.sub(r"\.kit$", "", os.path.dirname(p)) if os.path.dirname(p).endswith(".kit") else os.path.splitext(p)[0]
        if os.path.exists(base + ".mission.json"):
            return json.load(open(base + ".mission.json")) or {}
        who, at = missionwatch.clip_time(p)
        return missionwatch.lookup(who or streamer, at, category) if at else {}
    except Exception:
        return {}


def _saved_target(cut):
    """The search-desk target a re-title (review.py / retitle.py) must keep: <clip>.decision.json trigger, {} if none."""
    try:
        p = os.path.abspath(cut or "")
        base = re.sub(r"\.kit$", "", os.path.dirname(p)) if os.path.dirname(p).endswith(".kit") else os.path.splitext(p)[0]
        return ((json.load(open(base + ".decision.json")) or {}).get("trigger") or {}).get("search_target") or {}
    except Exception:
        return {}


def write(cut, words, chat, streamer, tmp, brief=None, context="", draft=None, rejected="", seen="", owner="", category="",
          trimmed_words=None, source="", mission=None, fmt="", search_target=None):
    """-> (fields {title, banner, caption, pin}, report). words/chat must be on the CUT's clock (remapped).
    draft: the old fields (dict), kept on failure. seen: what the visual reviewer saw (retitle). Never raises.
    trimmed_words: source-window words that are NOT in the final cut (grounding flags claims taken from them)."""
    draft = {k: (draft or {}).get(k, "") for k in FIELDS}
    rep = {"model": None, "secs": 0}
    t0 = time.time()
    dur = duration(cut) if cut and os.path.exists(cut) else (max((float(w["e"]) for w in words), default=0) if words else 0)
    tr, ch = _transcript(words, dur), _chat(chat, dur)
    dtxt = "\n".join(f"{k.upper()}: {v}" for k, v in draft.items() if v)
    out = dict(draft)
    if os.environ.get("TITLER", "1") != "0":
        import llm
        name = DISPLAY.get((streamer or "").lower(), streamer or "the streamer")
        steps = rep["steps"] = {}
        # 1. SCAN the video (the only call that looks at frames; Claude vision)
        pic, ts = sheet(cut, dur, tmp) if cut and dur else (None, [])
        scan = {}
        if pic:
            try:
                scan = _parse(llm.claude_lean(scan_prompt(pic, ts, dur, seen, category), MODEL, cwd=tmp, timeout=150))
                steps["scan"] = MODEL
            except Exception as e:
                steps["scan"] = f"failed: {str(e)[:80]}"
        rep["scan"] = scan_text(scan)
        rep["on_screen"] = scan.get("on_screen", "")
        # 1b. SEARCH NAME (25 Nov, Studio: 98% of our top Short's views came from searching the mission name)
        try:
            import searchname
            card = mission if mission is not None else _saved_mission(cut, streamer, category)
            hit = searchname.find(rep["on_screen"], rep["scan"], tr, category, card=card)
        except Exception as e:
            hit, steps["search"] = {}, f"failed: {str(e)[:80]}"
        rep["search"] = hit
        if hit.get("source") == "card":   # evidence for the claim check / grounding: the game named the mission
            rep["scan"] += (f" MISSION: the game showed the title card '{hit['term']}' when he started this mission, "
                            "before this clip; the clip is part of that mission.")
        # 2. STORY = scan + what streamer says (text only, free GLM first)
        try:
            st, steps["story"] = _ask_json(story_prompt(rep["scan"], tr, name, brief, context, seen, owner, category, streamer=streamer), "story")
        except Exception as e:
            st, steps["story"] = {}, f"failed: {str(e)[:80]}"
        story = str(st.get("story") or "") or rep["scan"] or (f"(no scan) transcript: {tr[:600]}" if tr else "")
        rep.update(what_happens=story, main_event=st.get("main_event", scan.get("main_visual_event", "")),
                   human_beat=st.get("human_beat", ""), best_line=st.get("best_line", ""))
        # 3. POST DESCRIPTION from the story
        try:
            cp, steps["caption"] = _ask_json(caption_prompt(story, name, owner, category, streamer=streamer), "caption")
            if str(cp.get("caption") or "").strip():
                out["caption"] = str(cp["caption"]).strip().strip('"')
        except Exception as e:
            steps["caption"] = f"failed: {str(e)[:80]}"
        # 4. TITLE / BANNER / PIN from story + post description
        look = (facts_block(name, category, source, dur, words) +
                f"VIDEO SCAN (step 1, from the frames):\n{rep['scan'] or '(no frames: if the event is not said plainly, title his reaction)'}\n\n"
                f"STORY (step 2, scan + his words; ground truth):\n{story}\nMAIN EVENT: {rep['main_event']}\n"
                f"HIS BEAT: {rep['human_beat']}\nHIS BEST CLEAN LINE: {rep['best_line']}\n\n"
                f"POST DESCRIPTION (step 3): {out['caption']}\n\n")
        try:
            d, steps["title"] = _ask_json(build_prompt(look, tr, ch, streamer, brief, context, dtxt,
                                                   ((f"OWNER'S NOTE (top priority, follow it exactly): {owner}\n") if owner else "") + (rejected or ""),
                                                   category, search=hit, fmt=fmt), "title")
        except Exception as e:
            d, rep["error"] = {}, str(e)[:200]
        try:  # 24 Nov (owner: titles too repetitive): one rewrite when it repeats our old pattern / the last titles
            import titlestyle, topic
            gl = topic.title_label(category) if topic.is_game(category) else ""
            probs = titlestyle.problems(str(d.get("title") or ""), titlestyle.recent_titles(), name, gl) \
                if d and fmt not in ("jank", "game_only") else []  # jank / easter egg titles start with the game
            if probs:
                rep["title_repeats"] = {"title": d.get("title"), "why": probs}
                d2, steps["title_redo"] = _ask_json(build_prompt(
                    look, tr, ch, streamer, brief, context, dtxt,
                    ((f"OWNER'S NOTE (top priority, follow it exactly): {owner}\n") if owner else "") + (rejected or "")
                    + f"YOUR LAST TITLE '{d.get('title')}' REPEATS OUR OLD PATTERN: " + "; ".join(probs)
                    + ". Keep the same true facts, change the shape.\n", category, search=hit, fmt=fmt), "title")
                if _usable(d2, streamer) and len(titlestyle.problems(str(d2.get("title") or ""), titlestyle.recent_titles(), name, gl)) < len(probs):
                    d = d2
        except Exception as e:
            steps["title_redo"] = f"failed: {str(e)[:80]}"
        rep["model"] = " > ".join(f"{k}:{v}" for k, v in steps.items())
        if _usable(d, streamer):
            for k in ("title", "banner", "pin"):
                v = str(d.get(k) or "").strip().strip('"')
                if v:
                    out[k] = v
            rep["confidence"] = d.get("confidence")
        # the scan is the ground truth for the claim check below (unless a reviewer's eyes are already given)
        seen = seen or rep["scan"]
    # STEP 3: claim check on the SAME cut-only evidence (no whole-window transcript, no chat).
    # 19 Nov 11:14 (IShowSpeed 111446): the writer's own what_happens used to go in as "ground truth", so its guess
    # "the NPC walks off" verified itself and the checker's rewrite put it in the TITLE, unchecked. Now: reviewer
    # `seen` = ground truth, writer notes = unverified, a rewrite is re-checked once, quotes must be verbatim,
    # and anything still failing falls back to his own line from the transcript.
    tr_cut = " ".join(w["w"] for w in words if float(w["s"]) <= dur + 0.5)
    notes = " ".join(str(rep.get(k) or "") for k in ("what_happens", "on_screen") if rep.get(k))
    try:
        import titlecheck
        f0 = {"TITLE": out["title"], "BANNER": out["banner"], "PIN": out["pin"]}
        # 20 Nov (visuals first): the editor's frame brief is evidence too, so a visible crash he never names survives
        f1, vr = titlecheck.verify(f0, tr_cut, brief, seen, streamer, notes=notes, category=category)
        if vr.get("changed"):  # the rewrite is new text: check it once more before trusting it
            f2, vr2 = titlecheck.verify(f1, tr_cut, brief, seen, streamer, notes=notes, category=category)
            vr["recheck"] = {"claims": vr2.get("claims"), "changed": vr2.get("changed")}
            bad = [c for c in vr2.get("claims") or [] if not c["ok"]]
            if bad:
                vr["recheck"]["unbacked"] = [c["claim"] for c in bad]
                f1 = f2
                fb = titlecheck.quote_title(tr_cut, str(rep.get("main_event") or ""), DISPLAY.get((streamer or "").lower(), streamer), _game(category))
                if fb:
                    f1["TITLE"], vr["fallback"] = fb, "quote"
        for k in titlecheck.FIELDS:
            out[k.lower()] = f1[k]
        if not titlecheck.quote_ok(out["title"], tr_cut):  # misquote ('always gotta push it' was never said)
            fb = titlecheck.quote_title(tr_cut, str(rep.get("main_event") or ""), DISPLAY.get((streamer or "").lower(), streamer), _game(category))
            vr["misquote"] = out["title"]
            out["title"] = fb or fallback_title(streamer or "streamer", False, category)
        rep["verify"] = vr
    except Exception as e:
        rep["verify"] = {"error": str(e)[:200]}
    # 24 Nov retitle: the model sometimes wrote 'Streamer ...' for the name, and game titles lost 'GTA 6'
    who_ = DISPLAY.get((streamer or "").lower(), streamer or "")
    if who_ and out.get("title"):
        out["title"] = re.sub(r"^(the )?streamer\b", who_, out["title"], flags=re.I)
    # 29 Nov: the draft (render_seam) and model copy the raw login ('brookeab', 'sweet_anita'): write the display name
    if who_ and streamer and who_ != streamer:
        for k in ("title", "banner", "caption", "pin"):
            if out.get(k):
                out[k] = display_names(out[k], streamer)
    gl = _game(category)
    if gl and out.get("title") and gl.lower() not in out["title"].lower():
        m = re.match(r"^(.*?)(\s*[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F]*)$", out["title"])
        t2 = re.sub(r"\s+in gta\b\s*$", "", m.group(1), flags=re.I) + f" in {gl}" + m.group(2)
        if len(t2) <= 80:
            out["title"] = t2
    # never ship an empty title
    who = streamer or "streamer"
    out["title"] = out["title"] or fallback_title(who, False, category)
    # STEP 4 (20 Nov audit): deterministic grounding on the final cut only (grounding.py). Any field that names
    # another streamer/game, teases an outcome, quotes words not in the cut or leans on cut-away footage is replaced
    # by a simple, accurate line. The claim -> timestamped evidence map goes into the decision record.
    try:
        import grounding
        g = grounding.check(out, words, streamer, category, rep.get("scan", ""), trimmed_words)
        if not g["ok"]:
            rep["grounding_before"] = {"violations": g["violations"], "fields": dict(out)}
            for f in g["bad_fields"]:
                if f in out:
                    out[f] = grounding.fallback(f, streamer, category, words, str(rep.get("main_event") or ""))
            g = grounding.check(out, words, streamer, category, rep.get("scan", ""), trimmed_words)
            if not g["ok"]:  # the quote fallback itself failed: the plain reaction title is always true
                for f in g["bad_fields"]:
                    if f == "title":
                        out["title"] = fallback_title(DISPLAY.get(who.lower(), who), any(b in who.lower() for b in BIG), category)
                g = grounding.check(out, words, streamer, category, rep.get("scan", ""), trimmed_words)
        rep["grounding"] = {k: g[k] for k in ("ok", "coverage", "violations", "claims")}
        rep["grounding"]["replaced"] = sorted((rep.get("grounding_before") or {}).get("fields", {}).keys() & set(
            v["field"] for v in (rep.get("grounding_before") or {}).get("violations", [])))
    except Exception as e:
        rep["grounding"] = {"error": str(e)[:200]}
    if fmt == "jank":  # JANK format: the game is the star; a streamer-named fallback/quote title doesn't belong here
        nm = [x for x in {(streamer or "").lower().rstrip("_"), who_.lower()} if len(x) >= 3]
        named = lambda t: any(x in (t or "").lower() for x in nm)
        if named(out.get("title")) or not re.search(r"gta ?(6|vi)", out.get("title") or "", re.I):
            rep["jank_fallback"] = out.get("title")
            out["title"] = jank_fallback(out.get("caption", "") + str(rep.get("main_event") or ""))
        if named(out.get("banner")) or not (out.get("banner") or "").strip():
            out["banner"] = "gta never disappoints 😭"
    if fmt == "game_only":  # 30 Nov EASTER EGG format: game-first, streamer-free title (credit stays in the description)
        nm = [x for x in {(streamer or "").lower().rstrip("_"), who_.lower()} if len(x) >= 3]
        named = lambda t: any(x in (t or "").lower() for x in nm)
        if named(out.get("title")) or not re.search(r"gta ?(6|vi)", out.get("title") or "", re.I):
            rep["egg_fallback"] = out.get("title")
            seed = out.get("caption", "") + str(rep.get("main_event") or "")
            out["title"] = EGG_FALLBACK[sum(map(ord, seed)) % len(EGG_FALLBACK)]
        if named(out.get("banner")):
            out["banner"] = ""
    # STEP 5 (25 Nov): the searched mission/place name goes in the title and the description. It is grounded by
    # construction (searchname.find only returns names read on screen / in the scan / said), so it is added after the
    # checks: "... in GTA 6" -> "... in GTA 6's Breakfast Run" when the writer or a fallback dropped it.
    hit = rep.get("search") or {}
    if hit:
        try:
            import searchname
            if out.get("title") and not searchname.has(out["title"], hit):
                t2 = searchname.add_to_title(out["title"], hit)
                if t2:
                    out["title"], hit["added"] = t2, True
            hit["in_title"] = searchname.has(out.get("title", ""), hit)
            tail = searchname.caption_tail(hit)
            if tail and tail not in (out.get("caption") or "").lower():
                out["caption"] = ((out.get("caption") or "").rstrip() + " · " + tail).lstrip(" ·")
        except Exception as e:
            hit["error"] = str(e)[:120]
    # STEP 6 (30 Nov, search desk): a clip rendered FOR a searched phrase leads its title with that exact phrase
    # ('GTA 6 Breakfast Run Reaction: Ludwig Robs The Diner'), but only when the card / frames ground it; otherwise
    # it stays a normal clip and publish.py does not count it as a search post.
    if search_target is None:
        search_target = _saved_target(cut)
    if search_target:
        try:
            import searchname
            ok, why = searchname.desk_grounded(search_target, hit, rep.get("scan", ""), rep.get("on_screen", ""))
            sl = rep["search_lead"] = {"id": search_target.get("id"), "term": search_target.get("term"),
                                       "lead": search_target.get("lead"), "ok": ok, "why": why}
            if ok:
                game = (hit or {}).get("game") or "GTA 6"
                t2 = searchname.lead_title(out.get("title", ""), search_target.get("lead", ""), game,
                                           search_target.get("term", ""))
                if t2:
                    sl["before"], out["title"] = out.get("title"), t2
                else:
                    sl.update(ok=False, why=why + "; lead did not fit the title")
            if sl["ok"]:
                tail = searchname.desk_caption(search_target, game)
                if tail.split(" · ")[0] not in (out.get("caption") or "").lower():
                    out["caption"] = ((out.get("caption") or "").rstrip() + " · " + tail).lstrip(" ·")
        except Exception as e:
            rep["search_lead"] = {"id": search_target.get("id"), "ok": False, "why": f"error {str(e)[:100]}"}
    rep["secs"] = round(time.time() - t0, 1)
    return out, rep


def main():
    """Dry run on a finished clip: prints old vs new, changes nothing."""
    import tempfile
    f = sys.argv[1]
    base = os.path.splitext(f)[0]
    txt = open(base + ".txt", encoding="utf-8").read()
    old = {k: (re.search(rf"^{k.upper()}:[ \t]*(.+)$", txt, re.M) or [None, ""])[1].strip() for k in FIELDS}
    streamer = (re.search(r"^🎥 @(.+)$", txt, re.M) or [None, ""])[1].strip()
    rj = json.load(open(base + ".review.json")) if os.path.exists(base + ".review.json") else {}
    kit = base + ".kit"
    cut = os.path.join(kit, "cut.mp4") if os.path.exists(os.path.join(kit, "cut.mp4")) else f
    tmp = tempfile.mkdtemp(prefix="titler_")
    import topic
    new, rep = write(cut, rj.get("words", []), rj.get("chat", []), streamer or (rj.get("meta") or {}).get("streamer", ""),
                     tmp, (rj.get("meta") or {}).get("brief"), draft=old, category=topic.clip_category(f, streamer))
    print(json.dumps({"cut": cut, "old": old, "new": new, "report": rep}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
