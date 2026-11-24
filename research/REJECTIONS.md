# Rules learned from reviewer rejections (auto, regenerated on every FAIL; 24 Nov 09:15)
<!-- Written by pipeline/learn.py. Read by render_seam.py (titles/cuts) and all 3 reviewers. Do not hand-edit: change CLASSES in learn.py or LEARNED.md instead. -->

## Most common rejections first (300 rejected reviews so far)
- [REJECTED 114x] CUT: start where the setup begins and end only after the payoff lands on a finished sentence; never end on a menu, autosave or blur.
- [REJECTED 107x] TITLE/BANNER/CAPTION/PIN: events (crashes, chases, fights, glitches) are proven by the FRAMES; the transcript need not mention them (streamers react or talk about something else while it happens). The words only matter for quotes and when they contradict the claim. Never invent an event the frames don't show; if unsure, describe the streamer's reaction.
- [REJECTED 56x] LAYOUT: the top half must show the streamer's face in most frames; if no facecam is found, do not post the clip in the stacked style (blurred fill with no face = reject).
- [REJECTED 45x] GAMEPLAY: the bottom half must be live gameplay; cut out pause/map/settings menus, logo or title screens, loading and 'NO SIGNAL' screens, and never pick a moment that is mostly menus.
- [REJECTED 28x] NSFW (VISUAL only): never clip gameplay showing strip clubs, pole/lap dances, sex or bed scenes, nudity or thong/bikini close-ups. Words, innuendo and jokes are allowed (copyrighted songs are their own class).
- [REJECTED 26x] DARK IS FINE (owner, 20 Nov): night driving, dim or tinted low-light gameplay/IRL footage is normal and never a reason to reject; only real black video counts (ffmpeg black_s > 3 s).
- [REJECTED 26x] ONE SCENE: the clip must be one continuous situation; no jumps between unrelated scenes, streamers or games.
- [REJECTED 16x] CAPTIONS: drop words with foreign-script or broken characters and whisper sound tags; if the speech is unclear, do not caption it.
- [REJECTED 16x] No game story spoilers (mission endings, deaths, final twist).
- [REJECTED 9x] Game streams need visible gameplay; talk-only or capture-card-off clips are not posted. Non-game streams (Just Chatting, IRL) need the real scene on screen, never a black or 'be right back' screen.
- [REJECTED 9x] THUMBNAIL quality is never a reason to reject (owner, 18 Nov 23:25): a blurred top half or a menu in the cover is fine; improve it in thumbs.py, but PASS the clip.
- [REJECTED 6x] TRANSLATIONS: DE = full natural German (no English left, no Chinese characters); a shorter simple line beats a broken long one.

## YouTube notices (platform facts, always active; YouTube Studio 24 Nov)
- COPYRIGHTED MUSIC: Content ID BLOCKED 3 Shorts worldwide and 1 in some countries (Drake 'Hold On, We're Going Home' UMG, Depeche Mode 'People Are People' SME, Rupa 'Aaj Shanibar' Merlin, Gorillaz 'DARE' WMG): songs from the GTA 6 in-game radio or the streamer's music. Studio: 'claimed content exceeds the length limits'. Every global block was a 1:33-1:42 clip with 37-99 s of the song; a 0:28 clip with 21 s was only blocked in some territories. Reviewers: a recognizable song under most of the clip = copyright_music, BLOCKER over 60 s, FIXABLE (recut) otherwise. Not claims: the streamer singing/freestyling himself, game sound effects.
- SWEARS IN TEXT: 8qzMq_mIXyc ('I wouldn't fuck with an electrician') went 18+ (YouTube Community Guidelines age restriction): 'FUCK' was in the title, the burned-in banner AND the thumbnail. Unmasked strong swears in TITLE/BANNER/THUMBNAIL = FIXABLE profanity_text; masked 'f**k' is fine; spoken swearing stays fine.
- LENGTH: keep Shorts <= 58 s. Over 60 s they got ~0 views AND carried every music block.

## New rules distilled from unusual rejections
- [NEW 19 Nov 16:15] SELF-HARM: reject clips where the streamer says anything about killing or harming himself, even as a joke, hyperbole or reaction to gameplay.
- [NEW 19 Nov 20:10] SLURS: reject any clip whose transcript or burned captions contain slurs or banned words (e.g. "nigga"); do not mask, bleep-edit, or ship it — re-cut to remove the line entirely.
- [NEW 20 Nov 17:40] TITLE: every game-stream clip title must contain the exact string "GTA 6"; before upload, search the title for "GTA 6" — if absent, rewrite the title or reject.
- [NEW 20 Nov 18:06] Before upload, copy the title into a text search for "GTA 6"; if the exact string is missing, rewrite the title — #gta6 in tags alone is not acceptable.

## Rule proposals (NOT active; enable with `learn.py enable ID` once the evidence holds)
  * p1795482153116 [distill] support 17 / counter 10 / 6 streamers: PAYOFF: cut the clip only if the punchline moment is actually visible in the frames before the end; if the claimed payoff never lands, re-cut to a segment with a complete payoff or reject.
  * p1795482671117 [postmortem] support 19 / counter 5 / 6 streamers: [CUT] End the cut 0.5s after the last word of the payoff sentence finishes, never mid-word or before a pause/map/menu appears, and start on a sentence start; if no clean boundary fits inside 60s, drop
  * p1795482671118 [postmortem] support 26 / counter 8 / 8 streamers: [SELECT] Render only moments with a discrete event visible in the bottom half (crash, kill, fail, landing, WASTED) or a clear on-screen reaction; drop audio-only jokes over plain driving, browser page
  * p1795482671119 [postmortem] support 25 / counter 11 / 9 streamers: [TITLE] Keep title at or under 70 characters and make banner and caption restate only the on-screen outcome and the quote's actual meaning (denial stays denial); if the payoff is not shown, drop the c
  * p1795487598120 [postmortem] support 11 / counter 6 / 3 streamers: [CUT] Start the cut at the beginning of a complete spoken sentence and end after the payoff line finishes, using word timestamps; never open or close mid-sentence, and the beat must lie inside the fin
  * p1795487598121 [postmortem] support 10 / counter 5 / 4 streamers: [TITLE] Name the game exactly as shown in the frames: write 'GTA 6' plus #gta6 only when GTA 6 is visible, never 'GTA V' or another game's name, and omit game names for non-game footage.
  * p1795487598122 [postmortem] support 16 / counter 7 / 6 streamers: [TITLE] Banner, caption and title may state an outcome (bought, crashed, died, won, speechless) only if that exact moment is visible inside the final cut; after any retitle or recut, re-verify against
  * p1795487598123 [postmortem] support 13 / counter 4 / 5 streamers: [CAPTIONS] Re-transcribe or re-align captions to the final cut after every recut; if any caption sits more than 1 second off the audible speech or contains a garbled line, fix it or drop the clip.
  * p1795489567124 [distill] support 13 / counter 5 / 4 streamers: GAMEPLAY: trim stray frames that briefly show chat overlay or static instead of gameplay (≤2s); the bottom half must show live gameplay in every frame.
  * p1795491935125 [postmortem] support 12 / counter 6 / 3 streamers: [CUT] Keep every Short at 45 seconds or less: start about 3s before the setup and end within 3s after the payoff, and cut out dead stretches rather than keeping a long window.
  * p1795491935126 [postmortem] support 11 / counter 7 / 2 streamers: [CUT] Remove any stretch longer than 1 second where the bottom half is a map, pause or settings menu, photo mode, chat-only, WASTED or death screen, or black; if removal breaks the story, drop the cli
  * p1795491935127 [postmortem] support 11 / counter 6 / 3 streamers: [SELECT] Drop any clip that shows or names the death of a main story character, or any other plot spoiler, in the frames, captions, title or banner.
  * p1795491935128 [postmortem] support 10 / counter 2 / 3 streamers: [CAPTIONS] Align each caption word to the audio within 0.5 seconds and drop low-confidence or misheard words; if captions stay out of sync or contain junk, re-transcribe the clip before review.
  * p1795493719129 [distill] support 8 / counter 7 / 2 streamers: CUT: run ffmpeg blackdetect; reject or re-cut if any black stretch exceeds 3 s, and end the clip within 2 s after the payoff reaction — never let it wander past the best moment.
  * p1795501736130 [distill] support 1 / counter 0 / 1 streamers: SPECULATION: mid-mission lore speculation or unconfirmed fan theories are allowed; only confirmed story events count as spoilers — never reject a clip for speculation alone.
  * p1795502472131 [distill] support 3 / counter 3 / 2 streamers: TITLE: every clip's frames must actually show GTA 6 gameplay before it is posted; if the game cannot be identified as GTA 6, reject at TITLE, regardless of tags or title text.
  * p1795502490132 [postmortem] support 1 / counter 1 / 1 streamers: [CUT] End the cut on a completed sentence plus 1 second of reaction, begin it on a sentence start, and never let a cut end on a trailing word; if no clean boundary exists inside the window, drop the c
  * p1795502490133 [postmortem] support 4 / counter 6 / 2 streamers: [CUT] Cap Shorts at 60 seconds: keep only the setup, the payoff beat and its reaction, and cut dead driving, walking, menus and facecam-only stretches; if the payoff is not within the first 45 seconds
  * p1795502490134 [postmortem] support 2 / counter 6 / 1 streamers: [SELECT] Before rendering, require the payoff timestamp named in the context-gate brief to appear in the sampled frames inside the cut; if the brief says the impact or result is not in the sampled fra
  * p1795502490135 [postmortem] support 5 / counter 5 / 2 streamers: [SELECT] Run a transcript slur and profanity check on every overflow and live clip, and also drop clips where on-screen chat shows a legible slur, before any render or paid review.

## Latest evidence (not read by the prompts)
  no_payoff: "The clip ends mid-sentence, before the payoff lands on a finished line. Trim to the end of the sentence or extend a few seconds. (at 36.8s)"
  title_mismatch: "ends before the payoff; the twist that justifies the title is never shown (at 36.8s)"
  layout: "The bottom half is not live gameplay in those stretches, and the top half is not one consistent stack. Re-check the render: use the stacked layout throughout or trim the facecam-only stretches. (at 0-"
  menu_screen: "Menus dominate large stretches mid-clip; rule forbids menus filling the bottom half in more than 1 of 10 frames (at 34-50s, 67-80s)"
  nsfw: "The setting looks like a strip club, which our hard rule excludes. Nudity is not clearly visible in the frames, so this is a precaution, not a confirmed violation. A human should check the full-resolu"
  dark_night: "Bottom half is very dark or near-black in several frames (including the red-tinted ones before the crash), so the action is not clearly visible throughout."
  incoherent_scenes: "Several unrelated locations and situations are stitched into one clip, so the story does not read as one continuous situation. (at 22s-60s)"
  garbled_text: "No visible payoff: it's just continuous motorcycle riding while freestyling; the punchline depends on garbled UK slang lyrics strangers won't get."
  spoiler: "This reveals a mission-level plot point, but it is not an ending, death or final twist, so it is not a blocking spoiler. (at 88.7s-115s)"
  no_gameplay: "Typed as a game clip but shows only a browser error screen with no GTA 6 gameplay, and the title lacks the required 'GTA 6'."
  thumbnail: "The top half shows no facecam (0/8 face frames) in most frames, and the bottom is mostly a map/pause menu, not live gameplay. The thumbnail is a tinted menu frame."
  translation: "The caption track does not match the English speech: it is a French mistranslation or hallucination of the English audio, repeating 'désolé' where the speaker says something else. Captions must be re-"
  other (119x, waiting to be distilled): "Strong swear written unmasked in the title; must be masked as 'b**ch' (at TITLE)"
