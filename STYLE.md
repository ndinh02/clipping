# Editing Style Spec — v1 ("Seam" style)

Source: your reference reel (Tommy Geoco / @itsdesignertom, Instagram `Dfz2ytNuskU`), measured on 16 Nov 2026.
Reference frames and the old `shorts-animatic` zip were removed in the 19 Nov cleanup (in the Trash, `Clipping-cleanup-20261119`).

## What the reference does (measured)
| Metric | Reference value |
|---|---|
| Length | 61 s, 1080×1920, 24 fps |
| Cut rate | **35 visual changes in 61 s → one every ~1.75 s** |
| Speech pace | **206 words/min**, zero pauses ≥ 0.25 s (every breath is cut out) |
| Loudness | −14.3 LUFS, very even (LRA 4.9) |
| Hook | Bold prediction as the first sentence: *"Every design tool canvas is about to get a new layer."* The visual on frame 1 is a brand logo, then the speaker. |
| Ending | No end card since 24 Nov (the clip ends on its payoff; credit lives in the description). Paid `--ad` clips keep the card |

## The four shot types (rotate between them; never hold one longer than ~3 s)
1. **Seam split (signature look).** Context on top (screen, B-roll, logo), speaker cam below. The split sits at **~50% height**. Caption label sits exactly **on the seam**.
2. **Two-person stack.** Two cams stacked 50/50 (the reference uses this for host and guest). For GTA: **streamer cam on top + gameplay below**, or **two streamers reacting to the same moment**.
3. **Full speaker.** Single cam fills 9:16, slight push-in. Used for punchlines with the big serif word on the chest.
4. **Letterbox punch.** 16:9-ish frame centered on black with bars top and bottom, zoomed into the face for peak reactions ("us" frame).
Plus **literal cutaways**: when a name/thing is said, show it (logo, tool, mascot) for 0.5–1 s.

## Captions: two layers
**A. Seam label (every word, running)**
- 1–3 words, ALL CAPS, pixel/mono font (**Departure Mono**; fallback Silkscreen / Space Mono).
- White on a black rounded box (radius ~6 px, padding 6×10 px), ~44 px cap height on 1080 width.
- Centered horizontally, sitting on the split line (or ~50% height on full shots).
- Updates per word group in sync with speech (word timestamps from whisper).

**B. Emphasis word (1–2 per 5 s)**
- Key word in lowercase, **condensed bold serif** (**Instrument Serif** / fallback Times Condensed), white with a soft glow, ~150–180 px.
- Placed over the speaker's chest/torso. v1.1: **behind the subject** (person segmentation), as in "serious".
- Chosen words: the emotional or surprising word ("necessary", "us", "and then", "let me just").

## Pacing rules
- Remove every pause > 0.15 s. Target ≥ 190 wpm feel.
- Change shot type or framing every 1.5–2.5 s, even inside one sentence.
- Start on the strongest claim, never on a greeting.
- Loudness: normalize to −14 LUFS. Light music bed only under gameplay sections.

## GTA 6 mapping
| Reference | GTA 6 clip |
|---|---|
| Screen/tool on top, speaker below | **Gameplay on top, streamer facecam below** (seam split) |
| Host + guest stack | Two streamers reacting to the same GTA moment |
| Logo cutaway on name drop | Cut to the gameplay thing they mention (car, NPC, location), or the other streamer |
| Letterbox punch | Peak scream/laugh reaction |
| Bold-prediction hook | Bold claim hook: *"GTA 6 NPCs are actually insane"*, *"bro broke GTA 6 in 4 minutes"* |
| End card "LIVE NOW" | End card "🔴 {streamer} is LIVE" + follow CTA (also fits campaign credit rules) |
Length: 20–55 s (under 60 s for YouTube monetization rules).

## Rivet campaign mapping
Same seam style: Rivet app screen on top / live-date recording below. End card = the **one CTA** (alternating "sign up for Rivet Live" / "download the app" 50:50). Subtitles always on (rule). 30–60 s. Caption starts with `#ad #Werbung` (`--ad`), and the platform's branded-content toggle is turned on when posting.

## Hook & caption voice
Gen Z / Gen Alpha, short, lowercase post caption, one question to farm comments, 3–5 hashtags (1 broad #gta6, 1–2 niche, 1 trend), credit `🎥 @streamer`.

## v2 changes (your feedback, 17 Nov)
- **Two moment types** (`--type`):
  - **talk**: the streamer says something intriguing (not GTA-related). Face-led rotation, 1.75 s shots, all pauses cut.
  - **game**: something happens on stream (bruh moment, lag, T-pose, bug, crazy NPC/game dialogue). Gameplay-led (`game`/`split`, 2.2 s shots). The **facecam reaction punch** lands on the loudest moment and holds on the face for one more shot. Only pauses > 1.2 s are cut, so visual moments aren't lost.
- **Label**: 76 px (was 50), up to 4 words, **active word in GTA pink `#FF4FA3`** (karaoke).
- **Serif words**: picked by **how loud the streamer says them**, with a bonus for hype words (bro, crazy, broke, bug, lag…), ≥ 3.5 s apart.
- **Hook**: written from the clip's own transcript by Claude (`claude -p`, Haiku, on your Pro plan). The post caption + hashtags + credit are saved next to the video as `.txt`.
- **End card: OFF since 24 Nov** (owner: "LIVE NOW" is false for VOD footage, and 2 s of frozen frame hurts the loop). `--end-len 2` or `--ad` brings it back. Old spec: last frame frozen, blurred and darkened. Red "● LIVE NOW" pill, streamer name big in serif, twitch link, pink "FOLLOW FOR MORE GTA 6".

## v3: story structure + chat as content (17 Nov)
Every clip tells a 3-act story instead of ping-ponging face ↔ game:
1. **Build-up** (≤ 12 s for game, ≤ 26 s for talk): clean single-subject shots, ~2.8 s each: gameplay only, streamer only, **calm chat only**. It always leads into gameplay right before the moment.
2. **The moment** (~3 s): gameplay (game) or face zoom (talk).
3. **Reaction**: the **3-tier shot** (gameplay strip / streamer / chat flooding) for ~3.5 s, then **streamer on top + chat below** until the end.
- **Chat panel**: real Twitch messages at the second they were typed, with names in their Twitch colors (dark colors brightened). Bots and `!commands` are hidden.
- **Pinned curiosity banner**: white box, black bold text, on top for the whole clip. It teases what's about to happen, never the result ("he had no idea what was in that tunnel").
- **Talk vs game**: decided by Claude (Haiku) from the transcript + chat with timestamps, not keywords. The chat keyword guess is only the fallback.
- **The moment** = loudest point 1–16 s before the chat spike (chat reacts late).

## Still open
- [ ] Fonts: download Departure Mono + Instrument Serif (both free, OFL) into `pipeline/fonts/`.
- [ ] v1.1: text-behind-subject (needs person segmentation, test speed on the Air).
- [ ] More references welcome. One reel = one data point. Send 1–2 GTA/streamer clips you like to tune the gameplay side.

## v4 candidates: learned from 6 channels (17 Nov, see `research/CHANNELS.md`)
- [ ] **"Ranking GTA 6 moments" compilation** (Kermit 2 format, 35M views on 34k subs). The 5–6 biggest chat spikes go into a list that fills in 5 → 1.
- [ ] **Premise banner** in the "this is ___" form, landing in the first second (SammyC).
- [ ] **15–20 s loop cut** per reaction moment next to the story cut (Speed Zone, 31M on a 17 s clip).
- [ ] **Fixed cam-top strip (30%) + gameplay (70%)** in game clips; fewer cuts.
- [ ] **One-big-word caption** option to A/B against the karaoke label.
- [ ] **Title template**: `{streamer} {what happened} 😭 #gta6 #{streamer}`. One account per streamer niche.

## Thumbnails (18 Nov, v2: gameplay-first, WCAG)
`pipeline/thumbs.py` makes `CLIP.thumb.jpg` (1080×1920) plus `CLIP.thumb.json` (measured checks) next to every short. It runs automatically from `live.py` and `publish.py`. Batch: `.venv/bin/python pipeline/thumbs.py output/live --force`. It costs $0 and runs locally.
- **Hero = gameplay.** It reads render_seam's layout edges (game band at 550–1370, split seam at 960, cam at 290–1470, face zoom with black bars) and uses the sharp gameplay rows. It skips frames with a serif emphasis word or caption label inside them, and the end card. Talk clips with no gameplay fall back to the full frame, with labels blurred.
- **Layout:** blurred, dimmed gameplay background → title → @streamer pill → sharp gameplay hero with an amber top rule, ending at y = 1600. The Shorts UI zone below that stays plain background.
- **Colour:** no pink, no red-with-white. The title is warm off-white `#FBF6EC`, with one amber line `#FFC24A` and a charcoal `#1C1F25` stroke. The pill is amber text on charcoal. Every tone is compressed to 18–232 and saved as JPEG at q1 in 4:4:4, so nothing clips to 0 or 255. The scrim opacity rises (0.25 → 0.92) until every title line reaches ≥ 4.5:1 against the 95th-percentile backdrop luminance behind it.

## v5: jump to chat, black-screen chat (your notes, 18 Nov)
Your note: *a lot of jumping around with chat, sometimes a black screen with only chat, with no relation to the gameplay.*
- **New shot `blackchat`:** pure black 9:16 with only the live chat (76 px, 11 lines, Twitch name colours). The spoken caption keeps running underneath, so the story never stops.
- **Chat jumps** (`render_seam.py --chat-jumps 6`, on by default; `0` turns them off): about one 1.1 s black-chat cutaway every 6 s, placed at **chat bursts** (≥ 1.5× the clip's average message rate in a 2 s window). They are independent of the gameplay. They never cover the moment or the first reaction beat, and never stack onto another chat shot.
- The build-ups use `blackchat` in place of the old dark-blurred `chat` shot. Talk clips have one per cycle, and the last build shot always goes to the face before the punchline.
- Measured on test plans: black chat is 12–20% of a clip, and no single hold is longer than 2.7 s.
- Research on the big streamers' own Shorts is in `research/STREAMERS.md`. None of Kai/Speed/MrBeast/xQc/Ludwig/Jack uses black-screen chat; it's a clip-channel style. **Open: 2–3 example Shorts of that exact style, to tune the rhythm.**
- v5 candidate from Kai Cenat Live: **`*ACTION*` captions** (`*STILL EATING*`, `*AURA FARMING*`) during silences.

## v6: Kai Cenat / Speed style (replaces v5 as default, 18 Nov)
Your call: replace the edit style, with Kai Cenat and Speed as the models. v5 stays available as `--style chatjump`.
Measured on the streamers' Shorts (`research/STREAMERS.md`; raw downloads removed 19 Nov):
- **Length: about 18 s loop** (Kai 12–17 s, Speed Zone 17 s). Window = moment − 11 s to moment + 7 s, no pause cutting.
- **Cut about every 2.5 s** between the streamer (`cam`), the face zoom (`punch`) and gameplay (`game`). The moment is held for about 2.6 s.
- **Captions (changed 18 Nov, after your note that pink on black was hard to read; reference: Ludwig Short `TWxa7j7cur4`):** white bold Helvetica Neue 84 px, black outline + soft shadow, no box, sentence case. Up to 5 words, 2 lines. Words already spoken are white, words still to come grey. The loudest word of each phrase is in CAPS. Positioned on the chest/seam (cam 1250, face zoom 1450, game 1390), above the Shorts UI. No pink anywhere in captions or the end card.
- **`*ACTION*` stage directions** in silences over 1 s, e.g. `*LAUGHS*`, `*SHOCKED*`, `*DEAD*`. The most common chat reaction word in that silence picks the action. It's a fixed keyword map, not AI. Kai's own captions are written by hand, so ours are a rough copy of the form.
- **Chat is back (18 Nov, your call):** black-screen chat jumps (about 1.1 s) at chat bursts, at most one per 6 s and never over the moment. After the moment, the reaction tail is streamer on top + chat below. Chat panels end at y = 1600, above the Shorts UI, on a darker background (−0.46), 64 px text under the streamer. Fallback name colours have no pink. No serif words.
- **Kept:** the pinned banner at the top, `🎥 @streamer` in the caption. (End card removed 24 Nov.)
- Test renders (v5-test) were removed 19 Nov. Test chat was synthetic; check with real chat before posting.
Not copied: Speed's trending sound (only allowed in-app at upload), and the Kai/Speed face and personality, which we can't copy.

## v7: Kai Cenat Live split (replaces v6 as default, 18 Nov, during the live session)
Reference: Kai Cenat Live Short `GoVqTZn7kSY` ("Kai Cenat Says The Reason He's Streaming GTA VI For His Younger Viewers 💀"). Measured: 8 s, 1080×1920, 60 fps, −14.0 LUFS, **zero hard cuts**.
- **Layout `stack`:** the streamer on top and the gameplay below, **50/50 fixed for the whole clip** (seam at y = 960). There are no shot changes. The gameplay half may change scene on its own. No usable facecam → full gameplay.
- **Captions:** **one word at a time, ALL CAPS**, condensed bold (DIN Condensed), white on a **tight black box**, centred **on the seam**. The word pops in at 112 % and settles in about 90 ms. It holds through short gaps (< 0.6 s).
- **Red flash:** a full-frame red tint (≈ 65 %) that fades in about 0.45 s on the loudest words (top 10 % energy, ≥ 3 s apart, max one per 4 s). In the ref it lands on "COULDN'T".
- **Length:** a 12 s loop (moment − 7 s to + 5 s). The ref is 8 s.
- **No banner** on screen (it would sit on the face). It's still written to the `.txt`. No serif words.
- **Kept:** `*ACTION*` tags in silences (same word box), `🎥 @streamer`, −14 LUFS. (End card removed 24 Nov.)
- **Chat: minimal (your call, 18 Nov): the streamer and gameplay stay the focus.** At most **one** black-screen chat flash per clip, **0.8 s**, only on a real chat burst (≥ 2× the clip's chat rate). It never lands in the first 2 s (the hook) or over the moment. No burst → no chat at all. `--chat-jumps 0` turns it off. v6 = `--style kaispeed`, v5 = `--style chatjump`.
- Test with chat (render removed 19 Nov): one chat flash at 4.0–4.8 s, the rest is the split.
- `live.py` doesn't pass `--style`, so the running live loop uses v7 from its next render. No restart is needed.
- Test renders and the v6 renderer backup were removed 19 Nov (in the Trash, `Clipping-cleanup-20261119`).
- **Cold-open tease (23 Nov, from Clippy):** when the clip has a clear impact at least 8 s in, the first 1.5 s replay the build-up that ends just before it (captions included), then the clip plays from its start. It's a hook that doesn't spoil the payoff. Talk, story and cutscene clips don't get one. Config `tease` in `config/clipping.json` (`enabled: false` turns it off).
