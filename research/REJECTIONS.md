# Rules learned from reviewer rejections (auto, regenerated on every FAIL; 26 Nov 12:15)
<!-- Written by pipeline/learn.py. Read by render_seam.py (titles/cuts) and all 3 reviewers. Do not hand-edit: change CLASSES in learn.py or LEARNED.md instead. -->

## Most common rejections first (356 rejected reviews so far)
- [REJECTED 125x] CUT: start where the setup begins and end only after the payoff lands on a finished sentence; never end on a menu, autosave or blur.
- [REJECTED 122x] TITLE/BANNER/CAPTION/PIN: events (crashes, chases, fights, glitches) are proven by the FRAMES; the transcript need not mention them (streamers react or talk about something else while it happens). The words only matter for quotes and when they contradict the claim. Never invent an event the frames don't show; if unsure, describe the streamer's reaction.
- [REJECTED 65x] LAYOUT: the top half must show the streamer's face in most frames; if no facecam is found, do not post the clip in the stacked style (blurred fill with no face = reject).
- [REJECTED 53x] GAMEPLAY: the bottom half must be live gameplay; cut out pause/map/settings menus, logo or title screens, loading and 'NO SIGNAL' screens, and never pick a moment that is mostly menus.
- [REJECTED 37x] NSFW (VISUAL only): never clip gameplay showing strip clubs, pole/lap dances, sex or bed scenes, nudity or thong/bikini close-ups. Words, innuendo and jokes are allowed (copyrighted songs are their own class).
- [REJECTED 33x] No game story spoilers (mission endings, deaths, final twist).
- [REJECTED 28x] DARK IS FINE (owner, 20 Nov): night driving, dim or tinted low-light gameplay/IRL footage is normal and never a reason to reject; only real black video counts (ffmpeg black_s > 3 s).
- [REJECTED 27x] ONE SCENE: the clip must be one continuous situation; no jumps between unrelated scenes, streamers or games.
- [REJECTED 17x] CAPTIONS: drop words with foreign-script or broken characters and whisper sound tags; if the speech is unclear, do not caption it.
- [REJECTED 9x] Game streams need visible gameplay; talk-only or capture-card-off clips are not posted. Non-game streams (Just Chatting, IRL) need the real scene on screen, never a black or 'be right back' screen.
- [REJECTED 9x] THUMBNAIL quality is never a reason to reject (owner, 18 Nov 23:25): a blurred top half or a menu in the cover is fine; improve it in thumbs.py, but PASS the clip.
- [REJECTED 6x] TRANSLATIONS: DE = full natural German (no English left, no Chinese characters); a shorter simple line beats a broken long one.
- [REJECTED 1x] COPYRIGHTED MUSIC (24 Nov, Content ID blocked 3 Shorts worldwide): a recognizable song (in-game radio, the streamer's music) under most of the clip gets it blocked when the clip is long. Keep clips <= 58 s and cut away from stretches where a song with vocals plays; the song may be audible for ~20 s at most.
- [REJECTED 1x] SWEARS IN TEXT (24 Nov, a Short went 18+): never write fuck/shit/bitch unmasked in the TITLE, BANNER or thumbnail; mask as f**k (profanity.clean_text does it at render/upload).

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
  * p1795657795229 [distill] support 20 / counter 7 / 6 streamers: TITLE and captions must quote only words visible or clearly audible in the clip; retitle misheard burned captions to what actually happens on screen, or cut them.
  * p1795658317230 [postmortem] support 21 / counter 4 / 7 streamers: [CUT] End on a finished sentence within 2 seconds after the visible payoff, trimming later death, results or black screens; drop the clip if the outcome never appears in the recording.
  * p1795658317231 [postmortem] support 13 / counter 3 / 5 streamers: [CUT] For jank clips, start at most 2 seconds before the glitch or crash so it lands within the first 3 seconds, cutting countdowns, boasts and ordinary driving.
  * p1795658317232 [postmortem] support 5 / counter 5 / 4 streamers: [CUT] Open on the action or line that causes the payoff; never open on a reaction such as 'Is he dead?' when its cause happened before the cut.
  * p1795658317233 [postmortem] support 6 / counter 1 / 3 streamers: [SELECT] Reject retellings, reminiscing and running gags unless the described event or its impact is visibly happening on screen inside the same window, however animated the streamer sounds.
  * p1795661069234 [distill] support 8 / counter 0 / 6 streamers: NUDITY (any signal): reject if audio implies nudity or the thumbnail looks unclothed; recut to a frame showing the figure clothed and replace the cover, regardless of visual confirmation.
  * p1795663428235 [postmortem] support 7 / counter 3 / 4 streamers: [CUT] Start and end on complete sentences; if the 58-second limit would split a word or sentence, end on an earlier finished sentence after the payoff, otherwise drop the clip.
  * p1795663428236 [postmortem] support 6 / counter 2 / 4 streamers: [CUT] Trim or drop any clip where pause, quit, weapon, settings, inventory, outfit or map menus, mission-failed cards, chat-only, blank or black screens fill the bottom half over 2 seconds anywhere.
  * p1795663428237 [postmortem] support 7 / counter 4 / 3 streamers: [SELECT] Select only moments whose setup, trigger and visible result fit one continuous cut of at most 58 seconds; drop any whose payoff falls outside it or exists only in chat messages.
  * p1795663428238 [postmortem] support 14 / counter 5 / 6 streamers: [TITLE] Name a reaction, animal, character or object in the title or banner only if the final cut clearly shows it; never claim 'speechless' or silence while the streamer is talking.
  * p1795670504239 [postmortem] support 0 / counter 0 / 0 streamers: [CUT] Start and end on complete sentences at natural pauses; never end on a dangling word such as 'so', and drop the clip if no complete payoff fits.
  * p1795670504240 [postmortem] support 1 / counter 0 / 1 streamers: [CUT] Allow at most 2 seconds of black, death, WASTED, FAILED or retry screens anywhere in the cut; end there or trim the dead stretch, otherwise drop the clip.
  * p1795670504241 [postmortem] support 2 / counter 1 / 1 streamers: [TITLE] Keep titles within 70 characters including 'GTA 6', and credit the streamer only with their own actions or words, never an in-game character's or reacted-video host's.
  * p1795670504242 [postmortem] support 6 / counter 1 / 2 streamers: [SELECT] Drop before rendering any moment showing ending scenes, final-mission outcomes, farewell story dialogue or streamer talk about the game ending.
  * p1795670882243 [distill] support 5 / counter 1 / 4 streamers: UPLOAD TEXT must match what the FRAMES at the cited timestamp actually show; verify TITLE/CAPTION/BANNER claims against gameplay before uploading.
  * p1795671855244 [distill] support 4 / counter 0 / 3 streamers: SWEARS SPOKEN IN AUDIO: any spoken swear audible in the clip must be bleeped/masked; if "fucking" or similar is clearly heard unmasked, re-cut or reject.
  * p1795679188245 [postmortem] support 0 / counter 0 / 0 streamers: [SELECT] Before rendering, reject story endings, final-mission outcomes, scripted main-character deaths or arrests, and scenes chat calls an ending; ordinary respawnable Wasted deaths remain allowed.
  * p1795679188246 [postmortem] support 1 / counter 0 / 1 streamers: [SELECT] Reject before rendering any live or VOD window whose transcript contains the n-word or another slur, including reclaimed or lyric use, unless the cut excludes it completely.
  * p1795679188247 [postmortem] support 3 / counter 0 / 2 streamers: [TITLE] Never claim 'final mission', 'last mission', 'ending' or 'out of ammo' in any title, banner, caption or fallback title, and use no more than one emoji per title.
  * p1795679188248 [postmortem] support 2 / counter 1 / 2 streamers: [CUT] Open on readable live action rather than a Wasted overlay or dim filler, end after the payoff before any black screen, and fix these faults by recutting, not retitling.

## Latest evidence (not read by the prompts)
  no_payoff: "Ends mid-sentence on a non-gameplay chat screen before any payoff (at 16-18s)"
  title_mismatch: "TITLE claims 'Ran Out Of Ammo On The Final Mission'; the clip shows neither a final-mission identifier nor being out of ammo (at TITLE/BANNER/CAPTION)"
  layout: "No real facecam is detected, and the stacked layout has a mascot crop with gray empty areas. Per the layout rule, render the full-gameplay layout instead of the 50/50 stack. (at 0-57s top half)"
  menu_screen: "The banner repeats the unshown freeze claim. The frames show a pause menu, which does not establish a freeze. (at BANNER)"
  nsfw: "Possible visible strip-club or private-dance sexual content, which is an automatic fail. (at 52.7-55.9s)"
  spoiler: "Clip shows a main mission ending / story-ending branch, which is a banned big story spoiler (at 0-58s)"
  dark_night: "Mission-fail card and dark pane fill the gameplay half for several seconds, more than 1 in 10 sampled frames. Trim or recut so the bottom half stays on live gameplay. (at 25-31s)"
  incoherent_scenes: "Ends on an unrelated outro shot instead of right after the payoff line. (at 27-30s)"
  garbled_text: "wrong/garbled repeated captions at the end (at 57.6s)"
  no_gameplay: "Typed as a game clip but shows only a browser error screen with no GTA 6 gameplay, and the title lacks the required 'GTA 6'."
  thumbnail: "The top half shows no facecam (0/8 face frames) in most frames, and the bottom is mostly a map/pause menu, not live gameplay. The thumbnail is a tinted menu frame."
  translation: "The caption track does not match the English speech: it is a French mistranslation or hallucination of the English audio, repeating 'désolé' where the speaker says something else. Captions must be re-"
  copyright_music: "Probable copyrighted song under most of the clip. The clip is under 60 s, so this is FIXABLE: trim to the part without the song or keep the song under about 20 s. The detector also fires on game score"
  profanity_text: "unmasked strong swear in title text must be masked as f**king (at TITLE)"
  other (164x, waiting to be distilled): "(at TITLE)"
