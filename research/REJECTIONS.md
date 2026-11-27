# Rules learned from reviewer rejections (auto, regenerated on every FAIL; 26 Nov 23:32)
<!-- Written by pipeline/learn.py. Read by render_seam.py (titles/cuts) and all 3 reviewers. Do not hand-edit: change CLASSES in learn.py or LEARNED.md instead. -->

## Most common rejections first (361 rejected reviews so far)
- [REJECTED 125x] CUT: start where the setup begins and end only after the payoff lands on a finished sentence; never end on a menu, autosave or blur.
- [REJECTED 122x] TITLE/BANNER/CAPTION/PIN: events (crashes, chases, fights, glitches) are proven by the FRAMES; the transcript need not mention them (streamers react or talk about something else while it happens). The words only matter for quotes and when they contradict the claim. Never invent an event the frames don't show; if unsure, describe the streamer's reaction.
- [REJECTED 65x] LAYOUT: the top half must show the streamer's face in most frames; if no facecam is found, do not post the clip in the stacked style (blurred fill with no face = reject).
- [REJECTED 55x] GAMEPLAY: the bottom half must be live gameplay; cut out pause/map/settings menus, logo or title screens, loading and 'NO SIGNAL' screens, and never pick a moment that is mostly menus.
- [REJECTED 38x] NSFW (VISUAL only): never clip gameplay showing strip clubs, pole/lap dances, sex or bed scenes, nudity or thong/bikini close-ups. Words, innuendo and jokes are allowed (copyrighted songs are their own class).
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
  * p1795670882243 [distill] support 24 / counter 3 / 6 streamers: UPLOAD TEXT must match what the FRAMES at the cited timestamp actually show; verify TITLE/CAPTION/BANNER claims against gameplay before uploading.
  * p1795671855244 [distill] support 13 / counter 0 / 5 streamers: SWEARS SPOKEN IN AUDIO: any spoken swear audible in the clip must be bleeped/masked; if "fucking" or similar is clearly heard unmasked, re-cut or reject.
  * p1795679188245 [postmortem] support 6 / counter 1 / 3 streamers: [SELECT] Before rendering, reject story endings, final-mission outcomes, scripted main-character deaths or arrests, and scenes chat calls an ending; ordinary respawnable Wasted deaths remain allowed.
  * p1795679188246 [postmortem] support 5 / counter 3 / 3 streamers: [SELECT] Reject before rendering any live or VOD window whose transcript contains the n-word or another slur, including reclaimed or lyric use, unless the cut excludes it completely.
  * p1795679188247 [postmortem] support 18 / counter 2 / 5 streamers: [TITLE] Never claim 'final mission', 'last mission', 'ending' or 'out of ammo' in any title, banner, caption or fallback title, and use no more than one emoji per title.
  * p1795679188248 [postmortem] support 18 / counter 5 / 5 streamers: [CUT] Open on readable live action rather than a Wasted overlay or dim filler, end after the payoff before any black screen, and fix these faults by recutting, not retitling.
  * p1795706573249 [postmortem] support 19 / counter 3 / 4 streamers: [CUT] End each cut 2-5 seconds after the visible outcome and spoken reaction finish; never end mid-air, mid-race, mid-sentence or mid-word, or run on into a new activity, map or black screen.
  * p1795706573250 [postmortem] support 7 / counter 2 / 4 streamers: [CUT] Cut out every span containing a slur (speech, captions or in-game subtitles) or possible nudity; if setup and payoff cannot survive without that span, drop the clip.
  * p1795706573251 [postmortem] support 6 / counter 5 / 3 streamers: [CUT] Trim spans with sung lyrics or prominent song-like music, including in-game radio and cutscene songs; drop the clip if the payoff cannot play without them.
  * p1795706573252 [postmortem] support 7 / counter 0 / 3 streamers: [TITLE] Mask or omit strong swear words in titles and banners, including quoted in-game lines, and keep the whole title, 'GTA 6' included, within 70 characters.
  * p1795708344253 [distill] support 8 / counter 4 / 2 streamers: CAPTION: a quote's attribution must match the transcript speaker; if unclear, drop the attribution ("he said" or no name) — never name a character the clip doesn't show speaking.
  * p1795717050254 [distill] support 1 / counter 1 / 1 streamers: SLURS IN AUDIO: any slur spoken in the audio ("retarded", etc.) blocks the clip even if captions omit it; re-cut to remove the line entirely — never mask or bleep it.
  * p1795717084255 [postmortem] support 11 / counter 4 / 3 streamers: [CUT] Start on a complete thought and end after the payoff, reaction and final sentence finish; if exceeding 60 seconds, move the start later instead of truncating the ending.
  * p1795717084256 [postmortem] support 12 / counter 3 / 3 streamers: [CUT] Never pad toward 60 seconds; keep only the shortest continuous live-gameplay stretch containing setup, payoff and reaction, even if that makes a 15-second clip.
  * p1795717084257 [postmortem] support 8 / counter 1 / 2 streamers: [SELECT] Drop the moment if song-like music covers more than a quarter of the cut or chat hype is mainly about the song; retitles and layout changes cannot fix it.
  * p1795717084258 [postmortem] support 8 / counter 1 / 2 streamers: [TITLE] After every retitle, verify the title is at most 70 characters and every quote in title, banner, caption or pin is attributed to the person who actually said it.
  * p1795727434259 [postmortem] support 4 / counter 0 / 2 streamers: [CUT] Open on the first word of a sentence and close after the final sentence and reaction finish; never start or end mid-word or on an unfinished phrase like 'but' or 'Oh,'.
  * p1795727434260 [postmortem] support 2 / counter 0 / 1 streamers: [CUT] Cut before any radio wheel or blurred, darkened or grey overlay; never end on one, and drop the clip if such screens last over 2 seconds and cannot be trimmed.
  * p1795727434261 [postmortem] support 3 / counter 1 / 2 streamers: [TITLE] Keep titles within 70 characters, mask swears in titles and banners, and name a place only when the on-screen location label inside the cut shows that exact name.
  * p1795728431262 [distill] support 1 / counter 0 / 1 streamers: TITLES: no story-beat names (plot, mission, or twist references) in game-stream titles — describe gameplay, events, or the streamer's reaction instead; a story mention alone means rewrite the title.

## Latest evidence (not read by the prompts)
  no_payoff: "Ends mid-sentence on a non-gameplay chat screen before any payoff (at 16-18s)"
  title_mismatch: "TITLE claims 'Ran Out Of Ammo On The Final Mission'; the clip shows neither a final-mission identifier nor being out of ammo (at TITLE/BANNER/CAPTION)"
  layout: "No real facecam is detected, and the stacked layout has a mascot crop with gray empty areas. Per the layout rule, render the full-gameplay layout instead of the 50/50 stack. (at 0-57s top half)"
  menu_screen: "Menu stretch inside the cut breaks the continuous scene; recut around it. (at 34s)"
  nsfw: "A visible nude or partly nude figure is a safety blocker. If it is a shirtless male character this is allowed, but the frames must be checked and the clip re-cut from a later start or the figure remov"
  spoiler: "Clip shows a main mission ending / story-ending branch, which is a banned big story spoiler (at 0-58s)"
  dark_night: "Mission-fail card and dark pane fill the gameplay half for several seconds, more than 1 in 10 sampled frames. Trim or recut so the bottom half stays on live gameplay. (at 25-31s)"
  incoherent_scenes: "Ends on an unrelated outro shot instead of right after the payoff line. (at 27-30s)"
  garbled_text: "wrong/garbled repeated captions at the end (at 57.6s)"
  no_gameplay: "Typed as a game clip but shows only a browser error screen with no GTA 6 gameplay, and the title lacks the required 'GTA 6'."
  thumbnail: "The top half shows no facecam (0/8 face frames) in most frames, and the bottom is mostly a map/pause menu, not live gameplay. The thumbnail is a tinted menu frame."
  translation: "The caption track does not match the English speech: it is a French mistranslation or hallucination of the English audio, repeating 'désolé' where the speaker says something else. Captions must be re-"
  copyright_music: "Probable copyrighted song under most of the clip. The clip is under 60 s, so this is FIXABLE: trim to the part without the song or keep the song under about 20 s. The detector also fires on game score"
  profanity_text: "unmasked strong swear in title text must be masked as f**king (at TITLE)"
  other (169x, waiting to be distilled): "Slur spoken in the clip; safety rule treats slurs as automatic blocker. (at 31.4s)"
