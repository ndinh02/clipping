# Rules learned from reviewer rejections (auto, regenerated on every FAIL; 03 Dec 19:21)
<!-- Written by pipeline/learn.py. Read by render_seam.py (titles/cuts) and all 3 reviewers. Do not hand-edit: change CLASSES in learn.py or LEARNED.md instead. -->

## Most common rejections first (422 rejected reviews so far)
- [REJECTED 154x] TITLE/BANNER/CAPTION/PIN: events (crashes, chases, fights, glitches) are proven by the FRAMES; the transcript need not mention them (streamers react or talk about something else while it happens). The words only matter for quotes and when they contradict the claim. Never invent an event the frames don't show; if unsure, describe the streamer's reaction.
- [REJECTED 147x] CUT: start where the setup begins and end only after the payoff lands on a finished sentence; never end on a menu, autosave or blur.
- [REJECTED 76x] LAYOUT: the top half must show the streamer's face in most frames; if no facecam is found, do not post the clip in the stacked style (blurred fill with no face = reject).
- [REJECTED 58x] GAMEPLAY: the bottom half must be live gameplay; cut out pause/map/settings menus, logo or title screens, loading and 'NO SIGNAL' screens, and never pick a moment that is mostly menus.
- [REJECTED 49x] No game story spoilers (mission endings, deaths, final twist).
- [REJECTED 43x] NSFW (VISUAL only): never clip gameplay showing strip clubs, pole/lap dances, sex or bed scenes, nudity or thong/bikini close-ups. Words, innuendo and jokes are allowed (copyrighted songs are their own class).
- [REJECTED 30x] DARK IS FINE (owner, 20 Nov): night driving, dim or tinted low-light gameplay/IRL footage is normal and never a reason to reject; only real black video counts (ffmpeg black_s > 3 s).
- [REJECTED 30x] ONE SCENE: the clip must be one continuous situation; no jumps between unrelated scenes, streamers or games.
- [REJECTED 20x] CAPTIONS: drop words with foreign-script or broken characters and whisper sound tags; if the speech is unclear, do not caption it.
- [REJECTED 10x] Game streams need visible gameplay; talk-only or capture-card-off clips are not posted. Non-game streams (Just Chatting, IRL) need the real scene on screen, never a black or 'be right back' screen.
- [REJECTED 9x] THUMBNAIL quality is never a reason to reject (owner, 18 Nov 23:25): a blurred top half or a menu in the cover is fine; improve it in thumbs.py, but PASS the clip.
- [REJECTED 4x] COPYRIGHTED MUSIC (24 Nov, Content ID blocked 3 Shorts worldwide): a recognizable song (in-game radio, the streamer's music) under most of the clip gets it blocked when the clip is long. Keep clips <= 58 s and cut away from stretches where a song with vocals plays; the song may be audible for ~20 s at most.
- [REJECTED 2x] SWEARS IN TEXT (24 Nov, a Short went 18+): never write fuck/shit/bitch unmasked in the TITLE, BANNER or thumbnail; mask as f**k (profanity.clean_text does it at render/upload).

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
  * p1796003474317 [distill] support 144 / counter 14 / 41 streamers: Setup not shown in the clip: a scolding about a character in water or on a boat needs the cause visible in-frame, or the payoff is unclear to strangers. Also end only after the reaction finishes its s
  * p1796008955318 [distill] support 23 / counter 6 / 13 streamers: Game-stream clips: TAGS must match the game and the clip's content only. Never use IRL or Just Chatting tags such as #irlfail. Check each tag before upload.
  * p1796015718319 [distill] support 94 / counter 8 / 37 streamers: Any color, vehicle model, or count written in TITLE, BANNER, CAPTION or PIN must match the frames; verify it on the exact frame before writing it.
  * p1796040078320 [distill] support 66 / counter 6 / 33 streamers: CUT: The clip must open where the premise is stated on screen, not mid-thought, and end within 2 s of the reaction line, with no dead screen between event and reaction.
  * p1796053062321 [distill] support 43 / counter 7 / 25 streamers: Flag any clip showing a mid-mission story beat (cutscene dialogue or plot reveal, not a clear ending, death or twist) for manual review before posting.
  * p1796108449322 [distill] support 5 / counter 0 / 4 streamers: Before upload, run ffprobe on each render; if there is no audio stream or the audio is silent, re-render with audio and do not post.
  * p1796177575323 [distill] support 11 / counter 2 / 9 streamers: Trim each clip's end to the last fully spoken word, and check that the final second has no black frame. Cut before any black tail.
  * p1796178926324 [distill] support 52 / counter 5 / 24 streamers: Every reaction (e.g. "Shit", "Ah") needs its trigger visible on screen within 3 s; if it has none, re-cut to a moment where it does or drop the clip.
  * p1796256944325 [distill] support 44 / counter 4 / 21 streamers: Quotes in TITLE or BANNER must appear word-for-word in the audible transcript of the cut; otherwise retitle from what is said or drop the quote.
  * p1796258822326 [distill] support 44 / counter 3 / 24 streamers: Clips need a visible event with setup and payoff inside the cut. If the opening 12 seconds are only walking or talk, start the cut at the event.
  * p1796259872327 [distill] support 43 / counter 3 / 23 streamers: CAPTION: never deny an event the frames or the streamer's speech show (e.g. "no collision" over a visible crash); check the caption against both before render.
  * p1796260984328 [distill] support 31 / counter 4 / 19 streamers: Clip must show a discrete visible event in its first 25 s that a stranger can see in the frames; if none, skip it. Title names only that event.
  * p1796261613329 [distill] support 21 / counter 2 / 16 streamers: TITLE: lead with the streamer's name and a verb matching his on-screen reaction, put "GTA 6" late, and never end the title with a " - Name" tail.
  * p1796262352330 [distill] support 16 / counter 3 / 11 streamers: Title and banner may name a game, mission, or content type only if live footage of it plays in the clip; otherwise drop the label.
  * p1796263065331 [distill] support 8 / counter 0 / 7 streamers: After rendering, confirm with ffprobe that the file has an audio stream; a silent render is never uploaded.
  * p1796264375332 [distill] support 9 / counter 1 / 6 streamers: Before cutting, run ffmpeg blackdetect on the full source. Any black run over 3 s means cut only the live gameplay segments, never render a clip containing it.
  * p1796269053333 [distill] support 12 / counter 2 / 8 streamers: Before writing a title or caption, check the frames. If the footage is not live game footage (a real room, a build, IRL), never name GTA 6, a game, a mission, or a character.
  * p1796277460334 [distill] support 0 / counter 0 / 0 streamers: Before writing metadata, read the game from the HUD or logo in frames; title, game field and hashtags must name that game only, never CS2 or another title.
  * p1796281137335 [distill] support 8 / counter 0 / 7 streamers: Quoted on-screen lines and titles must match what he actually says in the transcript near that timestamp; if the framing contradicts his words, rewrite it around the real line or the crash.
  * p1796321783336 [distill] support 1 / counter 0 / 1 streamers: TITLE: don't claim a reaction ("couldn't believe", "shocked", "mad") unless the frames show it; name the visible beat (robbery, getaway line), not vague "This".

## Latest evidence (not read by the prompts)
  title_mismatch: "The transcript clock and the on-screen subtitle disagree by about 17 seconds, so captions may be out of sync with the picture. (at 19.0s)"
  no_payoff: "The clip ends mid-sentence on an unfinished line instead of landing the payoff on a finished sentence. (at 6.5s)"
  layout: "Menu screens fill the bottom half for several seconds, and the facecam is partly covered at 8s. (at 2-4s, 8-11s)"
  menu_screen: "Menu screens fill the bottom half for several seconds, and the facecam is partly covered at 8s. (at 2-4s, 8-11s)"
  spoiler: "Visible chat text spoils the ending and character deaths of a GTA 6 story mission, which is a big story spoiler and not allowed. Crop the chat out or cut the clip before 11s. (at 11.4-12.8s)"
  nsfw: "This reads as a strip-club scene with sexualized framing of women, which is banned visual content. The text is clean, but the footage would fail the NSFW gate. (at 0-12s)"
  dark_night: "Real black video totals 13.9 s, which exceeds the 3 s limit. Dark gameplay is allowed, but these black stretches are not. (at 0-32s)"
  incoherent_scenes: "The sampled frames jump between unrelated scenes and do not show one continuous GTA 6 situation. (at 16-33s)"
  garbled_text: "The captions are whisper junk: a repeated phrase at fixed 30-second intervals over silence, not speech from the streamer. (at 0.1-90.2s)"
  no_gameplay: "The clip is typed as game but shows no GTA 6 gameplay. Game-stream clips need visible gameplay. (at TYPE)"
  thumbnail: "The top half shows no facecam (0/8 face frames) in most frames, and the bottom is mostly a map/pause menu, not live gameplay. The thumbnail is a tinted menu frame."
  copyright_music: "Song-like music covers most of a 13.4 s clip. It may be a recognizable track or the streamer's own music. Confirm it is instrumental background or cut it out, since this is a copyright risk for Conten"
  profanity_text: "An unmasked strong swear in the title is fixable by masking it as s**t. (at TITLE)"
  other (221x, waiting to be distilled): "'Couldn't Believe This' claims a reaction the frames do not prove, and 'This' is vague. Retitle to the visible beat, e.g. the Rococo Rich robbery or the 'I'm a hero' getaway line. (at TITLE)"
