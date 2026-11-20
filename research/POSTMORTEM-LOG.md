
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
