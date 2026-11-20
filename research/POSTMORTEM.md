# Post-mortem rules (pipeline/postmortem.py, auto-updated after every batch of rejections)
Stage tags: RECORD SELECT CUT EDIT CAPTIONS TITLE THUMB FACECAM. Lines starting with '- ' are injected into the cut/title writer, the context gate and all 3 reviewers.

- [SELECT] Drop clips shorter than 20 seconds that open mid-action or lack setup; a stranger must see cause, payoff and reaction inside the window, and a second-chance recut must not shrink the clip below that.
- [SELECT] Before render, confirm the gate's named payoff words or visual are inside the final cut's transcript or sampled frames; if the payoff falls after the window, extend the end past it or drop the clip.
- [CUT] A second-chance recut must change the failing end: if the reviewer cited a ride-off, WASTED screen or mid-sentence end, move the end to the next finished reaction line or drop; never resubmit the same ending.
- [FACECAM] If face detection finds a face in fewer than 4 of 8 frames, or the top shows a cartoon avatar, drop the clip or use the no-facecam layout before review, not after a layout fail.
- [CAPTIONS] Run a slur filter on the final transcript before burning captions: mask or drop any n-word or slur word, and if the slur sits at the payoff or cannot be masked cleanly, drop the clip.
- [TITLE] Write banner, title and tags only from nouns, colors, numbers and events visible in sampled final-cut frames or spoken in its transcript; never use words like 'speechless' when he talks, and cut unseen claims.
- [EDIT] For VOD story clips, require the stream's own gameplay (or, on IRL / Just Chatting streams, its own camera) in the bottom half in every sampled frame; drop clips showing bodycam, real-world footage, chat screenshots or dark/blank openings, and tag only what is shown.
- [SELECT] Require the gate's named payoff to be a visible event or spoken line, not an inference; a gate score of 6 with a clip under 25 seconds is dropped, since all such clips failed here.
