# Rules learned from reviewer rejections (auto, regenerated on every FAIL; 31 Dec 05:37)
<!-- Written by pipeline/learn.py. Read by render_seam.py (titles/cuts) and all 3 reviewers. Do not hand-edit: change CLASSES in learn.py or LEARNED.md instead. -->

## Most common rejections first (481 rejected reviews so far)
- [REJECTED 184x] TITLE/BANNER/CAPTION/PIN: events (crashes, chases, fights, glitches) are proven by the FRAMES; the transcript need not mention them (streamers react or talk about something else while it happens). The words only matter for quotes and when they contradict the claim. Never invent an event the frames don't show; if unsure, describe the streamer's reaction.
- [REJECTED 163x] CUT: start where the setup begins and end only after the payoff lands on a finished sentence; never end on a menu, autosave or blur.
- [REJECTED 82x] LAYOUT: the top half must show the streamer's face in most frames; if no facecam is found, do not post the clip in the stacked style (blurred fill with no face = reject).
- [REJECTED 67x] GAMEPLAY: the bottom half must be live gameplay; cut out pause/map/settings menus, logo or title screens, loading and 'NO SIGNAL' screens, and never pick a moment that is mostly menus.
- [REJECTED 55x] No game story spoilers (mission endings, deaths, final twist).
- [REJECTED 50x] NSFW (VISUAL only): never clip gameplay showing strip clubs, pole/lap dances, sex or bed scenes, nudity or thong/bikini close-ups. Words, innuendo and jokes are allowed (copyrighted songs are their own class).
- [REJECTED 31x] DARK IS FINE (owner, 20 Nov): night driving, dim or tinted low-light gameplay/IRL footage is normal and never a reason to reject; only real black video counts (ffmpeg black_s > 3 s).
- [REJECTED 31x] ONE SCENE: the clip must be one continuous situation; no jumps between unrelated scenes, streamers or games.
- [REJECTED 23x] CAPTIONS: drop words with foreign-script or broken characters and whisper sound tags; if the speech is unclear, do not caption it.
- [REJECTED 10x] Game streams need visible gameplay; talk-only or capture-card-off clips are not posted. Non-game streams (Just Chatting, IRL) need the real scene on screen, never a black or 'be right back' screen.
- [REJECTED 9x] THUMBNAIL quality is never a reason to reject (owner, 18 Nov 23:25): a blurred top half or a menu in the cover is fine; improve it in thumbs.py, but PASS the clip.
- [REJECTED 4x] COPYRIGHTED MUSIC (24 Nov, Content ID blocked 3 Shorts worldwide): a recognizable song (in-game radio, the streamer's music) under most of the clip gets it blocked when the clip is long. Keep clips <= 58 s and cut away from stretches where a song with vocals plays; the song may be audible for ~20 s at most.
- [REJECTED 3x] SWEARS IN TEXT (24 Nov, a Short went 18+): never write fuck/shit/bitch unmasked in the TITLE, BANNER or thumbnail; mask as f**k (profanity.clean_text does it at render/upload).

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
  * p1797342453342 [distill] support 140 / counter 29 / 25 streamers: TAGS: every GTA 6 clip must include #gta6 and only tags that match what is on screen; never #IRL or Just Chatting tags on gameplay.
  * p1797343347343 [distill] support 127 / counter 49 / 23 streamers: Set the game field and every tag to the game visible on screen; a wrong game name or tag (e.g. #fortnite on GTA 6) gets rejected.
  * p1797346203344 [distill] support 145 / counter 49 / 24 streamers: Before writing any pronoun in TITLE, BANNER, PIN or CAPTION, confirm the streamer on camera's gender; match it or drop the pronoun.
  * p1797346837345 [distill] support 184 / counter 71 / 23 streamers: BANNER/TITLE/CAPTION: never use he/him or she/her for the streamer unless the facecam clearly matches it; otherwise drop the pronoun, e.g. 'the reaction 😭'.
  * p1797349241346 [distill] support 19 / counter 11 / 13 streamers: Any "possible sexual content" flag on low-res or unclear frames goes to a human frame check at full resolution; do not post or auto-reject it.
  * p1797350061347 [distill] support 132 / counter 54 / 24 streamers: Title and game label must name the game the frames show, and name the visible event, not a generic reaction like "insane."
  * p1797351394348 [distill] support 55 / counter 41 / 18 streamers: Any clip where a bed or intimate scene might be on screen must be held for a manual full-resolution frame check before posting, never posted on a guess.
  * p1797652272349 [distill] support 18 / counter 13 / 10 streamers: Easter_egg clips must keep the streamer's audio: confirm the render has an audio track and mean_volume_db above -40 before review.
  * p1797654600350 [distill] support 130 / counter 67 / 22 streamers: STANDALONE: the clip must show its own visible event or audible reaction a stranger can see; a payoff only in chat, or off-screen, means recut or drop.
  * p1797659632351 [distill] support 82 / counter 38 / 19 streamers: AUDIO: if the transcript has speech but the render is silent or has no audio stream, it's a render failure; re-encode and never post.
  * p1797707623352 [distill] support 46 / counter 25 / 15 streamers: TAGS: the GAME label and every hashtag must name the game visible in the frames; if the footage is GTA-style, use GTA 6, never another title.
  * p1797712763353 [distill] support 42 / counter 29 / 15 streamers: Game name in TITLE, TAGS and game field must match the game visible in frames (e.g. GTA 6, not Minecraft); fix all three together before upload, or reject.
  * p1797720467354 [distill] support 30 / counter 15 / 14 streamers: Before render, verify the footage matches the stated game and lane and that the claimed beat is visible at its timestamps; if not, re-cut or drop.
  * p1797823498355 [distill] support 22 / counter 12 / 10 streamers: DEAD SCREENS: cut out any frozen, black or white stretch over 3 s anywhere in the clip, including before the end card; if trimming breaks the story, re-cut it.
  * p1797998584356 [distill] support 16 / counter 12 / 10 streamers: Before rendering, check any frames showing skin or lingerie at full resolution; if underwear or nudity is visible or unclear, cut that span out.
  * p1798038248357 [distill] support 4 / counter 0 / 3 streamers: If two frame descriptions of the same clip disagree on nudity or clothing, hold it for human frame review and do not post until a person rules nudity out.
  * p1798124409358 [distill] support 15 / counter 19 / 9 streamers: Public tag, game label and title must all name the game visible in the clip; verify each against the frames before upload.
  * p1798141855359 [distill] support 17 / counter 17 / 8 streamers: Title and game hashtag must name the game the footage shows; check the source VOD and game name before upload, and fix both if they don't match.
  * p1798160953360 [distill] support 26 / counter 26 / 8 streamers: Title, game field and tags must name the game visible in the frames, and describe only the exact on-screen event, not a bigger claim. Check before upload.
  * p1798474395361 [distill] support 11 / counter 3 / 4 streamers: AUDIO: reject any clip with silent or unusable audio; before render, confirm the audio track has audible speech or sound across the whole clip.

## Latest evidence (not read by the prompts)
  title_mismatch: "The caption describes objects and crowd density that the frames do not show. Correct the object names and the crowd claim. (at CAPTION)"
  no_payoff: "The final sentence starts at 21.2s and likely runs past the 21.7s cut, so the punchline may be clipped mid-sentence. (at 20.8-21.7s)"
  layout: "If the bed frames are cleared, the cut should drop 16.9-19.0s so the clip runs from the facecam reaction to the payoff without the tangle. (at 16.9-19.0s)"
  menu_screen: "A full pause/weapon menu sits inside the payoff window. Trim or recut the menu frames out of the clip. (at ~10-13s)"
  spoiler: "The banner hints that Donnie may die. The frames show only a fire by a car and no death, so this is a mild hint at most, not a visible story spoiler. (at BANNER)"
  nsfw: "Visible bare buttocks and underwear close-ups in a pool or lounge setting fall under the visual NSFW rule (thong/bikini close-ups). Captions and speech are not the problem; the frames are. The image i"
  dark_night: "The title's claim that he swears contradicts what he says in the clip. Retitle to what is said, e.g. 'DarkViperAU Says He Can Handle Either Way in GTA 6'. (at TITLE)"
  incoherent_scenes: "Second unrelated scene breaks the single-situation rule. (at 28-32s)"
  garbled_text: "Wrong, garbled caption that does not match what the streamer says. Re-caption from the transcript with correct wording and timing. (at 0-7s)"
  no_gameplay: "The clip is typed as game but shows no GTA 6 gameplay. Game-stream clips need visible gameplay. (at TYPE)"
  thumbnail: "The top half shows no facecam (0/8 face frames) in most frames, and the bottom is mostly a map/pause menu, not live gameplay. The thumbnail is a tinted menu frame."
  copyright_music: "Song-like music covers most of a 13.4 s clip. It may be a recognizable track or the streamer's own music. Confirm it is instrumental background or cut it out, since this is a copyright risk for Conten"
  profanity_text: "An unmasked strong swear in the banner must be masked (for example 'f**k'). (at BANNER)"
  other (274x, waiting to be distilled): "Possible visible nudity or underwear close-up. Hold the clip and check these seconds at full resolution. If it is clothing, the FAIL can be cleared. (at 28.75s-31.9s)"
