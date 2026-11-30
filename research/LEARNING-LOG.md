# Learning log (hourly learning agent)

## 2026-11-18 22:17 — run 1 (first run; log created)

### Data looked at
- Competitors (search "GTA 6 shorts/kai cenat/caseoh/funny moments shorts", ≤70 s): top is official trailers (Rockstar 17.8M, PlayStation 7.3M, Netflix 7.1M) — not comparable. Creator clips: IShowSpeed "iSHOWSPEED x GTA 6 | OFFICIAL TRAILER" 3.2M (66 s, 16 Nov, cinematic live-action promo); xQc Clips "Literally WHAT is GOING ON in GTA 6?? | xQc GTA VI" 53k in <1 day (61 s, landscape gameplay + small facecam inset, first frame black, one continuous drive→walk-out scene); Kai Mafia Updates talk clips 136–423 views (17–55 s, static facecam).
- Contact sheets: xQc winner = one continuous scene, no hard cuts, full 61 s, ends on the character stepping out (natural stop). Kai talk clip = static face, no gameplay → low views.
- yt-dlp note: "best[height<=720]" no longer available (no JS runtime); used fallback "bv*[height<=720]". Downloads deleted.
- Our posts (EN): "his craziest build ever... against this boss 👀" 198 views/12 h (non-GTA, no streamer suffix); "GTA 6 flying physics are not forgiving 😭 - xQc" 3 views/5 h; CaseOh + ohnepixel posts < 1 h old (not measured). DE: trymacs "NPC date ist peak romance" 0 views/1.4 h; xQc DE copy now "Video unavailable". Too little data to judge titles/streamers yet.
- Review gate (last 33 rows): 1 passed 3/3. Top FAIL reasons:
  1. Broken layout — top half blurred fill/chat/black with no face, gameplay missing or tiny (visual FAIL in ~18 rows)
  2. No payoff / starts or ends mid-sentence / moment happens off-screen (sense FAIL ~14 rows)
  3. NSFW strip-club, lap-dance, hotel-bed scenes (~10 rows)
  4. Title promises a moment not in clip (misclick, chase, crash, carjack) (~10 rows)
  5. Broken DE translations (English left in, junk words) (~5 rows)
- Clip lengths reviewed: 14–32 s, most ~20 s. Competitor creator winner 61 s.

### WHAT WORKS
- The 3 core rules stay (full arc, red flash only on shock/bruh, game-first titles). No data contradicts them yet; not enough views to confirm either.
- Gate is doing its job: every NSFW clip was caught 3/3.

### APPLIED THIS HOUR
- LEARNED.md +3 Adjustments: (a) skip strip-club/lap-dance/bed-scene clips (NSFW #3); (b) title/banner/caption only describe what is visible/audible, else describe the reaction (#4); (c) DE full German (#5).
- post.json: game 25→29, talk 32→36 (+4 each, max step). Reason: ~14 sense FAILs for ending mid-sentence / payoff never shown, and our clips (~20 s) are far shorter than the winning creator clip (61 s).

### WATCHING
- No first contradictions yet. Next run: does the +4 s reduce "ends mid-sentence / no payoff" FAILs? If yes and still frequent, another +4 on game.
- Non-GTA title without streamer suffix (198 views) beats our GTA titles (3 views) — single data point, older post; not a contradiction of "game-first titles" yet.

### BIGGER IDEAS (notes only, no code changed)
- Layout is the #1 failure: facecam/crop step produces blurred fill, chat-only or black halves. Worth a facecam.py fix: detect no-face frames and fall back to full gameplay instead of blur fill; reject clips where gameplay is visible <60% of frames before review.
- Add an NSFW pre-filter (scene keywords "strip club / dance / hotel" in transcript + a cheap frame check) before render to save review cost.
- Install deno (yt-dlp JS runtime) so format selection and metadata stay reliable.
- Consider longer cuts (30–60 s) for strong continuous gameplay scenes, as in the xQc Clips winner.

## 2026-11-18 23:21 — run 2

### Data looked at
- Competitors (≤70 s): official trailers again on top (Rockstar 17.9M/16.5M/10.7M, PlayStation 7.3M, Netflix 7.1M, IShowSpeed promo 3.3M) — not comparable. Creator clips: xQc Clips "Literally WHAT is GOING ON in GTA 6??" 64.7k (was 53k last run; 61 s, 1.0k likes, 127 comments, uploaded 18 Nov); TheGamingRevolution "GTA 6 Gameplay VS Real Life Miami" 62k (10 s, 11 Nov; contact sheet = real-life Ocean Drive car footage only, loop format); Caseoh clips "Caseoh talks about GTA 6" 3.2k (63 s, May 2024, static Discord screen + facecam). Kai Mafia Updates talk clips still 137–423.
- Contact sheets: xQc winner = landscape gameplay + small facecam inset, black first frame, one continuous drive→park→walk-out scene, ends on the character stepping out. CaseOh = no gameplay, static screen. TGR = continuous real-life drive-by, loops.
- yt-dlp: "best[height<=720]" still unavailable; used "bv*[height<=720]/b" (video-only, fine for sheets). Downloads deleted. (First attempt also tripped on zsh glob; fixed with find.)
- Our posts: EN "his craziest build ever... against this boss 👀" 198 views/13 h; "GTA 6 flying physics are not forgiving 😭 - xQc" 3 views/6 h (20 s); CaseOh "NPCs argue like real coworkers" 0/1.6 h (14 s); ohnepixel "NPCs turned on him out of nowhere" 0/1.0 h (26 s). DE: trymacs "NPC date ist peak romance" 0/2.4 h, "auto verrät ihn sofort" 0/2.0 h; DE ZtlR62VGJEM unavailable (removed/private). Likes/comments hidden (None). Still far too little data to rank titles or streamers.
- learn.py status top FAIL classes: title_mismatch 15, nsfw 11, no_payoff 10, layout 7, thumbnail 7 (owner: never a reject reason), menu_screen 4, incoherent_scenes 3, garbled_text 3.

### WHAT WORKS
- 3 core rules kept (full arc, red flash only on shock/bruh, game-first titles). No contradiction.
- Gate keeps catching every visual NSFW clip; title_mismatch is now a learn.py rule (16x), so LEARNED.md no longer needs its own copy.

### APPLIED THIS HOUR (2 of 3 budget)
- LEARNED.md: replaced the "title promises a moment not in the clip" Adjustment (now a duplicate of the auto rule in REJECTIONS.md) with a TRY bullet: let one continuous escalating gameplay situation run 30–60 s (xQc Clips 61 s winner grew 53k→64k over two runs; our 14–26 s cuts get 0–3 views).
- LEARNED.md: +1 TRY bullet: first frame must already show live gameplay + face, trim black/loading frames at the start (competitor wasted second 1 on black).
- NSFW and DE translation Adjustments kept unchanged.
- post.json NOT changed (game 29, talk 36): the +4 from run 1 is only ~1 h old and too few new clips to judge; game is 1 s from its 30 cap, so further length gains must come from render cut length, not post.json.

### WATCHING
- Whether "game-first title + - Streamer" holds: the only post with views (198) is a non-GTA title without suffix vs 0–3 for GTA titles. 1st contradiction already noted in run 1, still a single data point from an older post — not acting.
- Whether no_payoff FAILs drop after run 1's post.json +4.

### BIGGER IDEAS (notes only)
- title_mismatch (15→16) is still the #1 and growing class: fix lives in render_seam.py title prompt — generate the title AFTER the cut from the cut's own transcript + 3 frame captions only, and have a cheap self-check ("is every noun in the title in transcript/frames?") before review.
- render_seam: allow a "long continuous" mode (30–60 s) when scene-change detection finds no hard cut and chat stays hot, since post.json game is capped at 30 s.
- Install deno so yt-dlp format selection works again and like counts become readable.
- DE upload ZtlR62VGJEM is unavailable — check publish.py / channel for removed videos (possible copyright/claim).

## 2026-11-19 00:16 — run 3

### Data looked at
- Competitors (≤70 s): Rockstar "Pre-Load Now" 18.0M and IShowSpeed promo 3.3M (official/promo, not comparable); xQc Clips "Literally WHAT is GOING ON in GTA 6??" 75.8k (61 s, 1.1k likes, 18 Nov; 53k→64k→76k over 3 runs); Kai Mafia Updates talk clips 136–428 views; small launch-day shorts 1–39 views. CaseOh search returned only old clips (metadata fetch failed for one).
- Contact sheets: xQc winner (seen before: continuous landscape gameplay + small cam). Kai Mafia 28 s = static facecam talk in front of a GTA logo, no gameplay, flat 12 frames — 428 views in 3 months.
- yt-dlp: "best[height<=720]" still unavailable (zsh glob error too); fell back to "bv*[height<=720]/b". Downloads deleted.
- Our posts (no new uploads since run 2): EN "his craziest build ever..." 198/14 h; "GTA 6 flying physics... - xQc" 3/6 h (the 2nd posted.jsonl row for it is "unavailable" = duplicate entry); CaseOh 0/2 h; ohnepixel 0/2 h. DE trymacs 0/3 h and 0/2 h. Likes/comments hidden.
- learn.py top FAILs: title_mismatch 25, no_payoff 18, layout 14, nsfw 12, menu_screen 11, thumbnail 9, garbled_text 8.
- Gate skips: all 15 entries in skipped.jsonl are from the last 2 h, and no new post in ~2 h. Reasons: no visible cause/payoff, only spoken/garbled punchline, one bed scene. Post-mortem raised moment_min 6→7 and paused trymacs this hour.

### WHAT WORKS
- 3 core rules kept, no contradiction. The continuous-gameplay winner keeps growing (76k), backing the 30–60 s TRY bullet.
- Gameplay-on-screen clips massively beat talk-only clips across competitors.

### APPLIED THIS HOUR (2 of 3 budget)
- LEARNED.md: updated evidence on the 30–60 s continuous-gameplay TRY bullet (53k→64k→76k, 3 runs).
- LEARNED.md: +1 AVOID bullet: prefer moments with GTA 6 gameplay on screen over pure facecam talk/hype clips (Kai Mafia 136–428 vs 76k gameplay clip).
- post.json NOT changed (pre 70, game 29, talk 36): no new posted clips to judge the run-1 +4 s, game is 1 s from its cap.

### WATCHING
- "Game-first titles + - Streamer": still only the one older non-GTA post with views (198). Not a 2nd contradiction (no new data) — not acting.
- Context gate skipped everything for ~2 h (15/15, nothing posted) right after moment_min went 6→7. If this holds next run, it's the main bottleneck.

### BIGGER IDEAS (notes only)
- Gate starving: consider letting the gate pick the best window inside a longer buffer (shift start/end to where the cause is visible) before refusing, instead of a binary skip of the chat-spike window.
- posted.jsonl writes duplicate rows per upload (pre-/post-processing); analytics should dedupe by video_id.
- Install deno so yt-dlp's "best" formats and like counts work again.

## 2026-11-19 03:16 — run 4

### Data looked at
- Competitors (≤70 s): Rockstar "Pre-Load Now" 18.2M, PlayStation features trailer 7.4M, IShowSpeed promo 3.4M (official/promo, not comparable). Clip channels: xQc Clips "Literally WHAT is GOING ON in GTA 6??" 93.0k (61 s, 1.26k likes, 18 Nov; 53k→64k→76k→93k over 4 runs); Caseoh clips "Caseoh talks about GTA 6" 3.2k (63 s, 2024); Kai Mafia talk clips 146–448. Launch-day small clippers 0–1 views.
- Contact sheets (top 3 clip-channel Shorts, official trailers skipped as not comparable): xQc = landscape gameplay + small corner cam, first frame black, one continuous drive ending on the walk-out from the car; CaseOh = static Discord/desktop screen, no gameplay; Kai = static facecam talk in front of a GTA logo. Same picture as earlier runs.
- yt-dlp: "best[height<=720]" and the watch-URL retry both "format not available"; fell back to `-S res:720 -f "bv*+ba/b"`, which worked. Downloads deleted.
- Our posts (deduped by video_id): EN "his craziest build ever..." 200/17 h; xQc flying physics 3/10 h; CaseOh NPCs argue 0/5.6 h; ohnepixel NPCs turned 0/5 h; kaicenat bike crash (36 s, first longer cut) 0/0.9 h — too young. DE trymacs 0/6 h and 0/6 h; DE xQc upload not fetchable (unavailable). Likes/comments hidden.
- learn.py top FAILs: title_mismatch 27, no_payoff 23, layout 21, nsfw 12, menu_screen 11, thumbnail 9, garbled_text 9.
- Gate skips: 41 in the last 2 h, only 1 post (kaicenat) in that window. Main reasons: no visible contrast/absurdity/payoff for a stranger, inventory/menu screens, context-dependent dialogue, one bed scene.

### WHAT WORKS
- 3 core rules kept, nothing contradicts them in the data (no clip-level evidence either way yet).
- Continuous escalating gameplay at ~60 s keeps growing (93k), backing the 30–60 s TRY bullet.
- Gameplay on screen beats talk-only across all competitor data.

### APPLIED THIS HOUR (2 of 3 budget)
- LEARNED.md: updated evidence on the 30–60 s continuous-gameplay TRY bullet (→93k, 4 runs).
- LEARNED.md: +1 TRY bullet: keep "GTA 6" + the concrete visible thing, but word titles as the viewer's disbelief (short question / "why did...") and vary the emoji. Reason: all 6 template titles "GTA 6 X 😭 - Streamer" are at 0–3 views after 5–10 h (second run with this contradiction against "titles that work"). The core game-first bullet itself is NOT removed or weakened; this is an additive test. Caveat: 0 views on a new channel may be distribution, not titles.
- post.json NOT changed (pre 70, game 29, talk 36): post-mortem #2 says keep Shorts under ~35 s; game is 1 s from cap; the one longer (36 s) post is under 1 h old.

### WATCHING
- Core bullet "Titles that work start with GTA 6 ... - Streamer": contradicted in two runs (run 1 + this run). Not removed because it is a protected core rule; re-check once the disbelief-style titles have views.
- Whether the 36 s kaicenat post beats the 14–26 s posts (check at ≥3 h).
- Tension: LEARNED's 30–60 s TRY vs post-mortem #2's "under about 35 s" rule. Not touching POSTMORTEM; resolve with view data.

### BIGGER IDEAS (notes only)
- Context gate is starving output for the 2nd run in a row (41 skips / 2 h, 1 post). Most skips are "no visible contrast for a stranger". Idea: let the gate search a wider buffer (±30 s) for the window where cause + payoff are both visible before skipping; or add a "best-of-hour" fallback that posts the single highest-scoring skipped moment if nothing passed in 60 min.
- All our posts sit at 0–3 views: check channel-level reach (Shorts shelf eligibility, posting cadence, whether videos are Made for Kids/limited) — likely a bigger lever than any clip rule right now.
- Install deno so yt-dlp format selection / like counts work without the fallback.

## 2026-11-19 06:17 — run 5

### Data looked at
- Competitors (≤70 s): Rockstar "Pre-Load Now" 18.5M, PlayStation features 7.5M, IShowSpeed promo 3.4M (official, not comparable). Long launch streams dominate search (Kai Cenat VOD 11.3M, CarryMinati 14.2M). Clip channels: xQc Clips "Literally WHAT is GOING ON in GTA 6??" 101.4k (61 s, 1.34k likes; 93k→101k, growth slowing); Kai Mafia "Kai Cenat still cant believe we made it to GTA 6 😭💀" 161 (17 s, talk/hype over trailer); "Caseoh launches grenade in GTA 6 - full clip" 3 views (14 s, today).
- Contact sheets: xQc = landscape gameplay + corner cam, frame 1 black, continuous drive → walk-out; Kai Mafia = facecam talk over trailer/menu footage, no gameplay; CaseOh = raw landscape grenade throw + explosion at ~40 %, then aimless walking (no payoff after the beat). All three are raw 16:9 re-uploads, no captions/FX — our 50/50 stack + captions is already more produced than any of them. yt-dlp "best[height<=720]" failed again; "bv*[height<=720]+ba/b" worked. Downloads deleted.
- Our posts (deduped): EN non-GTA build 200/20 h; xQc flying physics 3/13 h; CaseOh NPCs argue 0/8.6 h; ohnepixel NPCs turned 0/8 h; kaicenat bike crash (36 s) 0/3.9 h; zackrawrr "cops showed up mid-robbery?? 💀" (34 s, VOD story, first question-style title) 0/1.1 h. DE trymacs 0/9.4 h, 0/8.9 h; DE xQc unavailable.
- learn.py top FAILs: title_mismatch 31, no_payoff 23, layout 23, nsfw 13, other (unverifiable streamer name) 12, menu_screen 11.
- Gate: skipped.jsonl at 107 entries (no timestamps, can't window exactly); only 1 post in the last 2 h. Reasons unchanged: no visible contrast/cause for a stranger.

### WHAT WORKS
- 3 core rules kept; still no view data that contradicts or confirms them on our own channel.
- Continuous escalating gameplay ~60 s remains the only clip-channel Short with real reach (101k).
- Gameplay on screen > talk-only (Kai Mafia talk 161 vs xQc gameplay 101k).

### APPLIED THIS HOUR (2 of 3 budget)
- LEARNED.md: refreshed evidence on the 30–60 s continuous-gameplay TRY bullet (→101k, 5 runs; our cuts now 14–36 s, all 0–3 views).
- LEARNED.md: refreshed evidence on the disbelief-title TRY bullet (7 flat titles at 0–3 views; first question-style title live, not yet judgeable).
- post.json NOT changed (pre 70, game 29, talk 36): the one 36 s post has 0 views like the 14–26 s ones, so length isn't separating anything yet; game is 1 s from cap.

### WATCHING
- Longer cut test: kaicenat 36 s = 0 views at 3.9 h (same as short cuts). Not a contradiction of the 30–60 s TRY yet — every post is at 0, so this is distribution, not length.
- Question-title test: zackrawrr ?? 💀 post — check at ≥3 h next run.
- Core "game-first titles" bullet: still protected; no new data either way.

### BIGGER IDEAS (notes only)
- Distribution is the bottleneck, not clip rules: 10 GTA posts over 13 h all at 0–3 views while the non-GTA post got 200. Worth a human check in YouTube Studio: Shorts-feed eligibility, "Made for kids" flag, reused-content/limited status, whether #shorts + "- streamer" tags trigger reused-content suppression.
- Gate still starving output (≈1 post / 2 h on launch day, the highest-traffic window). Idea from run 4 stands: search ±30 s around the spike for a window with visible cause + payoff before skipping.
- skipped.jsonl has no "at" timestamp — add one so this loop can count gate skips per hour.
- Install deno for yt-dlp (JS runtime warnings; like counts missing on our posts).

## 2026-11-19 09:14 — run 6

### Data looked at
- Competitors (search worked): official/promo still top (Rockstar Pre-Load 18.6M, PlayStation features 7.5M, Speed promo 3.5M — not comparable). Clip channels: xQc Clips "Literally WHAT is GOING ON in GTA 6??" 107.2k (62 s; 101k→107k, slowing); new xQc Clips GTA VI uploads: "CRIES LAUGHING over GTA 6 Radio host..." 66.6k (104 s), "LOVES watching TV BRAINROT in NEW GTA 6!" 37.9k (162 s), "Roleplays having a Real Job" 16.7k (175 s); TimTheTatman Shorts "THE GTA 6 TV IS CRAZY" 33.8k (96 s); Shini51 GTA 5 radio goodbye 85k (77 s); MajesticDrama "BUGS found in GTA 6 3 hours after release" 102k (83 s). Small ≤70 s clippers (CaseOh respray/stickup, "GTA 6 #Shorts Clip 1") at 0–1 views.
- Contact sheets: SKIPPED. Every per-video yt-dlp call (metadata + download) now hits "Sign in to confirm you're not a bot". Did not use browser cookies (would send the owner's session). Nothing downloaded.
- Our posts: no view counts this run (same bot wall; DE xQc still "Video unavailable"). Last known (run 5): all GTA posts 0–3 views. No new posts since zackrawrr ~06:12 → 0 posts in ~3 h.
- learn.py top FAILs: title_mismatch 35, no_payoff 26, layout 23, other 15, nsfw 13, menu_screen 12, garbled_text 10.
- Post-mortem #4 (07:28) raised moment_min 6→7 and added "keep Shorts under about 35 s"; post.json not touched by it.
- Gate: skipped.jsonl now has ts → 25 skips in the last 2 h (caseoh 7, Speed 6, kai 6), 0 posts. Reasons: "no contrast/absurdity for a stranger", mission dialogue, payoff described but not in frames, facecam not found, Kai in bed (off-stream).

### WHAT WORKS
- 3 core rules kept (no contradicting data).
- Continuous gameplay with visible escalation still the only ≤70 s clip-channel hit (107k).
- New pattern: in-game TV/radio/ads reactions are what clip channels are winning with today — strangers get the joke without story context.

### APPLIED THIS HOUR (2 of 3 budget)
- LEARNED.md: refreshed evidence on the 30–60 s continuous-gameplay TRY bullet (→107k, 6 runs).
- LEARNED.md: +1 TRY bullet: in-game TV / radio / ad reactions are strong standalone moments — show the broadcast and the reaction in one clip.
- post.json NOT changed (pre 70, game 29, talk 36): no view data this run, nothing posted in 3 h, and post-mortem #4 just set a ~35 s ceiling rule.

### WATCHING
- Question-title test (zackrawrr ?? 💀): could not read views (bot wall). Re-check next run.
- Core "game-first titles" bullet: still protected, no new data.
- Tension: TV/radio competitor hits run 96–175 s, well above our ~35 s post-mortem ceiling; our bullet only says to include broadcast + reaction, not to go longer.

### BIGGER IDEAS (notes only)
- Gate starvation is now severe: 25 skips / 2 h, 0 posts in ~3 h on launch day, after moment_min went 6→7 at 07:28. Owner/post-mortem should look at whether 7 is too strict or add a "best-of-hour" fallback (post the highest-scoring skipped moment if nothing passed in 60 min, still through the 3/3 review).
- Add an in-game TV/radio detector to moment.py (broadcast UI / TV frame + streamer laughing) and treat it as its own moment type with no story-context requirement.
- yt-dlp is bot-walled for per-video calls from this machine: this loop and analytics need another view source (YouTube Data API v3 with the channel's own key, or the Studio analytics already used by publish.py) — flat search still works.

## 2026-11-19 12:16 — run 7

### Data looked at
- Competitors (flat search OK; per-video metadata worked again this run, plain `best[height<=720]` format failed → used `bv*[height<=720]/b` for the contact sheets). Official/promo still top (Rockstar Pre-Load 18.7M, PlayStation 7.5M, Speed promo 3.6M — not comparable). Clip-channel ≤70 s: xQc Clips "Literally WHAT is GOING ON in GTA 6??" 118.5k (61 s, 1.6k likes, 200 comments; 107k→118k), Kai Mafia "Kai Cenat explains the FOMO he was going through this morning..." 13.7k (52 s, pure facecam talk), MajesticDrama "Kai Cenat couldn't believe how hard it is to run from the cops in GTA 6" 11.3k (58 s), Caseoh clips talk 3.2k (old). Small clippers 1–5 views.
- Contact sheets: xQc = opens on ~1 s of black, then one continuous drive → park → walk-out, small corner cam, no captions/FX. MajesticDrama Kai = full-screen gameplay with corner cam, continuous chase on foot → bike → crash, ends exactly on the in-game "BUSTED" screen. Kai Mafia = 52 s of facecam only, big expressive gestures, no gameplay. Downloads deleted.
- Our posts (views, >1 h old): xQc flying physics 3, ohnepixel NPCs 5, CaseOh coworkers 0, kaicenat bike bush 0 (36 s), zackrawrr question title 0 at 7 h, non-GTA post 200. DE: trymacs x2 0, DE xQc "Video unavailable". Speed (0.9 h) and jynxzi (0.3 h) too new. Likes/comments not returned.
- learn.py top FAILs: title_mismatch 37, no_payoff 30, layout 23, other 20, nsfw 13, menu_screen 12, garbled_text 10.
- Post-mortem: no new entry since #4 (07:28); post.json not touched by it this hour.
- Gate: 30 skips in last 2 h (Speed 7, kai 6, caseoh 5, trymacs 4) — mostly "no contrast/absurdity for a stranger", one bed-scene, one facecam-not-found. But 2 posts in the last hour (Speed, jynxzi) vs 0 in the 3 h before → starvation eased.

### WHAT WORKS
- 3 core rules kept (no contradicting data).
- Continuous escalating gameplay is still the ≤70 s clip-channel winner (xQc 118k, Kai chase 11k).
- Clear in-game result screen as the ending (BUSTED) = payoff a stranger reads instantly.

### APPLIED THIS HOUR (2 of 3 budget)
- LEARNED.md: refreshed evidence on the 30–60 s continuous-gameplay TRY bullet (→118k, 7 runs).
- LEARNED.md: +1 TRY bullet: end a chase/crash/fight on the in-game BUSTED/WASTED screen + the streamer's first reaction (MajesticDrama 11.3k). Does not conflict with the post-mortem "cut before LIVE NOW end card" rule — that is the stream overlay, this is the game's own result screen.
- post.json NOT changed (pre 70, game 29, talk 36): our clips sit at 0–5 views at every length (14–36 s), so length is not what the data points to.

### WATCHING
- FIRST CONTRADICTION of the Adjustments bullet "AVOID talk-only streamer clips": Kai Mafia pure-facecam talk clip hit 13.7k in 1 day (beats the 11k Kai gameplay clip). Not acting; if a second run shows talk-only clips winning, soften that bullet to "talk clips need a strong standalone line (FOMO/rant)" instead of AVOID.
- Question-title test: zackrawrr "??" title = 0 views at 7 h — no better than flat titles (also 0–5). Not a contradiction yet (everything is at 0); keep the TRY bullet, re-check Speed/jynxzi question titles next run.
- Core "game-first titles" bullet: protected, no new data either way.

### BIGGER IDEAS (notes only)
- Distribution is still the bottleneck: 8 GTA posts in ~19 h, all 0–5 views, while the only non-GTA post has 200. A human check in YouTube Studio is overdue (Shorts-feed eligibility, reused-content / limited status, made-for-kids flag).
- Note for the reviewers' owner: the Kai Mafia 13.7k clip is shirtless Kai — our review gate FAILs topless facecam as NSFW (layout/nsfw FAILs ~36). Competitors post it freely; worth the owner deciding whether shirtless male streamers should really be a hard FAIL (rule not changed here — out of scope for this loop).
- Add a BUSTED/WASTED screen detector (template/OCR on the gameplay half) to moment.py/render_seam.py so the cut end snaps to it automatically.
- yt-dlp: `best[height<=720]` no longer matches a single file on these Shorts; contact-sheet step should use `bv*[height<=720]/b`.

## 2026-11-19 15:13 — run 8

### Data looked at
- Competitors (flat search OK, but only 8 ≤70 s results this time): Rockstar "Out Now" 18.8M and Speed trailer 3.6M (promo, not comparable). Clip channels: Kai Mafia "Kai Cenat explains the FOMO he was going through this morning seeing everyone on GTA 6" 15.0k (52 s, 161 likes, 17 comments; 13.7k→15.0k), MajesticDrama "Kai Cenat couldn't believe how hard it is to run from the cops in GTA 6" 11.4k (58 s, 70 likes), Caseoh clips talk 3.2k (2024). xQc Clips 118k clip did not show up in search this run.
- Contact sheets (top 3 clip-channel Shorts; skipped the promo trailers): plain `best[height<=720]` failed again → `bv*[height<=720]+ba/b[height<=720]/b` worked. Kai FOMO = full-frame facecam only, constant big gestures (hands up, leaning in), no captions/FX. Kai chase = full gameplay + corner cam, continuous foot → bike → crash, last frame the in-game BUSTED screen. CaseOh = static Discord/screen talk, barely moves. Downloads deleted.
- Our posts (>1 h old): non-GTA 200; xQc 3; ohnepixel 6; CaseOh 0; kaicenat 0 (36 s); zackrawrr 0 (10 h); Speed x2 0 (35/45 s); jynxzi 0; jasontheween 0 (52 s). DE trymacs x2 0; DE xQc still "Video unavailable". darkviperau too new. Likes/comments not returned. All GTA posts 0–6 views at every length 14–52 s and every title style.
- learn.py top FAILs: title_mismatch 48, no_payoff 42, other 27, layout 24, menu_screen 16, nsfw 13.
- Post-mortem #6 (14:46): title-vs-final-cut and end-frame rules; post.json not changed (only an "optional" note on the game window).
- Gate: 37 skips in last 2 h (jasontheween 18, trymacs 7, darkviperau 6) — mostly "no contrast/absurdity for a stranger", one strip-club venue. 3 posts in the last 2 h, so not starving.

### WHAT WORKS
- 3 core rules kept.
- Continuous escalating gameplay ending on a readable result screen (BUSTED) still wins for clip channels.
- Talk clips can win when the streamer is visibly animated and the line is a standalone feeling (FOMO) — not calm talk.

### APPLIED THIS HOUR (2 of 3 budget)
- LEARNED.md: softened the "AVOID talk-only streamer clips" bullet → talk-only is OK with one clear standalone line + big visible reactions; calm/rambling talk still dropped. Reason: 2nd run in a row the Kai FOMO talk clip (13.7k→15.0k) beats the Kai gameplay clip (11.4k) — first contradiction was logged in run 7.
- LEARNED.md: re-tagged the question-title TRY bullet as "unproven" with new evidence (5 question titles = 0 views, same as flat). Wording of the rule unchanged.
- post.json NOT changed (pre 70, game 29, talk 36): views are 0 at every length, so length is not the signal; post-mortem #6 also touched this area this hour (note only).
- Backup: backups/LEARNED-20261119-1513.md.

### WATCHING
- FIRST CONTRADICTION (core rule, protected, not acting): both current Kai clip-channel hits put the streamer first ("Kai Cenat couldn't believe...", "Kai Cenat explains...") instead of "GTA 6 ..." first. Our game-first titles have 0 views, but so does everything else. Core rule stays regardless; only worth raising with the owner if streamer-first keeps winning.
- Question-title TRY bullet: if still 0 vs 0 after 2 more runs, it is neutral, not harmful — keep.

### BIGGER IDEAS (notes only)
- Distribution remains the real blocker: 10 GTA posts in ~22 h, all 0–6 views, non-GTA post 200. Someone needs to check YouTube Studio (Shorts-feed eligibility, reused-content / limited status, duplicate-upload penalty — the EN xQc clip was uploaded twice, one copy now "Video unavailable").
- Gate skips concentrate on jasontheween (18 of 37 in 2 h): calm IRL-style riding produces many weak spikes — post-mortem could pause or raise the bar for him only.
- Talk-moment detector: score facecam motion (gesture energy) + a short standalone transcript line, so animated talk clips like Kai FOMO pass the context gate without gameplay.
- Contact-sheet step: update the scheduled prompt's format to `bv*[height<=720]+ba/b[height<=720]/b`.

## 2026-11-19 18:18 — run 9

### Data looked at
- Competitors (flat search OK, 9 results ≤70 s): Rockstar "Out Now" 18.9M, PlayStation features trailer 7.6M, Speed trailer 3.7M (promo, not comparable). Clip channels: xQc Clips "Literally WHAT is GOING ON in GTA 6??" 156.7k (62 s; 118k→157k), Neurokeeper "If GTA 6 Happened in Vietnam" 133k (AI comedy, not a stream clip, ignored), Kai Mafia "Kai Cenat explains the FOMO..." 16.0k (53 s; 15.0k→16.0k), MajesticDrama "Kai Cenat couldn't believe how hard it is to run from the cops in GTA 6" 11.5k (58 s, uploaded 18 Nov, 74 likes, 6 comments), Caseoh clips talk 3.2k (old).
- Contact sheets SKIPPED: YouTube now answers both `-j` and the downloads with "Sign in to confirm you're not a bot" (also with `--js-runtimes node`). Only one `-j` call succeeded (MajesticDrama). No cookies used (would mean passing the user's login, which this loop is not allowed to do). Nothing was downloaded, so there was nothing to delete.
- Our posts: per-video `-j` was blocked, so I used the flat listing of @liveshorts_gamez000/shorts (NA = no views shown = 0). ohnepixel NPCs 8, xQc flying physics 3, jasontheween diner robbery 1, everything else 0: CaseOh, kaicenat x3, zackrawrr, Speed x2, jynxzi, darkviperau, theburntpeanut, jasontheween speechless. The non-GTA post has 200. DE channel was not checked (it is not in the flat listing and `-j` is blocked).
- learn.py top FAILs: title_mismatch 54, no_payoff 50, other 35, layout 31, menu_screen 17, incoherent_scenes 14, nsfw 13, garbled_text 12.
- Post-mortem #7 (17:26): dead air after the payoff, black chat-only frames, stale titles after a recut, garbled ASR; lacy was paused. post.json was not touched by the post-mortem.
- Gate: 43 skips in the last 2 h (kaicenat 12, trymacs 9, lacy 8, jasontheween 7, Speed 5), mostly "no contrast/absurdity for a stranger", plus 1 NSFW. 4 posts went out in the last 2.5 h, so the pipeline is not starving.

### WHAT WORKS
- The 3 core rules stay. No data contradicts them; the only competitor signal is about where the name goes, see WATCHING.
- Continuous, escalating gameplay at 50–60 s is still the clip-channel winner (xQc 157k after 8 runs, Kai chase 11.5k).
- Our least-bad posts (ohnepixel 8, xQc 3) are both game-first "GTA 6 NPCs / physics" titles, but the numbers are too small to prove anything.

### APPLIED THIS HOUR (3 of 3 budget)
- LEARNED.md core title bullet: made it stricter (not weaker). Every title must contain "GTA 6". Reason: the theburntpeanut title "She handles like a dream..." shipped without it, so it loses the search term.
- LEARNED.md new TRY bullet: write the streamer's name the way fans search it (Kai Cenat, IShowSpeed, CaseOh, xQc, Jason), never the lowercase login or a trailing underscore, and name them once. Reason: every competitor hit uses the real name; we ship "- kaicenat", "- jasontheween", and "kai ... - kaicenat" (named twice).
- LEARNED.md: updated the evidence on the 30–60 s continuous-gameplay TRY bullet (118k → 157k, 8 runs). The rule text is unchanged.
- post.json NOT changed (pre 70, game 29, talk 36). Our views are 0 at every length. Post-mortem #7 flagged dead air after the payoff in one Speed clip, but that belongs to its cut rules, not a global length change.
- Backup: backups/LEARNED-20261119-1818.md.

### WATCHING
- Core "game-first titles": SECOND run in a row where the Kai clip-channel hits put the streamer first ("Kai Cenat couldn't believe... in GTA 6"). This is a protected core rule that the task says to keep, so I am NOT changing it. The owner should decide whether to A/B test streamer-first titles. The new name-spelling bullet stays compatible with game-first.
- Question-title TRY bullet: still 0 vs 0. Neutral, kept.
- Streamer-name TRY bullet: re-check next runs for whether the "Kai Cenat"-style titles start getting views.

### BIGGER IDEAS (notes only)
- DISTRIBUTION IS THE BLOCKER: 15 GTA posts in about 25 h, 12 of them at 0 views, best 8, while the one non-GTA post has 200. This is not a clip-quality problem any more. Someone needs to check YouTube Studio by hand for Shorts-feed eligibility, a limited / reused-content status, and the duplicate xQc upload.
- render_seam title step: map login → display name (kaicenat→Kai Cenat, caseoh_→CaseOh, jasontheween→Jason) in code, and hard-fail any title without "GTA 6", instead of relying on the bullet.
- This loop's tooling: yt-dlp is bot-blocked from this IP for `-j` and downloads, and it reports itself as outdated. Options: run `yt-dlp -U` and install deno (recommended by yt-dlp), or use the YouTube Data API with the channel's own OAuth for our own stats (publish.py already has auth). Until then, step 1 contact sheets and step 2 per-video stats only work through flat listings.
- The context gate skipped 12 kaicenat moments in 2 h; a Kai talk-moment path (big gesture + standalone line, like the FOMO hit) might rescue some of them.

## 2026-11-19 21:14 — run 10

### Data looked at
- Competitors (flat search, 8 results ≤70 s): Rockstar "Out Now" 19.1M, PlayStation trailer 7.6M, Speed trailer 3.7M (promo, ignored). Clip channels: xQc Clips "Literally WHAT is GOING ON in GTA 6??" 173.8k (61 s, 2,060 likes, 290 comments; 157k→174k), Neurokeeper AI comedy 134.6k (not a stream clip, ignored), MajesticDrama Kai chase 11.7k (58 s; 11.5k→11.7k, so it has plateaued), Caseoh clips talk 3.2k (old), and a new Kai Mafia talk clip "Kai Cenat speaks on being the FIRST player to 100% complete GTA 6..." with 527 views (28 s). The Kai Mafia FOMO clip did not show up in search this run.
- `-j` and downloads WORK again. The earlier `-j` failure was a zsh glob on the unquoted `?v=` URL, not a block. Use `bv*[height<=720]+ba/b[height<=720]/b`; yt-dlp still warns about the missing JS runtime and that it is outdated.
- Contact sheets: xQc = horizontal full-frame gameplay with a small corner cam, opens on a black frame, one continuous drive → park → walk out with no cut and no captions or FX. Kai Mafia 100% = full-frame facecam, animated gestures, a GTA logo sticker, no gameplay. It is only 28 s and got 527 views. Kai chase was already studied in run 7. Downloads deleted.
- Our posts (flat channel listing plus one `-j`): jasontheween diner robbery 7 (was 1), ohnepixel 8, xQc 3, CaseOh 1, everything else 0 or not shown (kaicenat x3, Speed x2, zackrawrr, jynxzi, darkviperau, theburntpeanut, jasontheween speechless). The non-GTA post has 200. DE channel was not checked.
- learn.py top FAILs: title_mismatch 58, no_payoff 57, other (missing "GTA 6") 44, layout 34, menu_screen 20, incoherent_scenes 16, nsfw 14, garbled_text 12.
- Post-mortem #10 (19:56): per-span frame validator (no menu, photo-mode or black frames in the final cut). post.json was not touched.
- Gate: 23 skips in the last 2 h (jasontheween 8, kaicenat 6, trymacs 5, ohnepixel 3), mostly "payoff not visible / calm" plus 1 strip-club NSFW. NO posts in the last 3.7 h (EN) and 3.9 h (DE).

### WHAT WORKS
- The 3 core rules stay.
- One continuous, escalating situation at 50–60 s: xQc reached 174k, and for the first time our OWN best-growing GTA post (diner robbery, 52 s, continuous) agrees.
- Animated talk-only clips can work, but only with a strong standalone line. The short 28 s Kai talk clip (527 views) is far below the FOMO one.

### APPLIED THIS HOUR (1 of 3 budget)
- LEARNED.md: updated the evidence on the 30–60 s continuous-gameplay TRY bullet (174k, 9 runs, plus our own 52 s diner robbery as the best grower). The rule text is unchanged.
- post.json NOT changed (pre 70, game 29, talk 36). game 29 is already near the 30 ceiling and fits the 50–60 s winners. The post-mortem is busy with frame validation, so there is no length signal to act on.
- Backup: backups/LEARNED-20261119-2116.md.

### WATCHING
- PIPELINE OUTPUT: 0 posts in 3.7 h while the gate skipped 23 moments in 2 h, and post-mortem #10 has added a strict "drop on any non-gameplay frame" validator. If the next run also shows 0 posts, this is gate or validator starvation, not a lack of moments.
- Talk-only bullet: possible first contradiction (Kai 28 s talk clip at 527 views). It is weak evidence because it is new and short, so I am not counting it yet.
- Core "game-first titles": the streamer-first Kai titles are still the competitor pattern (3rd run noted). The rule is protected, so nothing changed; the owner should decide on an A/B test.

### BIGGER IDEAS (notes only)
- Distribution is still the main blocker: about 15 GTA posts at 0–8 views, versus 200 on the non-GTA post. Someone needs to check YouTube Studio by hand (Shorts-feed eligibility, limited / reused content).
- The frame validator should allow a short black frame at the start, or trim it instead of dropping the clip. The 174k xQc winner itself opens on a black frame.
- Install deno and run `yt-dlp -U` so this loop stops depending on deprecated extraction.
- Fix the scheduled prompt: quote URLs in `yt-dlp -j` calls (zsh treats `?` as a glob).

## 2026-11-20 00:16 — run 11

### Data looked at
- Competitors (4 flat searches, only 5 real Shorts ≤70 s, nothing new in 48 h): Rockstar "Out Now" 19.2M and Speed trailer 3.7M (promo, ignored), MajesticDrama Kai chase 11.9k (58 s, plateaued: 11.5k→11.7k→11.9k), Caseoh clips talk 3.2k (old), Kai Mafia "100% complete" talk clip 566 (28 s; 527→566). xQc "WHAT is GOING ON" 62 s showed up without views this run.
- Contact sheets SKIPPED on purpose: the top 3 clip-channel results (Kai chase, Kai Mafia 100%, xQc) were all already studied in runs 7 and 10. Nothing downloaded, nothing to delete.
- Our posts (flat listing + `-j`): jasontheween diner robbery 52 s = 10 (`-j`) / 31 (flat listing), still growing; ohnepixel 26 s = 8; xQc 3; CaseOh 1; kai pool 47 s = 0; the other 10 GTA posts = 0 / not shown. The non-GTA post has 200. DE (`-j`): trymacs gangster deal 48 s = 0, trymacs NPC date 20 s = 0; the rest were not checked.
- learn.py top FAILs: no_payoff 63, title_mismatch 62 (mostly missing "GTA 6"), other 50, layout 36, menu_screen 22, nsfw 16, incoherent_scenes 16, garbled_text 12.
- Post-mortem #11 (22:57): finished-sentence cut check, title linter, menu-frame drop, a 20 s minimum for clips with no setup, slur scan; paused lacy, montanablack88, kaicenat, trymacs. post.json was not touched.
- Gate: only 9 skips in the last 2 h (Speed 3, then one each for zackrawrr, ohnepixel, pietsmiet, xqc, zarbex, ludwig), mostly "no contrast for a stranger".
- OUTPUT: the newest recorded clip is trymacs 21:10 (3 h ago); the last EN post was 17:33 (6.7 h ago); the last DE post was 21:15.

### WHAT WORKS
- The 3 core rules stay; nothing contradicts them.
- One continuous, escalating situation at 30–60 s. It is now backed by our OWN numbers (diner robbery 52 s is the only GTA post still growing) on top of xQc at 174k. This is the second run where both sources agree.

### APPLIED THIS HOUR (1 of 3 budget)
- LEARNED.md: PROMOTED the 30–60 s continuous-gameplay bullet from Adjustments ([TRY]) to "What works" ([WORKS]), with fresh evidence. The rule text is unchanged, and the total is still 12 bullets.
- post.json NOT changed (pre 70, game 29, talk 36). game 29 already allows 50–60 s cuts, and the post-mortem just added a 20 s floor. There is no data that clips end too early or run too long.
- Backup: backups/LEARNED-20261120-0016.md.

### WATCHING
- STARVATION CONFIRMED (2nd run): 0 EN posts in 6.7 h and no new recording in 3 h. The gate is NOT the cause (only 9 skips in 2 h). The likely cause is the post-mortem pausing 4 streamers (kaicenat, trymacs, lacy, montanablack88) plus the stricter frame/menu validators, at a time of night when fewer streamers are live. The owner should check that live.py is still recording and review the pause list.
- Talk-only bullet: the Kai Mafia 28 s talk clip is at 566 (2nd weak contradiction). It is short and plain compared with the FOMO hit, so the bullet's own "drop calm talk" condition explains it. No change.
- Core "game-first titles": the streamer-first Kai titles are still the competitor pattern (4th run). The rule is protected; the owner should decide on an A/B test.

### BIGGER IDEAS (notes only)
- Distribution is still the main blocker: 15 GTA posts with a best of 10–31 views, versus 200 on the non-GTA post. Check YouTube Studio by hand.
- Pausing kaicenat for "real-life restaurant/bedroom" skips removes the biggest GTA streamer. Prefer a time-limited pause (e.g. 2 h) or a per-scene filter over a hard pause.
- Code: a login → display-name map and a hard "GTA 6" title linter (the post-mortem asks for the same thing) would clear the #2 FAIL reason before the paid reviewers run.
- Tooling: yt-dlp is still flagged as outdated. Run `yt-dlp -U` and install deno.

## 2026-11-20 04:01 — run 12

### Data looked at
- Competitors (4 flat searches, 8 Shorts ≤70 s): Rockstar "Out Now" 19.3M, PlayStation trailer 7.6M, Speed trailer 3.7M (promo, ignored). Clip channels: xQc Clips "Literally WHAT is GOING ON in GTA 6??" 192k (61 s, 2,176 likes, 308 comments; 174k→192k, still climbing), Neurokeeper AI comedy 136k (not a stream clip), MajesticDrama Kai chase 12.5k (58 s, slow), Caseoh clips talk 3.2k (2024). Nothing new in the last 48 h.
- Contact sheets: download step FAILED (the plain `best[height<=720]` format returned no file; run 10 found that `bv*[height<=720]+ba/b[height<=720]/b` works). Not retried, because the top 3 clip-channel videos (xQc, Kai chase, CaseOh) were already studied in runs 7 and 10. Temp dir deleted.
- Our posts (`-j`, all >1 h): jasontheween diner robbery 52 s = 34 views + 1 like (10→34, the only GTA grower); ohnepixel 26 s = 8; xQc 20 s = 3; CaseOh 14 s = 1; all 12 other EN GTA posts = 0 (kaicenat x3, Speed x2, zackrawrr, jynxzi, darkviperau, theburntpeanut, jasontheween speechless). The non-GTA post has 200. DE: all 6 at 0 (trymacs x4, pietsmiet, xQc; the xQc `-j` failed).
- learn.py top FAILs: title_mismatch 65, no_payoff 64, other 51, layout 37, menu_screen 22, nsfw 17, incoherent_scenes 16, garbled_text 13.
- Post-mortem: no new entry since #11 (19 Nov 22:57); post.json untouched by it.
- Gate: 0 skips in the last 2 h; the last skip was xqc at 00:31. The last EN post was 10.4 h ago (17:34), the last DE post was pietsmiet 3.7 h ago.

### WHAT WORKS
- The 3 core rules stay; nothing contradicts them.
- Continuous escalating 30–60 s gameplay: xQc 192k and our diner robbery (52 s, 34 views, the only one still growing) agree for the third run.

### APPLIED THIS HOUR (1 of 3 budget)
- LEARNED.md: ADDED an Adjustments bullet [AVOID] that bans the "GTA 6 had <streamer> speechless" template, because both posts that used it are at 0 views and the pietsmiet one shipped in English to the DE channel. It also requires DE-channel titles to be in German. 13 bullets total.
- post.json NOT changed (pre 70, game 29, talk 36). Nothing new was posted, so there is no length signal.
- Backup: backups/LEARNED-20261120-0401.md.

### WATCHING
- STARVATION (3rd run, worse): 0 EN posts in 10.4 h, 0 gate skips in 2 h, no new skip since 00:31. The pipeline looks stalled or idle, not just strict. The owner should check that live.py and the VOD story pass are running and review the post-mortem pause list (kaicenat, trymacs, lacy, montanablack88). Part of this is expected at 04:00 CET, when US streamers are offline.
- Talk-only bullet: no new data (the Kai Mafia talk clip did not show up this run).
- Core "game-first titles": competitors still lead with the streamer (5th run noted). The rule is protected; the owner should decide on an A/B test.

### BIGGER IDEAS (notes only)
- Code: publish.py / render_seam should block English titles on the DE channel. Here the VOD story pass reused the EN title for pietsmiet.
- Distribution: 18 GTA posts with a best of 34 views, versus 200 on the non-GTA post. Check YouTube Studio by hand (Shorts-feed eligibility, reused-content flags).
- Fix the scheduled prompt's download format to `bv*[height<=720]+ba/b[height<=720]/b`, and run `yt-dlp -U`.

## 2026-11-20 07:07 — run 13

### Data looked at
- Competitors (4 flat searches, 5 Shorts ≤70 s): Rockstar "Out Now" 19.4M, PlayStation trailer 7.6M, Speed trailer 3.75M (promo, ignored); xQc Clips "Literally WHAT is GOING ON in GTA 6??" 196k (62 s; 192k→196k, slowing); Caseoh clips talk 3.2k (old). Kai chase / Kai Mafia did not show up this run. Nothing new in the last 48 h.
- Contact sheets SKIPPED: the top clip-channel videos were already studied in runs 7 and 10, and there is nothing new. Nothing downloaded.
- Our posts: no new EN or DE posts since the last run (newest EN 19 Nov 17:34, newest DE pietsmiet 19 Nov 21:15). The `yt-dlp -j` stats pass mostly FAILED: 8 hard failures and the rest hung for more than 15 min (probably YouTube rate-limiting or the outdated yt-dlp). I stopped only the yt-dlp lookups this run had started. Only 2 results came back: non-GTA post 200 (unchanged), xQc flying physics 20 s = 3 (unchanged). There is no fresh number for the diner robbery (it was 34 at 04:01). A fallback flat channel listing also returned nothing within 60 s.
- learn.py top FAILs (unchanged order): title_mismatch 65, no_payoff 64, other 51, layout 37, menu_screen 22, nsfw 17, incoherent_scenes 16, garbled_text 13.
- Post-mortem: still no entry after #11 (19 Nov 22:57); post.json untouched by it.
- Gate: last skip 00:31 (xqc); 0 skips in ~6.5 h.
- PIPELINE IS NOT RUNNING: `ps` shows no pipeline/live.py, publish.py, vodstory.py or postmortem.py process. clips.jsonl was last written at 00:30, and the newest recording folder (output/live/2026-11-20/xqc) is from 00:31. I did NOT restart anything (hard limit).

### WHAT WORKS
- The 3 core rules and the 30–60 s continuous-escalation rule stay. Nothing new contradicts them; xQc's 62 s clip is still the top clip-channel Short at 196k.

### APPLIED THIS HOUR (0 of 3 budget)
- LEARNED.md: no change. There is no new post and no fresh view data, so any change would be a guess. Backup taken anyway: backups/LEARNED-20261120-0738.md.
- post.json NOT changed (pre 70, game 29, talk 36). There is no length signal.

### WATCHING
- STARVATION (4th run) has become an OUTAGE: the live, publish and VOD processes are all down since ~00:31 (6.5 h). The owner should restart the pipeline. US streamers are offline at 07:00 CET, but the EU ones (trymacs, pietsmiet, montanablack88) start in the morning.
- Talk-only bullet and core "game-first titles": no new data, so the earlier notes stand.

### BIGGER IDEAS (notes only)
- Add a watchdog (launchd KeepAlive or a cron health check) that restarts live.py and publish.py when they die and pushes an alert. 6.5 h of downtime on launch day +1 is the biggest loss right now.
- The stats step in this prompt should use a hard per-call timeout (macOS has no `timeout`: use `perl -e 'alarm 30; exec @ARGV'` or `gtimeout`) and fall back to the YouTube Data API. Run `yt-dlp -U` too, since -j now hangs or fails on most of our own Shorts.

## 2026-11-20 09:57 — run 14

### Data looked at
- Competitors: the sandboxed run hit a DNS failure, so I re-ran unsandboxed with a 75 s alarm. Of 6 Shorts ≤70 s, 3 were promos (Rockstar "Out Now" 19.46M, PlayStation 7.66M, Speed trailer 3.79M, all ignored). Clip channels: xQc Clips "Literally WHAT is GOING ON in GTA 6??" at 199k (62 s; 196k→199k, flattening), Caseoh clips talk at 3.2k (old), and the Kai Mafia "first to 100% GTA 6" talk clip at 631 (28 s).
- Contact sheets SKIPPED: nothing new in the top 3, and xQc was already studied in runs 7 and 10. Nothing downloaded.
- Our posts: no new EN or DE posts since 19 Nov 21:15 (pietsmiet, DE). The `yt-dlp -j` stats pass FAILED again: 0 of ~21 URLs returned within a 40 s alarm each. No fresh view data, so the last known numbers stand (diner robbery 34, the rest ≤8).
- learn.py top FAILs (unchanged): title_mismatch 65, no_payoff 64, other 51, layout 37, menu_screen 22, nsfw 17.
- Post-mortem: still nothing after #11 (19 Nov 22:57).
- Gate skips: the last one was xqc at 00:31 ("mild 'wrong way' line, no visible payoff"), 0 since.
- PIPELINE STILL DOWN: no live.py, publish.py, vodstory.py or postmortem.py process. The newest recording is output/live/2026-11-20/xqc from 00:31, so ~9.5 h down. Not restarted (hard limit).

### WHAT WORKS
- The 3 core rules plus 30–60 s continuous escalation stay. xQc's 62 s clip is still the top clip-channel Short; nothing contradicts the rules.

### APPLIED THIS HOUR (0 of 3 budget)
- LEARNED.md: no change, because there are no new posts and no view data. Backup taken anyway: backups/LEARNED-20261120-0959.md.
- post.json NOT changed (pre 70, game 29, talk 36). There is no length signal.

### WATCHING
- OUTAGE, 5th run: the pipeline has been down ~9.5 h. EU streamers (trymacs, pietsmiet, montanablack88) are live in the morning and are being missed. The owner must restart live.py, publish.py and vodstory.py.
- Talk-only bullet: the Kai Mafia 28 s talk clip at 631 views is weak evidence. Not acting yet.
- Core "game-first titles": no new data.

### BIGGER IDEAS (notes only)
- Watchdog (launchd KeepAlive + push alert) for live.py and publish.py. This is now the #1 loss.
- The yt-dlp sandbox blocks DNS, so this loop needs network access outside the sandbox. Even then `-j` on our own Shorts times out while search works, which points to throttling of per-video extraction. Use the YouTube Data API (videos.list statistics) for our stats, and run `yt-dlp -U`.

## 2026-11-30 00:42 — run 15 (first logged run since 20 Nov)

### Data looked at
- Competitors (4 flat searches, 115 results): only 3 Shorts ≤70 s. Two were promos (Rockstar "Out Now" 21.7M, Netflix extended look 7.1M, ignored). The one real clip Short was Hangarr57 "Killing NPC's on the beach - GTA 6" (39 s, 968k, uploaded 18 Nov, 1.4k comments). Near-Short: Player7 "What happens when Lucia finds out about Mandy?" (81 s, 1.36M, 23 Nov, story-character cutscene, which is in our BLOCKED lane). Search is now dominated by long VODs (Kai Cenat Day 1 12.7M, CaseOh full game 7.0M).
- Contact sheets FAILED: `-f "best[height<=720]"` downloaded nothing for either video (same format issue as before). Nothing left on disk.
- Our posts: I used output/perf/stats.json (perf.py snapshot from 29 Nov 21:02, 175 YT posts) instead of ~300 per-URL `yt-dlp -j` calls, which hung in earlier runs. Last 4 days, 64 posts: ohnePixel pool deal 1239 (43 s), Ludwig "creative financing" crash 1155 (39 s), Agent 00 slick tires 1127 (58 s), Ludwig bank with one pistol 1006 (34 s), Quin69 chasing cars 982 (39 s). Median of all 64 is ~4. By streamer: Ludwig 3 posts with median 1006, agent00 median 565, quin69 104; ohnePixel 13 posts with median 1 (one hit); angryginge13 11 posts with median 13; darkviperau, typicalgamer and nickmercs are all ≤7. By length (mean views): 31–45 s 161, 46–58 s 67, ≤30 s 33, >58 s 36.
- learn.py top FAILs: other/tags 190 (#gta6 missing), no_payoff 134, title_mismatch 133, layout 71, menu_screen 57, nsfw 38, spoiler 37.
- Gate: 1 skip in the last 2 h (lacy, sexual talk with no visible moment), so no starvation. 13 pipeline/lane processes are running.
- post.json is {pre 70, game 45, talk 45}. Post-mortem now owns it (raised pre 40→70 over its last runs), and game and talk sit outside this loop's 12–30 / 18–40 window. I did NOT touch it.

### WHAT WORKS
- Name-first + verb statement titles: all top 5 use them. The core game-first/name-first title rule stays.
- Visible vehicle/robbery mishaps plus the streamer's own spin line. Ludwig is the best streamer per post, which matches the owner's high-priority preference.
- The 30–60 s continuous-escalation bullet holds at the low end: 31–45 s is clearly best.

### APPLIED THIS HOUR (2 of 3 budget)
- Adjusted the "question titles" TRY bullet so a plain Name + verb + event statement is the default and a question is only an occasional variation. Evidence: our top 5 have 0 questions.
- Added a TRY bullet for a visible mishap + the streamer's own excuse/spin line, ending right after that line, with the excuse in the title. Evidence: 5 of 5 top posts follow this, and calm opinion talk scores 0.
- Backup: backups/LEARNED-20261130-0042.md. post.json unchanged.

### WATCHING
- FIRST CONTRADICTION (protected 30–60 s bullet): 46–58 s averages 67 views vs 161 for 31–45 s (n = 22 vs 30). perf.py already caps at 58 s. If the next run confirms this, narrow the bullet to "30–45 s, run longer only while it still escalates".
- ohnePixel has 13 posts with median 1. perf.py owns streamer bars, so I am not acting here.
- No stats yet for posts from the last ~8 h (the perf snapshot is 15 h old).

### BIGGER IDEAS (notes only)
- The tags FAIL (#gta6 missing, 190) is now the #1 reviewer FAIL. Post-mortem already asks for a deterministic tag append; this is the cheapest fix.
- Change the competitor step to `bv*[height<=720]+ba/b[height<=720]/b` and run `yt-dlp -U`. ytsearch also now returns almost no Shorts, so search `ytsearch40:GTA 6 #shorts` or the /hashtag/gta6/shorts feed instead.
- This log was not written from 20 Nov to 30 Nov. Check whether the scheduled task was paused or failing.
