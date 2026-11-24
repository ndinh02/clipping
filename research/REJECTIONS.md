# Rules learned from reviewer rejections (auto, regenerated on every FAIL; 24 Nov 22:22)
<!-- Written by pipeline/learn.py. Read by render_seam.py (titles/cuts) and all 3 reviewers. Do not hand-edit: change CLASSES in learn.py or LEARNED.md instead. -->

## Most common rejections first (309 rejected reviews so far)
- [REJECTED 117x] CUT: start where the setup begins and end only after the payoff lands on a finished sentence; never end on a menu, autosave or blur.
- [REJECTED 110x] TITLE/BANNER/CAPTION/PIN: events (crashes, chases, fights, glitches) are proven by the FRAMES; the transcript need not mention them (streamers react or talk about something else while it happens). The words only matter for quotes and when they contradict the claim. Never invent an event the frames don't show; if unsure, describe the streamer's reaction.
- [REJECTED 58x] LAYOUT: the top half must show the streamer's face in most frames; if no facecam is found, do not post the clip in the stacked style (blurred fill with no face = reject).
- [REJECTED 48x] GAMEPLAY: the bottom half must be live gameplay; cut out pause/map/settings menus, logo or title screens, loading and 'NO SIGNAL' screens, and never pick a moment that is mostly menus.
- [REJECTED 30x] NSFW (VISUAL only): never clip gameplay showing strip clubs, pole/lap dances, sex or bed scenes, nudity or thong/bikini close-ups. Words, innuendo and jokes are allowed (copyrighted songs are their own class).
- [REJECTED 26x] DARK IS FINE (owner, 20 Nov): night driving, dim or tinted low-light gameplay/IRL footage is normal and never a reason to reject; only real black video counts (ffmpeg black_s > 3 s).
- [REJECTED 26x] ONE SCENE: the clip must be one continuous situation; no jumps between unrelated scenes, streamers or games.
- [REJECTED 17x] CAPTIONS: drop words with foreign-script or broken characters and whisper sound tags; if the speech is unclear, do not caption it.
- [REJECTED 17x] No game story spoilers (mission endings, deaths, final twist).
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
  * p1795525359139 [postmortem] support 25 / counter 4 / 9 streamers: [TITLE] Keep titles at 70 characters or fewer and mask every strong swear in title, banner and caption as f**k or sh*t style, including inside quotes.
  * p1795525359140 [postmortem] support 27 / counter 8 / 9 streamers: [TITLE] Quote only words spoken verbatim inside the final cut, and claim a reaction such as 'speechless' or 'died' only if the frames show it; otherwise retitle to the literal visible beat.
  * p1795529727141 [distill] support 31 / counter 6 / 9 streamers: GAMEPLAY: before typing the game, verify the bottom half actually shows GTA 6 gameplay; reject clips that are mostly quiz/browser/chat screens for over 2 seconds, and never claim GTA 6 in TITLE/GAME/T
  * p1795530984142 [distill] support 15 / counter 6 / 7 streamers: If gameplay may show nudity or underwear but is too unclear to confirm, manually check full-size frames at those times before posting; do not upload until safety is confirmed.
  * p1795533237143 [distill] support 6 / counter 0 / 3 streamers: MUSIC TRIM: before cutting, find a section with no recognizable song; if unavoidable, keep the song under 20 s. A song through most of the clip = re-cut, not reject.
  * p1795533996144 [distill] support 19 / counter 6 / 7 streamers: End the clip after the reaction to the payoff lands (e.g., crash reaction by 47-50s); never extend past the payoff into a new setup. Title must match what visibly happens in frames.
  * p1795538856145 [distill] support 18 / counter 1 / 5 streamers: Reject clips where the gameplay or thumbnail shows a character in lingerie, underwear, or a sexualised outfit (bare skin, covered-only) for most of the clip.
  * p1795538872146 [postmortem] support 20 / counter 5 / 6 streamers: [CUT] Before render, check every second of the final cut: if any map, pause, save, weapon-wheel, wasted or black bottom-half stretch exceeds 2 seconds, cut it out or drop the clip; end on a finished s
  * p1795538872147 [postmortem] support 11 / counter 3 / 4 streamers: [SELECT] Drop the moment if sung music or lyrics run under more than 25% of the clip, or if any frame shows lingerie, bikini, thong or bare-skin close-ups; never use such a frame as the thumbnail.
  * p1795538872148 [postmortem] support 24 / counter 2 / 6 streamers: [TITLE] Before finalizing, verify each adjective and claim in the title against the transcript and frames (e.g. 'speechless' only if he is silent); keep it under 70 characters, grammatical, and name o
  * p1795538872149 [postmortem] support 15 / counter 2 / 5 streamers: [CAPTIONS] Run a spell and transcript check on burned captions; if any word is misspelled or garbled, or confidence is low in a stretch, re-transcribe that segment or drop those words rather than ship
  * p1795547582150 [postmortem] support 5 / counter 0 / 3 streamers: [CUT] Run a menu check on the final cut, not the source window: reject any clip where map, phone, wheel, or inventory screens cover more than 2 seconds in total, or where the last 3 seconds show a men
  * p1795547582151 [postmortem] support 10 / counter 0 / 6 streamers: [CUT] Start on a sentence start and end on a completed sentence at or after the payoff, never mid-word; if no clean boundary exists within 3 seconds of the payoff, extend the end rather than trim.
  * p1795547582152 [postmortem] support 11 / counter 0 / 6 streamers: [TITLE] Attribute every quote and action to its real speaker from the transcript, and state each noun (vehicle, weapon, item) exactly as seen; omit any detail that is not visible inside the final cut.
  * p1795547582153 [postmortem] support 9 / counter 1 / 5 streamers: [SELECT] Require the context-gate beat to name a visible payoff inside the cut; at score 4-5 reject any moment whose brief says the cause is unconfirmed, the kill or crash is off-clip, or the action i
  * p1795548846154 [distill] support 7 / counter 1 / 6 streamers: BLACK TAIL: never let the clip end on black frames or dead air — run ffmpeg black_s check; if any black video appears after the payoff reaction, recut to end right on the reaction.
  * p1795551101155 [postmortem] support 7 / counter 1 / 4 streamers: [CUT] End the cut 2-4 seconds after the payoff lands, and cut out any black, silent, desktop, OBS, menu or chat-only stretch longer than 1 second, whether mid-clip or at the tail; never ship black ove
  * p1795551101156 [postmortem] support 2 / counter 0 / 2 streamers: [EDIT] If the music detector flags a song for more than 20% of the clip, duck or mute the game/radio audio under the voice, or recut to a music-free window; otherwise drop the clip.
  * p1795551101157 [postmortem] support 7 / counter 0 / 4 streamers: [SELECT] Keep a moment only if its payoff or result is visible and audible inside the window, with the setup before it; if the beat ends after the cut or happened before it, extend the window or drop 
  * p1795551101158 [postmortem] support 5 / counter 0 / 4 streamers: [TITLE] Keep titles under 70 characters, name the game actually shown, and use 'GTA 6' and #gta6 only when the bottom half is GTA 6; never state deaths, cops or outcomes the cut does not show.

## Latest evidence (not read by the prompts)
  no_payoff: "The clip ends mid-sentence on a single word, so the payoff does not land on a finished line. Trim or extend to a complete sentence. (at 58.1s)"
  title_mismatch: "Upload title contradicts what the clip shows and says (at TITLE)"
  layout: "Per the EDIT rule, the stacked 50/50 layout should be replaced by the no-facecam full-gameplay layout, or the facecam crop should be verified. (at 0-58s)"
  menu_screen: "Clip trails off after the payoff with menus and unfocused driving instead of ending on a finished beat (at 49-58s)"
  nsfw: "Lingerie scene in a private room matches the banned strip-club/hotel-room pattern. (at 19-37s)"
  dark_night: "Bottom half is very dark or near-black in several frames (including the red-tinted ones before the crash), so the action is not clearly visible throughout."
  incoherent_scenes: "Several unrelated locations and situations are stitched into one clip, so the story does not read as one continuous situation. (at 22s-60s)"
  garbled_text: "wrong/garbled repeated captions at the end (at 57.6s)"
  spoiler: "The clip shows and headlines the in-game death of a named teammate mid-mission. The rules list character deaths as big story spoilers. If Kev is only a minor non-story NPC, this drops to FIXABLE. (at "
  no_gameplay: "Typed as a game clip but shows only a browser error screen with no GTA 6 gameplay, and the title lacks the required 'GTA 6'."
  thumbnail: "The top half shows no facecam (0/8 face frames) in most frames, and the bottom is mostly a map/pause menu, not live gameplay. The thumbnail is a tinted menu frame."
  translation: "The caption track does not match the English speech: it is a French mistranslation or hallucination of the English audio, repeating 'désolé' where the speaker says something else. Captions must be re-"
  other (128x, waiting to be distilled): "Clip should end right after the popup/reaction (~30s); everything after is dead air that kills the joke. (at 31-56s)"
