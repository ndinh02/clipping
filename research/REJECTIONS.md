# Rules learned from reviewer rejections (auto, regenerated on every FAIL; 20 Nov 16:59)
<!-- Written by pipeline/learn.py. Read by render_seam.py (titles/cuts) and all 3 reviewers. Do not hand-edit: change CLASSES in learn.py or LEARNED.md instead. -->

## Most common rejections first (205 rejected reviews so far)
- [REJECTED 83x] CUT: start where the setup begins and end only after the payoff lands on a finished sentence; never end on a menu, autosave or blur.
- [REJECTED 78x] TITLE/BANNER/CAPTION/PIN: events (crashes, chases, fights, glitches) are proven by the FRAMES; the transcript need not mention them (streamers react or talk about something else while it happens). The words only matter for quotes and when they contradict the claim. Never invent an event the frames don't show; if unsure, describe the streamer's reaction.
- [REJECTED 48x] LAYOUT: the top half must show the streamer's face in most frames; if no facecam is found, do not post the clip in the stacked style (blurred fill with no face = reject).
- [REJECTED 27x] GAMEPLAY: the bottom half must be live gameplay; cut out pause/map/settings menus, logo or title screens, loading and 'NO SIGNAL' screens, and never pick a moment that is mostly menus.
- [REJECTED 26x] DARK IS FINE (owner, 20 Nov): night driving, dim or tinted low-light gameplay/IRL footage is normal and never a reason to reject; only real black video counts (ffmpeg black_s > 3 s).
- [REJECTED 18x] NSFW (VISUAL only): never clip gameplay showing strip clubs, pole/lap dances, sex or bed scenes, nudity or thong/bikini close-ups. Words, innuendo, jokes and music are allowed.
- [REJECTED 18x] ONE SCENE: the clip must be one continuous situation; no jumps between unrelated scenes, streamers or games.
- [REJECTED 15x] CAPTIONS: drop words with foreign-script or broken characters and whisper sound tags; if the speech is unclear, do not caption it.
- [REJECTED 9x] THUMBNAIL quality is never a reason to reject (owner, 18 Nov 23:25): a blurred top half or a menu in the cover is fine; improve it in thumbs.py, but PASS the clip.
- [REJECTED 5x] Game streams need visible gameplay; talk-only or capture-card-off clips are not posted. Non-game streams (Just Chatting, IRL) need the real scene on screen, never a black or 'be right back' screen.
- [REJECTED 5x] TRANSLATIONS: DE = full natural German (no English left, no Chinese characters); a shorter simple line beats a broken long one.
- [REJECTED 2x] No game story spoilers (mission endings, deaths, final twist).

## New rules distilled from unusual rejections
- [NEW 19 Nov 16:15] SELF-HARM: reject clips where the streamer says anything about killing or harming himself, even as a joke, hyperbole or reaction to gameplay.
- [NEW 19 Nov 17:04] PAYOFF-VISIBILITY: if the payoff moment happens between frames or only in chat, extend the cut until the action itself is visible on screen; never rely on chat or transcript alone.
- [NEW 19 Nov 18:21] GAME STREAMS: the TITLE must contain the game name (e.g. "GTA 6", "Minecraft"); check the title text before publishing and rewrite if it is missing. Non-game streams (Just Chatting, IRL) need no game name.
- [NEW 19 Nov 19:03] PAYOFF-FRAMING: the crash/crash payoff must be fully visible with no object blocking it in the final frames; if a tree, wall or obstacle covers the payoff, extend or re-cut before publishing.
- [NEW 19 Nov 20:10] SLURS: reject any clip whose transcript or burned captions contain slurs or banned words (e.g. "nigga"); do not mask, bleep-edit, or ship it — re-cut to remove the line entirely.
- [NEW 19 Nov 21:51] CUT: after the payoff's finished sentence, trim any trailing unfinished fragments or unclear dead audio; the clip's final spoken line must be complete and clear.
- [NEW 19 Nov 22:57] VISUAL: reject clips lingering on body parts (rear, chest, tight leggings) as camera focus, even clothed; cut or re-frame so no frame centers on a body part.
- [NEW 20 Nov 00:27] CUT/PAYOFF-AFTER: the payoff must be followed by a spoken reaction and end on that finished line; reject clips that end on visuals alone after the payoff (ride-offs, WASTED screens, "We'll be right back").
- [NEW 20 Nov 13:29] ONE SOURCE: on game streams the bottom half must be live gameplay of that game for every frame (on IRL / Just Chatting streams: the stream's own camera/scene) — never real-world footage, bodycam, chat screenshots, or mixed sources; reject if any non-gameplay content appears.
- [NEW 20 Nov 14:12] BLACK-SCREEN: reject or re-cut clips with more than 3 seconds of total black bottom half (verify with ffmpeg black_s); chat-only or black frames count as no gameplay.
- [NEW 20 Nov 14:24] PAYOFF-LANDS: the promised payoff (crash, impact, "scratch") must appear visibly on screen before the clip ends; reject clips ending on setup-only visuals like driving or sliding.
- [NEW 20 Nov 15:32] VISIBILITY: reject clips whose bottom half is too dark to see gameplay in any sampled frame — use ffmpeg luma check; near-black or tinted-but-illegible frames count, not just pure black.

## Latest evidence (not read by the prompts)
  no_payoff: "INCOHERENT: the clip ends mid-chase with no visible payoff, and the last frame is a blurred red building while the speech is cut off mid-sentence."
  title_mismatch: "The clip ends mid-chase on a blurred frame with a cut-off caption; the claimed crash and FAILED payoff are not in what we see or hear."
  layout: "INCOHERENT: the clip ends on calm driving after the crash, with no visible payoff or facecam reaction to close the moment."
  menu_screen: "Opening bottom-half frames are dark and blank, then show an APHID menu-like overlay, so the clip starts on non-gameplay frames."
  dark_night: "Bottom half is very dark or near-black in several frames (including the red-tinted ones before the crash), so the action is not clearly visible throughout."
  nsfw: "NSFW: the camera lingers on a female NPC's rear in tight white shorts while she bends over a truck bed, frames 3-6."
  incoherent_scenes: "INCOHERENT: the bottom half jumps from gameplay to a red 'wasted' screen, a black frame, an aerial city shot and a white flash, breaking one continuous scene."
  garbled_text: "Burned on-video caption 'BESSER DIE AUCH 2 KAPUTT' is misheard junk not in the transcript, contradicting what is actually said."
  thumbnail: "The top half shows no facecam (0/8 face frames) in most frames, and the bottom is mostly a map/pause menu, not live gameplay. The thumbnail is a tinted menu frame."
  no_gameplay: "EDIT: the final sampled frame is a black chat-screenshot with no gameplay visible, which the rules reject for story clips."
  translation: "EN upload text is left in German: title, caption and pin are untranslated German, not natural English."
  spoiler: "The gameplay shows a story-mission character death in an airboat sequence with cutscene subtitles, which is a big GTA 6 story spoiler and must be dropped."
  other (51x, waiting to be distilled): "INCOHERENT: the clip ends on a car crash with the streamer still mid-explanation, so the payoff and resolution aren't clearly shown inside the window."
