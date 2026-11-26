# Post-mortem rules (pipeline/postmortem.py, auto-updated after every batch of rejections)
Stage tags: RECORD SELECT CUT EDIT CAPTIONS TITLE THUMB FACECAM. Lines starting with '- ' are injected into the cut/title writer, the context gate and all 3 reviewers.

- [CUT] Start the cut on the first frame of live gameplay in the bottom half; trim past maps, menus, loading, black and chat-only frames, and drop the clip if live play begins later than 4 seconds in.
- [TITLE] Write title, banner and caption only from events and quotes visible or audible inside the final cut; if the claimed beat's timestamp is outside the cut or unseen in the frames, retitle to what is shown or drop the clip.
- [EDIT] If the face is detected in fewer than 5 of 8 top-half frames, render the no-facecam full-gameplay layout instead of the 50/50 stack, and never ship a stack with an empty or corner facecam.
- [SELECT] Reject moments whose joke depends on unclear slang, lyrics, or off-screen context, and continuous driving or riding with no discrete visible event; a stranger must understand the payoff within the clip itself.
- [TITLE] Put the literal text 'GTA 6' in every title, whatever the TYPE, language or quote style (e.g. 'GTA 6: <English line>'), plus tag #gta6; if the clip does not show GTA 6, drop it instead.
- [SELECT] Drop the clip if the bottom half shows a browser, desktop, shop page, screen share or any non-GTA 6 content for more than 2 seconds, and never type such a clip as 'game'.
- [SELECT] Reject any moment whose context-gate brief says the payoff is not clearly visible or the result is not in the window, even if the score reaches moment_min; never render a score below moment_min.
- [CUT] Drop or recut the clip if weapon, settings, inventory, outfit or map menus fill the bottom half in more than 1 of 10 sampled frames; do not rely on the title to explain them.
