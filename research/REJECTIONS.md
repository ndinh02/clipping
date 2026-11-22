# Rules learned from reviewer rejections (auto, regenerated on every FAIL; 21 Nov 19:23)
<!-- Written by pipeline/learn.py. Read by render_seam.py (titles/cuts) and all 3 reviewers. Do not hand-edit: change CLASSES in learn.py or LEARNED.md instead. -->

## Most common rejections first (272 rejected reviews so far)
- [REJECTED 104x] CUT: start where the setup begins and end only after the payoff lands on a finished sentence; never end on a menu, autosave or blur.
- [REJECTED 101x] TITLE/BANNER/CAPTION/PIN: events (crashes, chases, fights, glitches) are proven by the FRAMES; the transcript need not mention them (streamers react or talk about something else while it happens). The words only matter for quotes and when they contradict the claim. Never invent an event the frames don't show; if unsure, describe the streamer's reaction.
- [REJECTED 55x] LAYOUT: the top half must show the streamer's face in most frames; if no facecam is found, do not post the clip in the stacked style (blurred fill with no face = reject).
- [REJECTED 36x] GAMEPLAY: the bottom half must be live gameplay; cut out pause/map/settings menus, logo or title screens, loading and 'NO SIGNAL' screens, and never pick a moment that is mostly menus.
- [REJECTED 26x] DARK IS FINE (owner, 20 Nov): night driving, dim or tinted low-light gameplay/IRL footage is normal and never a reason to reject; only real black video counts (ffmpeg black_s > 3 s).
- [REJECTED 23x] NSFW (VISUAL only): never clip gameplay showing strip clubs, pole/lap dances, sex or bed scenes, nudity or thong/bikini close-ups. Words, innuendo, jokes and music are allowed.
- [REJECTED 23x] ONE SCENE: the clip must be one continuous situation; no jumps between unrelated scenes, streamers or games.
- [REJECTED 16x] CAPTIONS: drop words with foreign-script or broken characters and whisper sound tags; if the speech is unclear, do not caption it.
- [REJECTED 9x] Game streams need visible gameplay; talk-only or capture-card-off clips are not posted. Non-game streams (Just Chatting, IRL) need the real scene on screen, never a black or 'be right back' screen.
- [REJECTED 9x] THUMBNAIL quality is never a reason to reject (owner, 18 Nov 23:25): a blurred top half or a menu in the cover is fine; improve it in thumbs.py, but PASS the clip.
- [REJECTED 9x] No game story spoilers (mission endings, deaths, final twist).
- [REJECTED 6x] TRANSLATIONS: DE = full natural German (no English left, no Chinese characters); a shorter simple line beats a broken long one.

## New rules distilled from unusual rejections
- [NEW 19 Nov 16:15] SELF-HARM: reject clips where the streamer says anything about killing or harming himself, even as a joke, hyperbole or reaction to gameplay.
- [NEW 19 Nov 20:10] SLURS: reject any clip whose transcript or burned captions contain slurs or banned words (e.g. "nigga"); do not mask, bleep-edit, or ship it — re-cut to remove the line entirely.
- [NEW 20 Nov 17:40] TITLE: every game-stream clip title must contain the exact string "GTA 6"; before upload, search the title for "GTA 6" — if absent, rewrite the title or reject.
- [NEW 20 Nov 18:06] Before upload, copy the title into a text search for "GTA 6"; if the exact string is missing, rewrite the title — #gta6 in tags alone is not acceptable.

## Rule proposals (NOT active; enable with `learn.py enable ID` once the evidence holds)
  * p179523103265 [postmortem] support 13 / counter 7 / 5 streamers: [THUMB] The thumbnail headline must restate the actual quote or visible event inside the cut and must never contradict what the streamer says; if no honest headline fits, use no headline.
  * p179523103266 [postmortem] support 13 / counter 5 / 6 streamers: [SELECT] Do not render when the brief calls the payoff weak, chat-confirmed only or absent from the sampled frames, or when the game is unverified as GTA 6; treat score below moment_min as a hard drop
  * p179523111167 [distill] support 18 / counter 5 / 5 streamers: PAYOFF: the final seconds must show the payoff or hype moment itself on screen (not just aftermath or chat reaction); if the payoff falls outside the clip, re-cut or reject.
  * p179523314368 [distill] support 8 / counter 6 / 3 streamers: PAYOFF RULE: the payoff event named in the rejection (e.g. crash at 131.6s) must appear in the clip's frames; check the cited timestamp is inside start–end before submitting.
  * p179523409869 [distill] support 16 / counter 7 / 6 streamers: GAMEPLAY: cut out any stretch (e.g. 23–26s) where non-game content fills the bottom half for more than 2 seconds; recut so only live gameplay shows.
  * p179523632170 [distill] support 13 / counter 6 / 4 streamers: CUT FOR PAYOFF: within the clip, frames + transcript must show one clear moment a stranger understands (a crash, win, or punchline); if the audio rambles with no frame-proven event, reject.
  * p179523652071 [postmortem] support 9 / counter 4 / 4 streamers: [CUT] Cap every clip at 60 seconds, start at the setup, and end within 3 seconds after the payoff line; cut dead driving, parked cars, map and chat screens rather than keeping them for length.
  * p179523652072 [postmortem] support 8 / counter 3 / 4 streamers: [SELECT] Reject the moment if the transcript or on-screen game subtitles contain a slur, including in rap lyrics or song audio, and check the chosen thumbnail frame for bare skin or buttocks before re
  * p179523652073 [postmortem] support 13 / counter 6 / 5 streamers: [TITLE] Before final review, verify every noun and verb in title, banner and caption against the final cut's transcript and frames; if the payoff happens off-cut or only in chat, retitle to what is sh
  * p179523652074 [postmortem] support 8 / counter 5 / 5 streamers: [EDIT] Keep gameplay in the bottom half for the full clip; if more than 3 seconds of the bottom half is face-only or a full-screen overlay, cut that segment out or drop the clip.
  * p179523736575 [distill] support 9 / counter 5 / 5 streamers: Start every clip on live gameplay from the first frame — trim any talk-only or giveaway intro; the bottom half must never show non-game content (browser, phone, screen share) for more than 2 seconds.
  * p179523927976 [postmortem] support 7 / counter 4 / 5 streamers: [CUT] End the cut about 1.5 seconds after the payoff line finishes, on a completed sentence with the final caption ending in terminal punctuation; if the payoff is not in the recording, drop the clip.
  * p179523927977 [postmortem] support 6 / counter 5 / 3 streamers: [SELECT] Render only if the context-gate beat timestamp falls inside the cut window with the payoff before the final 3 seconds; keep clips to 20-75 seconds unless a discrete visible payoff justifies m
  * p179523927978 [postmortem] support 1 / counter 1 / 1 streamers: [CAPTIONS] Transcribe in the streamer's spoken language and burn only high-confidence words; if captions show non-English garble or an implausible misheard phrase, drop those words or render the clip 
  * p179523974279 [distill] support 1 / counter 0 / 1 streamers: STORY DEATH: any clip showing or implying a named character dying in a cutscene or story moment is a spoiler, even if titled or narrated as a mishap or fall — reject it.
  * p179524041580 [distill] support 1 / counter 2 / 1 streamers: CUT: the first frame must show live gameplay (not talking, menus, or walking to start); if live gameplay starts after 4s, recut so the clip begins there.
  * p179524975381 [postmortem] support 1 / counter 0 / 1 streamers: [CUT] End the cut 2-3 seconds after the payoff line finishes, on a complete sentence with live, unblurred gameplay below. If the payoff timestamp is past the cut, extend the cut to include it or drop 
  * p179524975382 [postmortem] support 1 / counter 0 / 1 streamers: [CUT] Keep clips to 90 seconds or less and build them around one payoff beat. Recut any 100s+ continuous stretch to the setup plus that single beat, or drop it.
  * p179524975383 [postmortem] support 0 / counter 0 / 0 streamers: [CAPTIONS] Transcribe in the streamer's spoken language and drop low-confidence words, mishearings and on-screen HUD text such as percentages. A caption must match what is audibly said at that moment.
  * p179524975384 [postmortem] support 3 / counter 0 / 3 streamers: [TITLE] Keep titles at 70 characters or fewer with a clear subject, and name only an outcome visible in the cut's frames. If the crash, kill or fail is not on screen, quote the line shown instead.

## Latest evidence (not read by the prompts)
  no_payoff: "Ends before the payoff; the story is setup-only with no fail or reaction to it. (at 66-72s)"
  title_mismatch: "Upload text describes an event that is outside the final cut, contradicting what the clip shows. (at CAPTION)"
  layout: "There is no real facecam/gameplay split. If this stays as talk footage, it needs a single-shot layout, not a stacked 50/50 with gameplay. (at 0-92s)"
  menu_screen: "The clip ends on a map or menu screen. Trim the end to finish on the streamer's line at about 20s, or on live gameplay. (at 20.5-22.8s)"
  dark_night: "Bottom half is very dark or near-black in several frames (including the red-tinted ones before the crash), so the action is not clearly visible throughout."
  nsfw: "Possible sexual or thong/bikini content. Verify at full resolution; if it is revealing, trim the clip before about 42s or recut so the figure is not on screen. (at 42.8-45.9s)"
  incoherent_scenes: "The cut opens on about 40 seconds of unrelated food and dialect banter before the actual story begins. The start should move to about 41s. (at 0-40s)"
  garbled_text: "No visible payoff: it's just continuous motorcycle riding while freestyling; the punchline depends on garbled UK slang lyrics strangers won't get."
  no_gameplay: "Typed as a game clip but shows only a browser error screen with no GTA 6 gameplay, and the title lacks the required 'GTA 6'."
  thumbnail: "The top half shows no facecam (0/8 face frames) in most frames, and the bottom is mostly a map/pause menu, not live gameplay. The thumbnail is a tinted menu frame."
  spoiler: "Possible big story spoiler (character death) for the game; can't verify whether he is a main character, needs spoiler check before posting. (at 14-18s)"
  translation: "The caption track does not match the English speech: it is a French mistranslation or hallucination of the English audio, repeating 'désolé' where the speaker says something else. Captions must be re-"
  other (100x, waiting to be distilled): "Wrong tag: this is a game stream, not IRL; also no game-name tag despite it plainly being a game. (at TAGS)"
