# Rules learned from reviewer rejections (auto, regenerated on every FAIL; 29 Nov 22:53)
<!-- Written by pipeline/learn.py. Read by render_seam.py (titles/cuts) and all 3 reviewers. Do not hand-edit: change CLASSES in learn.py or LEARNED.md instead. -->

## Most common rejections first (383 rejected reviews so far)
- [REJECTED 134x] CUT: start where the setup begins and end only after the payoff lands on a finished sentence; never end on a menu, autosave or blur.
- [REJECTED 133x] TITLE/BANNER/CAPTION/PIN: events (crashes, chases, fights, glitches) are proven by the FRAMES; the transcript need not mention them (streamers react or talk about something else while it happens). The words only matter for quotes and when they contradict the claim. Never invent an event the frames don't show; if unsure, describe the streamer's reaction.
- [REJECTED 71x] LAYOUT: the top half must show the streamer's face in most frames; if no facecam is found, do not post the clip in the stacked style (blurred fill with no face = reject).
- [REJECTED 57x] GAMEPLAY: the bottom half must be live gameplay; cut out pause/map/settings menus, logo or title screens, loading and 'NO SIGNAL' screens, and never pick a moment that is mostly menus.
- [REJECTED 38x] NSFW (VISUAL only): never clip gameplay showing strip clubs, pole/lap dances, sex or bed scenes, nudity or thong/bikini close-ups. Words, innuendo and jokes are allowed (copyrighted songs are their own class).
- [REJECTED 37x] No game story spoilers (mission endings, deaths, final twist).
- [REJECTED 29x] DARK IS FINE (owner, 20 Nov): night driving, dim or tinted low-light gameplay/IRL footage is normal and never a reason to reject; only real black video counts (ffmpeg black_s > 3 s).
- [REJECTED 28x] ONE SCENE: the clip must be one continuous situation; no jumps between unrelated scenes, streamers or games.
- [REJECTED 19x] CAPTIONS: drop words with foreign-script or broken characters and whisper sound tags; if the speech is unclear, do not caption it.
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
  * p1795957410297 [postmortem] support 7 / counter 2 / 6 streamers: [SELECT] Drop any clip where the music detector or a reviewer hears a song, trailer track or music bed for more than 5 seconds, unless a recut removes it completely.
  * p1795957410298 [postmortem] support 28 / counter 6 / 15 streamers: [TITLE] Replace generic 'his reaction' banners with one visible action; claim reactions only when the facecam shows them, credit speech to the actual speaker, and add no unseen location details.
  * p1795957410299 [postmortem] support 20 / counter 2 / 13 streamers: [CAPTIONS] Re-transcribe unclear speech before burning captions, omit words that remain unintelligible, and drop the clip if its payoff line cannot be captioned accurately.
  * p1795965147300 [distill] support 24 / counter 3 / 11 streamers: HOOK: For physics/jank clips, start the cut about 3 s before the flip so the payoff is visible by 3.4 s of the clip.
  * p1795965795301 [postmortem] support 8 / counter 2 / 8 streamers: [CUT] Treat phone screens, blurred overlays and WASTED or black death screens like menus: trim them to under 2 seconds total, and start jank clips within 1.5 seconds before the glitch.
  * p1795965795302 [postmortem] support 8 / counter 0 / 7 streamers: [CAPTIONS] Burn no speech captions on jank (_jk) clips; on all other clips, remove looping phrases, cut-off fragments and gibberish words before rendering.
  * p1795965795303 [postmortem] support 16 / counter 4 / 9 streamers: [TITLE] On game clips, remove #irlfail and every IRL tag, confirm #gta6 after each retitle, and delete any banner object or action not visible or audible in the cut.
  * p1795968140304 [postmortem] support 9 / counter 0 / 5 streamers: [TITLE] Mask every swear in title, banner, description and pin, for example 'sh*t', or choose a clean quote instead.
  * p1795968140305 [postmortem] support 11 / counter 2 / 5 streamers: [TITLE] Match every pronoun and quote credit in title, banner, description and pin to the person actually seen or heard; when unsure, use neutral wording without attribution.
  * p1795968140306 [postmortem] support 1 / counter 0 / 1 streamers: [SELECT] Reject moments where singing or song-like music runs longer than 5 seconds, because it risks a copyright claim.
  * p1795982218307 [distill] support 7 / counter 0 / 4 streamers: Before upload, GAME, TYPE, tags and caption must match the frames; game clips need #gta6 in tags, and use 'they' unless the streamer's gender is visible.
  * p1795983084308 [postmortem] support 8 / counter 0 / 5 streamers: [CUT] End after the visible payoff on a finished sentence, keeping any FAILED, WASTED or map screen to 1 second maximum; if the cut cannot satisfy both, drop the clip.
  * p1795983084309 [postmortem] support 7 / counter 0 / 4 streamers: [TITLE] Set type 'game' and category GTA 6, never 'Just Chatting', whenever GTA 6 gameplay fills the bottom half, even if the joke is spoken.
  * p1795983084310 [postmortem] support 5 / counter 0 / 3 streamers: [CAPTIONS] Delete transcriber labels such as 'Unknown Language:', correct wrong homophones and game phrases from context ('shoot on sight', 'marked bills'), and verify caption timing against the audio
  * p1795983084311 [postmortem] support 5 / counter 0 / 4 streamers: [TITLE] Never infer a streamer's gender from their name or handle; use the name or 'they' unless the transcript or channel facts establish the pronoun.
  * p1795984603312 [distill] support 3 / counter 0 / 1 streamers: TAGS: every hashtag must match what the frames show; delete or change any event tag (e.g. #roadkill) that the visible footage contradicts.
  * p1795987014313 [postmortem] support 2 / counter 0 / 2 streamers: [CUT] Start on a sentence's first word and end only after the last sentence, reaction and visible outcome finish; trim any closing menu, and start jank clips within three seconds before the glitch.
  * p1795987014314 [postmortem] support 2 / counter 0 / 2 streamers: [CAPTIONS] Verify every burned caption against the audio, especially the first ten seconds; re-transcribe or remove misheard words and stray fragments, including words clipped by the cut boundary.
  * p1795987014315 [postmortem] support 2 / counter 0 / 2 streamers: [TITLE] Claim emotions, causes, idea authors or tags like 'speechless' and 'roadkill' only when frames and transcript prove them; never ask in title, banner or pin about an outcome the cut omits.
  * p1795987014316 [postmortem] support 1 / counter 0 / 1 streamers: [SELECT] For shots, jumps, bets or other attempts, require frames inside the planned cut to show the success or failure; never accept the transcript or an unconfirmed HUD claim as proof.

## Latest evidence (not read by the prompts)
  no_payoff: "The clip ends on a menu screen. Trim the last ~0.5-1 s so it ends on the payoff. (at 11.8s)"
  title_mismatch: "The caption credits chat with the plan, but Kai says he has his own idea and chat is silent. The upload text contradicts what the clip shows and says. (at CAPTION)"
  layout: "The streamer's face is not clearly visible in most frames, so the stacked layout does not show a readable reaction. Use the full-gameplay layout or a larger facecam crop. (at 0-32s)"
  menu_screen: "The clip ends on a menu screen. Trim the last ~0.5-1 s so it ends on the payoff. (at 11.8s)"
  nsfw: "A visible nude or partly nude figure is a safety blocker. If it is a shirtless male character this is allowed, but the frames must be checked and the clip re-cut from a later start or the figure remov"
  spoiler: "The clip shows a named story character's death during a mission. Character deaths are listed as big story spoilers, so this cannot be posted as is. Trim the death and the surrounding beat, or drop the"
  dark_night: "The chase is not shown in the frames. Retitle to what is visible, such as the white SUV switch and the man knocked down by the dark red SUV. (at TITLE)"
  incoherent_scenes: "The jank meme format has no speech captions. This stray filler line is unrelated to the crash and should be removed. (at 0.0s)"
  garbled_text: "This is garbled speech-to-text. The jank format has no speech captions, so the captions should be removed entirely. (at 3.4-14.1s)"
  no_gameplay: "Typed as a game clip but shows only a browser error screen with no GTA 6 gameplay, and the title lacks the required 'GTA 6'."
  thumbnail: "The top half shows no facecam (0/8 face frames) in most frames, and the bottom is mostly a map/pause menu, not live gameplay. The thumbnail is a tinted menu frame."
  translation: "The caption track does not match the English speech: it is a French mistranslation or hallucination of the English audio, repeating 'désolé' where the speaker says something else. Captions must be re-"
  copyright_music: "Probable copyrighted song under most of the clip. The clip is under 60 s, so this is FIXABLE: trim to the part without the song or keep the song under about 20 s. The detector also fires on game score"
  profanity_text: "unmasked strong swear in title text must be masked as f**king (at TITLE)"
  other (190x, waiting to be distilled): "The required #gta6 tag is missing and an incorrect IRL tag is used for a GTA 6 gameplay clip. (at TAGS)"
