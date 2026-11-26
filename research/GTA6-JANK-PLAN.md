# GTA 6 "jank" clips: plan (25 Nov 2026)

Owner: a second kind of GTA 6 clip is winning now that people have the game. The game itself is the joke:
weird NPCs, broken physics, ragdolls, glitches, "13 years for this" mockery of Rockstar. Short, shareable, no streamer needed.

## 1. What the reference reels are (checked 25 Nov: 8 of 9 frame by frame)

| reel | account | likes | len | what happens | overlay text |
|---|---|---|---|---|---|
| DgGMKszh5sJ | realsimgaming | 367k | 18 s | physics bug: utility truck stuck on a pole, bouncing up and down in a loop | "morning pump in Vice City" |
| DgCQUX-oh0R | aurawelness__ | 206k | 13 s | car flips over a bridge rail, police lose it in smoke | "ESCAPED THE POLICE WITH THE TESLA MANUVER" |
| DgGmgcrta56 | motmus | 95k | 19 s | motorbike race where the AI rivals are a joke | "This motorbike racing easy asf 😭" |
| DgCrmZnILE3 | prixyhd21 | 80k | 7 s | jumps off a ship, lands on a passing boat | "talk about bad luck 😭" |
| Df_sYqZs5dh | gta_vi.9 | 50k | 13 s | semi truck drives across a packed beach, NPCs fly | "we warned them gng" |
| DgI4fNHTfjy | gtamomentsxc | 28k | 15 s | mobility scooter driven down a cliff, ragdoll | meme template: "Main story can wait I got things to do… / The things:" |
| DgES61KB8Xf | vicewhreels | 16k | 12 s | crane truck swings a car "road or river?", replay | "Road or river?" → "Replay: over the rail." |
| DgJ7A-ZRsk7 | dima_.cs2 | 0.6k | 12 s | bike crash, ragdoll on a bridge | "Gta Never disappoint 💙😭" + "damn bro" |
| DgDVtXcRHE6 | – | – | – | can't be fetched (age/region restricted) | – |

The format, in short:
- **7–20 s, one event.** The payoff lands in the first 2–4 s or is teased first. Some end on a replay.
- **Gameplay only.** No facecam, no streamer name. Game audio (or a meme sound).
- **One short line of text at the top**, lowercase meme voice, often 😭. No word-by-word captions.
- **The biggest one (367k) is a plain physics bug that loops**, renamed into a joke ("morning pump"). The overlay
  turns the glitch into a situation, either a punchline line or a meme template ("Main story can wait… / The things:").
- **Captions under the post don't matter.** Several are copy-pasted spam in Japanese. The video and the overlay do the work.
- **Where the footage comes from:** Reddit players (e.g. "Gameplay by u/Kermitfrog13") and repost pages. We don't do
  that. We cut the same kind of moment out of the Twitch VODs we already farm.

## 2. What we already have

- **Demand:** research/GTA6-SHORTS-MARKET.md §1 found that 77 % of launch-week GTA 6 winners name no streamer
  (median 34.9k views). This is that pool.
- **Renderer:** `render_seam.py --game-only` and farm.json `game_only` exist (24 Nov). **They have never produced a
  clip.** `game_only` is empty since Kai left it for Content Rewards, and there are 0 `*_go.mp4` files. Untested.
- **Footage:** we have 61,082 Twitch viewer clips cached for our VODs. About 500 have jank titles: xQc "framegen
  ON vs OFF" (24k views), ohnePixel "gta-6-text-bug" (9k) and "physics enjoyer" (6k), xQc "13 years moment" (5k),
  CaseOh "broken" (4k), Kai "bug" (3.8k), "npc in GTA6 is crazy 💀", "jay got owned by an NPC", plus DarkViperAU
  (a GTA glitch/physics channel). Noise in that list: "jiggle physics", "cock physics". THIRST has to drop those.
- **What doesn't fit today:** the VOD story editor wants 3–8 cuts of setup → escalation → payoff with a facecam
  and "- Name" in the title. A jank clip needs the opposite.

## 3. Plan

1. **Jank lane in the farm (`vodstory.py`)**
   - `JANK` regex over the viewer clip titles in a context: glitch, bug, physics, ragdoll, npc, broken, t-pose,
     floating, stuck, despawn, framegen/fps/lag, "13/12 years", rockstar, "how is this", graphics. THIRST/NSFW
     still win, and spoiler contexts stay out.
   - These contexts become `lane: "jank"`, always rendered game-only. farm.json `jank_share` (start at 0.25)
     sets their share of farm slots.
   - They're dropped from the Content Rewards pools. Kai and Lacy campaigns need the streamer on screen and named.
2. **Jank editor prompt.** The same `pick()` call with a different brief: ONE event, 1–2 cuts, 8–20 s total,
   payoff visible on the contact sheet (a weird thing the frames show, not just the streamer complaining). An
   optional replay of the payoff at the end. `angle: "jank"`. Skip when the bug can't be seen.
3. **Render style "meme".** Game-only crop. One top line of 2–7 words in meme voice. No word captions and no
   banner. The streamer's voice stays, since their "bro what" is part of the joke, but their name doesn't go on
   screen. The `🎥 @streamer` credit stays in the description. Music gate unchanged (in-game radio is still the
   real Content ID risk).
4. **Titles (`titlestyle.py`).** New jank shapes that mock but stay honest, and only name what the frames show:
   "GTA 6 NPCs after 13 years of development 😭", "Rockstar had 13 years for this", "GTA 6 physics are something
   else", "nobody warned the beach about this truck". Search words go into title and tags: gta 6 glitch / npc /
   physics / funny (per search-titles: 0-view Shorts got no feed impressions).
5. **Review gate (`review.py`).** Add a jank class. PASS when the weird thing is visible with the sound off.
   FAIL when it's only talk, or when the "glitch" is a menu, loading screen or the streamer's own setup.
6. **Tracking (`perf.py`).** `_jk` file suffix → `format: "jank"` bucket next to game-only and facecam.
7. **Test.** 10 jank clips on the EN YouTube channel and IG, then compare views at 48 h with the facecam VOD
   stories from the same days. If it wins, raise `jank_share`.

## 4. Not doing

- Reposting Reddit or IG creators' gameplay. It's someone else's work, and YouTube's reused-content policy covers it.
- Putting jank clips into Content Rewards campaigns, whose rules need the streamer on screen.

## 5. Built (25 Nov)

- `vodstory.py`: `JANK` regex + `is_jank()` tag farm contexts `lane: "jank"` (a jank viewer-clip title worth ≥ 1/4 of
  the top clip's views; THIRST/NSFW titles never count). `mix_lanes()` gives them `jank_share` of the slots
  (farm.json, 0.25; `--jank-share` overrides). Jank contexts use `JANK_PROMPT` (one event, 1–2 cuts, 7–22 s, weird
  thing in the first 3 s, visible on the contact sheet), always game-only, file `*_jk.mp4`, clips.jsonl `lane`.
  `vod <id> --window a-b --jank` forces a jank edit for a test.
- `render_seam.py --meme` (implies `--game-only`): one big gameplay picture, no speech captions / flashes / chat /
  emphasis, the banner is the meme line in the top band; `setup / punchline` pops the 2nd line in at the moment.
  Kept in the kit, so review re-renders and DE translations keep the style. `MEME_NOTE` goes to the titler.
- `titler.py` `fmt="jank"`: game-first mocking title + meme banner rules instead of the "Name + verb" rules, no
  name-first rewrite, and a streamer-named / quote fallback is replaced by a jank fallback.
- `review.py`: `JANK_NOTE` for all 3 reviewers (no captions / face on purpose; PASS only if the jank is visible).
- `perf.py`: `format: "jank"` bucket. `crsubmit.py`: `_jk` / `_go` clips never alert for Content Rewards.
- The `farm` service starts a fresh `vodstory.py farm` every pass, so the lane is live from its next pass.

## 6. Jank sweep: finding jank from the footage itself (25 Nov)

The first 6 tests showed that viewer clip titles are a weak signal ("physics enjoyer" was a clothing menu, "13 years
moment" was talk). Scanning whole 50–80 h VODs is too expensive, so the farm now takes a second, jank-only look at
every **story** context it already downloads, when one of these says the game got weird:

1. **The story editor saw it.** The story prompt now also returns `jank_at` (the second where the game itself
   does something broken), even when that isn't its story.
2. **The streamer said it.** `JANK_TALK` over the Whisper transcript: physics, glitch, bug, "13 years", rockstar,
   T-pose, ragdoll, "how did that just happen", "this game is broken", "why is the car flying"...
3. **A lower-ranked viewer clip says it.** A JANK title the lane filter skipped because it had < 1/4 of the top views.

`do_context()` now downloads and transcribes once, then `edit(ctx, lane)` runs per lane. The sweep re-uses the
footage, so it costs a second contact sheet and one Haiku call only on triggered contexts. A sweep clip whose
cuts overlap the story clip just made from the same context by > 50 % is dropped (`dup_of_story`), so the
channel doesn't post the same moment twice. done.jsonl rows for the sweep carry `lane: jank, sweep: true`;
clips.jsonl carries `sweep: <why>`. Off switch: farm.json `jank_sweep: false`.

Tests (dry): the car-flip stretch run as a story context → the sweep fired (a viewer clip "13 years btw") and found
the same flip (20.9–31.4 s). Two plain contexts (Jason, Lacy) → no trigger, no extra call.
