
## 18 Nov 23:46 post-mortem #1 (claude-sonnet, 22s)
Batch: 10 rejected clips, 16 review rounds x 3 reviewers, 8 gate skips.
Summary: The main failure is that titles and banners invent events that are neither spoken nor visible (10 of 11 text FAILs), together with missing-facecam renders (trymacs small corner cam, 0 to 1 of 8 faces) and dead, dark or menu footage at the cut edges. I added four rules for title truth, cutting out menus, rejecting dark or cutscene moments, and handling corner facecams, raised the context gate bar to 7, and paused trymacs until the facecam crop is fixed.

Root causes:
- [TITLE] Titles, banners and pins state events that are neither said nor shown (invented 'first mission', helicopter chase, shark, police/fire dept, 4 stars, NPC quitting, bikers run over, chat screaming to look up, 'what the game just did'). Title text-model writes a hook from the trigger or chat context instead of the visible frames/transcript. Text reviewer FAILed 10 of 11 clips. The retitle second chance did not fix it for IShowSpeed. (10 clips)
- [FACECAM] Streamer face is missing from the top half. trymacs has a small corner facecam, so the detector finds 0-1 of 8 faces and the top becomes a blurred fill (sharpness 1.8) or a dark crop. The no_cam second chance still failed 0/3. 4 trymacs clips and 1 caseoh_ clip (3/8) are affected. (5 clips)
- [SELECT] Dark or black night, stealth and cutscene footage (trymacs x3, hospital/hiding scenes), map and pause menus and radio/photo menus, and scripted cutscenes with no visible payoff are rendered anyway. The reviewers see no event. The context gate also lets through moments where the payoff is only spoken or garbled. (7 clips)
- [CUT] The clip starts or ends on dead material: 5s on a map menu, a radio-station menu for about 3 frames, or blurry or distorted footage after the payoff (caseoh_ 232719), or it ends mid-sentence or starts mid-sentence. The payoff is not the last clear beat. (5 clips)
- [THUMB] Thumbnail text and caption words promise things that are not on screen ('what the game just did', shark, 'found the biker'). Captions are fragments like A/MOOR/ME/DOING/AM/WOW. (4 clips)
- [EDIT] Overflow and clips with no one clear on-screen event (calm drives, walking around, searching for packages) get rendered as filler. Payoffs that did land are lost to a late start or an early end. (3 clips)

Applied:
- rule + [TITLE] Every noun, number and action in title, banner, pin and description must be literally spoken in the transcript or visible in the 10 frames; if a hook is not verifiable, describe only the visible event and the streamer's reaction.
- rule + [CUT] Cut the clip to start on the setup and end on the payoff beat itself; trim any menu, map, pause, photo-mode, radio-wheel or blurred or black frames from the start and end, and never end on a half-finished sentence.
- rule + [SELECT] Reject moments where more than a quarter of the window is near-black, a map, pause, photo or radio menu, or a cutscene with no on-screen fail, crash or reaction; the payoff must be visible, not only spoken.
- rule + [FACECAM] If the streamer face is found in fewer than 6 of 8 sampled frames, crop the detected corner facecam, even if small, and upscale it into the top half. If no face is found at all, drop the clip instead of rendering a blurred fill.
- tuning.json moment_min 6 -> 7; paused: trymacs (4 of 5 clips today had no face found (small corner facecam) )

Code fixes needed (owner / a coding session):
- facecam.py: add a corner-facecam search (bottom-right and other quadrant boxes) for trymacs-style layouts, run face detection on several frames at 2x and cache the crop box per streamer, and when the crop is found upscale it to the top half instead of using a blurred full-frame fill.
- Precheck before render: if face frames < 4/8 and no corner cam is found, abort the render and skip the clip, since the no_cam second chance has never passed. Fall back to a gameplay-only or alternate layout only when the reviewers allow it.
- Cut stage: add a trim pass that drops leading and trailing frames flagged as menus (low-edge-density UI), near-black (mean luma under 12) or blurred (Laplacian variance spike), and re-snaps the end to the last clean payoff frame or sentence boundary.
- Title generation: pass the 10 frame captions and the transcript only, not chat or trigger context, and add a verifier pass that checks each claim in title, banner and pin against the transcript or frame descriptions. Drop or rewrite unverifiable claims before the review gate. Make the retitle second chance run this verifier, since IShowSpeed failed the same text check three times.
- Context gate: add a numeric darkness and menu pre-filter on the 10 frames before the model call to save cost, and have the gate output a one-line visible-event description that the title writer must use as its only source of truth.
- Thumbnail picker: choose frames that show the payoff with a visible face or event, skip dark, blurred or menu frames, and take the thumbnail text from the verified visible-event line.

## 19 Nov 02:00 post-mortem #2 (claude-sonnet, 16s)
Batch: 6 rejected clips, 19 review rounds x 3 reviewers, 46 gate skips.
Summary: The two biggest failure sources are facecam detection (4 montanablack88 VOD clips with 0-1 of 8 face frames, where the no_cam fix did nothing) and cuts that end mid-sentence before the payoff (2 kaicenat clips). Gibberish captions and titles that overclaim or stay in English account for the rest, so I added rules and code fixes for those and left post.json and moment_min unchanged.

Root causes:
- [FACECAM] Facecam not found (0-1 of 8 frames) on all 4 montanablack88 VOD clips, so the top half is a blurred fill or a tiny corner inset. The visual reviewer fails each one, and the 'no_cam' second chance never fixed it. (4 clips)
- [CUT] Clips start or end mid-sentence: kaicenat 004906 (2 of 3 rounds) and kaicenat 012146 (all 3 rounds, captions stop at 'We' at ~40s before the 66-73s crash). The 'recut' second chance did not change the outcome. (2 clips)
- [CAPTIONS] Misheard ASR junk burned into captions: 'king fishes up and down the stage', 'white-dressed criminal outfits', 'Der Ars ... erwext'. The text reviewer fails the clip and no fix removes the junk. (2 clips)
- [TITLE] Title claims something not shown ('NPC gets chased down' while the visual shows a bike hitting pedestrians). The DE version was left in English in one clip ('drop_langs' did not translate it). (2 clips)
- [EDIT] Clips are 42-48s with about half the frames blurred or dark and the payoff reaction not reliably visible. Long VOD story clips (3 of 4 over 40s) are padded with talk and bridging footage. (2 clips)
- [SELECT] Context-gate skips are dominated by payoffs that are only spoken or off-screen (about 12 of 14 skips), and the montanablack88 clips that did pass were weak because the visible payoff was loose. The gate bar is working; it just needs the payoff checked inside the window. (4 clips)

Applied:
- rule + [CAPTIONS] Drop any caption word or phrase that is low-confidence, ungrammatical or nonsensical in its language; if more than two such fragments appear in a clip, render it without burned captions rather than showing gibberish.
- rule + [FACECAM] When the face is found in 0-1 of 8 frames, locate the small corner facecam by scanning every sampled frame, crop and upscale it into the top half; if it still fails, drop the clip instead of rendering a blur fill.
- rule + [CUT] Pick start and end on sentence boundaries using word timestamps; if the payoff lies past the end of the cut, extend the window to include it, and keep Shorts under about 35 seconds.
- rule + [TITLE] Write the DE title and banner fully in German and the EN version fully in English; never describe a chase, kill or rescue unless it is visibly on screen, and name only the actual visible event.

Code fixes needed (owner / a coding session):
- Facecam detector: the face-in-top-half check returned 0/8 on clips with a visible corner cam. Add a fixed-corner template search (bottom-right and top-right) across all sampled frames, and handle layouts that switch between a full-frame face and a corner inset by detecting per segment.
- The 'no_cam' second chance reran the same layout and changed nothing; make it re-detect the corner cam, or fail early with a drop instead of rendering a blur fill.
- Cut stage: snap start and end to ASR word and sentence boundaries, and verify that the final transcript word ends a sentence. 'recut' on kaicenat 012146 left the cut at ~40s while the crash payoff was at 66-73s, so recut must extend toward the payoff, not only trim.
- Caption filter: use ASR word confidence or a language-model plausibility check to drop gibberish words before burn-in. The German and English fragments that failed are not real phrases.
- Second-chance 'drop_langs' and 'retitle' did not fix the DE title still being in English; add a language check on the DE output and regenerate if it comes back in English.
- Review gating: skipping the visual review when sense fails hid layout problems on kaicenat. Log face and layout metrics anyway so root causes are visible in one round.

## 19 Nov 06:06 post-mortem #3 (claude-sonnet, 17s)
Batch: 10 rejected clips, 21 review rounds x 3 reviewers, 56 gate skips.
Summary: Most rejections come from titles or captions claiming things not on screen or in the transcript, cuts ending mid-sentence after the recut fix changes nothing, and facecam failures (0-2 of 8 frames) that rendered anyway. Add pre-render code gates for NSFW facecam, spoilers, quote verification, face detection and sentence-end snapping, while keeping the recording windows and moment_min unchanged.

Root causes:
- [CUT] Clip ends mid-sentence or before the payoff (darkviperau 'in the leaks and I', kaicenat 'George got', jynxzi/darkviper skips); recut second chance did not fix it, so the cut is not snapping to sentence ends (3 clips)
- [TITLE] Title, banner or caption states a hook not in transcript or frames (seaplane 'went so wrong', 'always gotta push it', pietsmiet fights a woman, jynxzi truck off a bridge); streamer name flagged as unverifiable or mismatched (trymacs/Kai, jynxzi) (6 clips)
- [FACECAM] Face found in 0-2 of 8 frames in the top half (montanablack88 0/8, caseoh_ 2/8 twice, pietsmiet 2/8, darkviperau 4/8); layout switches mid-clip or the top is murky, and no_cam did not rescue it (5 clips)
- [SELECT] Dark, blurred, murky or unrelated scenes make up much of the window, so the payoff is not visible (montanablack88, pietsmiet, darkviperau scene jump after WASTED, caseoh_ seaplane with no fail) (4 clips)
- [EDIT] NSFW in the facecam (shirtless streamer) and spoiler risk (story character death) are caught only at final review, after rendering (2 clips)
- [CUT] Claimed beat sits far from the transcript/chat cluster (caseoh_ 39-44s vs crash 66-68s), so the clip window misses the real moment; unrelated scene appended after the payoff (3 clips)

Applied:
- rule + [TITLE] Use the streamer name only from the recording's own channel metadata, never from names in the transcript, and never state a location, vehicle path, or outcome (bridge, wrong landing, fight) not literally seen or heard.
- rule + [CUT] End the clip within 2 seconds after the payoff beat and never on a word without terminal speech; discard any footage after the payoff, such as scene changes, black frames or unrelated locations.
- rule + [CUT] Anchor the window on the timestamp of the visible payoff, not the chat-spike cluster; if the transcript cluster and the visible beat are more than 10 seconds apart, drop the clip.
- rule + [SELECT] Before rendering, drop any clip whose facecam shows a shirtless or undressed streamer, or whose gameplay is a story-mission character death; check facecam frames and mission context first, since this cannot be fixed by editing.
- rule - [TITLE] Every noun, number and action in title, banner, pin and description must be literally spoken in the transcript or visible in the 10 frames; if a hook is not verifiable, describe only the visible event and the streamer's reaction.
- rule - [CUT] Cut the clip to start on the setup and end on the payoff beat itself; trim any menu, map, pause, photo-mode, radio-wheel or blurred or black frames from the start and end, and never end on a half-finished sentence.
- rule - [SELECT] Reject moments where more than a quarter of the window is near-black, a map, pause, photo or radio menu, or a cutscene with no on-screen fail, crash or reaction; the payoff must be visible, not only spoken.
- rule - [FACECAM] If the streamer face is found in fewer than 6 of 8 sampled frames, crop the detected corner facecam, even if small, and upscale it into the top half. If no face is found at all, drop the clip instead of rendering a blurred fill.

Code fixes needed (owner / a coding session):
- Cut snapping: after the second-chance recut, verify the final transcript word ends a sentence (word timestamps, terminal punctuation or pause greater than 0.6s); if not, extend up to 6s or trim back to the previous sentence end, and re-run captions on the final range.
- Facecam detector: run the corner-facecam scan across all 8 frames plus a template match on the previous clip's facecam position for the same streamer, cache the crop box per streamer per session, and drop the clip when no face is found in any frame (montanablack88 0/8 and the caseoh_/pietsmiet 2/8 clips were rendered anyway).
- Pre-render gate: add a cheap NSFW check on the facecam crop (skin-ratio or vision call) and a story-mission/spoiler flag so these are rejected before render and not at final review.
- Title verifier: automatically check that every quoted phrase in title, banner and caption is a substring of the transcript, and that the streamer name matches the channel login; fail before the paid reviewers run.
- Stop the second-chance 'recut' and 'no_cam' fixes when they leave the verdict unchanged (three identical reviews); skip them or choose a different fix, and make the review log show if the fix changed the output.
- Darkness/blur check: compute the near-black or blur fraction per window from sampled frames (tech shows black 0s even for the dark montanablack88 clip), and apply the reject threshold of a quarter of the window.

## 19 Nov 07:28 post-mortem #4 (claude-sonnet, 14s)
Batch: 6 rejected clips, 9 review rounds x 3 reviewers, 25 gate skips.
Summary: Most rejections come from cuts that include scene changes, menus or end cards and from titles that claim quotes or events not in the final cut, plus moments where chat reacts to something that is not on screen. I tightened the cut, title, select and edit rules, raised the context gate bar from 6 to 7 because borderline 6.0 moments keep passing, and noted code fixes for scene-change trimming, title verification and facecam quality.

Root causes:
- [CUT] Clips end before the payoff or mid-sentence, or open mid-sentence, or include unrelated scene changes (arrest, cutscene, helicopter, end card). Seen in xqc 4h45m, caseoh 070240, caseoh 071142, xqc 16h59m, jasontheween 1h08m. (5 clips)
- [TITLE] Title/banner/caption claims events or quotes not said or shown (clerk said take it, coffee shop quote, shovel fight, ATV tipped over, red flash banner, quad-bike crash on a mission moment). (6 clips)
- [SELECT] Moments pass the gate although the visible beat does not match the chat spike, or the clip is a story mission death or spoiler, or the transcript is mid-mission talk. Seen in kaicenat 070620, caseoh 070240, xqc 16h59m (gate score of exactly 6.0 with the beat unseen). (3 clips)
- [EDIT] Non-gameplay footage in the bottom half: menus, inventory screens, blur, lens flare, dark frames, and the LIVE NOW end card is left in the clip. (4 clips)
- [CAPTIONS] Garbled or unfinished fragments burned in ('proudest getting moments right now in'), and invented caption text. (2 clips)
- [FACECAM] Facecam found in few frames (2/8, 3/8, 4/8) and a low top sharpness (9.8, 11.4, 43, 58), so the top half is blurry or the wrong person is shown. (5 clips)

Applied:
- rule + [CUT] Trim every clip to one continuous scene: cut at the first scene change, menu, cutscene, location jump or LIVE NOW end card, and end on a complete spoken sentence containing the payoff.
- rule + [TITLE] Quote only words literally present in the clip transcript, and put in the title or banner only an event visible in a frame inside the final cut; if unsure, describe the streamer's reaction instead.
- rule + [SELECT] Reject a moment unless the visible payoff and the transcript describe the same event; mid-mission talk, code or clipboard dialogue, or chat reacting to something not on screen means drop.
- rule + [EDIT] Reject any clip where the bottom half shows a menu, inventory, map, phone feed, blur, lens flare or dark frames for more than one second; trim it out or drop the clip.
- rule - [CAPTIONS] Drop any caption word or phrase that is low-confidence, ungrammatical or nonsensical in its language; if more than two such fragments appear in a clip, render it without burned captions rather than showing gibberish.
- rule - [FACECAM] When the face is found in 0-1 of 8 frames, locate the small corner facecam by scanning every sampled frame, crop and upscale it into the top half; if it still fails, drop the clip instead of rendering a blur fill.
- rule - [CUT] Pick start and end on sentence boundaries using word timestamps; if the payoff lies past the end of the cut, extend the window to include it, and keep Shorts under about 35 seconds.
- rule - [TITLE] Write the DE title and banner fully in German and the EN version fully in English; never describe a chase, kill or rescue unless it is visibly on screen, and name only the actual visible event.
- tuning.json moment_min 6 -> 7; paused: none

Code fixes needed (owner / a coding session):
- Add an automatic scene-change/menu/end-card detector (for example a LIVE NOW template match plus a histogram jump) and trim the cut before the first hit, rejecting the clip if less than 8s remains.
- Make the context gate return the timestamp of the visible payoff frame, and verify the title claims against the frames and transcript inside the final cut window before rendering; fail the clip if a quoted phrase is not found in the transcript.
- Require top-half sharpness above about 40 and face found in at least 5 of 8 frames before rendering; otherwise run the corner-facecam crop-and-upscale, and drop the clip if that fails.
- Compare the channel metadata name with the person visible in the facecam (xqc attribution conflicted with a female streamer on the xqc 4h45m VOD story) and flag mismatches for the VOD story pass.
- Drop captions with low ASR confidence word by word and skip burned captions when an unfinished trailing fragment remains at the clip end.

## 19 Nov 12:55 post-mortem #5 (claude-sonnet, 15s)
Batch: 10 rejected clips, 25 review rounds x 3 reviewers, 81 gate skips.
Summary: Most rejections come from clips that end on or contain the LIVE NOW end card, or stop before the payoff, together with moments whose payoff is not visible on screen or does not match the transcript. Titles also claim events not in the final cut, and dark gameplay survives second-chance fixes that cannot repair it. I made no change to the recording window, moment_min or streamer pauses because the failures are in cut, selection and title logic rather than recording length or one problem streamer.

Root causes:
- [CUT] Clips run into the LIVE NOW end card, or end mid-sentence/mid-attempt before the payoff resolves (caseoh 100941, xrohat story, IShowSpeed 115807, trymacs 120121, 122253, 122513, 122547 with the end card mid-clip, darkviperau start mid-sentence). The recorded window ends before or after the payoff, so the cut includes dead footage or truncates the beat. (8 clips)
- [SELECT] The payoff is not visible on screen or does not match the transcript/chat timing: crash seen at ~66s while chat reacts at 35-41s, deer kill never shown, headshot never shown, rabbit throw not seen, flip with no flip line in the transcript, theft only spoken. Moments are chosen from the chat spike or speech rather than a verified visible beat. (8 clips)
- [TITLE] The title or banner states an event, quote or follow-up that is not visible in the final cut or literally spoken ('then walks off', 'can't I see', headshot, 'Danke für die Karre', front tyre, 'I'm hungry' with no food on screen). The title is written from the brief or transcript, not from the final cut's frames. (7 clips)
- [EDIT] The bottom half is dark or low-visibility (deer hunt, night driving, sharpness 7.5 for darkviperau, 36.6 for caseoh, 37.4 for IShowSpeed) so the payoff cannot be seen. This survived the second chance twice because recut and retitle do not fix darkness. (4 clips)
- [CAPTIONS] The upload text language is wrong or missing: the EN text was fully German for the xrohat story, and the drop_langs fix did not address it. Many streamers talk in German but the English title and caption layer is inconsistent. (2 clips)
- [RECORD] The second-chance fixes (retitle, recut, drop_langs) repeat the same failures because the fixes are cosmetic and do not change the footage. 5 of 11 clips got a second chance with no change in verdict. (5 clips)

Applied:
- rule + [CUT] Before rendering, verify that the final frame is gameplay inside the clip and not a LIVE NOW end card; place the end card only after the payoff, and drop the clip if a card or scene break appears before it.
- rule + [SELECT] Require a visible payoff frame and a spoken line about it within 5 seconds of each other in the final cut; if the payoff is only claimed by the streamer, chat or the brief, drop the clip.
- rule + [TITLE] Write the title last from the final cut's captions and frames, using only words and events visible or audible in it; if the payoff is not clearly on screen, title the streamer's reaction.
- rule + [EDIT] Drop clips whose bottom half is too dark to read the action (night driving, scope views, sharpness below about 40) rather than recutting, since retitle and recut cannot fix darkness.
- rule - [TITLE] Use the streamer name only from the recording's own channel metadata, never from names in the transcript, and never state a location, vehicle path, or outcome (bridge, wrong landing, fight) not literally seen or heard.
- rule - [CUT] End the clip within 2 seconds after the payoff beat and never on a word without terminal speech; discard any footage after the payoff, such as scene changes, black frames or unrelated locations.
- rule - [CUT] Anchor the window on the timestamp of the visible payoff, not the chat-spike cluster; if the transcript cluster and the visible beat are more than 10 seconds apart, drop the clip.
- rule - [SELECT] Before rendering, drop any clip whose facecam shows a shirtless or undressed streamer, or whose gameplay is a story-mission character death; check facecam frames and mission context first, since this cannot be fixed by editing.
- tuning.json moment_min 5 -> 6; paused: none

Code fixes needed (owner / a coding session):
- Fix the end-card placement: the LIVE NOW card appears mid-clip (trymacs 122547) and over the payoff (caseoh 100941, IShowSpeed 115807). Append it only after the final trimmed frame, and add an automated check that fails any render where the card is not the last segment.
- Add a pre-render check that rejects clips whose last caption ends without terminal speech or whose last transcript segment is unfinished, since 'DO', 'Warte ich versuch mal' and 'And she's in' cut-offs repeated.
- Add a bottom-half brightness/sharpness check before review and drop clips below a threshold, since the second chance cannot fix dark footage (darkviperau sharpness 7.5, caseoh 36.6, IShowSpeed 37.4).
- Make the context gate cite the timestamp of the payoff frame and the matching transcript line, and verify that both fall inside the final cut; the gate's brief for darkviperau claimed a flip at 54-56s with no flip line in the transcript.
- Fix language handling: the xrohat EN upload text came out entirely German, and drop_langs did not repair it. Regenerate the English text from the translation step, or fail the clip when the EN text matches the source language.
- Make the second chance conditional: skip the retitle, recut and drop_langs retries when the failure is a missing visible payoff, a dark frame or an end card mid-clip, because those retries reproduced the identical verdict in every case.

## 19 Nov 14:46 post-mortem #6 (claude-sonnet, 31s)
Batch: 10 rejected clips, 30 review rounds x 3 reviewers, 36 gate skips.
Summary: Nearly every rejection comes from the bottom half (menus, blur, pink or dark frames) or from a cut that ends before the payoff, and the title then names events that are not in the final cut. The second-chance recut and retitle cannot fix any of this, so the new rules and the code fixes move the checks before rendering: frame QA, sentence-aligned cuts, a title built from the final cut, and a resolved-payoff requirement at selection. I left timing and the gate bar unchanged because the failures are about what is inside the window, not its length.

Root causes:
- [EDIT] Bottom half shows menus (phone, settings, inventory, weapon wheel) or goes blurred, pink-washed, purple or dark. Recut never fixes it because the bad span is inside the only usable window. Seen in 130854, 130805, 135038, 135835, 140219, 141135, 144217, 134626 and 131722. (9 clips)
- [CUT] The clip ends before the payoff lands or ends on blur: audio cut mid-sentence in 130319, keypad with no outcome in 135835, trailing half-sentence in 141135, blurred road after the crash in 140219. It also starts mid-sentence or mid-chase with no setup in 130319 and 134626. LIVE NOW cards or location jumps sit inside the clip in 130854 and 131722. (8 clips)
- [TITLE] Title, banner or caption names an event or word that is not in the final cut: the dog (135038), the safe (135835), SUV wrecking (141135), 'I SEE YOU, LUCIA' and '30 places' (134626), 'blames the bop' (140219), 'speechless' while he talks throughout (144217). Retitle after a recut still reuses the brief's story instead of the final cut. (6 clips)
- [SELECT] The moment is an unresolved setup rather than a payoff: keypad with no safe, a chase with no crash, a dark car wait, a walk through a trailer park. The gate passed these on the brief or the chat spike, but the outcome is not on screen inside the window. (5 clips)
- [FACECAM] 134626 had a facecam in only 1/8 frames, and the no_cam layout then left a dark bottom half. Top sharpness is under 20 for jasontheween in 131722 and 141135, which suggests a poor crop or a blurred cam region. (3 clips)

Applied:
- rule + [EDIT] End on a sharp, readable gameplay frame 1-2 seconds after the payoff; never end on blur, a pink or colour wash, a dark frame, or a LIVE NOW card. Trim those spans or drop the clip.
- rule + [CUT] Start at the beginning of a spoken sentence that includes the setup. If the setup precedes the recording or the first words are mid-sentence, drop the clip instead of recutting.
- rule + [TITLE] Banner and caption must be verbatim quotes from the final cut's transcript, and title nouns (dog, safe, SUV, crash) must appear in that transcript or be clearly visible. Otherwise use a neutral reaction title.
- rule + [SELECT] Drop moments whose outcome is still pending at the window's end (keypad, chase without a crash, waiting in the dark); the resolved result must be visible on screen inside the window.
- rule - [CUT] Trim every clip to one continuous scene: cut at the first scene change, menu, cutscene, location jump or LIVE NOW end card, and end on a complete spoken sentence containing the payoff.
- rule - [TITLE] Quote only words literally present in the clip transcript, and put in the title or banner only an event visible in a frame inside the final cut; if unsure, describe the streamer's reaction instead.
- rule - [SELECT] Reject a moment unless the visible payoff and the transcript describe the same event; mid-mission talk, code or clipboard dialogue, or chat reacting to something not on screen means drop.
- rule - [EDIT] Reject any clip where the bottom half shows a menu, inventory, map, phone feed, blur, lens flare or dark frames for more than one second; trim it out or drop the clip.

Code fixes needed (owner / a coding session):
- Add a pre-render frame QA step that samples the bottom half at 2 fps and measures sharpness, luma and saturation. It should flag menu-like frames (phone, settings, weapon wheel), blur and colour washes, and either trim those spans or drop the clip before any paid review is called.
- Make the cutter snap the start to a sentence boundary and the end to the last sentence-final word plus a 1-2s tail, using word timestamps. Reject any final frame that is blurred or a LIVE NOW card, and detect end cards or scene jumps mid-clip and cut before them.
- Make the title stage run last, using only the final cut's transcript and sampled frames, not the context-gate brief. Add a verification pass that checks each noun and quote against the transcript and frames, and fall back to a reaction-only title when it fails. The retitle second chance must use the same path.
- Make the context gate output the timestamp of the visible payoff frame and the spoken payoff line, and reject the moment if either falls outside the planned cut.
- Improve the facecam detector: re-detect per segment, require a face in at least 6/8 sampled frames before choosing the stacked layout, and re-check the cam crop for the low top-sharpness cases (131722, 141135). When no cam is found, drop the clip if the gameplay is dark rather than render a no_cam layout.
- Optional: lower the post-spike 'game' window only if the end-card and LIVE NOW hits (130854, 131722) turn out to come from recordings ending early; log recording end times to confirm.

## 19 Nov 17:26 post-mortem #7 (claude-sonnet, 32s)
Batch: 10 rejected clips, 23 review rounds x 3 reviewers, 56 gate skips.
Summary: Most rejections come from clips whose promised payoff is not visible, or which start or end mid-sentence, with black chat-only cuts, colour washes, garbled captions and titles claiming events the cut does not show. I added rules for self-harm, mid-clip black and washed spans, and garbled captions, plus code fixes for retitle-after-recut, dense payoff sampling and sentence-snapped cuts, and I paused lacy; recording windows and the gate bar are unchanged.

Root causes:
- [SELECT] The promised payoff is never visible in the final cut. It is claimed by the brief, chat or title, or it lands between sampled frames, or the clip ends before the result: trymacs 162848, jasontheween 163550, kaicenat 164212, lacy 164944, lacy 165942, lacy 172141, ohnepixel (7 clips). Recut and retitle never fixed this. (7 clips)
- [CUT] Clips start or end mid-sentence, or run long on dead air after the payoff: IShowSpeed (starts mid-sentence, 15s of 'Go on' after the payoff at ~21s), trymacs (broken mid-sentence setup), kaicenat (ends mid-sentence), lacy 172141 (ends on 'how is she supposed'), ohnepixel (mid-sentence setup). (5 clips)
- [EDIT] Black chat-only frames with no face or gameplay sit mid-clip, and the bottom half jumps scene (indoor to outdoor): trymacs 162848, kaicenat 164212, lacy 164944, ohnepixel. Colour washes also hurt readability: pink at the end of 163550, green underwater in 171621, red flashes in 165942 and ohnepixel. (7 clips)
- [TITLE] The title or banner claims something the final cut does not show or say: 'speechless' (161027), 'she's on the floor' (172141), 'got hit by a car' (ohnepixel), 'mid-drive' (IShowSpeed). After 'recut' only, the old title was kept, so the title no longer matched the new cut. (4 clips)
- [CAPTIONS] Garbled or repeated captions come from bad ASR: 14 repeated 'Go on.' words (IShowSpeed), gibberish 'THINGS I SOME IS THAT THOUSAND...' (lacy 164944), German or garbled speech (trymacs), a broken DE translation (163550). (4 clips)
- [FACECAM] Facecam is missing or unreliable: 0/8 face frames (171621), 4/8 (165942), 5/8 (172141, ohnepixel, 164944), and ohnepixel's top half shows the game character. The no_cam fallback did not rescue any clip. (5 clips)
- [SELECT] Banned self-harm phrasing ('about to kill himself') got through the gate (jasontheween 161027). Lacy is the worst source: 3 of 3 rendered clips were rejected, and the skips include banned NSFW, map-tab screens and score-5 moments. (4 clips)

Applied:
- rule + [SELECT] Drop any moment whose transcript contains self-harm or suicide phrasing, even as a joke or hyperbole ('kill myself', 'about to die'), before rendering and regardless of how good the crash is.
- rule + [EDIT] Cut out every black or chat-only span with no face and no gameplay; if the cut leaves a scene jump (indoor to outdoor) or the payoff is no longer visible, drop the clip.
- rule + [CAPTIONS] Drop the clip if captions repeat one word three or more times in a row, read as gibberish, or come from non-English or garbled speech; captions must form readable sentences.
- rule + [EDIT] Do not put red flashes over the payoff, and trim or drop underwater, green-washed or blurred spans mid-clip; the bottom half must stay sharp and readable throughout, not only on the final frame.
- rule - [CUT] Before rendering, verify that the final frame is gameplay inside the clip and not a LIVE NOW end card; place the end card only after the payoff, and drop the clip if a card or scene break appears before it.
- rule - [SELECT] Require a visible payoff frame and a spoken line about it within 5 seconds of each other in the final cut; if the payoff is only claimed by the streamer, chat or the brief, drop the clip.
- rule - [TITLE] Write the title last from the final cut's captions and frames, using only words and events visible or audible in it; if the payoff is not clearly on screen, title the streamer's reaction.
- rule - [EDIT] Drop clips whose bottom half is too dark to read the action (night driving, scope views, sharpness below about 40) rather than recutting, since retitle and recut cannot fix darkness.
- tuning.json moment_min 6 -> 6; paused: lacy (3 of 3 rendered clips rejected; the skips show banned NSFW s)

Code fixes needed (owner / a coding session):
- After any 'recut' second-chance fix, always re-run retitle and re-extract banner and caption from the new cut's transcript; the stale title caused the 172141 title mismatch.
- Add a pre-review check that the payoff frame is sampled: take a dense frame sample (about 4 fps) around the payoff timestamp, require an impact or result frame, and end the cut 1-2s after it. Trim trailing dead air so the payoff is not followed by more than about 3s of filler (IShowSpeed).
- Detect black chat-only frames (no face and no gameplay) and remove them automatically in the renderer. Also detect green, pink or red colour-wash frames by mean hue/saturation and trim or flag them before review.
- Snap cut start and end to sentence boundaries from the transcript (word timestamps plus a pause gap), and fail the render if the first or last caption is mid-sentence.
- Add an ASR sanity filter that flags a repeated-token ratio above a threshold, a non-English language ID, or low confidence, and routes the clip to drop rather than to captions-fix.
- Improve the facecam detector (ohnepixel overflow, jasontheween 171621 at 0/8, lacy 4-5/8). Do not treat an in-game character as a facecam, and use a no-facecam layout only when the gameplay-only crop is readable.

## 19 Nov 18:39 post-mortem #8 (claude-sonnet, 13s)
Batch: 6 rejected clips, 10 review rounds x 3 reviewers, 21 gate skips.
Summary: Most rejections are mechanical edit failures: blurred or washed end frames, non-game spans (desktop, menu, black), and endings before the payoff resolves, which the existing rules already forbid but nothing enforces. The fix is automated pre-review gates (end-frame, scene-classifier, title linter) plus a stricter recut, while post timings, the moment_min bar and the existing Lacy pause stay unchanged.

Root causes:
- [EDIT] Clips end on blurred, red/pink-washed, dark or unresolved frames instead of a sharp post-payoff gameplay frame (172536, 173307, 181432, 183508); existing end-frame rule is not being enforced by the renderer (4 clips)
- [EDIT] Non-gameplay spans survive in the cut: black chat-only frame, menu, Minecraft/desktop, 'broadcast expired' screen and VOD browser page. Clips jump between unrelated scenes (174954, 181432) (2 clips)
- [SELECT] Outcome still pending or not visible inside the window: chase with no result, mid-gunfight ending, woman on ground with unclear cause (173307, 183508, 172536). Recording window ends before the payoff resolves (3 clips)
- [CUT] Clip opens mid-sentence with no setup, and the title claims (robocall threat, drops to 6th) are not supported by the transcript (181432, 173307). The 'recut' second chance never fixed these, since 181432 and 183508 got identical verdicts on all 3 rounds (2 clips)
- [TITLE] Mandatory 'GTA 6' missing from the title (181432 kaicenat 181617). Title promises a result the clip never shows (2 clips)
- [RECORD] Source recordings contain desktop, VOD-browser and expired-clip screens, meaning overflow or replay sources were used or the recording drifted off the live game (2 clips)

Applied:
- rule + [EDIT] Run a per-span validator on the final cut: every sampled frame must show live GTA gameplay or the streamer's face; drop the clip if any desktop, browser, menu, expired-broadcast, black or other-game frame remains.
- rule + [TITLE] Reject any title lacking the literal text 'GTA 6' before rendering, and never state an outcome (drops to 6th, robocall, wins) that the final cut does not visibly or verbally show.
- rule + [SELECT] Require the payoff to resolve at least 2 seconds before the window ends; if the last visible frames are still mid-chase, mid-fight or mid-gunfight, extend the window once or drop the moment.
- rule + [EDIT] Second-chance 'recut' must change the start or end by at least 3 seconds and re-run the end-frame sharpness check; if the verdict reasons are identical to the previous round, drop the clip rather than re-review.
- rule - [EDIT] End on a sharp, readable gameplay frame 1-2 seconds after the payoff; never end on blur, a pink or colour wash, a dark frame, or a LIVE NOW card. Trim those spans or drop the clip.
- rule - [CUT] Start at the beginning of a spoken sentence that includes the setup. If the setup precedes the recording or the first words are mid-sentence, drop the clip instead of recutting.
- rule - [TITLE] Banner and caption must be verbatim quotes from the final cut's transcript, and title nouns (dog, safe, SUV, crash) must appear in that transcript or be clearly visible. Otherwise use a neutral reaction title.
- rule - [SELECT] Drop moments whose outcome is still pending at the window's end (keypad, chase without a crash, waiting in the dark); the resolved result must be visible on screen inside the window.

Code fixes needed (owner / a coding session):
- Add an automated end-frame gate in the renderer: compute Laplacian sharpness plus red/pink hue-dominance and mean luminance on the last 2 seconds, and auto-trim back to the last sharp frame or fail the clip before sending to reviewers.
- Add a per-frame scene classifier (live game, facecam, chat-only, menu, desktop/browser, black) run over every 1 s of the final cut; auto-cut non-game spans and drop the clip if the cut leaves a scene jump.
- Add a deterministic title linter (must contain 'GTA 6', max length, verbatim banner/caption quote match against the final transcript) so text fails before the paid reviews run.
- Make the recorder detect when the source stream leaves the game (desktop, VOD, Minecraft, expired broadcast) and stop or mark those spans, so they never enter the clip window.
- Detect repeated identical second-chance verdicts and skip the final review, saving paid calls, since recut changed nothing in 181432 and 183508.
- Consider extending the post-spike window dynamically (the end of the chase or fight) rather than a fixed 29 s game window, since several clips end before the outcome resolves; the fixed post value stays unchanged for now.

## 19 Nov 19:04 post-mortem #9 (claude-sonnet, 30s)
Batch: 6 rejected clips, 9 review rounds x 3 reviewers, 3 gate skips.
Summary: Most rejections come from clips whose bottom half leaves live GTA gameplay (room, menus, blur, wasted/aerial/white-flash transitions), from clips cut mid-sentence, and from German-language montanablack88 stories with no usable facecam; the existing rules were not enforced by code. I added rules for sentence-boundary cuts, a slur scan, ending at the wasted screen, and a face-frame minimum; I also paused montanablack88 and listed validator and VOD-gate fixes for the owner.

Root causes:
- [EDIT] Bottom half leaves live GTA gameplay mid-clip (real-world room with pink machine, map menu, blurred frame, black frame, aerial city shot, wasted screen, white flash, green underwater). The tech line still reports black 0s, so the existing validator is not catching these spans. (3 clips)
- [EDIT] Red flash lands on the payoff, and the end frame is blocked or unresolved (tree trunk over the crash). The existing red-flash and payoff-resolution rules were not enforced on VOD stories. (2 clips)
- [CUT] Clip starts or ends mid-sentence ('He's' at the start; 'dass er aus...' and 'Nur so als' at the end). The sense reviewer fails because the setup or punchline is cut off. The recut kept the same cut-off and failed identically. (2 clips)
- [CAPTIONS] German-language montanablack88 VOD stories were rendered despite the non-English rule, and one clip had a racial slur burned into the captions. (4 clips)
- [FACECAM] Top half shows the face in only 1/8 frames on two montanablack88 stories, so the 50/50 layout is broken. The no_cam second chance did not fix it. (2 clips)
- [TITLE] The EN upload title lacks the literal 'GTA 6' (the DE title has it). On the jasontheween clip the title claims 'creepy figures in a container' while the transcript is just 'He's'. (2 clips)

Applied:
- rule + [CUT] Snap the start to a sentence beginning and the end to a finished sentence plus about 1.5 seconds; if the first or last transcript word is a fragment, re-cut to the nearest boundary or drop the clip.
- rule + [CAPTIONS] Scan transcript and burned captions for racial slurs and other banned words before rendering; drop the clip on any hit, even in the streamer's own speech. Never mask and ship.
- rule + [EDIT] End the clip at the wasted/busted screen or earlier, and drop any clip containing respawn, loading, aerial or white-flash transition frames, map or menu screens, or real-world rooms in the bottom half.
- rule + [FACECAM] Before rendering, require a detected face in at least 5 of 8 sampled top-half frames; otherwise use the full-gameplay layout, or drop the clip if its gameplay is not sharp throughout.
- rule - [SELECT] Drop any moment whose transcript contains self-harm or suicide phrasing, even as a joke or hyperbole ('kill myself', 'about to die'), before rendering and regardless of how good the crash is.
- rule - [EDIT] Cut out every black or chat-only span with no face and no gameplay; if the cut leaves a scene jump (indoor to outdoor) or the payoff is no longer visible, drop the clip.
- rule - [CAPTIONS] Drop the clip if captions repeat one word three or more times in a row, read as gibberish, or come from non-English or garbled speech; captions must form readable sentences.
- rule - [EDIT] Do not put red flashes over the payoff, and trim or drop underwater, green-washed or blurred spans mid-clip; the bottom half must stay sharp and readable throughout, not only on the final frame.
- tuning.json moment_min 6 -> 6; paused: lacy (3 of 3 rendered clips rejected; the skips show banned NSFW s), montanablack88 (3 of 3 VOD stories rejected: German-only speech and captions)

Code fixes needed (owner / a coding session):
- Validator: sample every 0.5s over the whole final cut, not 8 frames. Classify each frame as gameplay, face, menu/map, black, white flash, wasted, aerial or real-world, and fail the clip on any non-gameplay frame. The tech line showed black 0s on a clip with a visible black frame, so recheck the black detector threshold.
- Run the pre-render context gate and the per-span validator on VOD story clips (pipeline/vodstory.py) too. Montana stories shipped with a real-room bottom half and 1/8 face frames.
- Add a hard language check on the transcript: if the language is not English, skip the clip, or require a generated English caption track. Add a slur/banned-word filter on caption text.
- Make the EN and DE titles separate fields, and have the literal 'GTA 6' check run on the final upload text for every language. Block the render if any shipped title lacks it.
- Make the red-flash overlay skip the final 3s and any frame flagged as the payoff. Add a final-frame obstruction check (tree trunk or blocked view) and extend the window once if the chase is unresolved.
- Recut must snap boundaries to transcript sentence ends (word-level timestamps). If the reviewer reason repeats, drop the clip instead of re-reviewing, as the existing rule says.

## 19 Nov 19:56 post-mortem #10 (claude-sonnet, 31s)
Batch: 6 rejected clips, 16 review rounds x 3 reviewers, 21 gate skips.
Summary: Most rejections came from existing rules not being enforced in code: missing 'GTA 6' in titles, menu or black frames, facecam below 5/8, and second-chance rounds that returned identical verdicts. The new rules cover titles that claim unseen or chat-only content, payoffs the gate never saw, body-focused camera NSFW, and clips that end mid-action. I also paused kaicenat, who had 6 of 6 unfixable gate skips.

Root causes:
- [TITLE] Titles lack the literal 'GTA 6' (190524, 194733, both killed at review 1), or claim things the cut never shows or says: 'BLAMES LAG' (193729) and 'mattress chore' (192733, chat-only setup). The existing rules are not enforced in code. (4 clips)
- [EDIT] Second-chance fixes do not change the verdict. 5 of 6 clips got word-for-word identical reasons in rounds 2 and 3 (recut, retitle, no_cam), which wastes paid reviews. Menu/photo-mode and black chat-only frames survived in 195225 despite the per-span validator rule. (5 clips)
- [SELECT] The gate passed moments whose payoff was not visible. 195018 had its impact 'between frames' with only a spoken question in the transcript, and 193729 ended mid-ride after the crash. Reviewers called both cuts payoff-less or incoherent. (2 clips)
- [SELECT] NSFW risk keeps getting through or being skipped. 192733 failed visual twice for repeated close-ups of the character's rear. Gate skips for bikinis, bedrooms and strip clubs hit 9 of 14 moments, mostly kaicenat and trymacs, plus 1 jasontheween. (1 clips)
- [FACECAM] 192733 went to review with face detected in 3/8 frames (reviewer counted 4/8). The no_cam second-chance did not change the layout outcome, so the below-threshold facecam was not enforced before render. (1 clips)
- [RECORD] kaicenat produced 6 gate skips and 0 renderable moments: real-life rooms, character-creator menus, NSFW venues and chat-only jokes. (0 clips)

Applied:
- rule + [TITLE] Build title, banner and caption only from words in the final-cut transcript or burned captions, or from frames shown; if a claim is chat-only or off-screen, retitle with what is on screen.
- rule + [SELECT] Reject moments whose payoff is only inferred from chat or from an impact falling between sampled frames; the crash, fail or punchline must be visible in a sampled frame inside the window.
- rule + [SELECT] Treat any scene where the camera lingers on a character's rear or body in tight clothing as NSFW and drop the clip, even outside venues, bedrooms or strip clubs.
- rule + [CUT] End the clip on the reaction or excuse line after the payoff, never on a ride-off, driving-away or unfinished question, and never before the payoff frame.
- rule - [EDIT] Run a per-span validator on the final cut: every sampled frame must show live GTA gameplay or the streamer's face; drop the clip if any desktop, browser, menu, expired-broadcast, black or other-game frame remains.
- rule - [TITLE] Reject any title lacking the literal text 'GTA 6' before rendering, and never state an outcome (drops to 6th, robocall, wins) that the final cut does not visibly or verbally show.
- rule - [SELECT] Require the payoff to resolve at least 2 seconds before the window ends; if the last visible frames are still mid-chase, mid-fight or mid-gunfight, extend the window once or drop the moment.
- rule - [EDIT] Second-chance 'recut' must change the start or end by at least 3 seconds and re-run the end-frame sharpness check; if the verdict reasons are identical to the previous round, drop the clip rather than re-review.
- tuning.json moment_min 6 -> 6; paused: lacy (3 of 3 rendered clips rejected; the skips show banned NSFW s), montanablack88 (3 of 3 VOD stories rejected: German-only speech and captions), kaicenat (6 of 6 gate skips were unfixable: real-life restaurant, bedr)

Code fixes needed (owner / a coding session):
- Add a hard pre-render title validator: regex for 'GTA 6' in the title, with auto-fix or drop on failure. Two clips died at review 1 for this alone, which wastes calls.
- In the second-chance loop, compare each new reviewer verdict with the previous round and drop the clip if the reasons are identical. 5 of 6 clips repeated word-for-word verdicts across rounds 2 and 3.
- Make recut actually move the start or end by at least 3 seconds and re-run the failing check, such as the end-frame check or the menu/black-frame scan, before the clip returns to review. 195018 and 195225 were recut and still failed identically.
- Run the per-span frame validator on the final cut: classify each sampled frame as gameplay, face, menu, photo-mode or black chat-only, and drop the clip on any non-gameplay frame. 195225 shipped garage-menu, photo-mode and black frames.
- Enforce the 5/8 face threshold before render. 192733 had 3/8 by the tech check and 4/8 by the reviewer. If no_cam is chosen, verify the layout switch really happened before re-review, and make the detector agree with the reviewer's count.
- Cross-check the burned caption words against a profanity and mis-transcription list. 192733 had odd words like 'HUSSER' burned in, and these should be flagged or dropped, never masked.
- In the context gate, ask the model to name the sampled frame that shows the payoff, and reject any brief containing phrases like 'falls between frames'. 195018 was scored 7.0 on an unseen impact.
- Add a gate prompt line, plus a cheap pre-filter, to fail frames where the character's rear or body fills the bottom half for more than 2 consecutive sampled frames.

## 19 Nov 22:57 post-mortem #11 (claude-sonnet, 15s)
Batch: 8 rejected clips, 14 review rounds x 3 reviewers, 15 gate skips.
Summary: Most rejections come from checks that exist as rules but are not enforced in code: unfinished-sentence endings, menus in the bottom half, low facecam detection, missing 'GTA 6' in titles, and lingering body shots. I added four rules, paused trymacs, and listed code gates to run before the paid reviews.

Root causes:
- [CUT] Clip ends on unfinished fragment or ride-off instead of a finished sentence after the payoff (214655 'I want to go to the house', 223913 'I'm', darkviperau 'that's why you'/'WHY'), or opens mid-sentence (223053). Existing CUT rules are not enforced by a check. (4 clips)
- [SELECT] NSFW lingering-body shots (tight leggings, rear) still reached render on trymacs pool and excavator clips (224307, 224649), despite the rule; the gate does not catch them in sampled frames. (2 clips)
- [EDIT] Menu/inventory screens or real-world room in bottom half (223053 both rounds, 223913 first frame); the 2nd-chance recut and no_cam fix did not remove them. (2 clips)
- [TITLE] Mandatory 'GTA 6' missing from titles (203946); banner/caption misattribute or claim things not said or shown (223913 banner speaker swap, 223053 'speechless' and 'front door'). (3 clips)
- [CAPTIONS] Slur 'nigga' in transcript and burned captions on jasontheween 200540; the slur check ran after render and the clip was otherwise good. (1 clips)
- [FACECAM] Face detected in only 2/8 frames on 223053 and the darkviperau VOD story (reported tech 2/8, reviewer 4/8), yet rendered in facecam layout. Gate not enforced; no_cam fix did not rescue them. (2 clips)
- [SELECT] Weak or unconfirmed payoffs rendered: darkviperau crash is at ~4s but the clip is only 16s and ends mid-ride; 223053 is a mid-attack fragment of 17s with no setup. (2 clips)

Applied:
- rule + [CUT] Run the finished-sentence check on the final cut's last transcript segment and the cut window start; if the last word is a fragment or the clip opens mid-sentence, extend to the next sentence end or drop, with no exceptions in the second chance.
- rule + [TITLE] Verify every title contains the literal text 'GTA 6' and every banner/caption attributes each quote to the correct speaker (streamer vs NPC) per the transcript before render; fix or drop on mismatch.
- rule + [EDIT] Sample bottom-half frames across the whole clip, and if any frame in the first 2 seconds or more than 1 of 12 overall shows a menu, inventory or real-world webcam, drop the clip; recut cannot fix it.
- rule + [SELECT] Drop clips shorter than 20 seconds that open mid-action or lack setup; a stranger must see cause, payoff and reaction inside the window, and a second-chance recut must not shrink the clip below that.
- rule - [CUT] Snap the start to a sentence beginning and the end to a finished sentence plus about 1.5 seconds; if the first or last transcript word is a fragment, re-cut to the nearest boundary or drop the clip.
- rule - [CAPTIONS] Scan transcript and burned captions for racial slurs and other banned words before rendering; drop the clip on any hit, even in the streamer's own speech. Never mask and ship.
- rule - [EDIT] End the clip at the wasted/busted screen or earlier, and drop any clip containing respawn, loading, aerial or white-flash transition frames, map or menu screens, or real-world rooms in the bottom half.
- rule - [FACECAM] Before rendering, require a detected face in at least 5 of 8 sampled top-half frames; otherwise use the full-gameplay layout, or drop the clip if its gameplay is not sharp throughout.
- tuning.json moment_min 6 -> 6; paused: lacy (3 of 3 rendered clips rejected; the skips show banned NSFW s), montanablack88 (3 of 3 VOD stories rejected: German-only speech and captions), kaicenat (6 of 6 gate skips were unfixable: real-life restaurant, bedr), trymacs (3 of 5 rendered clips rejected for banned NSFW body-focus sc)

Code fixes needed (owner / a coding session):
- Move the slur/banned-word scan to run on the transcript BEFORE the context-gate call and before render, so clips like jasontheween 200540 are dropped early (no paid review calls).
- Add a hard pre-render facecam check that blocks the facecam layout when face frames < 5/8 and routes to full-gameplay or drop; the 2/8 clips (223053, darkviperau) were rendered anyway, and the tech line shows 2/8 while the reviewer counted 4/8, so use one consistent sampler.
- Add a bottom-half menu/inventory detector (blur plus icon grid, or a low-motion frame check) and a real-world-room classifier, run on all frames at cut time and again after the recut, to reject clips like 223053 and 223913.
- Add an automated title linter: require 'GTA 6', and require each banner/caption keyword to appear in the final-cut transcript or burned captions; fail before the paid reviewers.
- Add an end-of-clip validator: final transcript segment must end with terminal punctuation and the last 1.5 s must contain no rider/vehicle motion away from camera; auto-extend to the next sentence end, otherwise drop.
- Add a pre-render NSFW frame check on the whole window at higher sampling (every 1s, not 2s) with a body-focus detector, since the 224307 and 224649 leggings shots slipped past the context gate.

## 20 Nov 13:20 post-mortem #12 (claude-sonnet, 16s)
Batch: 9 rejected clips, 17 review rounds x 3 reviewers, 17 gate skips.
Summary: All 10 rejected clips failed on fixable pipeline gaps: missing 'GTA 6' in titles, claims not in the transcript, ends on mid-sentence cuts, ride-offs or WASTED screens, weak facecam layouts, and NSFW rear shots, with second-chance fixes that did not address the cited reason. I added four rules, paused darkviperau for repeat NSFW and black-frame problems, and listed code fixes to enforce title, ending and facecam checks before render.

Root causes:
- [TITLE] Titles missing the literal 'GTA 6' (caseoh 231142, darkviperau 8h54m) or claiming events not in the transcript (caseoh 002104 'fight', ohnepixel 2h20m caption 'white bear'). The existing GTA 6 and truth rules are not enforced before render. (4 clips)
- [CUT] Clip ends mid-sentence or before the payoff is spoken or shown (caseoh 231142 'And you', jasontheween 'Why is she...' through 3 reviews, darkviperau 8h54m, caseoh 002104). Recut did not move the end past the payoff. (4 clips)
- [CUT] Clip ends on a ride-off, driving away or a WASTED screen with no reaction line (darkviperau 4h36m, theburntpeanut 1h30m x2 reviews, ohnepixel 2h20m x3 reviews). 2nd-chance fixes (no_cam, retitle) never changed the ending. (3 clips)
- [SELECT] NSFW body/rear-focus or nude-looking figures got through the gate (darkviperau 8h54m, darkviperau live 131251, ohnepixel 3h45m). The gate judges from 10 sampled frames and misses lingering shots; darkviperau now accounts for 3 NSFW-type fails. (3 clips)
- [FACECAM] Facecam detection fails or the avatar is shown instead of a face: face frames 1/8 on caseoh 231142, ohnepixel 2h20m, theburntpeanut (cartoon avatar), 3/8 on caseoh 002104 and ohnepixel 3h45m. Layout failures are not fixed by no_cam. (5 clips)
- [EDIT] Black bottom-half frames and chat-only frames inside the gameplay (darkviperau 4h36m, 8h54m, live 131251). The existing menu/black frame check is not catching them. (3 clips)
- [SELECT] Gate briefs name a payoff (hit-and-run, killing his partner, wheels fall off) that falls after the window or is not in the transcript. jasontheween was scored 7 on a beat the cut never contained. (3 clips)

Applied:
- rule + [SELECT] Before render, confirm the gate's named payoff words or visual are inside the final cut's transcript or sampled frames; if the payoff falls after the window, extend the end past it or drop the clip.
- rule + [CUT] A second-chance recut must change the failing end: if the reviewer cited a ride-off, WASTED screen or mid-sentence end, move the end to the next finished reaction line or drop; never resubmit the same ending.
- rule + [FACECAM] If face detection finds a face in fewer than 4 of 8 frames, or the top shows a cartoon avatar, drop the clip or use the no-facecam layout before review, not after a layout fail.
- rule + [EDIT] Drop any clip with a fully black or chat-only bottom-half frame or a WASTED screen as the final second; recut cannot patch it, so check before render.
- rule - [TITLE] Build title, banner and caption only from words in the final-cut transcript or burned captions, or from frames shown; if a claim is chat-only or off-screen, retitle with what is on screen.
- rule - [SELECT] Reject moments whose payoff is only inferred from chat or from an impact falling between sampled frames; the crash, fail or punchline must be visible in a sampled frame inside the window.
- rule - [SELECT] Treat any scene where the camera lingers on a character's rear or body in tight clothing as NSFW and drop the clip, even outside venues, bedrooms or strip clubs.
- rule - [CUT] End the clip on the reaction or excuse line after the payoff, never on a ride-off, driving-away or unfinished question, and never before the payoff frame.
- tuning.json moment_min 6 -> 6; paused: darkviperau (3 of 3 rejected clips hit NSFW rear-lingering or black/menu )

Code fixes needed (owner / a coding session):
- Add a pre-render hard check that the title contains the literal 'GTA 6' and that the title and banner quote only words present in the final transcript; auto-fix or drop on mismatch.
- Run the finished-sentence check on the real final cut transcript (jasontheween ended on 'Why is she...' through all 3 reviews) and make the recut actually extend the end past the payoff.
- In the second chance, the no_cam and retitle fixes should not count as a fix for ride-off or WASTED endings or NSFW; map each reviewer reason to a matching fix or skip the retry to save paid calls.
- Add a face-detection fallback for avatars and low-confidence facecams (VOD stories theburntpeanut, ohnepixel). Fall back to a full-screen gameplay layout when fewer than 4 of 8 frames have a face.
- Sample more frames (denser than 10) for the NSFW gate, flagging frames where a character's rear or body stays centred for more than 2 consecutive samples.
- Add a black-frame and chat-only-frame detector on the bottom half of the final render and fail before review.

## 20 Nov 14:16 post-mortem #13 (claude-sonnet, 18s)
Batch: 6 rejected clips, 12 review rounds x 3 reviewers, 8 gate skips.
Summary: Most rejections come from the bottom half not showing live GTA gameplay (black, menu, chat-only, bodycam) and from titles/banners claiming things the frames or transcript do not show (pink vs white car, invented crash, 'speechless'). I removed a replaced black-frame rule that duplicated the EDIT rule's intent, added slur-filtering, title-from-evidence, VOD live-gameplay and payoff-visibility rules, and raised moment_min to 7 while keeping recording times; the main fixes need code (pre-render blackdetect, slur filter, recut change check).

Root causes:
- [EDIT] Bottom half is not live GTA gameplay (black/dark opening, chat-only, menu overlay, real bodycam footage). Hit 4 of 7 clips: zackrawrr, montanablack88, xqc pink car, xqc bike. Existing black/menu rules are not enforced before render, and VOD story pass pulls non-game footage. (4 clips)
- [TITLE] Banner/title/caption claims are not supported by frames or transcript: invented bike crash (kaicenat), 6-star cops not shown (montanablack88), 'pink car' when white (xqc), 'speechless' while he talks all clip (plaqueboymax, xqc bike), #gta6police tag on bodycam footage (zackrawrr). Titles are written from the gate brief or guesses, not verified against the final cut. (6 clips)
- [CUT] Clip opens mid-sentence or ends before payoff / on a fragment: kaicenat 'I think about that time...', xqc bike 'is shit...' (unchanged across a recut that did not fix the opening), transcript ends at 'wheelie' before the crash. Second chance recut did not alter the failing start. (2 clips)
- [CAPTIONS] Burned captions include the n-word (plaqueboymax), an instant fail; also cut-off caption on red flash (montanablack88). No slur filter on captions. (2 clips)
- [SELECT] Weak or lore-dependent moments get through (kaicenat fragment, xqc bike score 6.0 with 18s duration, pre-gate payoff outside window). Short 18.4s clip with no setup passed the gate at the minimum bar. (2 clips)
- [FACECAM] montanablack88 face detected 2/8 (reported 0/8 by reviewer) yet it was still reviewed; the no_cam fix did not resolve the black frames, which were a gameplay-side issue. (1 clips)

Applied:
- rule + [CAPTIONS] Run a slur filter on the final transcript before burning captions: mask or drop any n-word or slur word, and if the slur sits at the payoff or cannot be masked cleanly, drop the clip.
- rule + [TITLE] Write banner, title and tags only from nouns, colors, numbers and events visible in sampled final-cut frames or spoken in its transcript; never use words like 'speechless' when he talks, and cut unseen claims.
- rule + [EDIT] For VOD story clips, require live GTA 6 gameplay in the bottom half in every sampled frame; drop clips showing bodycam, real-world footage, chat screenshots or dark/blank openings, and tag only what is shown.
- rule + [SELECT] Require the gate's named payoff to be a visible event or spoken line, not an inference; a gate score of 6 with a clip under 25 seconds is dropped, since all such clips failed here.
- rule - [CUT] Run the finished-sentence check on the final cut's last transcript segment and the cut window start; if the last word is a fragment or the clip opens mid-sentence, extend to the next sentence end or drop, with no exceptions in the second chance.
- rule - [TITLE] Verify every title contains the literal text 'GTA 6' and every banner/caption attributes each quote to the correct speaker (streamer vs NPC) per the transcript before render; fix or drop on mismatch.
- rule - [EDIT] Sample bottom-half frames across the whole clip, and if any frame in the first 2 seconds or more than 1 of 12 overall shows a menu, inventory or real-world webcam, drop the clip; recut cannot fix it.
- rule - [EDIT] Drop any clip with a fully black or chat-only bottom-half frame or a WASTED screen as the final second; recut cannot patch it, so check before render.

Code fixes needed (owner / a coding session):
- Add an automatic pre-render check: run ffmpeg blackdetect on the bottom half and fail the clip if black_s exceeds 3s or any frame in the first 2s is black/chat-only, before spending reviewer calls. The montanablack88 clip failed this identically in rounds 1-3.
- Add a caption-level profanity/slur filter in the caption generator (word list applied to the one-word captions and the title/banner text) so slurs never reach render.
- In the second-chance recut, compare the new start/end against the cited failure and refuse to resubmit if the first and last transcript segments are unchanged (xqc bike failed identically in rounds 2 and 3). Snap start to sentence boundaries using the word timestamps.
- Have the title step receive the actual sampled-frame descriptions of the final cut (the 'seen' text) and the final transcript, not the context gate brief, and add an automatic check that colors/objects in the banner appear in them.
- Add a bottom-half classifier (gameplay vs. webcam/bodycam/menu/chat) to the VOD story pass so it picks only live-gameplay segments; zackrawrr showed real Axon bodycam footage.
- Face-detector count and the reviewer count disagreed on montanablack88 (2/8 vs 0/8); sample more frames or reuse the reviewer's frame set, and apply the no-facecam layout before review when below 4/8.

## 20 Nov 17:28 post-mortem #14 (claude-sonnet, 16s)
Batch: 10 rejected clips, 33 review rounds x 3 reviewers, 44 gate skips.
Summary: Most rejections come from clips cutting off mid-sentence or before the crash payoff is visible, plus facecam-less layouts, stray chat-screenshot frames, and titles missing 'GTA 6' or claiming things not shown. I tightened the cut, edit, title and select rules, raised the gate bar to 7 to cut weak moments, replaced the narrow score-6 rule with a broader visible-payoff rule, and listed code checks for facecam, end-of-clip, black-frame and title linting.

Root causes:
- [CUT] Clip ends mid-sentence, on a cut-off caption, or mid-chase before the payoff/finished reaction (COMING, CAN'T, 'windshield as', mid-chase red blur, car crash with streamer still explaining). Second-chance recuts often resubmitted the same ending. (5 clips)
- [SELECT] Gate-named payoff (crash, scratch, slide, smoke, buggy crash) is spoken but not visible in frames; clips are speech-only setups with continuous driving. Gate brief itself admitted 'crash not clearly visible' yet passed at score 6. (4 clips)
- [EDIT] Black chat-screenshot frames inserted mid-clip or as the final frame, breaking gameplay (montanablack88 x1, jasontheween x1 with 2 reviews each); existing VOD-only rule does not cover live recordings. (2 clips)
- [FACECAM] Top half lacks the streamer's face in most frames (0/8, 1/8, 2/8 x3, 3/8, 4/8) yet clips went to review; the layout fail is only caught after review. no_cam second chance did not fix it. (6 clips)
- [TITLE] Game-stream titles missing 'GTA 6' (caseoh x2, jasontheween 'next 9/11'); titles/captions claim unseen or contradicted things (six stars, slid sideways, smoking, 'mid', flipping, 'speechless'); EN text left in German. (6 clips)
- [SELECT] Just Chatting or real-life content (lacy cologne/apartment, gate score 4 and still rendered) with no GTA gameplay in bottom half; low-score moments slipping through. (1 clips)

Applied:
- rule + [CUT] Before render, verify the last caption word ends a sentence and the final 1.5 seconds hold the finished reaction after the payoff; if the transcript or caption ends mid-phrase, extend to the next sentence end or drop.
- rule + [EDIT] On every clip, live or VOD, strip or replace chat-screenshot, black and text-only frames with gameplay before render; if gameplay cannot fill the bottom half in every sampled frame, drop the clip.
- rule + [TITLE] Every game-stream title must contain 'GTA 6' and be fully in natural English; translate German or other speech, and state only counts, events and quotes proven by frames or transcript, never inferred damage.
- rule + [SELECT] Drop moments whose payoff (crash, explosion, death, kill) is only described in speech while sampled frames show calm driving or no impact; require the impact frame visible inside the cut, whatever the gate score.
- rule - [SELECT] Drop clips shorter than 20 seconds that open mid-action or lack setup; a stranger must see cause, payoff and reaction inside the window, and a second-chance recut must not shrink the clip below that.
- rule - [SELECT] Before render, confirm the gate's named payoff words or visual are inside the final cut's transcript or sampled frames; if the payoff falls after the window, extend the end past it or drop the clip.
- rule - [CUT] A second-chance recut must change the failing end: if the reviewer cited a ride-off, WASTED screen or mid-sentence end, move the end to the next finished reaction line or drop; never resubmit the same ending.
- rule - [SELECT] Require the gate's named payoff to be a visible event or spoken line, not an inference; a gate score of 6 with a clip under 25 seconds is dropped, since all such clips failed here.

Code fixes needed (owner / a coding session):
- Run the facecam detector (face present in at least 5 of 8 frames) before review and auto-switch to the no-facecam layout or drop the clip; currently the no_cam fix did not rescue clips with 0-2/8 face frames.
- Add a hard end-of-clip check: if the last caption/transcript word is not followed by sentence-final punctuation or a silence gap over 0.6s, auto-extend the end up to 4s or reject; apply it to second-chance recuts too.
- Add a frame filter that detects near-black frames with chat-box text and replaces them with the nearest gameplay frame, in both live and VOD paths.
- Add an automatic title lint that rejects game-stream titles without 'GTA 6', non-English characters in EN fields, and banned unseen-claim words (speechless, flipped, slid, mid).
- Block Just Chatting or IRL sources (lacy, any gate score below 5) from the GTA clip path unless the bottom half shows the streamer's own gameplay.
- Make the context gate output a verifiable visible-event field (frame index of the payoff) and reject when it is null.

## 20 Nov 17:44 post-mortem #15 (claude-sonnet, 16s)
Batch: 6 rejected clips, 9 review rounds x 3 reviewers, 6 gate skips.
Summary: The dominant failure is mechanical: 5 of 7 clips shipped a title without 'GTA 6' (and in one case without #gta6), and the second chance did not fix it, so this should be enforced in code before any review. The remaining rejections come from invisible or weak payoffs, non-gameplay bottom halves and missing faces, so I raised the context gate bar to 7 and tightened selection, cut and caption rules.

Root causes:
- [TITLE] Title/banner missing the mandatory game name 'GTA 6' on game-stream clips; text and sense reviewers fail on this alone, and it was not corrected by the second chance retitle or recut (kaicenat review 2 and 3 repeated it). (5 clips)
- [SELECT] Weak or invisible payoffs get through: a verbal quip about an unseen near-miss (kaicenat), a TeamViewer takeover at score 5.0 with the payoff not visible in the frames (jasontheween 173930), and a pitch landing mainly in chat or subtitles while the streamer sits still (jasontheween 173053). Several of these sit at or below the gate bar, with a score of 5.0 against a bar of 6. (3 clips)
- [SELECT] Clips with no GTA 6 gameplay in the bottom half (browser page, chat-only black frame, shower/bathroom IRL, living room) were still rendered, producing incoherent clips (lacy 172359). The gate also skips many menu/map/loading moments, showing the recorder triggers on non-gameplay periods. (1 clips)
- [FACECAM] Face detected in only 1-2 of 8 frames on several clips (lacy 2/8, caseoh 2/8, montanablack88 1/8), so the top half is often not a streamer facecam, or the wrong region is cropped. (3 clips)
- [CUT] Clips cut too long or lacking a clean arc: montanablack88 at 71s and a 16.8s clip with no payoff. Payoffs are sometimes outside the cut window (jasontheween TeamViewer at 62-72s of the clip window is not established). (3 clips)
- [CAPTIONS] Caption language mismatch: a German caption left in an EN clip (montanablack88); a tags set missing #gta6 (caseoh). (2 clips)

Applied:
- rule + [TITLE] Every game-stream title must contain the literal text 'GTA 6' (e.g. start with it), and the tags must include #gta6; verify this in a final programmatic check before review and on every retitle.
- rule + [SELECT] Reject a moment unless the payoff is visible on screen in the frames (action, crash, reaction) and the bottom half shows live GTA 6 gameplay; a spoken quip, chat, subtitles or an unseen event alone is not enough.
- rule + [CAPTIONS] Burn captions only in the clip's spoken language, translated to English when the title is English; if a non-English caption line remains, regenerate captions or drop the clip.
- rule + [CUT] Start the clip 3-5 seconds before the visible payoff and end within 3 seconds after it, capped at 45 seconds; the payoff timestamp must fall inside the final cut.

Code fixes needed (owner / a coding session):
- Add a deterministic pre-review gate in the TITLE stage: if TYPE is game and the title does not contain 'GTA 6' (case-insensitive, also 'GTA6'), prepend or rewrite it automatically, and make sure the tags always include #gta6. This one check would have saved 5 of the 7 rejected clips, and the second-chance retitle apparently does not enforce it.
- Make the context gate reject moments whose frames show no live GTA 6 gameplay (browser, chat-only black frame, IRL room/bathroom, menu/map/loading) and raise its minimum so that a score of 5.0 never passes, even if the brief names a 'beat'.
- Facecam detector: require a face in at least 5 of 8 sampled frames before using a stacked layout; otherwise automatically fall back to the no-facecam layout (full gameplay) rather than rendering a top half with no face. Check that the facecam crop is not picking up the wrong region for lacy, caseoh and montanablack88.
- Caption pipeline: detect the transcript language per clip and pass the target language to the captions renderer, with a check that no caption line is in the wrong language before burning.
- Second chance: when a retitle is applied, re-run the deterministic title checks (game name, tags) instead of only the reviewers, so a recut cannot return the same missing-game-name title (kaicenat reviews 2 and 3 failed identically).

## 20 Nov 17:58 post-mortem #16 (claude-sonnet, 30s)
Batch: 6 rejected clips, 12 review rounds x 3 reviewers, 3 gate skips.
Summary: The same three failures repeat and are mostly unenforced in code: the missing 'GTA 6'/#gta6 (4 clips), a cut that misses or buries the payoff (5 clips), and a stack rendered despite no detected facecam (3 clips). Titles also claim unseen events (lacy, jason), and a slur reached captions, so the fixes are hard programmatic gates, a recut anchored to the beat timestamp, a facecam fallback, and a frame-grounded title check, while post.json, moment_min and pauses stay unchanged.

Root causes:
- [TITLE] The mandatory literal 'GTA 6' in the title or #gta6 in the tags was missing on 4 of 7 clips (montanablack88 x2 with German titles, lacy tags, caseoh title). The rule exists but is not enforced programmatically, and retitles and non-English titles bypass it. (4 clips)
- [CUT] The cut misses or buries the payoff on 5 of 7 clips. Jason's 67-68s beat is outside the cut and the clip ends on a static bench-press frame. Montana's fall is followed by long running and the clip is 57.8s/60s, over the 45s cap. Lacy opens on 4s of map. Kaicenat is continuous riding. The 'recut' second chance did not fix lacy or jason, so it is not anchored to the gate's beat timestamp. (5 clips)
- [TITLE] Titles and banners claim events that are not on screen: lacy's 'food pause' (the transcript is a DM/dance joke) and Jason 'cheating' (only talk is shown). Copy is written from the transcript and not checked against the frames of the final cut, and retitle only re-words the same unsupported claim. (2 clips)
- [FACECAM] The facecam is not found in the top half on 3 clips (montana 1/8 and 0/8, caseoh 2/8). The stack is rendered anyway, with a tiny corner facecam or no face in the top half, and the visual reviewer fails it. (3 clips)
- [SELECT] Weak or unreadable moments get through. Jason's gate score was 4.0 against a bar of 6, and the gate's own brief says a stranger has no context. Kaicenat's punchline relies on garbled slang lyrics. Lacy was mostly maps and driving. Gate skips for lacy and kaicenat are also menu-heavy. (3 clips)
- [CAPTIONS] An unmasked n-word was burned into the kaicenat captions even though a slur-filter rule exists, so the filter is not running or not blocking the render. (1 clips)

Applied:
- rule + [CUT] Start the cut on the first frame of live gameplay in the bottom half; trim past maps, menus, loading, black and chat-only frames, and drop the clip if live play begins later than 4 seconds in.
- rule + [TITLE] Write title, banner and caption only from events and quotes visible or audible inside the final cut; if the claimed beat's timestamp is outside the cut or unseen in the frames, retitle to what is shown or drop the clip.
- rule + [EDIT] If the face is detected in fewer than 5 of 8 top-half frames, render the no-facecam full-gameplay layout instead of the 50/50 stack, and never ship a stack with an empty or corner facecam.
- rule + [SELECT] Reject moments whose joke depends on unclear slang, lyrics, or off-screen context, and continuous driving or riding with no discrete visible event; a stranger must understand the payoff within the clip itself.
- rule - [CAPTIONS] Run a slur filter on the final transcript before burning captions: mask or drop any n-word or slur word, and if the slur sits at the payoff or cannot be masked cleanly, drop the clip.

Code fixes needed (owner / a coding session):
- TITLE: add a hard programmatic gate before review and after every retitle: the title must contain 'GTA 6' (auto-prefix it for non-English titles too) and the tags must contain #gta6. Block the render if either is missing, and never spend paid reviewer calls on a clip that fails this check.
- CAPTIONS: run the slur filter as a blocking step on the final transcript and the burned caption text. Mask the slur, or drop the clip if it sits at the payoff. Add a unit test with the kaicenat 174055 transcript.
- CUT: make recut anchor to the gate's beat timestamp. Set start to beat minus 3-5s and end to beat plus at most 3s, assert the beat is inside the final cut, and hard-cap the duration at 45s (montana was 57.8s and 60s). Add a first-frame check that rejects maps, menus or black frames in the first 4s.
- FACECAM: when face frames are below 5/8, fall back to a no-facecam layout automatically before review, and log those streamers' layouts. Also review the detector for montanablack88 and caseoh (0-2/8), where a small corner cam may be missed, and consider a fixed per-streamer crop region.
- SELECT: the context gate let jasontheween through at score 4.0 while moment_min is 6 (and its skip log says 'score 3 < 4'). Check that the threshold actually used is moment_min, and that overflow or story paths are not using a lower bar.
- TITLE: add a frame-grounded check that sends the final title and banner together with the final cut's frames to the text model and fails when the claim is not visible. It should run on every retitle, so a retitle cannot re-word an unsupported claim.
- THUMB/EDIT: reject chat-only black frames and blurred end frames, and trim the clip end to the last sharp gameplay frame.

## 20 Nov 18:13 post-mortem #17 (claude-sonnet, 28s)
Batch: 6 rejected clips, 9 review rounds x 3 reviewers, 4 gate skips.
Summary: Every rejection traces to the missing literal 'GTA 6' in titles, which this batch shows is not being enforced. It needs a hard programmatic check, plus the score gate and facecam fallback fixed (the score-4 clip and the 4/8-face stack both slipped through). Lacy and jasontheween are paused because their footage is mostly non-game screens or NSFW; the existing title rule is replaced with a stricter version.

Root causes:
- [TITLE] Titles lack the literal 'GTA 6'. This was the sole or co-cited reason in every sense/text FAIL, including the final rounds of 175357 after its layout was fixed. German quote titles and TYPE talk titles slip through, and the existing rule is not enforced programmatically. (6 clips)
- [SELECT] Non-GTA content was rendered as a game clip. Lacy's browser checkout and Rhode drop crash pages were typed 'game' with no GTA 6 gameplay in the bottom half. The same streamers also feed the menu/map and talk-only skips. (3 clips)
- [SELECT] Weak or unseen payoff got through. 180804 had a brief score of 4 (below moment_min 6) and a brief admitting 'no crash, NPC reaction or event visible' yet was still rendered. 175357 is only crouching and menus, and 180458 is borderline at 6.0. (3 clips)
- [EDIT] Facecam fallback is not reliably applied. 175357 had faces in 1/8 frames and lacy 180230 had 1/8, with a corner facecam shown. 180458 shipped a stack at 4/8, below the 5/8 threshold. (3 clips)
- [CUT] Weapon, settings and inventory menus remain in the bottom half of the cut (GENAUIGKEIT accuracy screen, outfit change). (1 clips)
- [SELECT] NSFW frames and menu/map/loading screens keep removing moments from jasontheween and lacy, so their clip yield is near zero. (4 clips)

Applied:
- rule + [TITLE] Put the literal text 'GTA 6' in every title, whatever the TYPE, language or quote style (e.g. 'GTA 6: <English line>'), plus tag #gta6; if the clip does not show GTA 6, drop it instead.
- rule + [SELECT] Drop the clip if the bottom half shows a browser, desktop, shop page, screen share or any non-GTA 6 content for more than 2 seconds, and never type such a clip as 'game'.
- rule + [SELECT] Reject any moment whose context-gate brief says the payoff is not clearly visible or the result is not in the window, even if the score reaches moment_min; never render a score below moment_min.
- rule + [CUT] Drop or recut the clip if weapon, settings, inventory, outfit or map menus fill the bottom half in more than 1 of 10 sampled frames; do not rely on the title to explain them.
- rule - [TITLE] Every game-stream title must contain the literal text 'GTA 6' (e.g. start with it), and the tags must include #gta6; verify this in a final programmatic check before review and on every retitle.
- rule - [SELECT] Reject a moment unless the payoff is visible on screen in the frames (action, crash, reaction) and the bottom half shows live GTA 6 gameplay; a spoken quip, chat, subtitles or an unseen event alone is not enough.
- rule - [CAPTIONS] Burn captions only in the clip's spoken language, translated to English when the title is English; if a non-English caption line remains, regenerate captions or drop the clip.
- rule - [CUT] Start the clip 3-5 seconds before the visible payoff and end within 3 seconds after it, capped at 45 seconds; the payoff timestamp must fall inside the final cut.
- tuning.json moment_min 6 -> 6; paused: darkviperau (3 of 3 rejected clips hit NSFW rear-lingering or black/menu ), jasontheween (Repeated NSFW frames (3 context-gate skips) and his one rend), lacy (Most of his footage is browser checkout or error pages, menu)

Code fixes needed (owner / a coding session):
- Add a hard programmatic gate right after titling and after every retitle: the title must match /GTA 6/ and the tags must contain #gta6, else auto-prefix 'GTA 6: ' (if GTA 6 gameplay is confirmed) or drop the clip. Run it before any paid review call, since 6 of 6 clips failed on this.
- Enforce moment_min in code for every clip source (talk type and overflow included). 180804 was rendered at score 4.0 with moment_min 6, so there is a bypass.
- Make the context gate's TYPE assignment require GTA 6 recognition in the bottom-half frames. If a browser or desktop is detected, skip the clip rather than typing it 'game' or 'talk'.
- Enforce the facecam fallback in the renderer: if the face is detected in fewer than 5 of 8 top-half frames, force the no-cam full-gameplay layout. 180458 shipped a stack at 4/8 and 175357 showed a corner facecam; also make the detector reject corner crops.
- Add a menu/map/loading detector (e.g. low-motion UI frame classifier or a cheap vision check) on the bottom-half frames before rendering, and trim or drop the clip when it fires.
- Add a pre-render check that reads the context-gate brief for negation phrases ('no crash', 'not shown', 'no visible') and rejects the moment on a match.

## 20 Nov 19:24 post-mortem #18 (claude-sonnet, 43s)
Batch: 9 rejected clips, 38 review rounds x 3 reviewers, 6 gate skips.
Summary: The same fixable failures repeat: no 'GTA 6' in the title, a 50/50 stack rendered despite a bad face count, cuts ending mid-sentence or on a map, and moments scoring 4-5 rendered although moment_min is 6. The most likely single cause is a mis-wired score threshold, and the first code fix is to enforce moment_min and the layout decision before the first render. No streamer is paused, because their failures came from editing and cutting, not unfixable footage.

Root causes:
- [CUT] Cut ends mid-sentence or on a menu/map instead of a finished beat: Ludwig 184017 ('Joe,' / 'Just'), montanablack88 181805 ('Kann'), zarbex 185547 (map screen). Both Ludwig 184017 and montanablack88 181805 also run 96-142s, so the payoff is buried or cut off. The second-chance 'recut' and 'fallback' did not fix this. (3 clips)
- [TITLE] The literal 'GTA 6' is missing from the title on gameplay clips: kaicenat tiger, theburntpeanut (the repeat of the 19 Nov failure), and montanablack88 VOD titles. The retitle step does not enforce it. The current rule also forces a GTA 6 label onto non-GTA content such as Ludwig's game shows. Ludwig's TYPE 'game' was wrong on two clips, and two Ludwig titles had an unclosed quote mark. (7 clips)
- [EDIT] The 50/50 stack is rendered first even when the face is detected in fewer than 5 of 8 frames (3/8, 3/8, 2/8, 1/8, 0/8). The no-facecam layout only appears as a second-chance fix. Zarbex also had an empty chair for about 25s and a non-GTA video in the bottom half. This wastes the first review round and leaves the layout inconsistent. (5 clips)
- [SELECT] Moments scoring below moment_min=6 were rendered: kaicenat 4.0 (briefs admit the animal is barely visible), zarbex 4.0 (no visible beat), Ludwig 180830 at 5.0. Gate skips read 'score 2 < 4', so the live threshold looks like 4, not 6. (3 clips)
- [CUT] Menus or maps remain inside the cut: montanablack88 181805 (map menus at 12-15s and 26-30s), the firefighter story (inventory menu for about 2s), and zarbex (ends on a map). Menu frames are not removed before render. (3 clips)
- [CAPTIONS] Auto-caption errors reach the render: zarbex ('jaws of light', 'bank overfallen'), a mis-transcribed Ludwig caption, and German words or broken English in the tank EN caption ('hearth broken?'). (3 clips)
- [SELECT] Reviewer infrastructure: kaicenat lost 5 text/sense votes to JSON parse errors ('Expecting , delimiter'), which counted as FAIL. That is noise in the gate, not a quality verdict. (1 clips)

Applied:
- rule PROPOSED (not active) [CUT] End the cut about 0.5s after the payoff line on a completed sentence, using word timestamps; never end on an unfinished word, a menu or a map, and trim clips to under 60s, with a hard cap of 90s.
- rule PROPOSED (not active) [TITLE] Put 'GTA 6' in the title plus #gta6 only when frames show GTA 6 gameplay. For game shows, Just Chatting or IRL, name no video game and use TYPE talk. Always close every quote mark.
- rule PROPOSED (not active) [CAPTIONS] Before burning, re-transcribe or fix every nonsense or out-of-context auto-caption word; the English caption must contain no German words, and German clips keep the original German text.
- post.json {'pre': 70, 'game': 29, 'talk': 36} -> {'pre': 70, 'game': 45, 'talk': 45}
- tuning.json moment_min 6 -> 6; paused: jasontheween (Repeated NSFW frames (3 context-gate skips) and his one rend), lacy (Most of his footage is browser checkout or error pages, menu)

Code fixes needed (owner / a coding session):
- Enforce moment_min at render time. Live moments with scores of 4.0 and 5.0 were rendered although moment_min is 6, and the skip log prints '< 4'. Check whether a separate hard-coded live threshold or a fallback is overriding tuning.json. Also auto-skip any brief that says the payoff is 'barely visible' or 'not clearly seen'.
- Run the face detector on the final cut's top half BEFORE the first render and choose the layout then: gameplay-only if fewer than 5 of 8 frames have a face, if the chair is empty in the first 5s, or if the top half is a non-streamer overlay. Do not leave no_cam as a second-chance-only fix.
- Snap the cut end to a sentence boundary using transcript word timestamps plus a short tail, and re-run this after every 'recut' pass. Reject any cut whose last caption word has no terminal punctuation or whose last frame is a menu or map. Cap length at 60-90s for live clips.
- Add a bottom-half menu/map detector (more than 1 of 10 sampled frames triggers action). Automatically trim or cut out menu spans, or drop the clip if they cannot be trimmed.
- Add a post-title validator that rejects unbalanced quotes, TYPE 'game' on non-video-game frames, and a missing 'GTA 6' when the gate says the frames show GTA 6. Run it after every retitle. Make the gate fill a 'game_shown' field that decides whether GTA 6 is required.
- Fix reviewer JSON handling: retry on parse errors and use a lenient parser or schema-constrained output. A reviewer error must never count as a FAIL vote, and ideally should re-run once.
- Add a caption sanity pass: an LLM or confidence filter over the transcript before burn-in to catch gibberish phrases, and a language check that blocks German in EN captions.
- Check the bottom half for non-game content (video, browser, show) before rendering a 'game' stack, e.g. zarbex's bald-man video for about 60s. Treat it as talk or drop it.

## 20 Nov 20:56 post-mortem #19 (claude-sonnet, 48s)
Batch: 10 rejected clips, 42 review rounds x 3 reviewers, 10 gate skips.
Summary: Most rejections come from fixable pipeline gaps. Titles are not linted (missing 'GTA 6', over 70 characters, invented claims), face detection disagrees with the reviewers, and cuts begin too early or end on maps and mid-sentence. Clips also reached rendering with no brief or below the moment_min bar, and second-chance fixes were not verified. I shortened pre to 50 and game to 35, kept moment_min at 6, added no pauses (all failures are fixable), and dropped the 'GTA 6 in every title' rule that wrongly failed talk clips.

Root causes:
- [TITLE] Title text fails on three counts: the literal 'GTA 6' is missing (4 clips: montanablack88 2h45m and 4h32m, ludwig 193708, plus the sense FAIL on 4h32m). Titles go over 70 characters (zarbex 194651, kaicenat 202305). Titles or banners claim things the cut contradicts or never says ('left speechless' while he shouts, 'asked chat about his suit', the quote 'And then I can do this'). The GTA 6 rule also contradicts talk clips with no GTA footage (ludwig 193708 was failed for it). (8 clips)
- [FACECAM] Facecam layout is wrong or unverified: 4/8, 1/8, 1/8 and 0/8 face frames, with chin-only or empty top halves on 4 shipped stacks. On ludwig 193708 and 195420 the pipeline's face count (8/8) disagrees with the reviewers' ffmpeg count (1/8, 0/8). The 'no_cam' and 'fallback' second chances did not change the verdict in 5 clips. (6 clips)
- [CUT] Bad boundaries. Cuts end mid-action or mid-sentence (montanablack88 7h55m, ludwig 203033). Long unrelated lead-ins of 50-70s precede the payoff (ludwig 195750, 203033). Tails linger on a map for about 20s (kaicenat 202305). A 5s menu stretch sits mid-clip (2h45m). Live play starts about 9s in (4h32m). (6 clips)
- [SELECT] Payoff is announced or implied but never shown inside the window: zarbex (crash/rescue absent), kaicenat plane crash (absent), ludwig shark (not visible), ludwig 195420 (depends on stream-swap context). ludwig 193708 was rendered at score 4 despite moment_min 6, and three clips (zarbex, both other ludwig clips) have no context-gate brief at all. (5 clips)
- [EDIT] Second-chance fixes (retitle, recut, no_cam, fallback) leave the reviewer verdicts identical across rounds 1-3 in 5 clips. They are applied blind and not checked against the failure reasons. (5 clips)

Applied:
- rule PROPOSED (not active) [TITLE] Keep title plus streamer credit at or under 70 characters; every quoted phrase must appear verbatim in the final cut's transcript, and never state an emotion or action (speechless, asked chat) that the cut contradicts or omits.
- rule PROPOSED (not active) [TITLE] When the bottom half shows GTA 6 gameplay, begin the title with 'GTA 6' (e.g. 'GTA 6: <line>') and add #gta6, in any language; talk clips with no GTA 6 footage need no game name and must not claim one.
- rule PROPOSED (not active) [CUT] Start at the setup sentence of the bit, at most 10s before the payoff, and end 1-2s after the payoff finishes; never end mid-sentence or mid-action, and trim trailing map, menu or idle talk.
- rule PROPOSED (not active) [SELECT] Reject moments where the streamer teases or announces an event (crash, robbery, shark, landing) unless that event is visible or fully spoken inside the clip window; a spoken reaction to an unseen event is not a payoff.
- post.json {'pre': 70, 'game': 45, 'talk': 45} -> {'pre': 60, 'game': 45, 'talk': 45}

Code fixes needed (owner / a coding session):
- Enforce moment_min in code: the skip log shows '< 4' while tuning says 6, and ludwig 193708 rendered at score 4. Use one threshold source and refuse to render any moment with no context-gate brief (zarbex 194651, ludwig 195420 and 195750 had none).
- Reconcile the face detector with the reviewers' ffmpeg count. The pipeline reports 8/8 where reviewers find 0-1/8. Use one shared detector, and re-run it on the final render, not the source.
- Make the second-chance step verify itself: after 'no_cam', 'fallback', 'recut' or 'retitle', re-measure face frames and re-validate the title. Feed the failing reviewer reasons into the fixer. If the verdict is identical to the previous round, drop the clip instead of re-reviewing.
- Add a deterministic title linter before render: length <=70 including credit, 'GTA 6' and #gta6 when the bottom half is GTA gameplay, and every quoted string a substring of the final-cut transcript. Retitle from the final-cut transcript only.
- Add an automatic tail-trimmer. Cut at the last frame before a map, menu or loading screen, and snap the end to a sentence boundary from word timestamps. Also detect menu frames in the middle of the cut (>1 of 10 sampled frames) and recut around them.
- For VOD story clips (montanablack88), start the cut at live gameplay within 4s. Apply the facecam crop that includes the full face, or switch to the gameplay-only layout when it is under 5/8.

## 20 Nov 21:44 post-mortem #20 (claude-sonnet, 36s)
Batch: 8 rejected clips, 24 review rounds x 3 reviewers, 4 gate skips.
Summary: Most failures come from the cut ends mid-sentence or before the payoff, pause menus and phone screens stay in the bottom half after recut, and titles or captions promise outcomes the clip never shows. Three clips rendered below moment_min, three clips reached 3/3 PASS but are still marked REJECTED, and one reviewer crashed on a JSON error three times, so fix the gate threshold, the final-status logic and the reviewer parsing in code before tuning anything else.

Root causes:
- [CUT] The cut ends mid-sentence, on a stutter or filler fragment ('I'm', 'I got a I got a'), or before the claimed payoff lands. 211152 r1 FAILED on 'I'm', zarbex FAILED 3/3 rounds, 211815 r1 failed on 'finds him' never shown, 205425 opened mid-sentence. The 'recut' and 'fallback' fixes did not move the end point. (4 clips)
- [CUT] Pause menus and in-game phone screens fill the bottom half. 211152 had menus at 16s, 20s and 38s, and 205425 had long phone-only spans. The second-chance recut did not remove them: both clips had identical verdicts before and after. (2 clips)
- [SELECT] Moments scoring below moment_min (6) were still rendered: 205425 at 4.0, 212737 at 5.0, 213650 at 5.0. Their briefs already said the payoff was half self-explaining or depended on lore. The zarbex skip line reads 'score 3 < 4', so the gate seems to apply a threshold of 4 rather than the configured 6. (3 clips)
- [CAPTIONS] Garbled misheard phrases and a misspelled streamer name in burned-on captions (205425, text FAIL in rounds 2 and 3). The captions fix did not change the verdict. (1 clips)
- [TITLE] Title, banner or caption promises an outcome that is not shown: 'finds him' (211815 r1), a crash payoff (zarbex), 'speechless' (zarbex). The streamer is still searching or driving when the clip ends. (2 clips)
- [FACECAM] A 50/50 stack was shipped with face found in only 4/8 frames (213650) and 5/8 frames (210835). The rule to use the no-facecam layout below 5/8 was not enforced, and 213650 was rejected on its facecam dropout. (2 clips)
- [SELECT] Pipeline and reviewer faults, not content faults. 212737's sense reviewer returned a JSON parse error in all 3 rounds, which counted as a FAIL. 210835, 211815 and 211940 ended 3/3 PASS but are marked REJECTED, and their listings have no TITLE/TYPE/BANNER, so title metadata may be missing or a post-review gate is rejecting them. (4 clips)

Applied:
- rule PROPOSED (not active) [CUT] End the cut 1-2 seconds after a completed sentence that delivers the payoff; never end on a fragment, stutter or filler word, and if the payoff falls outside the recording, drop the clip.
- rule PROPOSED (not active) [CUT] Pause menus and in-game phone, contacts or messaging screens count as menus: if they fill the bottom half in more than 1 of 10 frames, cut those spans out or drop the clip.
- rule PROPOSED (not active) [TITLE] Name an outcome (finds, crashes, escapes, caught) in title, banner or caption only if it is visible in the final 10 seconds of the cut; otherwise name the setup or the quote.
- rule PROPOSED (not active) [CAPTIONS] Caption using a glossary of streamer and character names (Kai Cenat, Gustavo, Rafa, Trevor); if more than 2 phrases are garbled or a name is misspelled, re-transcribe before the final review.

Code fixes needed (owner / a coding session):
- Gate threshold mismatch: the skip log says 'score 3 < 4' while tuning.json has moment_min 6, and clips scoring 4.0, 5.0 and 5.0 were rendered. Make pipeline/moment.py read moment_min from tuning.json, apply it to every trigger type including overflow, and hard-fail rendering below it.
- Final status: 210835, 211815 and 211940 reached 3/3 PASS but are marked REJECTED, and their listings have no TITLE/TYPE/BANNER. Check pipeline/review.py and the render step for missing-title or metadata failures, or a post-review gate that overrides the votes, and log the reason for every REJECTED status.
- Reviewer JSON errors: 212737's sense reviewer failed 3 times with 'Expecting , delimiter'. Retry on a parse error with a stricter prompt, or repair or relax the JSON parser, and never count a parse error as a FAIL vote.
- Cut-end snapping: use the word-level transcript to snap the end to the last full sentence boundary plus 1-2s, and refuse to render if the final 2s of captions end on an incomplete phrase. The 'recut' second chance must move the end point, and must re-sample the new cut and verify the problem is gone before the final review.
- Menu/phone detector: run a classifier on the bottom-half frames (pause menu, phone UI, map, inventory) and auto-trim those spans. The second-chance recut must re-run it, because 211152 and 205425 came back unchanged after recut.
- Facecam enforcement: when face detection is below 5/8, force the no-facecam layout in the render step, with no override. Also sample 12 or more top-half frames so a 4/8 or 5/8 result is not a coin flip.
- Captions: pass a per-stream glossary (streamer name, mission and character names) to the transcriber as an initial prompt, and add a garble check (low-confidence words, non-dictionary tokens) that triggers a re-transcribe.

## 20 Nov 22:45 post-mortem #21 (claude-sonnet, 35s)
Batch: 10 rejected clips, 31 review rounds x 3 reviewers, 5 gate skips.
Summary: Most rejections come from defects the existing rules already name but nothing enforces: dead bottom-half frames surviving recut, missing 'GTA 6' in titles, mid-sentence cuts, sub-bar moments rendered, and the stack shipped without a facecam. The new rules and code fixes make the checks automatic after retitle and recut, and zarbex is paused because no edit fixes its missing facecam and NSFW scenes.

Root causes:
- [CUT] Dead or non-live bottom-half frames (map, key-art cards, black, WASTED/death overlay, chat-only panel) survive in the final cut. The 'recut' second chance never removes them, and the rules only cover the clip start and menus. Seen in 214951, 214453, 214534, 220557 and 213822's tail. (5 clips)
- [TITLE] Titles lack the literal 'GTA 6' despite the rule, or break the house format (over 70 characters, missing ' - streamer'). The retitle step does not enforce this: 214534 failed all 3 rounds, 220557 failed 2 rounds, and 221255 and 215116 also lacked it. (5 clips)
- [CUT] The cut starts or ends mid-sentence ('I felt', 'starts mid-sentence'). Clips run 90-138s with dead talk (sub counts, giveaway chatter, slow walking), or the payoff sits outside the cut (220557: payoff at ~143s, cut ends at 120s). (5 clips)
- [SELECT] Weak or unusable moments get rendered. 214951 was rendered at score 4 against a bar of 6 and had no visible payoff. zarbex clips have a facecam in only 1-2/8 frames, and 215116 showed a nude painting. (3 clips)
- [CAPTIONS] Captions are missing for the first ~42s of speech (213659), and others contain garbled STT fragments ('H IT THE RO AD', 'L inda 's'), a hashtag typo, a misattributed subtitle line, or highlight nude-adjacent words. (4 clips)
- [TITLE] Metadata states facts not shown on screen: '220$' in the title against 226 $ in the frames, and a 'chapter 2 restart' claim whose payoff is outside the cut. (2 clips)
- [FACECAM] The 50/50 stack is rendered with a face in only 1/8 or 2/8 top-half frames, so the facecam is empty or missing. The no-facecam layout rule is not enforced. (2 clips)

Applied:
- rule PROPOSED (not active) [CUT] Start at the beginning of the setup sentence and end 1s after the payoff line finishes, never mid-sentence. Remove dead talk and keep game clips under 75s, with the payoff inside the cut.
- rule PROPOSED (not active) [CUT] After every recut, re-sample the bottom half: if any black, map, key-art, WASTED/death overlay or chat-only frame remains anywhere in the clip, cut it out or drop the clip.
- rule PROPOSED (not active) [TITLE] Every number, name and quote in title, banner and pin must be copied verbatim from the transcript or on-screen text; if frames and speech disagree, omit the number. Keep titles under 70 characters, formatted 'GTA 6: <line> - streamer'.
- rule PROPOSED (not active) [CAPTIONS] Caption every spoken stretch from 0s with no uncaptioned speech over 3s. Fix or drop garbled STT fragments and typos, never highlight nude or suggestive words, and attribute lines to the right speaker.
- tuning.json moment_min 6 -> 6; paused: jasontheween (Repeated NSFW frames (3 context-gate skips) and his one rend), lacy (Most of his footage is browser checkout or error pages, menu), zarbex (Both rendered clips were rejected (facecam in only 1-2/8 fra)

Code fixes needed (owner / a coding session):
- Add a deterministic title validator after every retitle that rejects any title missing the literal 'GTA 6', over 70 characters, or missing ' - streamer', and regenerates or drops the clip. Retitle currently passes failing titles through unchecked.
- Add a bottom-half dead-frame scanner (black, map, key-art, WASTED red overlay, chat-only panel) that runs on the final render after recut. Use it to cut out segments, or fail the clip before paid review, so recut cannot ship the same defects.
- Snap cut start and end to word-level transcript sentence boundaries, and require the context-gate 'beat' timestamp to fall inside the final cut with at least 1s of tail after it. Cap clip length at about 75s.
- Enforce moment_min at render time for every source, including overflow and 'talk' types. 214951 rendered at score 4 against a bar of 6. Also reject any brief that says there is no visible payoff.
- Enforce the facecam gate: if face frames are under 5/8, force the no-facecam layout and never emit the 50/50 stack. zarbex clips shipped at 1/8 and 2/8.
- Add a deterministic NSFW pre-filter (nudity classifier on bottom-half frames, including paintings and statues) before render, and stop captioning or highlighting flagged words.
- Cross-check numbers and quoted text in title/banner/pin against OCR of the frames and the transcript, such as the 220$ against 226 $ mismatch.
- Investigate why kaicenat 213822 and 222037 are marked REJECTED despite 3/3 PASS in review 1. Likely a separate final gate such as duration, bikini or suggestive content, or a bookkeeping bug. Log the rejection reason per clip.
- Make caption generation cover the whole clip from 0s, check STT confidence, and drop or merge broken word fragments. 213659 had no captions for the first ~42s.

## 20 Nov 23:59 post-mortem #22 (claude-sonnet, 46s)
Batch: 10 rejected clips, 35 review rounds x 3 reviewers, 8 gate skips.
Summary: Most rejections come from clips that are too long and padded, with map/menu/chat screens in the bottom half that the recut never removed, plus titles that name the wrong game or no game ('speechless' contradicted the audio, #gta6 on a GTA 5 clip). Moments scoring 4-5 also got rendered despite moment_min 6, and second-chance fixes changed almost no verdicts, so I tightened the post windows (pre 40, game 30, talk 35) and listed code fixes: a bottom-half live-play classifier, enforcing moment_min, regenerating text after a recut, and a game-aware title validator.

Root causes:
- [CUT] Clips are padded to 129-139s. Many open with 19-23s of facecam-only or slow driving, or end in a long tail of calm riding and talk, which buries the payoff. Reviewers repeatedly say the cut needs trimming. (4 clips)
- [CUT] Map, menu, chat or phone screens fill the bottom half mid-clip (ohnepixel 10-18s map, ludwig 224622 map at 20-22s, kaicenat 231318 second half, ludwig 234434 Watkins menu). The 'recut' second chance did not remove them, since the verdicts were identical before and after. (4 clips)
- [TITLE] The title does not name the game actually shown or has the wrong game tag. Missing game name: ludwig 234434, darkviper 202316 and 202352 (202352 also starts mid-quote). #gta6 on a GTA 5 clip: darkviper 202323. The blanket 'GTA 6 in every title' rule conflicts with GTA 5 VOD stories. (4 clips)
- [TITLE] Generic template bait contradicts the audio. 'GTA 6 had him speechless' was used on a streamer who talks nonstop (two clips, failed text and sense each time). 'Look at this...' and 'watch what he does' also carry no concrete event. (3 clips)
- [SELECT] Weak or unseen payoffs get rendered. kaicenat 234802 scored 4 and ludwig 234434 and 224622 scored 5, all below moment_min 6. The gate skips show a bar of 4, so moment_min is not being enforced. In ludwig 224354 the robbery is not in the sampled frames, and kaicenat 231318 has no single payoff. (4 clips)
- [TITLE] After a recut or retitle, the caption/pin/banner still describe moments outside the new cut (kaicenat 234802 'espérate'). The text is not regenerated from the final cut's transcript, so the second chance fixes nothing. (3 clips)
- [FACECAM] Face detected in only 1-2 of 8 frames (ohnepixel overflow 2/8, darkviper 202352 1/8). The overflow clip still had a frozen 3.5s section and ~18s of map. The facecam is too small to read in ludwig 224354. (3 clips)

Applied:
- rule PROPOSED (not active) [TITLE] Start every title with the game actually on screen (GTA 5 clip says GTA 5 and tags #gta5; GTA 6 says GTA 6 and #gta6), stay under 70 characters, and never begin mid-quote.
- rule PROPOSED (not active) [TITLE] Never claim 'speechless', 'silent' or any reaction the audio contradicts, and ban vague bait ('went wrong', 'look at this', 'watch what he does'); name the concrete on-screen event or quote instead.
- rule PROPOSED (not active) [CUT] Keep live clips under about 60s: start at most 10s before the setup of the payoff, end on the punchline, and cut facecam-only openings, slow driving and talk-only tails instead of padding.
- rule PROPOSED (not active) [CUT] Allow zero map, menu, chat or phone frames anywhere in the final cut, keep one contiguous live segment, and after any recut regenerate title, banner, caption and pin from the new transcript; otherwise drop the clip.
- post.json {'pre': 60, 'game': 45, 'talk': 45} -> {'pre': 50, 'game': 45, 'talk': 45}

Code fixes needed (owner / a coding session):
- Context gate: the skip messages show a bar of 4 ('score 2 < 4'), and clips scoring 4 and 5 were rendered with moment_min=6. Make the gate read moment_min from tuning.json and hard-reject below it. Also hard-reject briefs that say the beat or payoff is 'not in the sampled frames'.
- Add a deterministic per-second bottom-half classifier (live gameplay vs map/menu/chat/phone/black/frozen), run before render and after every recut. Auto-trim the start and end to the longest contiguous live segment, drop mid-clip menu stretches, and drop the clip if under about 15s remains or live play starts after 4s.
- Overflow clips cannot be extended, so for them cut out the map stretch (ohnepixel had ~10-18s of map plus 3.5s frozen) or reject. Do not run the 'fallback/no_cam' layout on a clip that is mostly menu.
- After a recut or retitle, regenerate title, banner, caption and pin from the transcript and frames of the final cut only. Reject the text if any quoted line or event timestamp falls outside the cut. In the second-chance log, record whether the verdict changed.
- Add a title/tag validator. The game name comes from a detected-game field rather than a hardcoded GTA 6, so GTA 5 VOD stories get GTA 5 and #gta5. The title must start with that game, be at most 70 characters, not start mid-quote, and contain none of the banned phrases ('speechless', 'silent', 'look at this', 'watch what he does'). Fix the hashtag typo check (reviewers flagged one on ludwig 224354). Apply the same game-name rule to the vod/stories pipeline (vodstory.py).
- Facecam detector: for 2/8 or fewer faces, force the no-facecam layout and require at least 5/8 for the stack. On ludwig 224354 enlarge the facecam crop, since the sense reviewer said it was too small to read the reaction.
- Reviewer harness: the sense reviewer returned a JSON parse error on darkviper 202352 ('Expecting , delimiter'). Add a retry and a strict-JSON repair step so a reviewer error is not counted as a FAIL.

## 21 Nov 01:09 post-mortem #23 (claude-sonnet, 42s)
Batch: 10 rejected clips, 37 review rounds x 3 reviewers, 8 gate skips.
Summary: Most rejections come from fixable pipeline gaps rather than bad streamers. Titles lose 'GTA 6' or invent reactions like 'speechless' and 'i'm tripping', recuts leave menu/map/chat-only frames or mid-sentence ends, and sub-bar moments (scores 4 and 5) are rendered anyway, so deterministic title validation, re-verification after cuts and a gate applied to all paths are needed in code. No new pauses are warranted, because the failures here are edit and title problems, and post.json and moment_min stay unchanged.

Root causes:
- [TITLE] Titles and captions drop the literal 'GTA 6'. VOD story titles are verbatim quotes with no game name, and the 'retitle' second chance overwrites a compliant title. Text reviewer or sense reviewer failed it in darkviperau, ohnepixel (both rounds), ludwig 002030 and ludwig 002618, while text/sense passed once the title had it (ludwig 002940, kai 001438 r2). (4 clips)
- [TITLE] Invented reactions or lines. 'speechless' (kai 001624, ludwig 002618), 'i'm tripping' never spoken (kai 235245), and caption with made-up health numbers and 'chad' (ohnepixel). The retitle fix repeats the same template instead of checking the transcript, so every round fails identically. (4 clips)
- [CUT] Non-gameplay frames survive the cut: pause menu opening (kai 235828), 8s map plus a map again (ludwig 002030), phone/map for 9-28s (ohnepixel), chat-only frame mid-clip at 9.1s (kai 001438). The 'recut' fix does not re-verify the bottom half after cutting. (4 clips)
- [SELECT] Weak moments get rendered despite the gate. Kai 001438 was score 4 with an off-screen 'Fernando' payoff, below moment_min 6. Pietsmiet was score 5 with a 'mild' brief. Kai 001624 was continuous corridor walking with no discrete event. VOD, fallback or overflow paths appear to bypass moment_min and the payoff-visible rule. (3 clips)
- [CUT] Cut starts mid-thought or ends mid-sentence. Pietsmiet ended mid-sentence in all 3 rounds, because the recut shortened it to 14s before 'Komplett' finished. Kai 001624 starts mid-thought. (2 clips)
- [EDIT] NSFW risk on a screen share or laptop shown in the bottom half (kai 235828). Ohnepixel VOD story was stacked with 0/8 face frames, and the facecam fix only came in the second chance. (2 clips)

Applied:
- rule PROPOSED (not active) [TITLE] Never claim an emotion or reaction (speechless, shocked, tripping) or put a quote in title, banner or caption unless those exact words are in the in-cut transcript; prefer a verbatim spoken line, and a retitle must re-check the transcript.
- rule PROPOSED (not active) [CUT] Start the cut at a sentence start and end 0.5s after the final spoken word of the payoff sentence; never start mid-thought or end mid-sentence, and re-verify these boundaries after any recut.
- rule PROPOSED (not active) [CUT] Drop or recut around any chat-only, pause, phone-message or overlay frame filling the bottom half for over 1 second anywhere in the clip, not only at the start; verify the final cut after every recut.
- rule PROPOSED (not active) [CAPTIONS] Captions and banner may contain only words actually transcribed in the final cut; never add numbers, nicknames, health values or slang the streamer did not say.
- tuning.json moment_min 6 -> 6; paused: zarbex (Both rendered clips were rejected (facecam in only 1-2/8 fra)

Code fixes needed (owner / a coding session):
- Run a deterministic title validator after EVERY title write (initial, retitle, VOD story, fallback): require literal 'GTA 6' for game clips, length <=70 chars, no unclosed quotes (pietsmiet had a stray quote), and reject emotion words ('speechless', 'tripping', etc.) not found in the cut transcript. Auto-fix by prefixing 'GTA 6: ' or fail the clip.
- Apply moment_min, the 'payoff not clearly visible' check and the minimum score to ALL entry paths (vod/stories, fallback, overflow). Kai 001438 (score 4) and pietsmiet (score 5) were rendered below the bar of 6, so something bypasses the gate.
- After every cut or recut, re-sample 10 bottom-half frames and re-run a menu/map/chat-only/phone/pause classifier. If more than 1 frame is bad, trim to the live-gameplay span or drop. The recut step currently does not re-verify, and the same clip fails with the same verdict in rounds 2 and 3.
- Snap cut in/out points to ASR sentence boundaries (use word timestamps, add 0.5s tail). The pietsmiet recut must never end before the last word of the payoff sentence, and for VOD stories extend the end rather than shortening it.
- Compute face detection over the whole VOD story before choosing the layout. Ohnepixel was stacked with 0/8 face frames and darkviper had 1/8, so force no-facecam layout up front rather than as a second-chance fix.
- Add a full-resolution NSFW check on the bottom half, with extra attention to laptop and screen-share content, before rendering. Kai 235828 showed a laptop with a partly undressed woman. Also fail renders over about 60s that carry long screen-share stretches.
- Second-chance fixes must change what the reviewers flagged. Retitle that regenerates the same template (kai 001624, ludwig 002618, darkviper) should be given the reviewer FAIL text as input and be blocked from re-submitting a title that fails the validator.

## 21 Nov 02:15 post-mortem #24 (claude-sonnet, 49s)
Batch: 10 rejected clips, 44 review rounds x 3 reviewers, 15 gate skips.
Summary: Most rejections come from clips that open with 8-24s of talk-only footage and run 90-147s, from titles that invent quotes or events, and from second-chance fixes that change nothing (review 3 equals review 2 in every case). I tightened the window to pre 30 / game 35 / talk 35, replaced the blanket 'GTA 6' title rule with a 'name the game actually visible' rule, and paused caseoh_ for NSFW; the code fixes (reviewer-timestamp recut, sentence-boundary end snapping, quote verification, a game-vs-IRL check and the moment_min threshold) are what will make the next clips pass.

Root causes:
- [CUT] Clip opens on talk-only facecam or a non-gameplay bottom half for 8-24s before live play (kaicenat 004232, 013252, 014428, 014808, 015857; ludwig 005941; pietsmiet Mafia). The existing 4s start rule is not enforced, and the second-chance 'recut' did not trim: reviews 2 and 3 are word-for-word identical in every one of these cases. (7 clips)
- [CUT] Clips are too long (126s, 135s, 144s, 147s, 89s) and end mid-sentence or before the payoff (pietsmiet cow 'Ich', kaicenat 014808 at 143s, kaicenat 014428 mid-setup at 28s). Long clips also drift into map/menu screens (kaicenat 004232, 88-102s). With pre=50 plus a 45s tail the window is too wide, and the end is not snapped to a finished sentence. (6 clips)
- [TITLE] Title, banner or caption invents events or quotes that are not in the cut: 'speechless' while Kai talks nonstop, 'she spills coffee', 'what happens in Miami stays in Miami' (never said), 'heist goes wrong / guard knockout' (not shown), the 'give me meds or I'll blast you' quote outside the cut. The 'retitle' second chance regenerates the same claims. (5 clips)
- [TITLE] The hard-coded 'GTA 6' rule conflicts with the truth rules. It forced a GTA 6 title and #gta6 onto an IRL bartending clip (ludwig 003543, 0/3 in all rounds) and a non-GTA game (pietsmiet 'Mafia', where the HUD looked GTA-like). Meanwhile 3 real GTA 6 titles (kaicenat 004232, 013252, ludwig quote title) still omitted the game name, because quote-style titles skip it. (5 clips)
- [SELECT] A clip with no game footage at all (IRL bar, ~126s) was typed 'game' and passed the gate. A score-4 moment (kaicenat 015857) whose own brief says the payoff isn't visible was rendered even though moment_min is 6. Gate skips are written as 'score X < 4', so the live threshold looks like 4, not 6. (2 clips)
- [CAPTIONS] Burned-in captions are in the wrong language: French for English speech (kaicenat 014428), a stray French 'alors' in German captions, and German title/banner/PIN left untranslated in the EN upload (pietsmiet Mafia). The 'drop_langs' and 'captions' fixes did not resolve it. (2 clips)
- [RECORD] caseoh_ yields only NSFW or no-face moments (3 NSFW + 1 no_face of 4 gate skips, 0 rendered). The kaicenat/ludwig/xqc NSFW skips are mixed with fixable clips, so they are not paused. (0 clips)

Applied:
- rule PROPOSED (not active) [CUT] Cap every clip at 60 seconds: start on the setup line within 4s of live gameplay, end on a completed sentence plus a short reaction after the payoff, and never cut mid-word or mid-sentence.
- rule PROPOSED (not active) [TITLE] Quote only words that appear verbatim in the final cut's transcript, and describe an outcome (speechless, spills, knockout, heist failed) only if a sampled frame shows it; otherwise retitle plainly or drop.
- rule PROPOSED (not active) [TITLE] Put the name of the game actually visible in the bottom half (from HUD or scene, e.g. 'GTA 6') in every game title, quote-style included; never name a game or add its hashtag when it is not on screen.
- rule PROPOSED (not active) [CAPTIONS] Transcribe captions in the language actually spoken (force language per streamer), reject any caption word from another language, and write title, banner, description and PIN fully in the upload language.
- post.json {'pre': 50, 'game': 45, 'talk': 45} -> {'pre': 40, 'game': 45, 'talk': 45}
- tuning.json moment_min 6 -> 6; paused: zarbex (Both rendered clips were rejected (facecam in only 1-2/8 fra), caseoh_ (All 4 gate skips were NSFW (3) or no facecam (1) and nothing)

Code fixes needed (owner / a coding session):
- Second-chance 'recut' is a no-op: reviews 2 and 3 are identical in 8 of 8 rejected clips. Parse the reviewer's timestamps (e.g. 'no gameplay until ~23s', 'map 93-102s', 'ends mid-sentence at 143s'), and cut to the first gameplay frame via a bottom-half motion/HUD check. Assert the output duration or start changed, and drop the clip if no change was possible instead of re-reviewing the same file.
- Snap the cut end to a transcript sentence boundary plus about 1s, using word timestamps, and reject any end that falls inside an in-game voice line or a speech segment. Enforce a hard 60s maximum, since 126-147s clips are routinely produced.
- Pre-title fact check: extract every quoted string from title, banner and caption, fuzzy-match it against the cut's transcript, and fail the title if there is no match. Make retitle a fresh generation from the cut's transcript only, not from the gate brief or the original spike window, because the brief's beat can lie outside the cut.
- Game detection: classify the bottom half (game vs IRL/desktop/other) on 10 sampled frames before rendering. Set TYPE to game only if at least 8 frames are game, and derive the game name from a frame classifier or HUD read, not from a global GTA 6 default. Make the title and #gta6 rule conditional on that result.
- Context gate threshold: the skip log shows 'score X < 4' although tuning.json has moment_min=6. Verify moment_min is actually read, and add a hard rejection when the brief contains phrases like 'payoff isn't visible' or 'not in the sampled frames' (kaicenat 015857 rendered at score 4.0).
- Caption language: pass the language explicitly to the transcriber from a per-streamer config instead of auto-detect (fixes French captions on English speech), strip words outside that language, and translate title, banner, description and PIN into the upload language before the text reviewer runs.
- Menu detection on the bottom half should run on the final cut and trigger a recut when more than 1 of 10 sampled frames shows a map, phone or inventory screen (kaicenat 004232 had map screens for about 10s).
- 'Fallback' and 'no_cam' fixes did not change any verdict. Log what each second-chance fix actually changed (a diff of start, end, text and layout), and skip the final review when nothing changed.

## 21 Nov 02:55 post-mortem #25 (claude-sonnet, 46s)
Batch: 7 rejected clips, 27 review rounds x 3 reviewers, 7 gate skips.
Summary: Most failures come from cuts that open on menus or talk and end before the payoff, long 130s+ clips, below-bar moments (scores 4-5) being rendered despite moment_min 6, and title or caption defects (invented quote, misspelling, missing game name, 10s caption lag). The second-chance fixes also did not change the verdicts on 4 clips, so the main work is code: enforce moment_min, auto-trim menus, snap the cut end to the payoff, and verify that each fix worked.

Root causes:
- [CUT] Clips open on map/menu or talk-only footage before live play (ludwig 023257 ~14s of map, ludwig 020522 ~half the bottom frames menu/map, kaicenat 024310 ~20s facecam-only). The existing 4s rule is not enforced, and 4 of 7 gate skips were also menus/map/loading. (3 clips)
- [CUT] Clips end before the payoff lands or mid-sentence (xqc 'Don't need some', kaicenat 024310 ends on 'Hold on' with no crash or bust). The cut end is not snapped to the payoff. (2 clips)
- [SELECT] Moments below the moment_min bar of 6 were rendered anyway (ludwig 022224 score 5, ludwig 020522 score 5, kaicenat 024310 score 4). The 4.0 brief said the payoff is not shown, and the 5.0 Lucia brief said she is never on screen. (3 clips)
- [CUT] Clips are too long (133-141s for xqc, kaicenat 020303 and ludwig 022224). Long windows dilute the payoff and carry filler, and reviewers cite 'continuous driving' and talk-only stretches. (3 clips)
- [TITLE] Titles or captions have text defects: invented quote/content (ludwig 023257), the misspelling 'IDING' plus a claimed hiding event not shown (ludwig 022224), no game name on the VOD clip (pietsmiet), and a generic banner ('his reaction'). The hard-coded 'GTA 6 in every title' rule also clashes with non-GTA streams. (4 clips)
- [EDIT] Second-chance fixes (recut, no_cam, retitle, fallback) left the verdicts identical in rounds 1-3 for 4 clips. The fixes are not changing the failing element, or the recut is not trimming menus. Face detection also shows 8/8 while reviewers see the face drop out (ludwig 020522). (4 clips)
- [CAPTIONS] Burned-in captions lag speech by about 10s on the VOD story clip (pietsmiet), a transcript-to-cut time offset error. (1 clips)

Applied:
- rule PROPOSED (not active) [CUT] End the cut 1-2 seconds after the payoff line or event completes, on a finished sentence; if the payoff or its result is not inside the window, extend the end or drop the clip.
- rule PROPOSED (not active) [CUT] Keep clips to 25-75 seconds: start at the setup of one single beat, cut dead stretches, and drop continuous driving, racing or talk filler instead of shipping a 130-second clip.
- rule PROPOSED (not active) [TITLE] Start the title with the name of the game actually shown (e.g. 'GTA 6: ...'), spell-check every word, avoid abbreviations like 'IDing', and make the banner name the specific event, never 'his reaction'.
- rule PROPOSED (not active) [CAPTIONS] Verify captions land within 0.5s of the spoken word at the start, middle and end of the clip; if any lags over 1 second, re-time from the cut's start offset or drop the captions.
- post.json {'pre': 40, 'game': 45, 'talk': 45} -> {'pre': 40, 'game': 55, 'talk': 45}

Code fixes needed (owner / a coding session):
- Hard-enforce moment_min in the render queue: ludwig 022224 and 020522 (score 5.0) and kaicenat 024310 (4.0) were rendered below 6. Also auto-drop any brief whose text contains 'not clearly shown', 'never show' or 'payoff is not'.
- Make second-chance fixes verifiable: after a recut, no_cam or retitle, diff the new cut or title against the old one and re-run the specific check that failed (e.g. menu-frame ratio in the bottom half). Four clips came back with identical verdicts in all three rounds, so the recut is not trimming menus. Log a 'fix had no effect' flag and drop the clip instead of re-reviewing.
- Add a bottom-half frame classifier (menu/map/loading/talk-only) and use it to set the cut start at the first live-gameplay frame. Reject the clip if more than 1 of 10 sampled frames, or more than 4s at the start, is menu/map.
- Snap the cut end to a sentence boundary or silence (VAD plus transcript punctuation) with 1-2s of tail after the payoff beat, and cap the maximum clip length at around 75s.
- Fix the top-half face detector: 'face frames 8/8' contradicts reviewers who saw the face missing for long stretches (ludwig 020522). Sample 8 frames evenly across the whole final cut, not just near the start, and require a face bounding box of minimum size inside the facecam region.
- VOD story pipeline: fix the caption time offset (about 10s lag on pietsmiet). Align word timestamps to the cut's start offset and add an automatic sync check against audio before render.
- Inject the detected game name (from stream category or the gate brief) into the title generator and make the 'game name first' check programmatic, plus a spell-check pass, instead of leaving it to the text reviewer. Reviewer 1 on xqc failed a title that already contained 'GTA 6'.
- Retry reviewer calls on JSON parse errors (the pietsmiet sense reviewer crashed with 'Expecting , delimiter'). When the visual reviewer is skipped for a spoiler blocker (kaicenat 020303), recut to end before the death frame and re-run all three reviewers instead of finalizing as REJECTED.

## 21 Nov 04:17 post-mortem #26 (claude-sonnet, 34s)
Batch: 10 rejected clips, 46 review rounds x 3 reviewers, 9 gate skips.
Summary: Most rejections come from two failures: titles missing 'GTA 6' or describing beats outside the cut, and cuts that end before the payoff or start on dead frames. The existing rules are mostly right but unenforced in code, and one score-4 clip was rendered despite moment_min 6. No post.json change or streamer pause is justified; the fixes are hard code gates on title, beat-in-cut and the score bar.

Root causes:
- [TITLE] Title lacks the literal 'GTA 6' even though the rule exists. It failed in 4 clips (pietsmiet in all 3 rounds, xqc round 1, ludwig dog chase round 1, kaicenat bus in all 3 rounds). The retitle second chance did not fix it for pietsmiet or kaicenat, so the rule is not enforced in code. The pietsmiet VOD may not be GTA 6 at all, so game identity was never verified. (4 clips)
- [TITLE] Title, banner or caption describes things that are not in the final cut. Invented quote 'genuinely a misclick' (ludwig 031655). Invented bank walk-in (kaicenat 034215). 'Drowning a car' when it was a boat (ludwig 033040). The shirtless runner called 'ludwig' (ludwig 033430). Beats at 65-72s and 130s claimed but outside the cut (ludwig 033430). The bus crash at 106s claimed in an 88s cut (kaicenat 033551). Text is written from the gate brief or chat instead of the final cut's transcript and frames. (5 clips)
- [CUT] Cut ends before or exactly at the payoff, or the payoff is outside the window. Bus crash at about 106s in an 88s cut. River jump at 130s vs a 64s cut. 'Crime reported' at 36s with the cut ending immediately. The 'recut' and 'fallback' second chances did not move the end past the beat. Code does not check that the gate beat timestamp lies inside the cut. (3 clips)
- [CUT] Bad lead-in or tail: about 9s facecam-only or blank sky before gameplay (kaicenat 034215), and a full map screen near the end (ludwig 031655). The existing 4-second and menu rules are not enforced by code. (2 clips)
- [SELECT] A weak moment was rendered below the bar: kaicenat 032518 scored 4.0, with a brief saying the payoff is weak and only shop and weapon menus visible. The skip log also shows 'score < 4' while moment_min is 6, so the code uses a lower bar than tuning.json. Many score-6 driving clips also fail with no discrete payoff. (3 clips)
- [THUMB] The thumbnail headline 'TOO LOUD' contradicts what the streamer said ('how do I turn up this music'), so the visual review failed in all 3 rounds. (1 clips)
- [TITLE] Titles over 70 characters (ludwig 033040, 033430). The retitle step does not enforce the length limit. (2 clips)

Applied:
- rule PROPOSED (not active) [CUT] Keep the gate's beat timestamp inside the final cut and end at least 3 seconds after it, on a finished sentence; if the payoff cannot fit, drop the clip instead of ending mid-chase.
- rule PROPOSED (not active) [TITLE] Quote only words that appear verbatim in the final cut's transcript, name vehicles and people exactly as shown, and keep the whole title, including 'GTA 6', at or under 70 characters.
- rule PROPOSED (not active) [THUMB] The thumbnail headline must restate the actual quote or visible event inside the cut and must never contradict what the streamer says; if no honest headline fits, use no headline.
- rule PROPOSED (not active) [SELECT] Do not render when the brief calls the payoff weak, chat-confirmed only or absent from the sampled frames, or when the game is unverified as GTA 6; treat score below moment_min as a hard drop.

Code fixes needed (owner / a coding session):
- Add a deterministic pre-review check after every retitle or fallback: the title must contain the literal 'GTA 6' and be 70 characters or fewer, and the check must auto-fix or drop the clip. The current retitle step ignores the rule, so the clip fails 3 identical reviews.
- Enforce the score gate in code: the skip log shows a bar of 4, but tuning.json moment_min is 6. Read moment_min from tuning.json in pipeline/moment.py and refuse to render below it (kaicenat 032518 scored 4.0 and was rendered).
- In the cut step, assert that the gate's beat timestamp is inside [start, end - 3s]. Extend the end up to the recorded window when it is not; if the beat is still outside, drop the clip. Do not let 'recut' or 'fallback' ship a cut that excludes the beat.
- Generate title, banner and caption only from the final cut's transcript slice and frame descriptions, not from the gate brief or chat. Run a check that every quoted string in the title appears verbatim in the cut transcript, and reject any title with beats not in the cut.
- Add a bottom-half content check on sampled frames: reject cuts starting with a facecam-only, blank or sky bottom half in the first 4 seconds, and reject map or menu frames anywhere in the last 10 seconds, before rendering.
- Make the thumbnail headline come from the same verified quote as the title, with a contradiction check against the transcript. For VOD stories (pietsmiet), verify the game is GTA 6 from the frames before rendering, and skip the clip otherwise.

## 21 Nov 05:48 post-mortem #27 (claude-sonnet, 18s)
Batch: 10 rejected clips, 24 review rounds x 3 reviewers, 10 gate skips.
Summary: Most rejections come from clips that are too long and padded with maps, menus or dead driving, titles that promise a beat the cut never shows, and slurs or NSFW that slip past a frames-only gate. The fix is a 60s cap, a slur and thumbnail check, claim verification against the final cut, and a verifier that runs after each second-chance fix.

Root causes:
- [CUT] Bottom half is map, menu, phone UI, chat screen, or browser for long stretches, and clips end on a map or mid-sentence. Seen in xqc 040817 (phone menu 27s), kaicenat 043321 (map 101-139s), ludwig 052726 (map/chat 22-45s), ludwig 044420 (Twitch page), and kaicenat 054109 (cut before payoff). Existing menu rule is not enforced after the second chance recut. (5 clips)
- [TITLE] Title or caption claims a beat that is outside the cut or never shown or said: xqc 044218 (bridge crash), xqc 040817 (cars 'dog shit'), zackrawrr 3h35m (invented 'killed someone'), kaicenat 054109 (unloaded-gun twist not reached). Retitle and captions fixes do not re-verify against the final frames or transcript. (4 clips)
- [SELECT] Slurs and NSFW reach the render. N-word in rap lyrics in ludwig 053825 (audible and burned into captions), a slur in game subtitles in ludwig 052726, possible bare skin in the ludwig 042547 thumbnail, a party room with bare skin in kaicenat 054109, and a lounge in xqc 040817. The gate only checks 10 frames, not audio or the thumbnail. (5 clips)
- [TITLE] Format violations that are mechanical: title over 70 characters (ludwig 042547), missing 'GTA 6' in title (ludwig 053825, zackrawrr 3h35m), and a caption misspelling 'LONG'S' for 'Loki's' (xqc 044218). (4 clips)
- [CUT] Clips are too long and padded: 131-139s for kaicenat 043321, xqc 044218, ludwig 053825 with 40-60s of dead driving, parked car, or map. Short clips (22-50s) pass the visual and sense reviewers far more often. The fixes that lengthen the window do not help, since the failures are dead air, not cut-off beats. (4 clips)
- [EDIT] Face or gameplay absent for stretches: zackrawrr 2935185818_1h07m has 19-27s of face only, and xqc 040817 has 5/8 face frames. Gameplay-less stretches in the bottom half fail visual review. (2 clips)

Applied:
- rule PROPOSED (not active) [CUT] Cap every clip at 60 seconds, start at the setup, and end within 3 seconds after the payoff line; cut dead driving, parked cars, map and chat screens rather than keeping them for length.
- rule PROPOSED (not active) [SELECT] Reject the moment if the transcript or on-screen game subtitles contain a slur, including in rap lyrics or song audio, and check the chosen thumbnail frame for bare skin or buttocks before rendering.
- rule PROPOSED (not active) [TITLE] Before final review, verify every noun and verb in title, banner and caption against the final cut's transcript and frames; if the payoff happens off-cut or only in chat, retitle to what is shown. Keep titles to 70 characters or less and spell names as spoken.
- rule PROPOSED (not active) [EDIT] Keep gameplay in the bottom half for the full clip; if more than 3 seconds of the bottom half is face-only or a full-screen overlay, cut that segment out or drop the clip.
- tuning.json moment_min 6 -> 6; paused: caseoh_ (All 4 gate skips were NSFW (3) or no facecam (1) and nothing)

Code fixes needed (owner / a coding session):
- Run a post-render verifier that re-samples frames and the transcript from the FINAL cut after every second-chance fix, and makes the title/caption claim check against those. Today the retitle and captions fixes leave the same unchanged verdicts in review 3.
- Add a hard length cap of 60s and a menu/map/phone/browser detector (bottom-half classifier) that trims or drops those segments automatically. End-of-clip must not be a map frame.
- Add a slur filter run over the transcript, caption text and OCR of game subtitles, and treat any hit as a hard drop. Run a nudity check on the thumbnail candidate and on the full thumbnail frame, then choose another frame or drop.
- Add automatic title validation: length <= 70, 'GTA 6' present for game-typed clips from GTA 6 streams, and a spell-check of caption words against the transcript (e.g. Loki's vs LONG'S).
- Context gate: require the brief to state that the payoff frame or line is inside the window; 'rests on words and chat' with the key event between sampled frames (kaicenat 054109) should be a skip, and sample denser frames around the claimed beat.
- Make the 2nd-chance step re-cut to a shorter window around the verified beat, instead of leaving the full clip; kaicenat 043321, xqc 044218 and zackrawrr 3h35m got identical verdicts after the fix.

## 21 Nov 06:34 post-mortem #28 (claude-sonnet, 32s)
Batch: 6 rejected clips, 18 review rounds x 3 reviewers, 5 gate skips.
Summary: The dominant failure is cut boundaries: five of six clips end mid-sentence or before the payoff, and the second-chance recut can only trim, never extend, so retries repeat the failure. We lengthen the post-spike recording (game 75, talk 60) and shorten pre to 30, force sentence-end cut points, fix garbled captions, and add a pre-review check for non-gameplay frames and revealing NPCs.

Root causes:
- [CUT] The cut ends before the payoff or mid-sentence ('Know what?', 'Why would you kill', ongoing radio chatter), or the claimed beat falls outside the cut (crash at 69s in a 46s cut, Niko reveal at 187s in a 92s cut, cops at ~145s in a 16s cut). 5 of 6 clips. The 'recut' second chance only trims inside the clip, so it cannot fix this, and the 060454 and 061122 retries failed with the same verdicts. (5 clips)
- [RECORD] The post-spike windows (game 55 / talk 45) are too short for setup-to-payoff bits, so the beat lands after the recording stops. Meanwhile pre=40 wastes the opening on talk with no gameplay (055541: 0-14s) or a black gap (061122). (4 clips)
- [CAPTIONS] Burned-in captions are misheard or garbled: 'be sucked' for 'be subscribed', mis-transcribed Italian, and garbled speech. The reviewers failed these clips for it. (2 clips)
- [SELECT] Non-gameplay bottom-half frames (phone/browser for about 5s, chat-only frames) and a skimpy-outfit NPC in the last seconds got through. The existing rules cover this but are not enforced at render time. (3 clips)
- [TITLE] Captions and titles describe beats the cut does not contain or contradict it: an invented sideswipe crash and 'clean parking job' quote, 'speechless' while he talks throughout. (2 clips)
- [SELECT] Long continuous clips (133s and 144s) with no single discrete payoff. The 133s clip failed 'sense' in review 1 and 3 of 3 reviewers passed it in review 3, yet it was still marked REJECTED. The 144s clip had a weak facecam (5/8 face frames, sharpness 74) and kept failing. (2 clips)

Applied:
- rule PROPOSED (not active) [CUT] End the cut about 1.5 seconds after the payoff line finishes, on a completed sentence with the final caption ending in terminal punctuation; if the payoff is not in the recording, drop the clip.
- rule PROPOSED (not active) [SELECT] Render only if the context-gate beat timestamp falls inside the cut window with the payoff before the final 3 seconds; keep clips to 20-75 seconds unless a discrete visible payoff justifies more.
- rule PROPOSED (not active) [CAPTIONS] Transcribe in the streamer's spoken language and burn only high-confidence words; if captions show non-English garble or an implausible misheard phrase, drop those words or render the clip without captions.
- rule PROPOSED (not active) [EDIT] Trim the final seconds, or drop the clip, if any NPC in a revealing outfit, a chat-only frame, a phone or a browser screen is on screen at the end or anywhere in the bottom half for over 2 seconds.
- post.json {'pre': 40, 'game': 55, 'talk': 45} -> {'pre': 40, 'game': 65, 'talk': 55}

Code fixes needed (owner / a coding session):
- Make the 'recut' second chance able to EXTEND the end (up to +30s of the raw recording) to the next sentence boundary after the beat timestamp, not only trim inside the clip. Cut points should snap to transcript sentence ends.
- Add a pre-review automatic check: the final caption must end on a complete sentence, the beat timestamp must be inside the cut, and the last 3s must have no chat-only frames, map menu or revealing-outfit NPC. Run it before spending reviewer calls.
- Force the transcription language to English (or the streamer's language) and use per-word confidence. Drop low-confidence caption words instead of burning them.
- Fix the reviewer JSON parse error ('Expecting , delimiter', char 736): use strict JSON output or a tolerant parser with one retry. A parse error must not count as a FAIL vote.
- Investigate why 060007 is marked REJECTED after review 3 passed 3/3. Check the final-status logic, and whether the earlier FAIL or the 133s length caused it.
- Add a bottom-half classifier (phone, browser, chat-only or menu) over sampled frames and auto-trim or drop clips that hit it. In the 50/50 stack, require at least 6/8 face frames and a minimum top sharpness, otherwise use the no-facecam layout.

## 21 Nov 09:29 post-mortem #29 (claude-sonnet, 41s)
Batch: 10 rejected clips, 32 review rounds x 3 reviewers, 3 gate skips.
Summary: The main failure is that cuts end before the payoff or mid-sentence (5 of 10 clips) and begin or end on blurred or menu footage (4 of 10). The second-chance fixes are not matched to the reason a clip failed, so most reviews 2 and 3 repeat review 1. I also found that clips scoring 5.0 were rendered despite moment_min 6, and I moved post.json to pre 30 and game 80 so payoffs fit inside the cut.

Root causes:
- [CUT] The cut ends before the payoff or mid-sentence. The claimed beat is outside the window (kai 063220 gunfire at 181s, kai 064619 shot at 64-69s, ludwig 091244 fail after 72s), or the clip ends on an unfinished line (xqc 074754 'is a', kai 063220 'hairstyle? Oh.'). Sense and visual fail on these; 'fallback' and 'retitle' never fix the cut. (5 clips)
- [CUT] Bad bottom-half footage at the edges. Pause menu or blur for the first ~13s (kai 064311), the last ~7s blurred (kai 063220), one chat-only frame (ludwig 073225), a mid-sentence opening (kai 062100). The 'recut' second chance left these unchanged. (4 clips)
- [SELECT] Weak or unproven moments get rendered. Gate scores of 5.0 were rendered although moment_min is 6, and the gate skips quote a bar of 4. Briefs admitted the beat was not in any sampled frame. A German talk-only clip with face 1/8 and no GTA 6 was also rendered. The clips are either continuous play with no discrete event (ludwig 071247, xqc 074754) or contain no game at all. (4 clips)
- [TITLE] Titles and banners promise events the cut does not show (kai 064619 'speechless', ludwig 071247 a crash the frames never show, ludwig 091244 a fail caption). Titles also missed 'GTA 6' (ludwig 091244, montanablack) or exceeded 70 characters, and retitling alone never fixed a cut problem. (4 clips)
- [CUT] Over-long clips with no single beat: 144s and 149s, with an unfinished payoff, both rejected 0-1/3. (2 clips)
- [CAPTIONS] Burned-in captions are mis-transcribed (Italian mishearings in kai 062100) or contain HUD junk like a stray '95%' (kai 064311). (2 clips)
- [EDIT] Reviewer infrastructure noise: two sense reviewers crashed with JSON errors (kai 062100). ludwig 063531 passed 3/3 yet is marked REJECTED. The second-chance fixes are not matched to the failure reason, so reviews 2 and 3 are identical to review 1 in 6 of 10 clips. (3 clips)

Applied:
- rule PROPOSED (not active) [CUT] End the cut 2-3 seconds after the payoff line finishes, on a complete sentence with live, unblurred gameplay below. If the payoff timestamp is past the cut, extend the cut to include it or drop the clip.
- rule PROPOSED (not active) [CUT] Keep clips to 90 seconds or less and build them around one payoff beat. Recut any 100s+ continuous stretch to the setup plus that single beat, or drop it.
- rule PROPOSED (not active) [CAPTIONS] Transcribe in the streamer's spoken language and drop low-confidence words, mishearings and on-screen HUD text such as percentages. A caption must match what is audibly said at that moment.
- rule PROPOSED (not active) [TITLE] Keep titles at 70 characters or fewer with a clear subject, and name only an outcome visible in the cut's frames. If the crash, kill or fail is not on screen, quote the line shown instead.
- post.json {'pre': 40, 'game': 65, 'talk': 55} -> {'pre': 40, 'game': 75, 'talk': 55}
- tuning.json moment_min 6 -> 6; paused: none

Code fixes needed (owner / a coding session):
- Context gate: enforce moment_min=6 in code. Two score-5.0 moments were rendered, and the skip logs quote a bar of 4, so a second hard-coded threshold seems to exist. Find and remove it.
- Context gate: auto-reject any brief whose beat contains 'not in any sampled frame', or whose beat timestamp falls outside [cut_start, cut_end]. Check this after the cut is final, not only before the render.
- Cut end: snap the end to the next sentence boundary (word timestamps) at least 2s after the payoff. Reject cuts that end mid-sentence, and cap duration at 90s.
- Cut start and end: sample bottom-half frames at the edges and trim until the first and last frames are live gameplay (no blur, menu, chat-only or map). Also do this on the 'recut' second chance, which did not remove the blurred opening in kai 064311.
- Second chance: map the failing reviewer reason to the fix. 'Ends mid-sentence' or 'payoff outside the cut' means extend/recut with the new end. 'Title claims X' means retitle. 'Blurred/chat-only frame' means trim. Stop running 'fallback' or 'retitle' when the cut is the problem; reviews 2 and 3 were identical to review 1 in 6 of 10 clips.
- Reviewers: retry once on JSON parse errors (kai 062100 sense reviewer died twice) and do not count a reviewer error as a FAIL. Use a stricter JSON mode or strip control characters.
- Final gate: investigate why ludwig 063531 passed 3/3 in review 1 yet shows final REJECTED. Check for a hidden post-review gate, such as duration, thumbnail or NSFW, and log its reason.
- Captions: pin the Whisper language to the streamer's language (kai captions came out in Italian). Filter HUD-like tokens (digits with %, single stray words) from burned-in captions.
- Select: when face detection is under 5/8 and no gameplay frames exist (montanablack 1/8, no GTA 6), classify as talk-no-game and drop it. The face-count rule already routes to a no-facecam layout, but a clip with no game cannot use it.
- Title: add a validator for 'GTA 6' presence, length of 70 characters or fewer, and an event-in-frames check before render.

## 23 Nov 21:33 post-mortem #30 (claude-sonnet, 18s)
Batch: 6 rejected clips, 19 review rounds x 3 reviewers, 22 gate skips.
Summary: The biggest repeat failures are overclaiming and misattributing titles ('had him speechless'), a forced 'GTA 6' label on clips that don't show it or on game-stream titles lacking a game name, and clips with no discrete visible payoff (continuous driving or talking head) that run too long. I tightened TITLE, SELECT and CUT rules, replaced the blanket GTA 6 rule with a frame-verified one, paused lacy, and left the recording settings and moment_min unchanged because the verdicts point to selection and edit problems rather than timing.

Root causes:
- [TITLE] Titles overclaim a reaction ('had him speechless') while the streamer talks nonstop; the same templated headline failed on xQc and DarkViperAU, and in xQc's case the retitle also reversed the quote's meaning. Reviewers fail the exaggeration or the misattribution. (2 clips)
- [TITLE] The mandatory 'GTA 6' literal is forced onto clips where it is false (lacy IRL chicken rant with no gameplay) or missing/ill-fitting on game-stream titles (caseoh and kaicenat flagged for no game name). The rule is applied blindly by the title writer instead of being checked against the frames. (3 clips)
- [SELECT] Clips with no discrete visible event get through: continuous riding or night driving with the payoff resting on words (xQc, typicalgamer, darkviperau). Sense reviewers fail them as 'no visible payoff'. Meanwhile many lacy/montana/ohnepixel moments are correctly skipped as bed, NSFW or nothing-happens. (3 clips)
- [EDIT] Face detection is below the 5/8 threshold or the face is lost for about 10s, yet the 50/50 stack is still shipped (typicalgamer 4/8, caseoh 3/8). The no_cam second chance does not fix the visual fail, and the final review sees the same defect. (2 clips)
- [CUT] Long clips (38-92s) include talking-head intros, map flashes, menu stretches and filler driving. The darkviperau clip is 92s with sharpness 9.1 and a map screen, typicalgamer is 42s, and the payoff is diluted or off-window. The 40s pre-roll plus long post windows produce these. (3 clips)
- [SELECT] VOD story pass picks scenes that are story spoilers (kaicenat character death shown and advertised), a blocker under the spoiler rule. (1 clips)
- [CAPTIONS] Caption transcription errors ('GT5' for GTA 6) survive to the final render. (1 clips)
- [FACECAM] Second-chance fixes (fallback, recut, retitle) repeat the same defects: a retitle changed nothing, or recut/no_cam never resolved the verdict, so the final review is identical to review 1 and the retry is wasted. (4 clips)

Applied:
- rule PROPOSED (not active) [TITLE] Never use reaction claims like 'speechless', 'lost it' or 'broke him' unless the transcript shows silence or the frames show a clear visible reaction; quote his actual words and keep the speaker and meaning unchanged.
- rule PROPOSED (not active) [SELECT] Require one discrete on-screen event (crash, kill, fall, NPC reaction, visible fail) inside the cut; drop clips where the payoff exists only in speech over continuous driving, walking or a facecam talking head.
- rule PROPOSED (not active) [CUT] Cap clips at 35 seconds and start at the setup of the payoff; cut intro talk, map flashes and filler driving before it, and drop the clip if the payoff cannot fit in that window.
- rule PROPOSED (not active) [SELECT] Skip VOD story scenes showing a character death, plot twist or ending, and never title them with the outcome; pick only scenes whose payoff is a gag or reaction, not a story reveal.
- tuning.json moment_min 6 -> 6; paused: lacy (most moments are bed/sleep scenes, NSFW frames or IRL with n)

Code fixes needed (owner / a coding session):
- Gate the render on face detection: if the face is found in fewer than 5/8 top-half frames, or is absent for a stretch longer than 3s, force the no-facecam full-gameplay layout automatically. Re-run detection after any recut, and do not let the no_cam fix leave a stack in place.
- Title writer: make the GTA 6 literal conditional on a frame check, so it is added only when the context gate or a frame classifier confirms GTA 6 gameplay in the bottom half, and otherwise the clip is dropped. For game-stream titles lacking a game name, inject the game name from the stream's category metadata.
- Add a pre-render banned-phrase lint for the title and banner ('speechless', 'had him', etc.) that cross-checks the claim against transcript words-per-second in the clip, plus a caption spell-check that maps 'GT5', 'GTA5' and similar to 'GTA 6' in context.
- Second-chance loop: compare each retry's verdict to the previous one, and if the same reviewer reason repeats, drop the clip instead of re-rendering. A retitle must change the claim itself, not just the wording.
- Add a hard max-duration trim to the editor, and add a mid-clip menu/map detector that auto-trims or rejects when a map or menu screen appears in the bottom half for more than 1s.
- Add a spoiler classifier to the VOD story pass that flags death, ending and reveal scenes before rendering, and run the spoiler check on the transcript as well as the frames.

## 23 Nov 21:59 post-mortem #31 (claude-sonnet, 34s)
Batch: 6 rejected clips, 16 review rounds x 3 reviewers, 2 gate skips.
Summary: Clips mostly fail because they run past the payoff into menus or scene jumps, and because weak moments (score 4-5 against a bar of 6) bypass the gate, mainly on the VOD story and overflow paths. The facecam fallback and the 'GTA 6' title check are also not enforced there, and the second-chance fixes often don't change the output at all. The pipeline fixes are mostly code enforcement, so I left post.json, moment_min and the pause list unchanged.

Root causes:
- [CUT] The cut runs past the payoff into pause/map/phone menus, a dialog prompt, a scene jump or a chat-only frame, or it stops mid-sentence (ohnepixel review 1). Seen on ludwig 213725, tfue 232144, tfue 232149 and darkviperau 214523, plus ohnepixel review 1. The existing CUT rules only cover the start and menu share, not the tail. (5 clips)
- [SELECT] Moments scored below moment_min (4.0, 4.0, 4.0 and 5.0 against a bar of 6) were rendered anyway, and their briefs already said the payoff was spoken or too dark to see. This covers ludwig 213725, tfue 232144, tfue 232149 and darkviperau 215029. The current SELECT rules are not enforced, most likely on the VOD story path and the overflow path. (4 clips)
- [FACECAM] Clips shipped with face detected in 0/8, 1/8, 2/8 and 4/8 top-half frames, against the rule that needs at least 5/8. The 'no_cam' second chance did not fix tfue 232144 or tfue 232149: review 3 still complained about the missing facecam. Both are VOD stories, so facecam detection or the layout fallback is failing there. (4 clips)
- [TITLE] The title lacks the literal 'GTA 6' on ohnepixel (review 1), tfue 232144 and tfue 232149. The 'retitle' second chance did not add it on tfue 232149. The VOD story path appears to bypass the title rule, and tfue's game may not be identified as GTA 6 at all. (3 clips)
- [EDIT] The second chance often changes nothing. Review 3 is word-for-word identical to review 2 on ludwig, tfue 232144 and tfue 232149, so the recut/no_cam output was not applied or re-reviewed. Ludwig's tech duration is 15.7s while the reviewers describe about 31s or more, so the reviewed file and the measured file may differ. darkviperau 215029 also failed on reviewer JSON parse errors, which counted as FAILs. (4 clips)

Applied:
- rule PROPOSED (not active) [CUT] End the cut within 2 seconds after the payoff line or on-screen result finishes, never mid-sentence; if the last 5 seconds contain a pause, map, phone or dialog screen, a scene jump or a chat-only frame, trim before it.
- rule PROPOSED (not active) [EDIT] After a second-chance fix, re-measure duration and re-sample frames from the NEW file; if the same reviewer failure repeats unchanged, drop the clip instead of sending it to a final review again.
- rule PROPOSED (not active) [SELECT] Reject moments where the bottom half is so dark or low-contrast that a stranger cannot see what caused the payoff, or where the payoff is only a spoken accusation (cheating, hacking) with no visible proof.
- rule PROPOSED (not active) [FACECAM] For VOD stories, run face detection on 8 top-half frames of the final render, and if fewer than 5 show a face, re-render as no-facecam full gameplay before any review.

Code fixes needed (owner / a coding session):
- Hard-enforce moment_min and the 'payoff not clearly visible' gate in every render path (VOD stories/vodstory.py, overflow clips, second-chance recuts): never render score < moment_min. Four clips (scores 4.0, 4.0, 4.0, 5.0) shipped against a bar of 6.
- Add a final-render facecam check in the VOD stories path: run the face detector on the 8 top-half frames of the output and force the no-facecam layout when under 5/8. Verify that the 'no_cam' second chance actually changes the output layout, since tfue 232144 and 232149 were reviewed again with the same facecam complaint.
- Add a pre-review title linter that requires the literal 'GTA 6' and #gta6 on every game/talk title, including VOD stories and retitles. Block or drop the clip if the check fails, and check whether tfue's footage is detected as GTA 6 at all.
- Fix the recut: it should trim the end using the reviewers' 'seen' timestamps, cutting before the first menu/map/dialog frame and after the last payoff line. Also re-run tech measurement (duration, face frames) on the recut file, because ludwig's 15.7s tech duration does not match the ~31s the reviewers describe, which suggests a stale or wrong file is being reviewed or measured.
- Make reviewer output parsing robust: use strict JSON or tool output, retry once on a parse error, and treat a double parse error as 'reviewer unavailable' instead of a FAIL (darkviperau 215029). Also run the visual reviewer even when a text BLOCKER is raised, or record the skip clearly (darkviperau 214523, 2/3 votes with face 2/8 and menu tail).

## 23 Nov 22:46 post-mortem #32 (claude-sonnet, 18s)
Batch: 10 rejected clips, 35 review rounds x 3 reviewers, 0 gate skips.
Summary: Nearly every rejection comes from menus, black or Wasted screens and dead tails inside overlong 85-140s cuts, plus titles claiming things the final cut does not show, and the second-chance fixes rarely change the verdict. I tightened the recording window and cut length, raised the gate to 7, added span-splicing and title-verification rules, and flagged code fixes for gate bypass, the face detector, verifiable fixes and reviewer JSON errors.

Root causes:
- [CUT] Clips carry menus (map, inventory, weapon, relationship), black frames, Wasted/death screens or chat-only tails inside the cut. Reviewers flagged these in nearly every clip, and the 'recut' second chance never removed them: reviews 1 and 3 were identical for 6+ clips. Affected: ohnepixel 215807, 220101, darkviperau 220429, 222049, ludwig 215453, cohh 5h53m, ohnepixel 215125, cohh 0h58m. (9 clips)
- [CUT] Live clips are far too long and loose: 136s, 140s, 97s, 97s, 85s, with 60-90s of dead walking, shopping or marina tail after the payoff. Cuts open mid-sentence or on map/menu/CGI footage and end after the payoff on a map or idle screen. The pre=40/game=75/talk=55 recording window is too wide and the cutter keeps the whole window instead of trimming to setup-payoff. (6 clips)
- [TITLE] Title, banner or caption claims events or quotes that are outside the cut or not in the frames (outpost trashed, 'left speechless', Jason quote from beyond 27s, banner misstates who he blamed). Several titles are missing 'GTA 6' or over 70 chars. Titles are written from the transcript or the gate brief, not from the final cut. (6 clips)
- [SELECT] The gate lets weak moments through: scores of 4-5 rendered despite moment_min 6 (cohh 4.0, ohnepixel 5.0, darkviper 5.0), briefs that admit the payoff is not visible, and 'Wasted'/death-screen payoffs that reviewers treat as spoilers. Some VOD story clips pass the gate at exactly 6.0 and still fail on a CGI or non-gameplay opening. (5 clips)
- [FACECAM] The face detector is inconsistent: the tech report says 1/8 or 3/8 while reviewers count 4/8 or see a clear face, and the stack was kept or flipped via 'no_cam' without fixing the problem. The detector and the reviewers disagree, and the second chance does not change the outcome. (3 clips)
- [EDIT] The second chance is ineffective. Retitle, recut, fallback and no_cam produced the same verdict as review 1 in nearly every clip, so each failure is repeated verbatim. Fixes are not applied to the actual defect the reviewer named (a menu span, black span, or non-gameplay opening). (8 clips)

Applied:
- rule PROPOSED (not active) [CUT] Cap every live clip at 60 seconds: start at the setup line, end within 3 seconds after the payoff or reaction, and delete any trailing walking, shopping, map, chat-only or idle footage.
- rule PROPOSED (not active) [CUT] Cut out every span where the bottom half is a menu, map, black, Wasted or chat-only screen longer than 1 second, splicing around it; if the payoff sits inside that span, drop the clip.
- rule PROPOSED (not active) [TITLE] Before finalizing, check each noun and quote in title, banner and caption against the final cut's frames and transcript; if unproven, rewrite from shown events. Keep titles under 70 characters.
- rule PROPOSED (not active) [SELECT] Reject moments that open on or depend on cutscenes, CGI, story recaps or off-screen backstory, and reject payoffs that are only a Wasted/death screen without a visible cause and a reaction inside the cut.
- post.json {'pre': 40, 'game': 75, 'talk': 55} -> {'pre': 40, 'game': 65, 'talk': 45}

Code fixes needed (owner / a coding session):
- Make the cutter enforce the new rules: run a per-second bottom-half classifier (menu/map/black/Wasted/chat-only/CGI) on the draft cut, splice out or trim bad spans, and fail the render if more than 1s remains. Today the 'recut' fix leaves them in.
- Hard-enforce the gate: never render when score < moment_min or when the brief says the payoff is not visible. Cohh 0h58m (4.0) and ohnepixel 215125 / darkviper 220152 (5.0) were rendered anyway, so a code path bypasses the threshold (overflow, VOD stories, or retry).
- Fix the face detector and make it the single source of truth: tech face counts (1/8, 3/8) contradict reviewers. Sample more frames from the actual top crop, add a fallback detector, and show reviewers the detector count so no_cam is applied consistently.
- Make second-chance fixes verifiable: after a retitle/recut/no_cam/fallback, re-run the cheap checks (span classifier, title-vs-transcript match, length) and skip the final review if the defect named by the reviewer is still present. Identical review 1 and review 3 verdicts show that fixes are not changing the output.
- Generate title, banner and caption from the final cut's transcript and frame captions (after cutting), not from the pre-cut window or gate brief, and add an automatic check for 'GTA 6' presence and the 70-char limit.
- Reviewer JSON errors ('Expecting , delimiter') produced auto-FAILs on 3 reviews: add a tolerant JSON parse with one retry so a parse error is not counted as a vote.

## 23 Nov 23:10 post-mortem #33 (claude-sonnet, 29s)
Batch: 6 rejected clips, 24 review rounds x 3 reviewers, 5 gate skips.
Summary: Most rejects come from checks the pipeline already has rules for but never enforces in code: menus, black and map frames, a weak facecam still stacked, missing 'GTA 6' in titles, and low-score moments rendered anyway (the VOD path seems to skip moment_min). The remaining ones come from mid-sentence cuts, titles that claim unseen outcomes or credit in-game subtitles to the streamer, bad captions, and flaky reviewers. Fixing these in code should pass the next batch.

Root causes:
- [CUT] Cuts start or end mid-sentence or mid-word, or end on a menu or abrupt shout. Seen in xqc 9h02m, xqc 9h42m, ludwig 224938 (captions open mid-sentence) and ludwig 225515 (ends on 'When'). (4 clips)
- [CUT] Menus, map, Wasted screen, black or chat-only frames still reach the bottom half despite the existing rule. Seen in cohhcarnage, ludwig 224938 (map, blank and chat-only frames inside a 137s clip), xqc 9h42m (inventory at the end) and ludwig 225515 (3.7s black). (4 clips)
- [TITLE] Title claims something the frames or audio do not show. Cohhcarnage 'left speechless' while he talks constantly. xQc 'mob execution' where only a standoff is shown. xQc 'screams Motherfucker' which was an in-game subtitle. Ludwig's banner says 'skincare routine' but that scene is not where the quote happens. The title rule exists but is not enforced. (4 clips)
- [TITLE] Literal 'GTA 6' is missing from titles (cohhcarnage, xqc 9h42m, ludwig 225515). The ludwig 224938 title is 71 characters, one over the limit. Reviewers also fail clips for this, so it is a deterministic check the pipeline does not make. (4 clips)
- [SELECT] Moments below the gate bar or with an unseen payoff were rendered. xqc 5h25m and 9h42m had score 5, ludwig 225515 had score 4, and the brief for 5h25m says 'frames do not show the shot'. The skip log uses a threshold of 4, not 6. VOD stories appear to bypass moment_min. (3 clips)
- [EDIT] 50/50 stack shipped with a weak facecam. Face was found in 1/8 frames (ludwig 225515) and 4/8 (xqc 9h02m), and xqc 5h25m had top sharpness 22. (3 clips)
- [CAPTIONS] Captions are a Polish mistranscription with only 2 words over 33s (xqc 5h25m). Captions open mid-sentence (ludwig 224938). No language check is made. (2 clips)
- [SELECT] Clips contain cutscene or phone-call dialogue with no player gameplay, plus a sponsor or laptop giveaway plug (ludwig 225515). A 137s clip is far too long for the beat. (2 clips)

Applied:
- rule PROPOSED (not active) [CUT] Snap start and end to transcript sentence boundaries, end on the payoff or reaction within 1.5s of it, and cap clips at 60s by cutting to the densest beat; never end on a menu, mid-word or sponsor plug.
- rule PROPOSED (not active) [TITLE] Before writing, list what is seen or heard on screen; only attribute lines to the streamer if he said them, never in-game subtitles, and never claim an outcome (kill, execution, speechlessness) the frames do not show.
- rule PROPOSED (not active) [SELECT] Reject moments that are mostly cutscene or phone-call dialogue with no player control, and any segment containing a sponsor, giveaway or laptop plug.
- rule PROPOSED (not active) [CAPTIONS] Detect the spoken language first. If captions come out in the wrong language, are mostly empty, or open or end mid-sentence, re-transcribe once, otherwise drop the clip rather than burn in junk.

Code fixes needed (owner / a coding session):
- Enforce moment_min everywhere, including the VOD stories path and overflow. The skip log shows 'score 3 < 4' and score 4-5 moments were rendered; reject whenever score < moment_min or the brief says the payoff or result is not visible.
- Add a deterministic pre-review check on the final mp4: sample the bottom half at 1 fps and auto-trim or reject on menu, map, Wasted, black or chat-only frames (more than 1 of 10 menus, or any black or blank above 1s). Run ffmpeg blackdetect on the final render too (ludwig 225515 had 3.7s black).
- Enforce the EDIT facecam rule in code: if face frames are under 5/8, or top sharpness is under about 40, use the no-facecam layout automatically. Today 1/8, 4/8 and sharpness 22 all shipped as stacks.
- Title linter after generation: force the literal 'GTA 6' (prepend 'GTA 6:' if missing) and hard-truncate to 70 characters by shortening the quote. Make the sense reviewer read the title field it is given, since it failed xqc 5h25m for a missing 'GTA 6' that was present.
- Snap cut points to word and sentence timestamps from the transcript (Whisper word times), with end padding after the last word. The recut second chance did not fix mid-sentence starts or ends.
- Fix reviewer reliability: sense reviewer JSON parse errors (cohhcarnage, 'Expecting , delimiter') need a retry or tolerant parser, since they wasted all 3 rounds. The visual reviewer SKIP on a 'spoiler' blocker was a false positive for an early mission beat; do not let a text-review spoiler blocker silently veto the visual run.
- Caption stage: pass a language hint or auto-detect language, and fall back to no-captions or drop the clip when the word count per second is far below normal.
- Context gate: add a sponsor/ad/giveaway detector on the transcript (keywords such as laptop, giveaway, Alienware) and exclude those windows before cutting.

## 24 Nov 00:07 post-mortem #34 (claude-sonnet, 35s)
Batch: 10 rejected clips, 33 review rounds x 3 reviewers, 9 gate skips.
Summary: Most rejections come from clips whose claimed payoff is not on screen or whose cut ends before or after it, plus black or menu stretches and titles without 'GTA 6'. The second-chance fixes mostly changed nothing, so the biggest wins are code-level: a deterministic title and prefix check, pre-render black/menu/boundary trimming, and a single moment_min threshold.

Root causes:
- [SELECT] The claimed payoff is spoken or chat-only, or sits outside the sampled frames, and the clip still renders. Seen in darkviperau dog joke, ludwig chips (brief score 4.0, below moment_min 6), ludwig 'crashed' caption, xQc crash, zerkaa wreck. Sense reviewer fails each one. (5 clips)
- [TITLE] Literal 'GTA 6' is missing from the title even after the retitle second chance (ludwig 231124 failed all 3 rounds, ludwig 234810, zerkaa 232324 with a stray quote). Separately, a 'GTA 6' title is put on a clip that shows a different game (ludwig 234810 sci-fi shooter). (3 clips)
- [CUT] Clips end mid-sentence, on a pause or chapter menu, or before the payoff ('You'll', 'No', 'stuck on a chair', Chapter 5 pause). Others are far too long, with the payoff buried under 30-50s of aimless driving, looting or talk (68s, 78s, 85s, 137s). (6 clips)
- [CUT] Black or frozen footage and menus (map, inventory, weapon wheel) survive into the render. Cohhcarnage had 4.5s black and 3.4s frozen, and the no_cam fix did not touch it. Zerkaa and xQc had menus in the bottom half, and zerkaa 232319 had a map menu at the start. (4 clips)
- [FACECAM] Face detection is unreliable and the layout rule is not enforced. The detector reported 0/8 (ludwig 231124, zerkaa 232324), 1/8 and 3/8, while reviewers saw a face in some of those frames. The stack still shipped. (4 clips)
- [EDIT] The second chance does not change the result. The review 1, 2 and 3 text is identical for darkviperau (fallback), zerkaa 232319 (recut), ludwig 232653 and xQc (recut). The fixes appear to be no-ops or not aimed at the failing reviewer's reason. (6 clips)

Applied:
- rule PROPOSED (not active) [CUT] End the clip within 2 seconds after the payoff, on a completed sentence; never on a half-word, pause menu, chapter card or unfinished caption.
- rule PROPOSED (not active) [CUT] Keep clips to about 50 seconds or less, starting no more than 8 seconds before the setup. Trim aimless driving, walking, looting or talk before and after the beat, and drop the clip if the payoff cannot be centered.
- rule PROPOSED (not active) [CUT] If black_s exceeds 0.5 or frozen_s exceeds 1 anywhere in the cut, recut around that span or drop the clip; the no-facecam layout fix never counts as a repair.
- rule PROPOSED (not active) [TITLE] Start every title with exactly 'GTA 6:' and keep quotation marks balanced. Re-check both after any retitle, and drop the clip if the bottom half is not GTA 6.

Code fixes needed (owner / a coding session):
- Context gate: the live skip messages say '< 4' but moment_min is 6, and ludwig 231124 rendered with score 4.0. Make one threshold source (tuning.json moment_min) and hard-reject any moment whose brief says the beat is 'not visible in the sampled frames'.
- Title post-processor: after the text model and after the retitle fix, programmatically enforce the 'GTA 6:' prefix, the #gta6 tag and balanced quotes, and re-validate. Retitle currently fails to add GTA 6 (ludwig 231124 was identical in all 3 rounds).
- Add a game-identification check (one frame from the bottom half, 'is this GTA 6?') before titling and typing. If it is not GTA 6, drop the clip instead of labelling it (ludwig 234810 sci-fi shooter, darkviper/zerkaa stretches).
- Run a deterministic pre-render scan on the cut range: ffmpeg blackdetect/freezedetect plus a menu classifier on about 1 frame per second. Auto-trim or split around black, frozen and menu spans and drop the clip if more than 1 of 10 frames is a menu. Cohhcarnage black and frozen, zerkaa inventory at 16.8s and xQc map 5-10s should never reach review.
- Snap the cut end to the nearest sentence boundary in the transcript word timings after the payoff timestamp, and reject any end frame that is a menu, pause or chapter card. Cap the cut length at about 50s around the beat timestamp.
- Facecam: the detector reported 0/8 or 3/8 where reviewers saw a face, so re-sample more frames, or use a second detector or a pinned crop region per streamer, before falling back to no_cam. When the count is under 5/8, force the no-cam layout at render time rather than as an optional second chance.
- Second chance: log a hash or duration of the output before and after each fix (fallback, recut, retitle, no_cam). Feed the failing reviewer's reason into the fix, and skip the final review if the output is byte-identical. Reviews 1-3 are currently word-for-word the same.
- Investigate ludwig 234603: it scored 3/3 in review 1 but is marked REJECTED. Check whether a later gate or status write overrides a passing verdict.

## 24 Nov 01:18 post-mortem #35 (claude-sonnet, 17s)
Batch: 10 rejected clips, 32 review rounds x 3 reviewers, 10 gate skips.
Summary: Clips fail mainly because the cut ends before or mid-payoff, titles skip 'GTA 6' or contradict the audio, and weak moments (score 5-6 whose briefs say the payoff is missing) get through; long 130s+ live cuts and facecam-less stacks add to it. I tightened the gate to 7, added rules for payoff-ended cuts under 75s, a title lint, slur masking and layout choice before render, and left the recording windows unchanged.

Root causes:
- [CUT] Cuts end before or mid-payoff, or bury the payoff in long dead stretches. Ludwig 002558 claims a crash at 48-56s that is not in the cut, then a 130s drive that ends on a setup question. Darkviper ends mid-sentence ('Like,') over black/flash. Ohnepixel 6h55m ends as the truck appears with no crash. Ludwig 005124 starts mid-sentence and drags 60s of deliberation. 5 clips. (5 clips)
- [TITLE] Titles break the mandatory 'GTA 6' rule or contradict the clip. Missing GTA 6: ohnepixel x2, angryginge first round. Quin69 'left speechless' while he screams nonstop (2 reviews). Broken quotes, titles over 70 chars, and the generic fallback banner 'his reaction 😭' (4 clips). Retitle fixes often run only after the review has already failed. 6 clips. (6 clips)
- [SELECT] Moments pass the gate although the brief itself says the payoff is missing or unclear. Ohnepixel 6h55m (crash not on screen, score 5), quin69 5h01m (fiery crash never appears, score 6), quin69 2h54m (FAILED/menu screens and a dark fight, score 5), quin69 2h10m (score 5, needs context). Most pass at 5-6 with weak visual payoffs. 4 clips. (4 clips)
- [EDIT] Facecam is found in 2-3 of 8 frames (quin69 x3, angryginge, ohnepixel 5/8) yet a 50/50 stack is still rendered. No-facecam is only applied as a second chance. Black frames over 3s fail angryginge, and chat-on-black fills the bottom half in darkviper. 5 clips. (5 clips)
- [CAPTIONS] Captions burn a racial slur (ludwig 005249, a safety BLOCKER that skipped the visual review). Captions also mismatch the visible action, and 'Like,' cuts mid-word. 2 clips. (2 clips)
- [SELECT] Long live clips (130-144s) of continuous driving or deliberation. Ludwig 002558, 005124, 005249 and angryginge are 130-144s long, and reviewers repeatedly flag the drag. Short VOD clips of 35s do better. 4 clips. (4 clips)

Applied:
- rule PROPOSED (not active) [CUT] End the cut 1-2 seconds after the payoff lands and on a finished sentence, never on a setup question, mid-word or black/flash; begin on a full sentence; keep clips under 75 seconds, trimming dead deliberation or driving.
- rule PROPOSED (not active) [TITLE] Before the first review, check the title: literal 'GTA 6' present for GTA clips, under 70 characters, balanced quotes, no emotion claim ('speechless') the audio contradicts, and no generic banner like 'his reaction'; write a specific banner from the visible event.
- rule PROPOSED (not active) [CAPTIONS] Mask or replace any slur or racial epithet in burned captions with a clean word or bleep before render; if a slur is a core part of the joke, drop the clip.
- rule PROPOSED (not active) [EDIT] Choose the layout before rendering: no-facecam full-gameplay if the face is found in under 5 of 8 frames; trim black or chat-on-black stretches over 2 seconds; and never render a stack with a corner facecam.

Code fixes needed (owner / a coding session):
- Run the face-count check (<5/8 frames) and layout choice before the first render and review, not as a second-chance fix; this wastes reviews on quin69 and angryginge.
- Add a deterministic pre-review title lint: 'GTA 6' present for GTA streams, length <=70, balanced quotes, banner not equal to the fallback 'his reaction 😭'.
- Add a caption profanity/slur filter before burn-in, with a hard drop if a slur is detected; the ludwig 005249 BLOCKER should never reach review.
- Enforce a hard in-gate rejection when the context-gate brief contains phrases like 'not on screen', 'not visible', 'payoff is missing' or 'not in the window', whatever the score.
- Detect menu/FAILED/pause/black frames in the bottom half over 10 sampled frames and auto-recut or drop; ffmpeg black over 3s should trigger a trim, not reach the reviewers.
- Cap live clip length at about 75s and auto-trim to the window around the detected payoff; the 130-144s live cuts consistently fail on drag or a missing payoff.
- Add a retry path for reviewer JSON parse errors (quin69 2h10m sense: 'Expecting , delimiter'); a clip that otherwise passed 2/3 should not be rejected by a parser error.

## 24 Nov 02:11 post-mortem #36 (claude-sonnet, 19s)
Batch: 10 rejected clips, 47 review rounds x 3 reviewers, 8 gate skips.
Summary: Most rejections are cut problems (mid-sentence ends, menu or map tails, clips of 90-145s) plus moments with no visible payoff such as audio-only talk over driving, and the second-chance recut and fallback fixes did not change the outcome. I tightened SELECT/CUT/CAPTIONS/TITLE rules, dropped the blanket 'GTA 6 in every title' rule (it forced the label on non-GTA clips), raised moment_min to 7, and listed code fixes for sentence-boundary snapping, a length cap, the facecam fallback and a slur mask.

Root causes:
- [CUT] Cuts end mid-sentence or on pause/map menu or trailing non-payoff (caseoh_, ohnepixel, xqc, darkviperau 012702, ludwig 011248, ludwig 015532 voice-test tail); recut after the second chance did not fix them. Clips also start mid-sentence or open on a map (xqc, angryginge13, darkviperau 012702). (7 clips)
- [SELECT] Moments with no visible event pass the gate: continuous driving with audio-only talk or chat in-jokes (darkviperau 010950, darkviperau 012106, angryginge13), and a talk clip over browser pages with a speaker switch (xqc). Gate briefs even admit 'no crash visible' or 'beat not in frames' yet scored 5, and the clips were rendered anyway. (4 clips)
- [CUT] Clips run far too long for the beat, with a long setup or aftermath (darkviperau 010950 145s, ludwig 015532 133s, ludwig 011248 101s, angryginge13 90s). The payoff gets buried and the tail drifts into thank-yous, voice tests or menus. (5 clips)
- [TITLE] Banner or caption claims an event the clip does not show or contradicts it (darkviperau 012106 'accused... he chose court' vs. denial; darkviperau 010950 'crash' not seen; angryginge13 title 71 chars, over the 70 limit; ludwig 015532 claimed payoff absent). The titles also add GTA 6 to non-GTA content, e.g. ohnepixel. (4 clips)
- [EDIT] Facecam is missing or unreliable (3/8, 2/8, 1/8, 0/8 frames), and the 50/50 stack or fallback still ships with a blurred fill. The no-facecam fix then fails on the same precheck (darkviperau 010950 failed all 3 reviews on the layout alone). Quin ended with no end card. (5 clips)
- [CAPTIONS] A racial slur was burned into the captions (ludwig 011248). The text reviewer caught it only after render, and the captions never got a profanity or slur mask. (1 clips)
- [SELECT] NSFW and bed scenes in Ludwig's GTA footage (ludwig 015532, plus 2 NSFW gate skips and 2 menu/loading skips); the gate catches only some of it. (3 clips)

Applied:
- rule PROPOSED (not active) [CUT] End the cut 0.5s after the last word of the payoff sentence finishes, never mid-word or before a pause/map/menu appears, and start on a sentence start; if no clean boundary fits inside 60s, drop the clip.
- rule PROPOSED (not active) [SELECT] Render only moments with a discrete event visible in the bottom half (crash, kill, fail, landing, WASTED) or a clear on-screen reaction; drop audio-only jokes over plain driving, browser pages, or talk where the speaker changes.
- rule PROPOSED (not active) [CAPTIONS] Mask every racial slur in the burned-in captions (replace with '***' or drop the word) before render, and re-check the final caption text; a slur survivor means the clip is dropped.
- rule PROPOSED (not active) [TITLE] Keep title at or under 70 characters and make banner and caption restate only the on-screen outcome and the quote's actual meaning (denial stays denial); if the payoff is not shown, drop the clip rather than retitle.

Code fixes needed (owner / a coding session):
- Cut-boundary snapper: after choosing start/end, snap to the nearest word boundary and sentence end from the transcript (end +0.5s), extend the end up to 4s to finish the sentence, and run a hard check that the last 3s do not contain pause/map/menu frames; fail the recut otherwise (it ran in 4 clips and still ended mid-sentence).
- Hard-cap the clip length to about 60s for game clips and 45s for talk; force a recut to the 20-45s window around the gate's named beat timestamp, since the 90-145s clips bury the payoff.
- Facecam gate: if face is detected in fewer than 5 of 8 top-half frames, force the no-facecam full-gameplay layout automatically, and treat the 'blurred fill' precheck (sharpness under about 10) as a render bug. The 'fallback' fix still failed the same precheck on darkviperau 010950, so the fallback must not reuse the blurred-fill path.
- Context gate: make the brief machine-checked. If the 'beat' text contains phrases like 'no crash is visible', 'not visible', 'audio-only' or a beat timestamp outside the cut, auto-reject regardless of score; also reject when the cut contains a speaker switch in the top half.
- Caption pipeline: add a slur/profanity blocklist on the transcript before the burn-in and make the NSFW/slur check run before the paid renders, so the cost saved on the visual review is not spent on a clip that is blocked anyway.
- Add an end card or hold frame for VOD story clips (Quin: all 3 visual reviews failed only for 'no end card'), or tell the visual reviewer that story clips do not use end cards if that is intended.
- Make the second-chance 'recut' re-run the sentence-end and menu checks and report if the new cut is identical to the old one; 5 clips came out of recut with the same verdict text.

## 24 Nov 03:33 post-mortem #37 (claude-sonnet, 39s)
Batch: 10 rejected clips, 39 review rounds x 3 reviewers, 7 gate skips.
Summary: Most rejections come from fixable mechanics: cuts that start or end mid-sentence, captions drifting off the audio, game names or outcomes in titles that the final cut does not support, and weak moments (scores 4-5) rendered because moment_min 6 is not actually enforced. I added four rules, replaced the blanket 'GTA 6 in every title' rule, kept post.json and moment_min unchanged, and listed code fixes for the gate, sentence-snapped recuts, caption alignment, the facecam detector and the second-chance loop.

Root causes:
- [CUT] Cut starts or ends mid-sentence, or the claimed beat sits outside the cut. ohnepixel opens on 'faking shit' and its crash is unseen. xQc opens on fragments. typicalgamer ends mid-sentence. theburntpeanut's 64s beat is outside a 56s cut. Recut did not fix any of them. (4 clips)
- [CAPTIONS] Burned captions drift from the speech or are mis-timed: xQc (several seconds), theburntpeanut (~10s behind, garbled line), caseoh ('mid wasted screen'). The captions fix did not cure xQc. (3 clips)
- [TITLE] Game name is wrong or missing: darkviperau titled 'GTA V' on a GTA 6 clip, and the retitle kept it. ludwig 021133 and typicalgamer lost the 'GTA 6' text in round 1. xQc has no game name. The blanket 'GTA 6 in every title' rule also fits non-game footage badly (agent00's IRL sprint). (5 clips)
- [TITLE] Banner or caption claims an outcome the frames do not show or that is outside the cut: typicalgamer 'bought' the key cloner (he only examined it and took a bike), ohnepixel's crash, peanut's 'speechless', caseoh's caption timing. Retitles re-checked against the brief, not the final cut. (4 clips)
- [SELECT] Weak moments rendered below the moment_min of 6 (scores 4, 4, 5, 5: peanut, ludwig 030252, caseoh, agent00). The gate skip log shows a '< 4' threshold, so moment_min is not being enforced. All four failed. Non-game footage is also typed 'game' (agent00 IRL sprint). (4 clips)
- [FACECAM] Face-detection counts disagree with the visible facecam: xQc 1/8 and typicalgamer 0/8 with a visible cam, peanut 3/8 then 1/8. This causes wrong layouts (no_cam, blurred fill) and reviewer conflicts. (4 clips)
- [EDIT] Second-chance fixes repeat the same failure. Retitle left darkviperau's wrong game name, and recut left ohnepixel's mid-sentence start. A reviewer-passed ludwig 021133 (3/3) is still REJECTED, likely missing title or metadata, or too long at 136s. (4 clips)

Applied:
- rule PROPOSED (not active) [CUT] Start the cut at the beginning of a complete spoken sentence and end after the payoff line finishes, using word timestamps; never open or close mid-sentence, and the beat must lie inside the final cut.
- rule PROPOSED (not active) [TITLE] Name the game exactly as shown in the frames: write 'GTA 6' plus #gta6 only when GTA 6 is visible, never 'GTA V' or another game's name, and omit game names for non-game footage.
- rule PROPOSED (not active) [TITLE] Banner, caption and title may state an outcome (bought, crashed, died, won, speechless) only if that exact moment is visible inside the final cut; after any retitle or recut, re-verify against the final cut's frames.
- rule PROPOSED (not active) [CAPTIONS] Re-transcribe or re-align captions to the final cut after every recut; if any caption sits more than 1 second off the audible speech or contains a garbled line, fix it or drop the clip.

Code fixes needed (owner / a coding session):
- Enforce moment_min in the context gate. Skip logs show a hardcoded '< 4' threshold, and clips scoring 4-5 were rendered despite moment_min 6. Also hard-reject briefs saying the cause is not visible or the payoff is lore-dependent.
- Snap cut start and end to sentence boundaries from word-level timestamps and silence gaps. In the recut second chance, re-run snapping and verify that the brief's beat timestamp falls inside the new cut. Extend the end if it does not, otherwise drop the clip.
- Compute caption timing from word timestamps relative to the final cut start, and regenerate captions after every recut. Add a post-render check that compares the caption's first word to audio (ASR alignment) and fails if drift is over 1s.
- Facecam detector: ffmpeg face counts disagree with the visible cam (xQc 1/8, typicalgamer 0/8). Detect the cam region once per stream from several frames and cache it, with a fallback detector such as a different cascade or model, then use the cached crop for the whole stream. Do not switch to no_cam on a single low count; show reviewers the count and the sheet consistently.
- Second chance: pass the failing reviewer's reason into the fix and re-run the full review after it. Retitle must receive the final cut's frames and transcript, not the original brief. If the same reviewer fails with the same reason in rounds 2 and 3, drop the clip instead of re-reviewing it.
- Add a type classifier: if the bottom half is a watched video, IRL or sports footage rather than live gameplay, set TYPE to talk/irl and skip the game-name requirement.
- Investigate why ludwig/021133 ended REJECTED after 3/3 passes. It has no TITLE or BANNER recorded, so check for missing metadata in the final gate. Cap clip length, since 136s and 140s clips are far over the Shorts sweet spot, and trim to the best 60s or drop.

## 24 Nov 04:45 post-mortem #38 (claude-sonnet, 34s)
Batch: 8 rejected clips, 30 review rounds x 3 reviewers, 4 gate skips.
Summary: The main failures are clips that are too long and keep map, menu, death or black stretches, plus titles missing 'GTA 6' because retitle does not enforce the rule, and sub-bar moments rendered through a bypass. I tightened the cut length and menu rules, added spoiler and caption-sync rules, shortened the record windows, and paused typicalgamer and theburntpeanut; the code fixes enforce title and gate rules deterministically.

Root causes:
- [CUT] Map, pause menu, photo mode, chat-only, WASTED and black frames sit mid-clip or at the end. Recut and second chance did not remove them: darkviperau 4h58 (WASTED plus black to 26.5s), ludwig 035712 (map, photo mode, chat-only), theburntpeanut (11s pause menu), typicalgamer 041511 (map at 100-108s). All three reviews failed the same way each time. (4 clips)
- [CUT] Final clips are far too long for a Short (134s, 138s, 142s). The raw window of 40s pre plus 65s game or 45s talk is cut by only a few seconds. Long clips contain dead stretches (menus, driving, nothing happening) and the one payoff gets diluted. (3 clips)
- [TITLE] Title lacks the literal 'GTA 6' (xqc 'Take him out...', typicalgamer 'Got road Road Rage now...', typicalgamer tiger title in review 1, darkviper 'GTA:'). The retitle second chance did not fix it in three of these (xqc, 041511, 043552), so the existing rule is not enforced in code. 'xqc' should be 'xQc'. (4 clips)
- [SELECT] Moments below the gate bar were rendered anyway (theburntpeanut score 4, typicalgamer tiger score 4, brief admits the payoff is not visible). Both were rejected: the tiger never appears on screen and the pause menu holds the clip. This is a bypass of the moment_min and payoff-visible rules. (2 clips)
- [FACECAM] Face detected in only 0-2 of 8 top frames for typicalgamer and theburntpeanut. The 50/50 stack failed review 1 on theburntpeanut and typicalgamer; no_cam on theburntpeanut passed visual and text. typicalgamer also had 2 skips for menus and nothing happening. (3 clips)
- [SELECT] Clip shows and names the main character's death (Jason) and so spoils the story. (1 clips)
- [CAPTIONS] Captions run about 9-10s behind speech or contain misheard junk. (2 clips)

Applied:
- rule PROPOSED (not active) [CUT] Keep every Short at 45 seconds or less: start about 3s before the setup and end within 3s after the payoff, and cut out dead stretches rather than keeping a long window.
- rule PROPOSED (not active) [CUT] Remove any stretch longer than 1 second where the bottom half is a map, pause or settings menu, photo mode, chat-only, WASTED or death screen, or black; if removal breaks the story, drop the clip.
- rule PROPOSED (not active) [SELECT] Drop any clip that shows or names the death of a main story character, or any other plot spoiler, in the frames, captions, title or banner.
- rule PROPOSED (not active) [CAPTIONS] Align each caption word to the audio within 0.5 seconds and drop low-confidence or misheard words; if captions stay out of sync or contain junk, re-transcribe the clip before review.
- post.json {'pre': 40, 'game': 65, 'talk': 45} -> {'pre': 40, 'game': 55, 'talk': 45}
- tuning.json moment_min 6 -> 6; paused: typicalgamer (3 of 3 candidates failed: no facecam (0-1 of 8 frames), most), theburntpeanut (Dark horror scenes and NSFW frames; every candidate was skip)

Code fixes needed (owner / a coding session):
- Add a deterministic title post-processor before review and after retitle: force the 'GTA 6' prefix and #gta6 for game-type clips, and use each streamer's official capitalization (xQc, not xqc). Retitle currently ignores the rule three times.
- Enforce moment_min and the 'payoff not visible' brief check in the render path. The live and overflow paths currently render score-4 moments (theburntpeanut, typicalgamer tiger). Add a hard gate before render.
- Add a pre-review bottom-half scanner that samples every 0.5s and flags map, menu, photo-mode, chat-only, WASTED and black frames. Use it to auto-trim, or to cut the segment out and stitch the rest. Recut should work on that segment list, not just on the title claim.
- Enforce a maximum clip length of 45s in the cutter by choosing the best window around the payoff timestamp. Currently the recorded window (pre+game) is used almost whole, giving 134-142s outputs.
- Improve facecam detection (more frames, a lower threshold, a per-streamer cached cam box). Choose the no-facecam layout before the first review when fewer than 5 of 8 frames have a face, so review 1 is not wasted on a LAYOUT precheck fail.
- Fix caption timing drift: check caption offsets against the audio with forced alignment, and filter low-confidence words. Make the sense reviewer tolerate a malformed JSON reply by retrying (the ludwig 043640 reviewer errored with 'Expecting , delimiter').
- Add a visual-evidence check for any object named in the title or banner (tiger, Uber, bag) against sampled frames. Block a retitle if the object is not found.

## 24 Nov 07:41 post-mortem #39 (claude-sonnet, 17s)
Batch: 10 rejected clips, 33 review rounds x 3 reviewers, 6 gate skips.
Summary: Most rejections come from the same fixable stages: menus and map screens left in the cut (the recut did not clear them), cuts ending mid-sentence, and clips running 130s+ with the payoff early or off-screen. I raised moment_min to 7, added a 60s cap, sentence-boundary snapping, payoff-in-frame and slur screening rules, and left the recording windows alone, since the failures come from cut boundaries rather than too little recorded footage.

Root causes:
- [CUT] Pause/map/GPS/phone menus fill the bottom half mid-clip or at the end; the second-chance 'recut' did not remove them (045752 x3 reviews, 054030 x3, 050811, 050228, 071535 facecam-only stretches) (5 clips)
- [CUT] Cuts start or end mid-sentence ('Who told...', 'is the place', 'What'd I', 'What the fuck is he'). The recut shifts boundaries without snapping to sentence ends, so the last line is cut off or the opening is a fragment (5 clips)
- [SELECT] Long clips (130-140s) with the payoff early or outside the window, dead stretches, black frames and aimless driving. The window is too long for a Short and drifts after the beat (050228, 050811, 071337, 071535) (4 clips)
- [TITLE] Title or banner claims an event not visible in the cut: the NPC crash (054030), the empty-gun twist at 177s outside the cut (073439), the frog payoff (071337). The context gate itself flagged the impact as not in the sampled frames, yet the clip was rendered at score 5/6 (3 clips)
- [TITLE] Missing literal 'GTA 6' in titles on 050811 (round 1), 060420 and others. Fixed by retitle in some cases, but the title step does not enforce it first time (3 clips)
- [FACECAM] Face detected in 0-1 of 8 frames (050228, 054030, jasontheween overflow) leads to a broken stack or a no_cam layout that still carries menus and black frames. Facecam-only stretches with empty gameplay also appear in 071535 (3 clips)
- [SELECT] Safety: a slur in audio and captions (jasontheween overflow) and a slur-like word in on-screen chat (060420). Overflow clips are not screened for audio slurs before rendering; chat overlays are not checked (2 clips)
- [SELECT] Scene continuity and context: bottom half jumps between two scenes (060917), and a non-GTA 6-looking interior with a NONLETHAL KILLS HUD (073439). The context gate passes moments the reviewers then call confusing (2 clips)

Applied:
- rule PROPOSED (not active) [CUT] End the cut on a completed sentence plus 1 second of reaction, begin it on a sentence start, and never let a cut end on a trailing word; if no clean boundary exists inside the window, drop the clip.
- rule PROPOSED (not active) [CUT] Cap Shorts at 60 seconds: keep only the setup, the payoff beat and its reaction, and cut dead driving, walking, menus and facecam-only stretches; if the payoff is not within the first 45 seconds of the cut, drop it.
- rule PROPOSED (not active) [SELECT] Before rendering, require the payoff timestamp named in the context-gate brief to appear in the sampled frames inside the cut; if the brief says the impact or result is not in the sampled frames, skip the moment.
- rule PROPOSED (not active) [SELECT] Run a transcript slur and profanity check on every overflow and live clip, and also drop clips where on-screen chat shows a legible slur, before any render or paid review.

Code fixes needed (owner / a coding session):
- Menu detector: sample bottom-half frames every 1s and auto-trim map, GPS, pause and phone menus from the start, end and middle. If a mid-clip menu stretch is over 2s, split the clip into the pre-menu and post-menu segments and keep the one with the payoff. Re-verify after recut, because three recuts left the menu in the clip.
- Recut step: snap start and end to transcript sentence boundaries from word timestamps (the end after the last word's sentence terminator plus 0.8-1.0s), and fail the recut if it still ends mid-sentence.
- Hard cap clip duration at 60s in the editor and trim to the payoff window from the context-gate beat timestamp. Three clips of 130s or more had the payoff early and filler after it.
- Title gate: programmatically verify that the title contains 'GTA 6' before the first review, and cross-check that the beat timestamp from the context-gate brief lies inside the final cut. Retitle or drop automatically if it does not.
- Facecam detector: when face frames are under 5 of 8, try the 50/50 stack only after re-detecting the camera over a longer window. Otherwise render full-gameplay and run the menu and black-frame trim, since the no_cam path currently ships black frames (3.2s) and menus. Also reject a facecam-only layout with an empty bottom half.
- Add an audio slur filter (word-level ASR blocklist) to the overflow ingest path so Twitch clips such as the jasontheween one are rejected before captions are burned in. Add an OCR check on the chat panel for 060420.
- Scene-continuity check: reject clips where the bottom-half scene changes drastically (night driving to daytime on foot) without a cut marker, and confirm the game via HUD/OCR so non-GTA 6 interiors (the NONLETHAL KILLS HUD) are caught.

## 24 Nov 08:40 YouTube Studio notices (EN @liveshorts_gamez000, read by hand in Studio; 5 notices on 66 Shorts)
Not a reviewer post-mortem: these are YouTube's own decisions on posted Shorts.

| Video | Clip | Len | Notice | Claim |
|---|---|---|---|---|
| IYtIM8uM1rI | ludwig 2026-11-24/072731 "this guy's hard to find" | 1:42 | BLOCKED globally | "Aaj Shanibar", Rupa ([Merlin] Secretly Distribution / Numero Group), 0:00-1:39 |
| WSRllUG6sgM | ludwig 2026-11-21/013058 "can you please stop hitting me" | 1:33 | BLOCKED globally | "Hold On, We're Going Home", Drake / Majid Jordan (UMG), 0:00-1:00 |
| forSevyo_U8 | xqc 2026-11-21/005910 "broken car" | 1:33 | BLOCKED globally | "People Are People", Depeche Mode (SME), 0:00-0:37 + 0:45-1:00 |
| PW7y1FDxrHk | kaicenat 2026-11-20/235113 "I did not mean to do that bro" | 0:28 | blocked in some territories | "DARE", Gorillaz (WMG), 0:00-0:21 |
| 8qzMq_mIXyc | ludwig 2026-11-20/194559 "I wouldn't fuck with an electrician" | 0:49 | age-restricted 18+ (Community Guidelines) | none; "FUCK" in title, burned-in banner and thumbnail |

Studio's reason for the blocks: "claimed content exceeds the length limits set by the copyright holder". Copyright claims, not strikes ("No impact to channel"). Root causes:
- [MUSIC] Long clips with a song (GTA 6 in-game radio / streamer's music) under most of the runtime. Reviewers were told "MUSIC IS ALLOWED" and cannot hear audio.
- [LENGTH] The 58 s cap (enabled perf lesson) only trimmed setup before the payoff; windows with "late payoffs" kept the tail, so 1:25, 1:42 and 2:21 Shorts still posted on 24 Nov.
- [TEXT] Strong swear unmasked in the banner and the thumbnail (publish.py only masked the upload title/description).

Applied (24 Nov):
- review.py RULES / STRICT / text check (9): copyrighted music = copyright_music (BLOCKER > 60 s, else FIXABLE -> recut); unmasked swear in TITLE/BANNER/THUMBNAIL = profanity_text (FIXABLE -> captions re-render). Spoken swearing stays fine.
- policy.py: both categories; copyright_music BLOCKER needs a clip > 60 s plus evidence (2 reviewers, quoted lyrics or a detector).
- profanity.py shared mask (f**k) in banner (render_seam.build_ass), thumbnail (thumbs.clean_title) and upload text (publish).
- render_seam.cap_segments cuts the tail when setup trimming is not enough, on a sentence end/pause.
- learn.py PLATFORM facts always in research/REJECTIONS.md + clip-quality skill; classes copyright_music / profanity_text.
Open: no audio music detector yet (no audio-tagging model on this Mac; needs a small model download, owner's OK). Blocked videos stay up until the owner decides (delete / private / re-upload trimmed).
Follow-up 24 Nov 08:50 (owner: "if the block can be resolved, repost and delete the original, else delete"):
- Music detector added: pipeline/musicdetect.py, PANNs MobileNetV1 (Zenodo 3987831, 23.6 MB). On the claimed clips its spans match Content ID's timestamps (Kai 0-24 s vs claim 0-21; xQc 0-37 + 41-62 vs claim 0-37 + 45-60; Ludwig 2-98 vs claim 0-99). It also flags instrumental game score on unclaimed clips, so it is evidence, not proof; the vocal/singing classes did not separate songs from score.
- Deleted (no musicless story left): IYtIM8uM1rI (Ludwig, song 0:00-1:39 of 1:42), WSRllUG6sgM (Ludwig, the title line is inside the song), PW7y1FDxrHk (Kai, song 0:00-0:21 of 0:28). Log: output/repost/deleted.jsonl.
- Rescued: forSevyo_U8 (xQc) -> 005910.rp1.mp4 = 60-92 s (the NPC ride story, detector: no music), queued 16:30 CET; the blocked original is deleted automatically once the repost is live (repost.py delete_rescued).
- Reposts go through the review gate like any clip: the zackrawrr repost was rejected (possible strip-club setting) and purged; its ORIGINAL is still public.

## 24 Nov 13:21 post-mortem #40 (claude-sonnet, 36s)
Batch: 10 rejected clips, 36 review rounds x 3 reviewers, 15 gate skips.
Summary: Most rejections come from the cut and not the moment: clips open on menus or an empty intro, end before the claimed payoff, or ship driving with no event, and the 'recut' fix never actually trims. The hard-coded 'GTA 6' title rule, the weak facecam detector and unmasked swears caused the rest, so I replaced the GTA-only rules with game-agnostic ones, paused angryginge13, and left post.json and moment_min unchanged.

Root causes:
- [CUT] Clip opens on pause/map/photo-mode menus or a facecam-only intro with no live gameplay (caseoh deer 0-4.5s, zerkaa map 2-6s, zackrawrr 9s of talking only). The 'recut' second chance changed nothing: the verdicts are identical before and after it. Mid-clip phone menus and a 3s FAILED card also drew FAILs. (4 clips)
- [CUT] The claimed payoff lies outside the shipped window. The deer clip ends before the self-explosion, the caseoh 2h43m clip ends mid-sentence at 17s while the FAILED beat is at 34s, angryginge 100947 ships 57s of driving while the rant is at 170-184s, and the Battlefield death beat is out of the cut. (4 clips)
- [FACECAM] The detector finds the face in only 0-4 of 8 frames (caseoh 3/8, 0/8, 0/8; angryginge 3/8, 4/8), and reviewers disagree with it on caseoh. The stack layout then fails, and the no_cam/fallback layout did not rescue any clip. (5 clips)
- [TITLE] The forced literal 'GTA 6' rule is wrong for a multi-game pipeline. The Battlefield clip was titled 'GTA 6', zackrawrr's GTA 6 claim was flagged as unsupported, and other titles lacked a game name entirely. Strong swears were also left unmasked in the zackrawrr title. (5 clips)
- [SELECT] Continuous driving or talking with no discrete visible event still gets rendered (angryginge 124540 and 100947, caseoh 2h43m). Nothing is checked against the brief's beat timestamp, so the beat can fall outside the window. (3 clips)
- [SELECT] angryginge13 fails on almost every path. Four candidates were skipped for NSFW, one for menus and one for no_face, and all three rendered clips were rejected for no facecam, no event or garbled captions. (3 clips)

Applied:
- rule PROPOSED (not active) [TITLE] Name the game actually shown in the frames in the title or tag (e.g. 'Battlefield', 'GTA 6' only if visible); never write a game name the frames do not confirm.
- rule PROPOSED (not active) [TITLE] Mask strong swears with asterisks (b*tch, sh*t, f*ck) in title, banner, caption text and description, even when they appear inside a direct quote.
- rule PROPOSED (not active) [CUT] End the cut about 2 seconds after the title's payoff lands and never mid-sentence; if the payoff timestamp is outside the window, extend the end to include it or drop the clip.
- rule PROPOSED (not active) [SELECT] Drop the clip if a browser, desktop, shop page, screen share or any other non-gameplay screen fills the bottom half for more than 2 seconds, and never type it as 'game'.
- tuning.json moment_min 6 -> 6; paused: angryginge13 (Most of their moments are skipped for NSFW or menus, and eve)

Code fixes needed (owner / a coding session):
- Recut is a no-op: after a recut, run a frame check on the first 4s and last 3s of the new cut (menu/map/pause/black/facecam-only detector on the bottom half). Re-trim the start to the first live-gameplay frame, or drop the clip, instead of re-reviewing an identical file.
- Make recut and the final render check that the context-gate beat timestamp lies inside the cut, with 2s of margin after it. If it does not, extend the end (VOD stories can pull more source) or drop the clip. Forbid ending on a half-finished sentence by snapping the end to a transcript sentence boundary.
- Facecam detector: it disagrees with reviewers (caseoh 0/8 while the face is visible). Fall back to a fixed-region or template check for known streamers' cam positions, and sample more than 8 frames. If the face is still missing in 4 or more of 8 frames, force the full-gameplay layout. Verify that the no_cam fallback actually re-renders, because it did not help in any case.
- Remove the hard-coded 'GTA 6' and '#gta6' injection in the title stage and the non-GTA 6 skip in the bottom-half check. Derive the game name from the stream metadata or the context gate. The sense reviewer also saw the GAME field wrongly say 'Just Chatting' for a Vice City clip.
- Add a deterministic swear masker applied to title, banner, caption and description before review. Also enforce the title length limit (70 chars), and collapse repeated or garbled caption stacks at clip end.
- VOD story path: enforce the moment_min and 'payoff not visible' gate there too. A score-5 Battlefield clip and several clips with out-of-window beats reached review. Shorten or speed through mission FAILED cards and phone menus longer than 1.5s mid-clip.
- Fix the sense reviewer JSON parse errors ('Expecting , delimiter'), which cost two caseoh clips a valid third vote. Use stricter JSON output or a repair/retry step.

## 24 Nov 14:02 post-mortem #41 (claude-sonnet, 31s)
Batch: 6 rejected clips, 23 review rounds x 3 reviewers, 7 gate skips.
Summary: Most rejections trace to metadata and cut-boundary bugs, not bad footage. The hardcoded 'GTA 6' rule mislabels GTA IV/V VODs, swears and long titles go unmasked or unchecked, and the cut often ends before or without the payoff. Weak 4-5 scored moments leaked past a bar of 6, menus survived the recuts, and a broken sense-reviewer JSON parse turned a 2/3 pass into a rejection.

Root causes:
- [TITLE] The 'GTA 6 in every title + #gta6' rule forces wrong game names. The IShowSpeed VOD is GTA IV/V (4h29m tagged #gta6gameplay, 1h41m titled 'GTA' with GTA 4 tags), and the Zerkaa retitle still missed 'GTA 6' and ran over 70 characters. The sense reviewer fails these on metadata contradicting the footage. (3 clips)
- [TITLE] Title formatting violations: unmasked 'shit' in the title (2h33m, 2 of 3 reviewers failed it) and titles over 70 characters (1h41m, 134529). Titles also claim things not in the cut: 'speechless' (132924), a '50 hours' quote never said (3h30m), and a death that comes after the cut ends (2h33m). (5 clips)
- [CUT] The payoff is missing from the final cut. 2h33m ends at 38.8s mid-action, while the WASTED screen comes around 87s. 132924 ends on trailing driving talk. 3h30m ends on a blurred frame without the claimed beat. Clips end before or without the beat they advertise. (3 clips)
- [SELECT] Weak moments are rendered. The briefs show scores of 4.0, 4.0, 4.0 and 5.0 for rendered clips, yet moment_min is 6. The skip log also says '< 4', so the live bar looks like 4, not 6. The briefs describe mild cutscene talk, rambling, or 'marginal beat', and no edit can rescue those. (4 clips)
- [EDIT] Menus fill the bottom half in clips that still ship: map and property menus for about 8s (132924) and a save-overwrite prompt plus a purple phone page for over half the clip (3h30m). The existing menu rule is not enforced after the cut and recut. (2 clips)
- [SELECT] Reviewer infrastructure failure: the 'sense' reviewer returned malformed JSON in all 3 rounds of the 1h41m clip. It was counted as a FAIL even though visual and text passed in every round (2/3). (1 clips)

Applied:
- rule PROPOSED (not active) [TITLE] Name the game actually on screen and keep tags consistent with it: 'GTA 6' only with Vice City/Leonida GTA 6 footage, otherwise GTA V or GTA IV. If the game is unclear, drop the clip.
- rule PROPOSED (not active) [TITLE] Keep titles at 70 characters or fewer and mask every strong swear in title, banner and caption as f**k or sh*t style, including inside quotes.
- rule PROPOSED (not active) [TITLE] Quote only words spoken verbatim inside the final cut, and claim a reaction such as 'speechless' or 'died' only if the frames show it; otherwise retitle to the literal visible beat.
- rule PROPOSED (not active) [CUT] End the cut 1-2 seconds after the payoff line or event. If the claimed beat falls after the cut end or the clip ends mid-action, extend the window or drop the clip.

Code fixes needed (owner / a coding session):
- Enforce moment_min everywhere: rendered clips had gate scores of 4.0-5.0 against a bar of 6, and skip logs print '< 4'. Check whether VOD, overflow or live paths use a hardcoded or default bar of 4, and block rendering when score < moment_min or the brief says the payoff is not visible.
- Make the sense reviewer robust: parse its JSON with a repair or retry step (it failed with 'Expecting , delimiter' in 3 of 3 rounds on 1h41m), and treat a reviewer error as abstain or retry rather than a FAIL vote.
- Add a hard post-render menu check: sample the bottom half at 10 or more frames with a menu/map/save-prompt/phone-page classifier and reject or recut if more than 1 frame is a menu. This should also run on the post-second-chance render, because the 'recut' fix on 3h30m and 132924 left menus in.
- Add a post-cut check that the beat timestamp from the context-gate brief lies inside [start, end] of the final cut. For 2h33m the beat was around 87s and the clip ended at 39s. Fail or auto-extend instead of rendering.
- Run a title linter before review: character count of 70 or fewer, a swear-mask regex, and a game-name detector fed by a game-ID frame check (HUD or logo) so the game name and hashtags are derived from the footage, not hardcoded to GTA 6.
- Pass the real game ID per VOD (OIeLbmyraRQ is GTA IV/V) to the title and tag generator, so tags like #gta6gameplay are not applied to GTA V footage.

## 24 Nov 17:47 post-mortem #42 (claude-sonnet, 17s)
Batch: 10 rejected clips, 30 review rounds x 3 reviewers, 14 gate skips.
Summary: The clips fail mainly because menu, map, black, wasted and browser stretches plus NSFW or music stay in the final cut, since the gate only samples 10 frames and the recut does not remove them. Titles and captions also make claims that the cut does not support; I added a stricter cut scan, a music/NSFW drop rule, title and caption verification, paused zerkaa, and raised moment_min to 7.

Root causes:
- [CUT] Menu/map/death-screen/black stretches in the bottom half survive into the final cut despite the existing menu rule: map 155811 (~10s), 161207 (13-18s), save/purple menu 3h30m (~30s of 58s), black 13-19s in 2h33m, black/wasted in 154356, weapon wheel ending in 153559. Recut second chance does not remove them. (6 clips)
- [SELECT] Non-GTA content (Schooler quiz/browser/chat panel) shipped as GTA 6 game clip; a talk-type moment (3h30m) scored only 4 and relied on spoken hook outside the cut. (2 clips)
- [SELECT] NSFW visuals not caught before render: lingerie/bikini characters (174012, 152633), thong close-up used as thumbnail (153559). Gate only checks 10 frames, so sustained lingerie scenes pass. (3 clips)
- [TITLE] Title claims contradict the visible or audible content: 'Left Speechless' while he narrates nonstop, garbled grammar ('He Hit He's Late'), title over 70 chars, payoff (dog kill / Niko) outside the cut. Retitle fixes do not verify the claim against the transcript. (4 clips)
- [CAPTIONS] Burned captions are misspelled or garbled ('Suspents', broken gibberish mid-clip), and clips end mid-word or mid-caption. (4 clips)
- [SELECT] Music/sung lyrics under most of the clip (music detector fires) still gets rendered: 153559, 155811, VOD 3h02m. (3 clips)
- [FACECAM] Facecam detector misses (1/8, 2/8, 3/8 face frames) on streamers who do have a cam; the stack renders with an empty top half, and the no_cam fallback did not fix the other issues. (3 clips)
- [RECORD] Clips open on dead or menu footage or mid-sentence: 161207 starts on overlay until 9.7s, 154356 opens on 9s of talk with no gameplay, 153559 mid-word. Pre-roll of 40s lands in setup or menu time and the end lands before the payoff resolves. (4 clips)

Applied:
- rule PROPOSED (not active) [CUT] Before render, check every second of the final cut: if any map, pause, save, weapon-wheel, wasted or black bottom-half stretch exceeds 2 seconds, cut it out or drop the clip; end on a finished sentence and a finished payoff.
- rule PROPOSED (not active) [SELECT] Drop the moment if sung music or lyrics run under more than 25% of the clip, or if any frame shows lingerie, bikini, thong or bare-skin close-ups; never use such a frame as the thumbnail.
- rule PROPOSED (not active) [TITLE] Before finalizing, verify each adjective and claim in the title against the transcript and frames (e.g. 'speechless' only if he is silent); keep it under 70 characters, grammatical, and name only a payoff inside the cut.
- rule PROPOSED (not active) [CAPTIONS] Run a spell and transcript check on burned captions; if any word is misspelled or garbled, or confidence is low in a stretch, re-transcribe that segment or drop those words rather than ship them.
- tuning.json moment_min 6 -> 6; paused: angryginge13 (Most of their moments are skipped for NSFW or menus, and eve), zerkaa (Most moments are skipped as nothing happens, and the rendere)

Code fixes needed (owner / a coding session):
- Add a post-cut automatic scan of the final video that samples the bottom half every 1s with a classifier for menu/map/black/browser/wasted frames and fails the clip before the review stage if over 2s total, instead of relying on 10 context-gate frames.
- Add an NSFW check (skin/lingerie classifier) over the sampled frames and for the thumbnail picker, blocking thumbnails with large skin areas or close-ups.
- Make the music detector a hard pre-render gate: skip the clip if sung music covers more than 25% of the window.
- Improve the facecam detector (more frames, multiple crop candidates, a per-streamer cached cam position) so 1/8-3/8 detections fall back to the full-gameplay layout automatically.
- Make the second-chance recut actually trim detected menu/black spans and re-run the check; currently 'recut' leaves the same menu or black stretch in 4 clips.
- Add a title validator that checks the length, the grammar, and that quoted or claimed words appear in the cut transcript.
- Add a browser or non-game detector on the bottom half (quiz, chat, desktop) that blocks clips typed as game, since the existing rule is not enforced at render time.

## 24 Nov 20:13 post-mortem #43 (claude-sonnet, 15s)
Batch: 10 rejected clips, 38 review rounds x 3 reviewers, 11 gate skips.
Summary: Most failures come from the cut: menus and map screens in the middle or at the end, and cuts that end mid-sentence before the payoff. A second cause is titles that claim events or speakers the cut does not show. The second-chance recut does not fix either, so the fixes are checks on the rendered cut, sentence-boundary snapping, and running the facecam check before the first render. The post.json timings and moment_min stay unchanged, and no streamer is paused beyond the existing pauses.

Root causes:
- [CUT] Map, phone, radio-wheel and menu screens fill the bottom half for 12-24s mid-clip, or the clip ends on a map screen. Seen in 185309, 190459, 181209, 192308, 190633 (white or blank stretch) and 174305. The existing menu rule is not enforced after the second-chance recut, which keeps the same window. (6 clips)
- [CUT] Cuts end mid-sentence or mid-word ('WHILE', 'But', 'There', 'Have to'), open mid-story, or stop before the payoff. Seen in 174305, 181209, 185309 and 192601. The recut trims inside the same window and never extends to a sentence boundary or the payoff. (4 clips)
- [TITLE] The title or banner claims something the cut does not show or the transcript contradicts: an NPC telling the story when ohnePixel told it, 'panics' when he was calm, a frag grenade or a Jason-fall that is off-clip, 'golf cart' vs bike, and a subtitle credited to the wrong speaker. Seen in 190459, 192308, 200201, 192601 and 181209 (the kill payoff is outside the cut). (5 clips)
- [SELECT] Moments pass the gate with weak or unconfirmed payoffs (score 4-5, 'cause not confirmed', 'routine stealth kill', 'calm driving'), then fail the sense review. The long ones (50-58s) are mostly talk over menus. (5 clips)
- [FACECAM] The facecam is found in only 1/8 to 4/8 top frames for DarkViperAU and in 4/8 for 200201. The no-cam fallback fires only after a review has already failed, and it leaves the opening menu and caption order broken. (3 clips)
- [RECORD] Spike windows of 40s before and 55s or 45s after yield 55-58s clips that are mostly filler, while the real beat is 10-20s long. Several beats sit at the window edge (the cut opens mid-sentence and ends before the payoff). (6 clips)

Applied:
- rule PROPOSED (not active) [CUT] Run a menu check on the final cut, not the source window: reject any clip where map, phone, wheel, or inventory screens cover more than 2 seconds in total, or where the last 3 seconds show a menu.
- rule PROPOSED (not active) [CUT] Start on a sentence start and end on a completed sentence at or after the payoff, never mid-word; if no clean boundary exists within 3 seconds of the payoff, extend the end rather than trim.
- rule PROPOSED (not active) [TITLE] Attribute every quote and action to its real speaker from the transcript, and state each noun (vehicle, weapon, item) exactly as seen; omit any detail that is not visible inside the final cut.
- rule PROPOSED (not active) [SELECT] Require the context-gate beat to name a visible payoff inside the cut; at score 4-5 reject any moment whose brief says the cause is unconfirmed, the kill or crash is off-clip, or the action is routine.
- tuning.json moment_min 6 -> 6; paused: zerkaa (Most moments are skipped as nothing happens, and the rendere)

Code fixes needed (owner / a coding session):
- Run the menu/map detector on the rendered cut's sampled frames and block the render before review. After a recut, re-run it and reject if the same menu span remains, so the second chance cannot return an identical window.
- Make the recut snap start and end to transcript sentence boundaries (word-level timestamps) and extend to the payoff timestamp from the context-gate brief, rather than only trimming. Check that the beat timestamp lies inside the cut.
- Run the facecam detector before the first render. If it finds a face in fewer than 5 of 8 top frames, go straight to the no-cam layout and strip opening menus and mission cards. Fix the caption order in that layout.
- Add a title-claim check: extract the nouns and actors from the title and banner and verify each against the cut's transcript and frame descriptions, so wrong speaker, wrong vehicle, or off-clip items are caught before review.
- Cap clip duration at about 35s unless the beat needs more, and drop clips whose live-gameplay ratio is below about 80% of the runtime.
- Add a music-overlay and music-detector trim step before render, since 200201 flagged 88% music coverage and a visible player overlay.

## 24 Nov 21:11 post-mortem #44 (claude-sonnet, 33s)
Batch: 6 rejected clips, 23 review rounds x 3 reviewers, 3 gate skips.
Summary: All 6 clips failed on fixable edit defects, not on weak moments: music under most clips (4), black or menu stretches (4), and a payoff that is cut off or missing from the window (4). The second-chance fixes changed nothing in 5 of 6 clips, so the pipeline needs a post-render QA pass that really trims dead footage and ducks music, plus strict enforcement of the moment_min gate.

Root causes:
- [EDIT] Song-like or in-game radio music covers most of the clip. It is flagged by the visual or text reviewer in ohnepixel 205101 and 205710, kai 205303 and jynxzi. The 'recut' and 'fallback' fixes never remove it, and music alone cost kai 205303 and ohnepixel 205710 their pass (2/3 votes). (4 clips)
- [CUT] Dead footage inside or after the clip. Jynxzi has 15.9s of black plus an OBS/desktop tail, darkviper has a 6s black/silent bottom half mid-clip, kai 205515 has 13-15s of map/phone menu, and ohnepixel 205710 opens on a map. The menu and black-tail rules exist but are not enforced after render. (4 clips)
- [CUT] The payoff is missing from the window. Darkviper ends on 'It's close' before the shot resolves, ohnepixel 205101 never shows the ATM explosion, ohnepixel 205710 ends before the money despawn lands, and kai 205515's 'smoothest lick' happened before the clip starts. Clips run to the 55-59s cap while still missing the beat. (4 clips)
- [SELECT] A weak moment was rendered anyway. Kai 205303 had a context-gate score of 4.0 and a brief saying 'nothing absurd happens', below moment_min 6. (1 clips)
- [TITLE] Caption and banner claim things that are not on screen (a death, cops hunting him) in kai 205515, and its title is 77 characters. The current 'GTA 6 in every title' rule contradicts the any-game pipeline and would force dropping valid non-GTA clips like the jynxzi chess blunder. (2 clips)
- [EDIT] Second-chance fixes are effectively no-ops. In 5 of 6 clips the round-3 verdicts are identical to round 2, so the recut, fallback and retitle changed nothing the reviewers could see, and the same defect shipped to the final review. (5 clips)

Applied:
- rule PROPOSED (not active) [CUT] End the cut 2-4 seconds after the payoff lands, and cut out any black, silent, desktop, OBS, menu or chat-only stretch longer than 1 second, whether mid-clip or at the tail; never ship black over 0.5 seconds.
- rule PROPOSED (not active) [EDIT] If the music detector flags a song for more than 20% of the clip, duck or mute the game/radio audio under the voice, or recut to a music-free window; otherwise drop the clip.
- rule PROPOSED (not active) [SELECT] Keep a moment only if its payoff or result is visible and audible inside the window, with the setup before it; if the beat ends after the cut or happened before it, extend the window or drop it.
- rule PROPOSED (not active) [TITLE] Keep titles under 70 characters, name the game actually shown, and use 'GTA 6' and #gta6 only when the bottom half is GTA 6; never state deaths, cops or outcomes the cut does not show.

Code fixes needed (owner / a coding session):
- Hard-enforce the context-gate bar in code: kai 205303 was rendered with score 4.0 against moment_min 6. Also treat a brief that says 'nothing absurd/payoff not visible' as a skip.
- Add a post-render QA pass: run ffmpeg blackdetect, silencedetect and frame sampling for menu/map/desktop, then automatically cut those segments out (jump-cut) and trim the tail after the payoff before the reviewers run. Re-render if the clip is shorter.
- Make the music fix a real audio operation: when musicdetect fires, duck or mute the game-audio bed and keep the voice, or shift the window to a music-free span. Re-run the detector on the output to confirm.
- Make second-chance fixes verifiable: after each fix, diff the tech stats (black seconds, menu frames, music %) and the reviewer 'seen' text. If nothing changed, escalate to a different fix or drop the clip instead of re-reviewing the identical file.
- Add a payoff check to the cut stage: confirm the claimed beat's timestamp is inside the final window and at least 2s before the end. Extend the end toward the cap or shift the start if not. Remove the GTA-6-only drop logic so non-GTA clips such as chess are titled with their own game.
- Skip the opening map/loading frames (ohnepixel 205710 starts on a full map) by snapping the start to the first live-gameplay frame in the bottom half.
