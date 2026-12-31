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

## 2026-11-30 03:16 — run 16

### Data looked at
- Competitors (4 flat searches, 115 results): still only 5 Shorts ≤70 s. Four are promos (Rockstar "Out Now" 21.7M, PlayStation features 7.9M, Netflix 7.1M, IGN 3.0M; ignored). The only clip Short is Hangarr57 "Killing NPC's on the beach - GTA 6" (39 s, 971k, up from 968k at 00:42). The rest of the results are "how to clip GTA 6 shorts with AI" tutorials (NoCodeHack 247k, "I Made a GTA 6 Shorts Channel Using Claude" 85k). The niche is getting crowded with AI clip farms.
- Contact sheet: WORKED this time with `-f "bv*[height<=720]+ba/b[height<=720]/b"`; the old `best[height<=720]` still returns nothing. Hangarr57 is one unbroken 39 s shot: a white pickup drives along a busy Vice City beach, plowing through sunbathers and tents. There are no cuts, no facecam, no captions and no effects. The hook is "truck on a crowded beach" in frame 1, and it escalates as more NPCs come into view. This matches our jank lane (gameplay-only, continuous), so no new bullet is needed. The download was deleted.
- Our posts: output/perf/stats.json (perf.py snapshot 30 Nov 03:08, 177 YT posts). Last 4 days, 62 posts, median 3. Top: ohnePixel pool deal 1251 (43 s), Ludwig "creative financing" 1177 (39 s), Ludwig one pistol at the bank 1020 (34 s), Quin69 chasing cars 981 (39 s), ohnePixel roof flip 211 (11 s), Quin69 cruiser into railing 205, CohhCarnage tiger after pushing a van 195, Kai Cenat "Run" dark figure 181 (56 s, 17 h). Only 2 posts in the last 10 h: Zerkaa tiger 4 (0.7 h) and Quin69 wipeout 0 (3.2 h). By length (mean/median): 31–45 s 164/4.5 (n 30), 46–58 s 18/3.5 (n 20), ≤30 s 30/3 (n 8), >58 s 0 (n 4). Questions: 1 post, 0 views.
- learn.py top FAILs: other 191 (endings on a half-finished reaction), no_payoff 135, title_mismatch 134, layout 71, menu_screen 57, nsfw 38, spoiler 37.
- Gate: 7 skips in 2 h (story cutscenes, a talk-format skip, a weak pull-up rep), so no starvation. The latest post-mortem is #79 (29 Nov 22:16), with no change since the last run.
- post.json is {pre 70, game 45, talk 45}, owned by the post-mortem and outside this loop's window. Not touched.

### WHAT WORKS
- Visible vehicle/robbery mishap + the streamer's own spin line, in a Name + verb statement title. The top 4 are unchanged and all follow it.
- 31–45 s single continuous situations. All 4 of the top 4 sit in that range.

### APPLIED THIS HOUR (1 of 3 budget)
- Protected bullet "30–60 s continuous escalation", NARROWED on its 2nd contradiction (1st was logged in run 15): the default is now one 30–45 s piece, running toward 60 s only while it is still clearly escalating, ending right after the payoff line. The core idea (one continuous situation, don't trim to ~20 s) is kept. Evidence: 46–58 s mean 18 vs 164 for 31–45 s, and >58 s at 0. Caveat: the medians are close (3.5 vs 4.5), so the gap is driven by the hits, and every hit is ≤45 s.
- Backup: backups/LEARNED-20261130-0316.md. post.json unchanged.

### WATCHING
- FIRST CONTRADICTION (core rule "every game-stream title must contain the game name"): both of the last 2 posts drop "GTA 6" ("Zerkaa ... Mauled By A Tiger In The Game", "Quin69 Taunts Them To Keep Up, Then Wipes Out On The Grass"), while 7 of the top 8 contain "GTA 6". This is not a contradiction of the rule itself but a sign that titlestyle.py or the retitle path is dropping it. If the next run's posts also lack the game name, add an explicit reminder bullet.
- ohnePixel: 1 hit (1251) and a median of ~1 otherwise. perf.py owns streamer bars, so no action here.
- Post volume is low (2 posts in 10 h at night CET). Recheck in the morning; if it is still under 1/h, note starvation.

### BIGGER IDEAS (notes only)
- Update this task's contact-sheet format to `bv*[height<=720]+ba/b[height<=720]/b` (confirmed working). Install deno so yt-dlp stops warning about the missing JS runtime.
- AI clip-farm tutorials are trending (NoCodeHack 247k, "GTA 6 Shorts Channel Using Claude" 85k), so expect more same-template competition. Our edge should be the context gate and the spin-line payoff, not volume.
- Make a deterministic check that the game name is in the title just before upload (append "in GTA 6" if missing) instead of relying on the reviewers.

## 2026-11-30 06:15 — run 17

### Data looked at
- Competitors (4 flat searches, 115 results, plus a new `ytsearch40:GTA 6 #shorts` search, 40 results): no clip Shorts ≤70 s at all this time. The `#shorts` search only gave promos (Rockstar "Out Now" 21.7M, Netflix 7.1M, IShowSpeed trailer 4.5M). Near-Shorts: Player7 "What happens when Lucia finds out about Mandy?" (82 s, 1.38M, up from 1.36M; story cutscene, BLOCKED lane) and MajesticDrama "RaKai left Kai Cenat speechless asking how to play GTA 6 after 5 hours..." (71 s, 36k). With no new clip Short, I skipped the contact sheets. Hangarr57's beach truck (sheet made in run 16) is still the only clip reference.
- Our posts: no new uploads since run 16. The last post is Zerkaa tiger (02:34), so that is ~3.7 h with 0 posts, and 2 posts in ~13 h. mode.txt = sleep, which explains the night pause. output/perf/stats.json is still the 03:08 snapshot, so there are no fresh view numbers. Per-URL `yt-dlp -j` FAILED again (empty output) for luX3AQ2K7qI, 8tLJGrH40M0 and aW3FZ-AvCaI, so I have no stats for the 2 newest posts.
- Review gate, last 4 h: 2 passed / 37 failed (5%). learn.py top FAILs: other 193 (claimed events such as a wheelie not visible in frames), title_mismatch 135, no_payoff 135, layout 71, menu_screen 57, spoiler 39, nsfw 38. The loop owns these, so I did not copy them here.
- Gate: 7 skips in 2 h (plain pool plunge, audio-only complaint, chase not visible, nothing happening on a balcony), so no starvation. The reasons look correct.
- post.json is {pre 70, game 45, talk 45}, owned by the post-mortem and outside this loop's 12–30 / 18–40 window. Not touched.

### WHAT WORKS
- No change from run 16: visible vehicle/robbery mishap + spin line, Name + verb statement titles, 31–45 s single continuous situations (top 4 unchanged).

### APPLIED THIS HOUR (0 of 3 budget)
- Nothing. There is no new view data (no new posts, perf snapshot unchanged, yt-dlp per-video still failing) and no new competitor clip Short, so any change would be a guess. LEARNED.md is unchanged, so no backup was taken. post.json is unchanged.

### WATCHING
- Game-name-in-title (first noted run 16): still unconfirmed because there were no new posts. Check the first morning posts.
- Pass rate is 5% over 4 h. If it stays under ~10% once sleep mode ends and posts stay under 1/h in daytime, that is real starvation. Note it for the post-mortem, which owns the review bar.
- ohnePixel: 1 hit, median ~1 (perf.py owns it).

### BIGGER IDEAS (notes only)
- Plain `ytsearch` no longer finds GTA 6 clip Shorts (0 of 155 results this run). The competitor step needs a different source: channel `/shorts` tabs of known clip channels (MajesticDrama, Kai Cenat Live clips, xQc Clips, Hangarr57) via `--flat-playlist`, sorted by views and filtered to the last 48 h.
- Our own stats depend on perf.py's snapshot, which was 3 h old at this run. Per-URL yt-dlp is dead; the YouTube Data API videos.list (batch of 50 IDs) would fix both this loop and perf.py.

## 2026-11-30 09:15 — run 18

### Data looked at
- Competitors: the 4 flat searches (115 results) again gave no clip Shorts ≤70 s, only promos (Rockstar "Out Now" 21.7M, PlayStation features 7.9M, Netflix 7.1M). I tried the run-17 idea of reading channel `/shorts` tabs. @Hangarr57/shorts works, but it returns only old GTA 4 / Hitman 3 uploads (top: 1.5k) with no durations. @MajesticDrama returned nothing. No new GTA 6 clip reference, so I made no contact sheets.
- Our posts: output/perf/stats.json (fresh perf snapshot from 09:13, 178 YT posts). New since run 17: Zerkaa tiger has 43 views at 6.7 h (best post of the last 18 h), Quin69 wipeout has 1 at 9.2 h, and a new jank post "GTA 6 Ragdoll Physics Sends A Rider Over An SUV's Hood" (8 s) has 0 at 0.2 h, too early to judge. Kai "Run" dark figure: 188 views at 23 h. Last 5 days (n 74, >1 h old) median 4. By length (mean/median): ≤30 s 32/3 (n 11), 31–45 s 162/5 (n 31), 46–58 s 62/5 (n 25, lifted by Agent 00's 58 s clip at 1127), >58 s 26/1 (n 7). The top 5 are unchanged: ohnePixel pool 1260, Ludwig creative financing 1186, Agent 00 slick tires 1127, Ludwig one pistol 1037, Quin69 chasing cars 981. Jank lane: 3 posts, with 211/6/3 views.
- DE channel: no new posts since 24 Nov (DE is switched off).
- learn.py top FAILs (not copied here): other 193 (claimed events not shown in frames), title_mismatch 135, no_payoff 135, layout 71, menu_screen 57. Gate skips in the last ~3 h are normal (cabin stash, lecture, firefight, a talk-format skip, prison room), so there is no starvation. post.json is still {pre 70, game 45, talk 45}, owned by the post-mortem and outside this loop's window. Not touched.

### WHAT WORKS
- No change: visible vehicle/robbery mishap + the streamer's own spin line, in a Name + verb statement title. The top 5 are unchanged.
- 31–45 s remains the best length (mean 162 vs 62 for 46–58 s). This confirms the bullet narrowed in run 16.

### APPLIED THIS HOUR (0 of 3 budget)
- Nothing. The only new view data (3 posts) fits the existing bullets, and there is still no competitor clip Short to learn from. LEARNED.md is unchanged, so no backup was taken. post.json is unchanged.

### WATCHING
- CLOSED: the game-name-in-title watch from run 16. The newest post has "GTA 6" again. The tiger post without it got 43 views, and over 5 days titles without "GTA 6" (n 8) have a median of 5.5 vs 3.5 with it, so the data does not support a reminder bullet. The core rule stays.
- Very short clips (≤15 s, mostly jank: 7 s → 3 views, 11 s → 211): mixed. Wait for the 8 s ragdoll post's 24 h number before saying anything.
- ohnePixel: 1 hit, median ~1 (perf.py owns streamer bars).

### BIGGER IDEAS (notes only)
- The competitor step is effectively blind: ytsearch returns no GTA 6 clip Shorts, and the Hangarr57 /shorts tab now shows unrelated games. Replace it with a fixed list of GTA 6 streamer clip channels (e.g. official Kai Cenat / xQc / CaseOh clip channels) read via `--flat-playlist` on their /shorts tab, or with the YouTube Data API search (videoDuration=short, publishedAfter=48 h, order=viewCount).
- Our 5-day median is still 4 views with a handful of ~1k hits. Volume isn't the lever; the hits share one shape (mishap + spin line). A moment.py score bonus for that shape (crash/robbery event + a streamer excuse line within 5 s) could surface more of them.

## 2026-11-30 12:15 — run 19

### Data looked at
- Competitors: the 4 flat searches (115 results) again gave no clip Shorts ≤70 s. The only ≤70 s results were promos: Rockstar "Out Now" 21.7M (30 s) and PlayStation features trailer 7.9M (49 s). The rest were long VODs (Kai Cenat day 1 12.7M, CaseOh 7.1M, Speed $1M 6.4M) and compilations (Zynxize WTF #2 5.1M, 18 min). No contact sheets made.
- Our posts (per-URL `yt-dlp -j` WORKS again; the earlier "FAIL" this run came only from the `timeout` command, which macOS doesn't have): BrookeAB "Panics Mid-Flight, Then Says She's Good In GTA 6" 36 s → 65 views at 2.4 h (well above the 5-day median of 4). Zerkaa tiger 38 s → 44 at 9.7 h (43 at 6.7 h, so it has flattened). Jank "GTA 6 Ragdoll Physics Sends A Rider Over An SUV's Hood" 8 s → 0 at 3.2 h. CaseOh "Blames the White Sedan" is only 0.2 h old, too early. Old check: aW3FZ-AvCaI (24 s) has 194.
- posted.jsonl writes every post TWICE (same video_id on 2 consecutive lines for the last 4 posts). Dedupe by video_id when counting. This may also inflate counts elsewhere (perf/analytics).
- learn.py top FAILs (owned there, not copied): other 194, no_payoff 136, title_mismatch 135, layout 71, menu_screen 57, spoiler 39, nsfw 38. Gate: 5 skips in 2 h with sensible reasons (routine scuffle, mundane repair, nothing shown), so no starvation. post.json is still {pre 70, game 45, talk 45}, owned by the post-mortem and outside this loop's window. Not touched.

### WHAT WORKS
- No change: a visible vehicle/flight mishap + the streamer's own spin line in a Name + verb statement title. BrookeAB "Panics..., Then Says She's Good" is the newest example (65 at 2.4 h).
- 31–45 s holds again: both recent posts with >40 views are 36–38 s.

### APPLIED THIS HOUR (0 of 3 budget)
- Nothing. The new data confirms the existing bullets, and there is still no competitor clip Short. LEARNED.md is unchanged, so no backup was taken. post.json is unchanged.

### WATCHING
- Very short jank (≤10 s): 8 s ragdoll 0 at 3.2 h, 7 s jank 3 views earlier, vs 11 s → 211. FIRST SIGNAL that sub-10 s jank clips get no views. If the ragdoll post is still under 10 at 24 h, add an Adjustments bullet: jank clips should be ≥11 s, with a clear setup before the physics moment.
- ohnePixel: 1 hit, median ~1 (perf.py owns streamer bars).

### BIGGER IDEAS (notes only)
- Fix the duplicate posted.jsonl writes in publish.py (each upload appended twice), or dedupe in readers.
- Per-URL yt-dlp works, so the "per-URL dead" notes in runs 16–17 were probably transient. A per-post refresh in this loop is viable (~5 s per URL).
- The competitor step is still blind via ytsearch (3 runs in a row). Use a fixed list of GTA 6 clip channels, or the Data API search with videoDuration=short and publishedAfter=48 h.

## 2026-11-30 run 20

### Data looked at
- Competitors: the 4 flat searches again gave no clip Shorts ≤70 s. The only ≤70 s results were the Rockstar "Out Now" promo (21.8M, 30 s) and the PlayStation features trailer (7.9M, 49 s). No contact sheets made. (The first attempt used `timeout`, which macOS lacks and which silently returned nothing; the rerun without it worked.)
- Our posts (posted.jsonl deduped by video_id: 167 EN, 18 DE): BrookeAB "Panics Mid-Flight, Then Says She's Good" 36 s → 106 views at 5.4 h (65 at 2.4 h, still growing). Zerkaa tiger 38 s → 48 at 12.7 h (flat). Quin69 "Taunts Them..., Then Wipes Out" 20 s → 1 at 15.2 h. Jank ragdoll 8 s → 0 at 6.2 h. CaseOh "Blames the White Sedan" 20 s → 0 at 3.2 h. Cinna forklift 34 s → 0 at 2.6 h. Jynxzi "Asks An Officer To Arrest..." 58 s → 0 at 2.0 h. Jynxzi "Feels Like Jason Bourne" 53 s → 0 at 1.4 h.
- learn.py top FAILs (owned there): other/tags 195, title_mismatch 136, no_payoff 136, layout 71, menu_screen 57, spoiler 40, nsfw 38. Gate: 0 skips in the last 2 h (the last one was a valkyrae talk skip via formats.skip_talk_clips). The last post-mortem was #79 on 29 Nov 22:16, with none since. post.json is still {pre 70, game 45, talk 45}, outside this loop's 12–30 / 18–40 window and owned by the post-mortem, so it is not touched.

### WHAT WORKS
- No change: a visible mishap + the streamer's own spin line in a Name + verb statement title. BrookeAB keeps climbing (106 at 5.4 h) and is the strongest new post.
- 31–45 s holds: the only two new posts with views >40 are 36 s and 38 s. Both 20 s posts are at ≤1 view.

### APPLIED THIS HOUR (0 of 3 budget)
- Nothing. The new data confirms the existing bullets, and there is still no competitor clip Short to learn from. LEARNED.md is unchanged, so no backup was taken. post.json is unchanged.

### WATCHING
- Sub-10 s jank: the 8 s ragdoll post is at 0 after 6.2 h (2nd data point after the 7 s → 3). Still waiting for the 24 h number promised in run 19 before adding a "jank ≥11 s" bullet.
- ~20 s talk/streamer clips: Quin69 20 s → 1 at 15 h, CaseOh 20 s → 0 at 3 h. FIRST SIGNAL that ~20 s streamer clips underperform 31–45 s. It already fits the 30–45 s bullet, so no new bullet yet.
- 53–58 s Jynxzi posts are too young (≤2 h). Check them next run against the 46–58 s weakness.
- Quiet pipeline: 0 gate skips in 2 h and no post-mortem for ~14 h. If this is still the case next run, check whether live/VOD intake has stalled (notes only).

### BIGGER IDEAS (notes only)
- The competitor step has been blind for 4 runs in a row. Switch to a fixed list of GTA 6 clip channels (their /shorts tab via --flat-playlist) or the Data API search (videoDuration=short, publishedAfter=48 h).
- posted.jsonl has no timestamp/duration fields in these rows (ts/posted_at/duration are all None). Adding posted_at + duration would let this loop and perf.py skip per-URL fetches for age/length.
- Fix the duplicate posted.jsonl writes (from run 19).

## 2026-11-30 run 21

### Data looked at
- Competitors: the 4 flat searches (115 results) again gave no clip Shorts ≤70 s. Most rows have no view count, and the only ≤70 s items were promos: Rockstar "Out Now" (21.8M, 30 s) and the Netflix "Extended Look" (27 s). No contact sheets made. This is the 5th blind run in a row.
- Our posts (deduped by video_id, per-URL `yt-dlp -j`): BrookeAB "Panics Mid-Flight, Then Says She's Good" 36 s → 134 at 8.5 h (still growing). Zerkaa tiger 38 s → 47 at 15.7 h (flat). Quin69 "Taunts..., Then Wipes Out" 20 s → 2 at 18.3 h. Jank ragdoll 8 s → 0 at 9.3 h. **Every post after BrookeAB is at 0:** CaseOh sedan 20 s (6.3 h), Cinna forklift 34 s (5.7 h), Jynxzi officer 58 s (5.0 h), Jynxzi Bourne 53 s (4.4 h), Kai Cenat "Thank You For The Win While His Car Wrecks" 31 s (2.2 h), Jynxzi dispatch radio 46 s (1.6 h). The 4 oldest refreshes (Kai/Jay, vanillamace, sweet_anita, truck float) were still running when the log was written and are not included.
- learn.py top FAILs (owned there): other/spoiler-ish 197, title_mismatch 137, no_payoff 137, layout 73, menu_screen 57, spoiler 41, nsfw 38. Gate: skips continue at a normal rate with concrete reasons (Kai vault, Quin69 shack, BrookeAB flipped pickup, Loserfruit boat), so intake has not stalled. The last post-mortem is still #79 (29 Nov 22:16). post.json {pre 70, game 45, talk 45} is still owned by the post-mortem and outside this loop's window, so it is not touched.

### WHAT WORKS
- No change: a visible mishap + the streamer's own spin line in a Name + verb statement title, at 31–45 s. BrookeAB (134 and climbing) is still the proof.

### APPLIED THIS HOUR (0 of 3 budget)
- Nothing. LEARNED.md is unchanged, so no backup was taken, and post.json is unchanged. The new zeros include clips that already fit the winning shape (Kai 31 s mishap + spin line, Cinna 34 s apology), so they point to a reach/distribution problem, not a format problem. Changing format rules on that data would be noise.

### WATCHING
- NEW, most important: 6 posts in a row at 0 views after 1.6–6.3 h. Before this, BrookeAB had 65 at 2.4 h. If the next run still shows 0 for posts older than 3 h, treat it as a channel-level stall (shadow-limit, upload/visibility issue, or posting too often) rather than a clip-quality issue.
- Sub-10 s jank: ragdoll 8 s is at 0 at 9.3 h. Still waiting for the 24 h number, but the channel-wide zeros now confound it.
- 46–58 s Jynxzi posts are at 0, which matches the 46–58 s weakness, but the stall confounds this too. No action.
- ~20 s streamer clips: Quin69 20 s → 2 at 18 h (2nd look, still weak). This fits the existing 30–45 s bullet, so no new bullet.

### BIGGER IDEAS (notes only)
- Check the 0-view stall outside this loop: confirm in YouTube Studio that the last 6 uploads are Public and not "Limited/age-restricted", check the posting cadence (6 posts in ~5 h vs the earlier rhythm), and look for duplicate uploads (posted.jsonl double-writes, from run 19).
- The competitor step is still blind (5 runs). Replace ytsearch with a fixed list of GTA 6 clip channels' /shorts tabs or a Data API search (videoDuration=short, publishedAfter=48 h, order=viewCount).
- Add posted_at + duration to posted.jsonl rows so this loop needs fewer per-URL fetches. Each fetch takes ~15–20 s, and the 14-post refresh overran 200 s this run.
- Run 21 addendum (the late refreshes finished): Kai Cenat "Asks 'How Bad Is This?' As Jay Bleeds Out" 34 s → 0 at 25.9 h, vanillamace "Knuckle Sandwiches" 34 s → 27 at 27.8 h, sweet_anita "Coffee Shop" 32 s → 4 at 28.4 h, jank truck float 7 s → 3 at 29.0 h. The sub-10 s jank clip is still at 3 views a day later, a 3rd weak point for the "jank ≥11 s" watch. Act on it once the 8 s ragdoll's 24 h number is in. Being 31–45 s is not enough on its own: Kai/Jay is 34 s and got 0, and it is a talk/injury beat with no mishap or spin line.

## 2026-11-30 run 22

### Data looked at
- Competitors: the 4 flat searches (115 rows), plus a new `ytsearchdate40:GTA 6 #shorts` try, again gave no clip Shorts ≤70 s. The only ≤70 s items were promos (Rockstar "Out Now" 21.8M/30 s, Netflix "Extended Look" 7.1M/27 s). The date-sorted #shorts search returned no ≤70 s rows with durations. No contact sheets made. This is the 6th blind run in a row.
- Our posts (per-URL `yt-dlp -j`, all `public`, age_limit 0): BrookeAB mid-flight 36 s → 153 at 11.4 h (134 at 8.5 h, still growing). Zerkaa tiger 38 s → 51 at 18.7 h. **Still 0:** jank ragdoll 8 s (12.2 h), CaseOh sedan 20 s (9.3 h), Cinna forklift 34 s (8.6 h), Jynxzi officer 58 s (8.0 h), Jynxzi Bourne 53 s (7.4 h), Kai "Thank You For The Win" 31 s (5.2 h), Jynxzi dispatch 46 s (4.6 h). No new EN upload in the last 4.6 h. DE posted.jsonl has 35 lines, unchanged.
- learn.py top FAILs (owned there): other/spoiler-ish 197, title_mismatch 139, no_payoff 138, layout 74, menu_screen 57, spoiler 43, nsfw 38. Gate skips keep coming with concrete reasons (vanillamace wrecked car, lacy hotel/pool hall, caseoh_ patio). The last post-mortem is still #79 (29 Nov 22:16). post.json {pre 70, game 45, talk 45} is post-mortem-owned and outside this loop's window, so it is not touched.

### WHAT WORKS
- No change: a visible mishap + the streamer's own spin line in a Name + verb statement title, at 31–45 s. BrookeAB (153) and Zerkaa (51) are the only posts that are earning views.

### APPLIED THIS HOUR (0 of 3 budget)
- Nothing. LEARNED.md is unchanged, so no backup was taken, and post.json is unchanged. The zeros cover every length, streamer and title shape, including clips that match the winning shape. That is a distribution signal, not a format signal, so changing render/review bullets on it would be noise.

### WATCHING
- **CONFIRMED (2nd run): channel-level reach stall.** All 7 posts after BrookeAB are at exactly 0 views after 4.6–9.3 h, while the 2 older posts keep growing. Before the stall, BrookeAB had 65 at 2.4 h. All 7 are public with no age limit according to yt-dlp. Exactly 0 (not even 1–3) on 7 public Shorts is unusual and points to YouTube not serving them at all (possibly a spam/duplicate/reused-content limit or a Shorts-feed hold), not to weak clips. The owner needs to check this in YouTube Studio; this loop cannot see it.
- Sub-10 s jank: ragdoll 8 s is at 0 at 12.2 h. The stall confounds it, so the "jank ≥11 s" bullet is still on hold until there is a 24 h number from a non-stalled period.
- Intake: gate skips are flowing, but there has been no EN upload for 4.6 h. This may be the free-slot/buffer rhythm, or the publisher may be holding. Notes only.

### BIGGER IDEAS (notes only)
- URGENT for the owner: in YouTube Studio, open the 7 zero-view uploads (S69UBbll8Vo, 33SXC9a2_wg, Q8Vdkjwab9Q, -nfxvWHUXw8, UVuvm5xyvFY, xCsPdAogpRg, sNICWPdqwC8). Check the Checks/copyright/"reused content" flags, the Shorts-feed impressions, and whether any duplicate re-uploads exist (posted.jsonl double-writes, from run 19). Consider pausing uploads for a few hours if Studio shows a limit, so the stall doesn't burn good clips.
- Have perf.py (or a small watchdog) alert when N≥4 consecutive posts are at 0 views after 3 h. That is a channel-health signal that no format loop can fix.
- The competitor step is still blind (6 runs). Replace ytsearch with fixed GTA 6 clip channels' /shorts tabs or a Data API search (videoDuration=short, publishedAfter=48 h, order=viewCount).

## 2026-12-01 run 23 (23:59)

### Data looked at
- Competitors: the 4 flat searches (115 rows) plus a filtered search URL (`sp=EgQIAxgB`, short + this week) again gave no clip Shorts ≤70 s. The only ≤70 s items were promos: Rockstar "Out Now" 21.9M/30 s and Netflix "Extended Look" 7.1M/27 s. The filtered URL returned only 2 NickEh30 rows with no view counts. No contact sheets made. This is the 7th blind run in a row.
- Our posts (16 unique, per-URL `yt-dlp -j`, all `public`): **the stall broke.** Emiru "Brags About Her Driving Skills, Then Flies Off A Bridge" 34 s → **875** (10 likes) at 21.4 h. Lacy "Yells Wheelie, Wipes Out On The Bike, Then Says I'm Good" 26 s → **738** at 22.7 h. BrookeAB mid-flight 36 s → 278 at 38 h. Zerkaa tiger 38 s → 133 at 45 h. Everything else is at 0–4: BrookeAB libs rant → smoking car 20 s 4, CaseOh handling 34 s 0, Jynxzi dispatch 46 s 1, Kai "Thank You For The Win" 31 s 0, Jynxzi Bourne 53 s 0, Jynxzi officer 58 s 3, Cinna forklift 34 s 0, CaseOh sedan 20 s 0, Quin69 20 s 3, Kai/Jay 34 s 0. Jank: SUV rooftops 8 s → 1 (22 h), ragdoll 8 s → 1 (39 h). The newest EN upload is 21.4 h old, so nothing was uploaded today. There is no DE posted.jsonl (output/youtube/de/posted.jsonl is missing; the DE account is off since 25 Nov).
- learn.py top FAILs (owned there): other 200, title_mismatch 140, no_payoff 139, layout 75, menu_screen 57, spoiler 43, nsfw 38, dark_night 29, incoherent_scenes 28 (jank stray captions). Gate skips are still flowing with concrete reasons (ironmouse, lacy, ludwig, vanillamace, heyyouvideogame small-streamer tests). The last post-mortem is still #79 (29 Nov 22:16). post.json {pre 70, game 45, talk 45} is post-mortem-owned and outside this loop's window, so it is not touched.

### WHAT WORKS
- Boast/announce → visible fail → spin line, in a 'Name + verb, Then <fail>' title at 26–38 s. Emiru (875) and Lacy (738) are the two best posts in 2 days, and BrookeAB/Zerkaa (same shape) keep growing slowly.
- The 30–45 s bullet holds: every post ≥46 s is at 0–3.

### APPLIED THIS HOUR (2 of 3 budget; backup backups/LEARNED-20261201-2359.md)
1. CHANGED the "visible mishap + spin line" TRY bullet → REINFORCED. It now also asks for the boast/announce line before the fail, keeps that line in the cut, and gives the 'Name Brags/Yells X, Then <visible fail>' title shape. Evidence: Emiru 875 and Lacy 738 vs 0–4 for the 11 other recent posts.
2. ADDED an AVOID bullet: jank clips must run ≥~12 s (4–6 s of normal lead-up + 2–3 s of aftermath). This acts on the sub-10 s jank watch from runs 19–22, which now has 24 h+ numbers: 7 s → 3, 8 s → 1 at 39 h, 8 s → 1 at 22 h.
- post.json unchanged.

### WATCHING
- The reach stall is resolved for posts from ~22 h ago (2 of the 3 newest posts broke out). The 7 zero-view posts from 31–36 h ago are still at 0, so that batch looks lost to the stall, not to clip quality.
- No EN upload for 21 h while the gate keeps skipping/approving. This could be a deliberate pause, the buffer/slot rhythm, or a stuck publisher. If it is still the case next run, flag it more strongly.
- ~20 s streamer clips: BrookeAB rant 20 s → 4 at 23 h (3rd weak 20 s point after Quin69 and CaseOh). If the next 20–25 s post is also weak, fold it into the length bullet (Lacy at 26 s shows ~25 s+ can work).
- Talk-then-unrelated-payoff (BrookeAB "rants about libs, then the pink car smokes") got 4. First signal that a rant joined to an unrelated wreck doesn't read as one story. Watching only.

### BIGGER IDEAS (notes only)
- The competitor step has been blind for 7 runs. Replace it with fixed GTA 6 clip channels' /shorts tabs (e.g. MajesticDrama, xQc Clips) via --flat-playlist, or a Data API search (videoDuration=short, publishedAfter=48 h, order=viewCount). This needs a task-prompt change by the owner.
- Have moment.py score a "boast/announce before fail" cue (transcript lines like "watch this", "I got this", "wheelie", "I'm the best driver" in the 3–8 s before a crash/fall). This is the strongest shape the data shows.
- posted.jsonl still double-writes every row (each video_id appears twice) and has no posted_at/duration fields (from runs 19–21).
- An upload-gap alert: warn when there has been no EN upload for >12 h while clips are being approved.

## 2026-12-02 run 24 (00:20)

### Data looked at
- Competitors: I ran the 4 flat searches again (115 rows) and still found no streamer-clip Shorts of 70 s or less. The short items were the Rockstar "Out Now" promo (21.9M, 30 s), the IGN trailer (9.4M, 91 s), Player7 "What happens when Lucia finds out about Mandy?" (1.47M, 82 s, a search-question title) and MajesticDrama "RaKai left Kai Cenat speechless…" (36k, 71 s). I made no contact sheets; this is the 8th blind run. I also tried channel /shorts tabs as the runs 21–23 ideas suggested: @MajesticDrama returned a 404, and @xQcClips worked but had no GTA 6 items (top: "xQc top 5 manly screams" 62k, "hired an actor for his sponsored PS5 stream" 11k). The channel-tab approach works mechanically but needs a list of channels that post GTA 6 Shorts.
- Our posts (14 newest older than 1 h, per-URL `yt-dlp -j`, all public). Almost nothing moved, because run 23 was only 21 minutes ago: Emiru 875, Lacy 737, BrookeAB mid-flight 278, Zerkaa 133, and every other post at 0–4. Both jank clips (8 s) are at 1. **The upload gap ended:** a NICKMERCS clip ("Took 'Put Him Down' Literally", recorded live on 24 Nov) was posted about 0.1 h ago. It is too new to judge. There is still no DE posted.jsonl (DE is off).
- learn.py top FAILs (owned by learn.py): other 200, title_mismatch 140, no_payoff 139, layout 75, menu_screen 57. Gate skips are still coming in (vanillamace gym 'Failed', ludwig restricted lot, lacy, ironmouse, heyyouvideogame), last one at 23:49. The last post-mortem is still #79. post.json {pre 70, game 45, talk 45} is unchanged.

### WHAT WORKS
- Same as run 23: a boast or announcement, then a visible fail, then the streamer's spin line, at 26–38 s, titled 'Name + verb, Then <fail>' (Emiru 875, Lacy 737).

### APPLIED THIS HOUR (0 of 3 budget)
- Nothing. LEARNED.md content is unchanged (a backup was taken anyway: backups/LEARNED-20261202-0020.md). post.json is unchanged. With only 21 minutes of new data, any change would be noise.

### WATCHING
- ~20 s streamer clips: still 3 weak points (Quin69, CaseOh sedan, BrookeAB rant 20 s → 4). I'm waiting for one more 20–25 s post before folding this into the length bullet.
- NICKMERCS: it is a 7–8-day-old live clip posted into a free slot. Check at 6 h and 24 h whether older live-stream clips perform like fresh VOD stories.
- Talk-then-unrelated-payoff (BrookeAB libs rant → pink car smokes, 4 views): still a single data point.

### BIGGER IDEAS (notes only)
- Competitor step: channel /shorts tabs via `--flat-playlist` work (xQcClips returned rows; durations are NA but the views are there). The owner should give a fixed list of channels that post GTA 6 streamer clips, or allow a Data API search. The @MajesticDrama handle is wrong (404); find the real handle from a video's channel_url.
- This loop now often fires within about 20 minutes of the last run. Skip it when the previous entry is less than 45 minutes old, or the per-URL refresh (~3 min) costs money for no new signal.

## 2026-12-02 run 25 (19:54)

### Data looked at
- Competitors: the 4 flat searches (115 rows) gave only one item ≤70 s, a 0-view "Chat in Leonida" climb clip. A second try with filtered search URLs (short + this week + video, 3 queries) returned GTA 5 lives, Brazilian Davy Jones essay cuts (8.7k/143 s) and kids' cartoons, so there was no streamer-clip Short to study. No contact sheets were made. This is the 9th blind run in a row. Note: about 70 other yt-dlp processes are running on the machine, so per-URL fetches took more than 5 minutes.
- Our posts (29 unique posts aged 1 h–4 d; 20 returned stats, the rest failed or timed out): Emiru bridge 34 s **948** (41 h), Lacy wheelie 26 s **864** (42 h), BrookeAB mid-flight 36 s 371 (58 h), **joe_bartolozzi "Loves the Truck Even After the Crash" 30 s 250 at 2.8 h** (a fast start), Kai "Yells Run When a Dark Figure Appears" 56 s 237 (82 h), Cohh tiger 37 s 216, Zerkaa tiger 38 s 172, **Zerkaa "Hid His Car In A Garage" 58 s 56 at 2.1 h**, vanillamace 34 s 33. Everything else is at 0–10, including NICKMERCS (the 7-day-old live clip) 51 s → 1 at 19.5 h, ohnePixel "Says Not One Crash Then Crashes" 37 s → 0 at 91 h, Kai/Jay 0, and all 8 s jank clips at 1–6. There is still no DE posted.jsonl (DE is off).
- learn.py top FAILs (owned there): other 204, title_mismatch 143, no_payoff 143, layout 75, menu_screen 57, spoiler 47, nsfw 41. Gate skips are still flowing with concrete reasons (arckon talk with no visual, carmen with no visual payoff, darkviperau glitch not in frames; 993 rows). The last post-mortem is still #79 (29 Nov). post.json {pre 70, game 45, talk 45} is post-mortem-owned and outside this loop's 12–30/18–40 window, so it was not touched.

### WHAT WORKS
- A visible vehicle mishap followed by the streamer's own spin line, at 26–38 s, titled 'Name + verb, Then/Even After <fail>'. joe_bartolozzi is at 250 in 2.8 h, the fastest start in days; Emiru and Lacy keep climbing (948/864).
- The ≥12 s jank rule holds: every 7–8 s jank post is at 1–6 after 41–83 h.

### APPLIED THIS HOUR (1 of 3 budget; backup backups/LEARNED-20261202-1954.md)
1. CHANGED the evidence tag on the mishap + spin / boast→fail TRY bullet. The numbers are refreshed to Emiru 948 and Lacy 864, and joe_bartolozzi 250 in 2.8 h is added as a new repeat. The instruction text is unchanged.
- post.json unchanged.

### WATCHING
- **First contradiction to the 30–45 s bullet:** Zerkaa garage at 58 s got 56 in 2.1 h, and Kai dark figure at 56 s got 237. The 46–58 s band was a mean of 18. NICKMERCS at 51 s got 1, so the evidence is mixed. Not acted on; the bullet stays.
- First contradiction to boast→fail: ohnePixel "Says Not One Crash Then Crashes" got 0 at 91 h. It was posted during the 30 Nov–1 Dec reach-stall window, so it is probably the stall, not the format.
- Old live clips posted into free slots: NICKMERCS (7 days old) got 1 at 19.5 h, but Zerkaa garage (24 Nov live) got 56 in 2 h. No conclusion yet.
- Titles still ship logins ("joe_bartolozzi", "vanillamace", "sweet_anita", "brookeab") despite the fan-name bullet. This is a titlestyle/render issue, not a LEARNED gap; it is noted for the owner. joe_bartolozzi did well anyway.
- ~20 s streamer clips: there were no new 20–25 s posts, so this is still waiting.

### BIGGER IDEAS (notes only)
- The competitor step is still blind (9 runs). It needs a fixed channel list (the /shorts tabs of GTA 6 clip channels) or a Data API search. This needs an owner change to the task prompt.
- titlestyle.py: map Twitch logins to display names (joe_bartolozzi → Joe Bartolozzi, sweet_anita → Sweet Anita, vanillamace → VanillaMace, brookeab → BrookeAB) before the title ships.
- yt-dlp contention: about 70 concurrent yt-dlp processes make this loop's refresh slow. perf.py already collects views, so this loop could read perf.py's cache instead of re-fetching.

## 2026-12-02 run 26 (21:15)

### Data looked at
- Competitors: the 4 flat searches returned 115 rows. Only the Rockstar "Out Now" promo (21.9M, 30 s) and the Netflix extended look (7.1M, 27 s) had durations of 70 s or less. All other results were long VODs or videos (TmarTn2 jet 13.4M, Kai Day 1 12.8M, Speedy Boykins "iShowSpeed Finds A HULK-LIKE MONSTER" 5.2M at 129 s). The flat search gives no Shorts, so I made no contact sheets. This is the 10th blind run in a row.
- Our posts: there have been no new uploads since run 25 (posted.jsonl last written 17:38). I re-fetched the 5 newest: Emiru bridge 34 s **950**, Lacy wheelie 26 s **866**, **joe_bartolozzi truck 30 s 387 at ~4.1 h** (up from 250 at 2.8 h), **Zerkaa garage 58 s 136 at ~3.4 h** (up from 56), NICKMERCS 51 s 1. There is still no DE posted.jsonl. The per-URL fetch of the 5 posts took about 1 minute (42 yt-dlp processes are running, down from ~70).
- learn.py top FAILs (owned there, not copied): other 204, title_mismatch 143, no_payoff 143, layout 75, menu_screen 57, spoiler 47, nsfw 41. The last post-mortem notes are about caption re-transcription, dense menu-edge trimming and a tighter facecam crop. post.json {pre 70, game 45, talk 45} is post-mortem-owned and outside this loop's window, so I left it alone.

### WHAT WORKS
- A visible vehicle mishap plus the streamer's spin line, at 26–38 s, with a 'Name + verb, Then/Even After <fail>' title. joe_bartolozzi gained another 137 views in 1.3 h.
- A single continuous escalating situation can run to about 58 s: the Zerkaa garage chase gained 80 views in 1.3 h.

### APPLIED THIS HOUR (1 of 3 budget; backup backups/LEARNED-20261202-2116.md)
1. CHANGED the evidence tag on the protected 30–45 s length bullet. This is the second contradiction in two runs (run 25: first). The tag now says 26–38 s holds the top 3, but 46–58 s is not dead when the situation keeps escalating (Zerkaa 136 in 3.4 h, Kai 237; NICKMERCS 1). The instruction text ("30–45 s; run toward 60 s only while still clearly escalating") is unchanged, because the data supports it as written. Only the old "46–58 s mean 18" evidence was stale.
- post.json: unchanged.

### WATCHING
- Gate skips: skipped.jsonl has not been written since 17:55 (3 h 20 min), while review.jsonl is still active (21:14). The last skip was a config skip (formats.skip_talk_clips). This could be quiet streams, or the context gate not being reached. If it is still silent next run, flag it.
- No new EN upload for about 3.5 h (the last was 17:38). This is fine for now; the slot rhythm could explain it.
- ~20 s streamer clips: there are still no new 20–25 s posts.
- boast→fail first contradiction (ohnePixel 0, posted during the stall): there is no new data on it.

### BIGGER IDEAS (notes only)
- The competitor step is still blind (10 runs). Same proposal: a fixed channel list of /shorts tabs, or a Data API search with videoDuration=short. This needs the owner to change the task prompt.
- titlestyle.py should map display names (joe_bartolozzi → Joe Bartolozzi). This is still open from run 25.

## 2026-12-03 run 27 (00:15)

### Data looked at
- Competitors: the 4 flat searches returned 115 rows. The only results of 90 s or less were Rockstar "Out Now" (21.9M, 30 s), the PlayStation Features Trailer (7.9M, 49 s) and Player7 "What happens when Lucia finds out about Mandy?" (1.5M, 82 s, a long video). None were streamer-clip Shorts, so I made no contact sheets. This is the 11th blind run in a row.
- Our posts (EN; there is still no DE posted.jsonl): Emiru bridge 34 s **970**, Lacy wheelie 26 s **867**, **joe_bartolozzi truck 30 s 662 at ~7.3 h** (up from 387 at 4.1 h), Zerkaa garage 58 s **255 at ~6.6 h** (up from 136), NICKMERCS 51 s 1 (~24 h), jank white SUV 8 s 1 (~46 h). There is one new upload, Zerkaa "Blames Lucia After Getting Flattened Mid Tail" (posted ~00:03), which is under 1 h old and was not fetched. Two earlier posts are now "removed by the uploader": CaseOh "Blames The Handling While Fleeing The Cops In GTA 6 Phoenix" (pXtdqnQC2ak) and BrookeAB "Rants About Libs, Then The Pink Car Smokes" (fSncC6Rg3Dg). This is probably repost/rescue.py pulling flops; I did not investigate, because it is outside this loop's scope.
- learn.py top FAILs (owned there): other 204, title_mismatch 143, no_payoff 143, layout 75, menu_screen 57, spoiler 47, nsfw 41. The latest POSTMORTEM-LOG entry is still #79 (29 Nov). post.json {pre 70, game 45, talk 45} is post-mortem-owned and outside this loop's 12–30/18–40 window, so I left it alone.
- Gate skips: skipped.jsonl was last written 2 Dec 17:55, **6 h 20 min of silence**. review.jsonl is active (sweet_anita at 00:08), so clips still reach review.

### WHAT WORKS
- Mishap + spin line at 26–38 s remains the only reliable format. joe_bartolozzi's 30 s truck crash is now our 3rd-best post (662) and still climbing roughly 70 views/h.
- A continuously escalating chase up to ~58 s keeps growing (Zerkaa garage 255).

### APPLIED THIS HOUR (1 of 3 budget; backup backups/LEARNED-20261203-0018.md)
1. CHANGED the evidence tag on the mishap + spin / boast→fail TRY bullet: Emiru 970, Lacy 867, joe_bartolozzi 662 in ~7 h. The instruction text is unchanged.
- post.json: unchanged.

### WATCHING
- **Gate-skip silence is now 2 runs in a row (6 h 20 min).** Under the task rule this is "the context gate skips almost nothing", not "almost everything", so it is not a failure signal by itself. But the last skip type before the silence was a config skip, and moment.py may no longer be logging skips. Flagged for the owner to check that moment.py still writes skipped.jsonl.
- Removed posts: 2 uploads deleted by the uploader. If this is repost.py, fine. If not, the owner should know.
- boast→fail first contradiction (ohnePixel 0, posted during the stall): there is no new data on it.
- ~20 s streamer clips: there are still no 20–25 s posts.

### BIGGER IDEAS (notes only)
- The competitor step is still blind (11 runs). Same proposal: a fixed channel list of /shorts tabs, or a Data API search with videoDuration=short. This needs the owner to change the task prompt.
- titlestyle.py display-name mapping (joe_bartolozzi → Joe Bartolozzi) is still open. The new Zerkaa title is fine.
- Let this loop read perf.py's cached views instead of re-fetching per URL (38 yt-dlp processes are running).

## 2026-12-10 run 28 (23:39)

### Data looked at
- Competitors: the 4 flat searches returned 115 rows with no view counts. The only results of 70 s or less were Rockstar/PlayStation trailers and a "Dogpoo" South Park promo (22 s). None were streamer-clip Shorts, so I made no contact sheets. This is the 12th blind run in a row.
- Our posts (EN; there is still no DE posted.jsonl). This is the first run since 3 Dec. I fetched the 14 newest uploads (3–9 Dec):
  - Winners: Emiru "Barely a Bump After Her Car Flips" 30 s **1341**, DarkViperAU "Hasn't Failed as His Car Smokes" 32 s **1339**, Kai Cenat "Says Breakfast Is On Him" 39 s **1260** (posted 9 Dec), CohhCarnage "Calls His Wipeout 'Actually Amazing'" 32 s **989**, Sweet Anita "'Ignite?' ambulance fire" 33 s 582, LilyPichu pink coupe hits a pedestrian 33 s 460, JasonTheWeen "'That Wasn't Me' Near Cops" 36 s 348.
  - Flops: Sweet Anita heli 28 s 287 and DarkViperAU monorail 33 s 236 are middling. **Flat at 0–9:** "Emiru Couldn't Believe This" 24 s 1, "Emiru Can't Believe Jason Is on a Normal Bike" 34 s 4, "Emiru Asks How a Mission Gets Done Without Casualties" 32 s 0, "DarkViperAU Was Sure He Had a Parachute. The Ledge Disagreed" 32 s 1, BrookeAB "Racer's Ride Is Ours Now" 28 s 9.
  - All 14 are 24–39 s, so length did not separate winners from flops. The title and the visible event did.
- perf.py cache: snapshots.jsonl was last written 8 Dec 21:31 and has no rows for these 14 IDs, so I fetched each URL directly.
- learn.py status: skipped, because `timeout` is missing in zsh and I did not retry it (owned there anyway). The last POSTMORTEM-LOG entry lists code fixes only (moment_min on the VOD path, #gta6 tag, sentence-boundary snapping, facecam crop). post.json {pre 70, game 45, talk 45} is post-mortem-owned and outside this loop's 12–30/18–40 window, so I left it alone.
- Gate skips: skipped.jsonl is active (last 22:41). In its last 300 rows: talk 83, crash_fail 42, action 38, formats.skip_talk_clips 30, story 26, cutscene 14.

### WHAT WORKS
- Visible vehicle mishap + the streamer's own spin line at 30–34 s is still the format. The top 4 of this batch (989–1341) are all crash, flip or wipeout clips titled "Name Says/Calls <spin> As/After <fail>".
- A warm, clear standalone talk line can also work (Kai breakfast 1260). This is consistent with the existing talk-only bullet.

### APPLIED THIS HOUR (2 of 3 budget; backup backups/LEARNED-20261210-2339.md)
1. WIDENED the "speechless" AVOID bullet. It now covers all reaction-only titles ("can't believe", "couldn't believe this", "asks how"), with evidence of 4 posts at 0–4 views against 989–1341 for event-naming titles.
2. CHANGED the evidence tag on the mishap + spin TRY bullet. I added Emiru 1341, DarkViperAU 1339 and Cohh 989, and noted that "Says <spin> As/After <fail>" works as well as "Then". The instruction text is unchanged.
- post.json: unchanged.

### WATCHING
- **No upload for about 34 h** (the last was 9 Dec 13:40). This could be the freeze (max 6/day, review gate off) or slot rules. Meanwhile, VOD story candidates keep getting skipped as `formats.skip_talk_clips`, yet Kai's talk clip was our #3. The owner may want to check why nothing has posted since 9 Dec.
- DarkViperAU parachute (1 view) had a visible fail, but its title was a two-sentence joke with no crash word. This is the first data point that a "cute" two-sentence title hurts. Not acted on yet.
- boast→fail (ohnePixel 0) contradiction: no new data.

### BIGGER IDEAS (notes only)
- The competitor step is still blind (12 runs). The fix is a fixed list of /shorts tabs (e.g. clip channels), or a Data API search with videoDuration=short. This needs a change to the task prompt.
- perf.py stopped snapshotting on 8 Dec 21:31. If it is meant to run during the freeze, it is down. This loop could read its cache if it were fresh.
- Consider lifting skip_talk_clips for standalone talk lines that score at least 6 (Kai breakfast 1260 proves the type). That is the owner's config call.

## 2026-12-10 manual analysis (23:50, owner asked "learn from the new videos")

### Data looked at
- Ran `perf.py collect` and `perf.py analyze` by hand. The perf service had been failing since 8 Dec with `PermissionError` on output/youtube/accounts.json, because the background loops had lost macOS file access. perf, panel and supervisor were restarted at 23:46 and collect again. 201 YouTube posts and 76 Reels were fetched. analyze proposed 0 new lessons.
- Since the freeze started (3 Dec evening) there have been 13 YouTube posts with a **median of 348 views**, against the 2 Jan bar of 150. Eight of the 13 reached 236 to 1341 views. The 3 Dec burst (11 posts that day) left its last 8 posts at 0 to 9 views.

### Findings (all 217 settled YouTube posts)
- **Posting density matters most.** Hit = 100+ views.
  - 0–2 posts in the 24 h before: 70% hit, median 271 (n=10).
  - 3–5 posts: 32% hit (n=19).
  - 6–8 posts: 50% hit (n=20).
  - 9 or more posts: 12% hit, median 1 (n=168).
- **Stacking the same streamer hurts.** With 2 or more posts of the same streamer in the 6 h before, the hit rate is 8% (n=51). With 0 or 1, it is 22–24%. Example: on 5 Dec three Emiru posts went out 22 min apart and got 0, 1 and 4 views.
- **Moment kind.** crash_fail 30% hit (n=61), story 33% (n=15), action 12% (n=24), weird_world 8% (n=12), talk 10% (n=10), roast_take 0% (n=4). Kai breakfast (1252 views) is tagged `story`, not `talk`. So the data does NOT support lifting skip_talk_clips, contrary to run 28's idea.
- **Title names a physical event** (crash, flip, smoke, fire, wipeout, hits): 44% hit (n=32). Talk and other titles: 16% (n=185). This agrees with run 28's widened AVOID bullet.
- **Brightness checked and rejected.** I tested whether night or dark footage explains the 5 Dec flops. Mean luma of the gameplay area shows no effect: Spearman −0.11, and every brightness quartile has a 15–25% hit rate. No rule was made.

### APPLIED
- LEARNED.md: added 1 Adjustments bullet on moment kind (crash_fail/story first, then action/weird_world/roast). Backup: backups/LEARNED-20261210-2350-manual.md.
- Nothing applied for posting density or same-streamer stacking. These belong to the posting side (owner approvals; publish.py `--max-streak`, default 3), and changing them is the owner's call under the freeze.

## 2026-12-11 run 29 (00:14)

### Data looked at
- Competitors: the 4 flat searches again returned no streamer-clip Shorts of 70 s or less. The only short results were Rockstar "Out Now" 22.4M, PlayStation features trailer 8.0M and the Dogpoo/South Park promo 1.2M, so no contact sheets. This is the 13th blind run in a row.
- Our posts: still **no new upload since 9 Dec 13:40** (about 35 h), and there is no DE posted.jsonl. I re-fetched the 4 newest posts: Emiru car flip 30 s 1341, Kai Cenat breakfast 39 s 1260, JasonTheWeen "That Wasn't Me" 36 s 348, DarkViperAU parachute/ledge 32 s 1. All are unchanged from run 28, so there is no new signal.
- Gate skips: 4 in the last 2 h (3 talk, 1 skip_talk_clips). The live recorder is active (darkviperau 00:11). This is not an "everything skipped for 2 h" situation.
- post.json {pre 70, game 45, talk 45}: owned by the post-mortem and outside this loop's 12–30/18–40 window. I left it alone.

### WHAT WORKS
- No change: a visible vehicle mishap plus the streamer's spin line at 30–34 s, with titles that name the physical event (44% hit vs 16%).

### APPLIED THIS HOUR
- Nothing (0 of 3 budget). No new posts means no new evidence, and evolving without data would be noise. Backup made anyway: backups/LEARNED-20261211-0014.md.

### WATCHING
- The posting stall is now about 35 h. Under the freeze (max 6/day) this is likely slots or approvals, but the owner should confirm it is intended.
- The "cute two-sentence title" (DarkViperAU 1 view) still has only one data point. I will act if a second one appears.
- boast→fail contradiction (ohnePixel 0): no new data.

### BIGGER IDEAS (notes only)
- The competitor step is still blind (13 runs). It needs a fixed /shorts channel list or a Data API videoDuration=short search, which means a change to the task prompt.
- While nothing posts, this hourly loop has nothing to learn. Consider pausing it, or running it daily, until posting resumes.

## 2026-12-11 run 30 (03:15)

### Data looked at
- Competitors: the 4 searches plus an extra "GTA 6 #shorts funny" search found no streamer-clip Shorts of 70 s or less. Only Rockstar "Out Now" (22.4M) and the Dogpoo/South Park promo (1.2M) came back, so no contact sheets. This is the 14th blind run.
- Our posts: still **no new upload since 9 Dec 13:40** (about 38 h). There is no DE posted.jsonl. Views now: Emiru car flip 1341 (unchanged), Kai breakfast 1273 (+13), LilyPichu pink coupe 460, JasonTheWeen 352 (+4), DarkViperAU parachute 1 (unchanged).
- Gate skips: 0 in the last 2 h. The last darkviperau skips were at 00:35, all of them browser/Reddit/no-gameplay segments, which were correct refusals. At 03:00 the stream is likely offline, so this is not the "gate skips everything" case.
- post.json {pre 70, game 45, talk 45}: still owned by the post-mortem and outside this loop's window. Left alone.

### WHAT WORKS
- No change: a visible vehicle mishap plus the streamer's spin line at 30–39 s, with titles that name the physical event. LilyPichu 460 fits this pattern too: the event ("Clips a Pedestrian") is in the title.

### APPLIED THIS HOUR
- Nothing (0 of 3 budget), because there was no new evidence. Backup made: backups/LEARNED-20261211-0315.md.

### WATCHING
- The posting stall is about 38 h. The owner should confirm it is intended under the freeze.
- The "cute two-sentence title" (DarkViperAU 1 view) is still a single data point.
- boast→fail contradiction (ohnePixel 0): no new data.

### BIGGER IDEAS (notes only)
- Same as run 29: the competitor step needs a /shorts channel list or a Data API videoDuration=short search. While nothing posts, run this loop daily instead of hourly.

## 2026-12-11 run 31 (12:20)

### Data looked at
- Competitors: none of the 4 searches (115 results) returned a video of 70 s or less. The shortest were CarbotAnimations "How to get GTA6" at 77 s (922k), the IGN and Rockstar DE launch trailers at 91 s (8.4M and 8.7M), and Kai Cenat Live "Road To Doomsday" at 95 s (1.9M). No contact sheets. This is the 15th blind run.
- Our posts: still **no new upload since 9 Dec 13:40** (about 47 h). There is no DE posted.jsonl. Views now: Emiru car flip 1341 (unchanged), Kai breakfast 1279 (+6), LilyPichu pink coupe 460 (unchanged), JasonTheWeen 360 (+8). The DarkViperAU and CohhCarnage lookups returned no data this run; both were flat last run.
- Gate skips: 0 in the last 2 h. The recorder wrote files today for darkviperau, vanillamace and typicalgamer. The last skips (vanillamace, 04:32–04:56) were correct refusals: parking, radio menu, makeup screen.
- post.json {pre 70, game 45, talk 45}: still owned by the post-mortem and outside this loop's window. Left alone.
- POSTMORTEM-LOG: 4 rules are only PROPOSED (cut boundaries, captions, title claims, attempt outcome), plus code fixes waiting on the owner. Not copied here.

### WHAT WORKS
- No change: a visible vehicle mishap plus the streamer's spin line at 30–39 s, with titles that name the physical event.

### APPLIED THIS HOUR
- Nothing (0 of 3 budget), because there was no new evidence. Backup made in backups/.

### WATCHING
- The posting stall is now about 47 h. Under the freeze (max 6/day), at least a few posts would be expected, so the owner should check approvals and the publish service.
- The "cute two-sentence title" (DarkViperAU 1 view) is still a single data point.
- boast→fail contradiction (ohnePixel 0): no new data.

### BIGGER IDEAS (notes only)
- The flat ytsearch has been blind for 15 runs. Swap step 1 for a fixed list of clip channels' /shorts tabs (MajesticDrama, Mosat Clips, Kai Cenat Live) or a Data API videoDuration=short search.
- While nothing posts, run this loop daily instead of hourly.

## 2026-12-11 run 32 (13:55)

### Data looked at
- Competitors: the 4 searches (115 results) found only 2 videos of 70 s or less, Rockstar "Out Now" 30 s (22.5M) and the Dogpoo/South Park promo 22 s (1.16M). Neither is a streamer clip, so no contact sheets. Next shortest: CarbotAnimations 77 s (922k) and Player7 "Lucia finds out about Mandy" 82 s (1.65M). This is the 16th blind run. Note: the first attempt failed because macOS has no `timeout` command. I reran it without one.
- Our posts: still **no new upload since 9 Dec 13:39** (about 49 h). There is no DE posted.jsonl. Views: Emiru car flip 30 s 1341 (unchanged), Kai breakfast 39 s 1279 (unchanged), CohhCarnage wipeout 32 s 989, LilyPichu pink coupe 33 s 460, JasonTheWeen 36 s 368 (+8), DarkViperAU parachute 32 s 1.
- Top FAIL reasons (learn.py): vague claimed-reaction titles 221, caption/clock mismatch 154, no_payoff 147, layout/menu 134. No change in the order.
- Gate skips: 0 in the last 2 h. The last skips (vanillamace, 04:32–04:56) were correct refusals.
- post.json {pre 70, game 45, talk 45}: still owned by the post-mortem. Left alone.

### WHAT WORKS
- No change: a visible vehicle mishap plus the streamer's spin line at 30–39 s, with a title that names the physical event.

### APPLIED THIS HOUR
- Nothing (0 of 3 budget), because there was no new evidence. Backup made: backups/LEARNED-20261211-1355.md.

### WATCHING
- Posting has stalled for about 49 h. Even under the freeze (max 6/day) about 12 posts would be expected by now. The owner should check approvals and the publish service.
- The "cute two-sentence title" (DarkViperAU 1 view) is still a single data point.
- boast→fail contradiction (ohnePixel 0): no new data.

### BIGGER IDEAS (notes only)
- Same as run 31. Replace the flat ytsearch with the /shorts tabs of known clip channels, or a Data API videoDuration=short search. Run this loop daily while nothing posts.

## 2026-12-11 run 33 (15:30)

### Data looked at
- Competitors: none of the 4 searches (115 results) returned a video of 70 s or less. Shortest: CarbotAnimations "How to get GTA6" 77 s, Player7 "What happens when Lucia finds out about Mandy?" 82 s (1.65M), launch trailers 91 s. No contact sheets. This is the 17th blind run.
- Our posts: still **no new upload since 9 Dec 13:40** (about 50 h; posted.jsonl last written 9 Dec 13:40). No DE posted.jsonl. Views: Emiru car flip 30 s 1341 (unchanged), DarkViperAU car smokes 32 s 1339, Kai breakfast 39 s 1289 (+10), CohhCarnage wipeout 32 s 989 (15 likes, best like rate), LilyPichu pink coupe 33 s 460, JasonTheWeen 36 s 375 (+7), DarkViperAU parachute 32 s 1.
- Top FAIL reasons (learn.py): vague claimed-reaction titles 221, caption/clock mismatch 154, no_payoff 147, layout 76 + menu_screen 58. Order unchanged.
- Gate skips: 0 in the last 2 h; last skips vanillamace 04:32–04:56 (correct refusals).
- post.json {pre 70, game 45, talk 45}: still owned by the post-mortem. Left alone.

### WHAT WORKS
- No change: visible vehicle mishap + the streamer's spin line at 30–39 s, title names the physical event. All six 375+ posts fit it.

### APPLIED THIS HOUR
- Nothing (0 of 3 budget): no new evidence. Backup made: backups/LEARNED-20261211-1532.md.

### WATCHING
- Posting stall about 50 h. Under the freeze (max 6/day) ~12 posts would be expected; owner should check approvals / the publish service.
- "Cute two-sentence title" (DarkViperAU parachute, 1 view) still a single data point.
- boast→fail contradiction (ohnePixel 0): no new data.

### BIGGER IDEAS (notes only)
- Same as runs 31–32: replace the flat ytsearch with clip channels' /shorts tabs or a Data API videoDuration=short search; run this loop daily while nothing posts.

## 2026-12-11 run 34 (18:15)

### Data looked at
- Competitors: the 4 searches found only 1 video of 70 s or less, the Dogpoo/South Park promo (22 s, 1.16M). It is not a streamer clip, so there are no contact sheets. This is the 18th blind run.
- Our posts: still **no new upload since 9 Dec 13:40** (about 52.5 h). There is no DE posted.jsonl. Views: Emiru car flip 30 s 1341 (unchanged), DarkViperAU car smokes 32 s 1339, Kai breakfast 39 s 1297 (+8), CohhCarnage wipeout 32 s 989 (15 likes), LilyPichu pink coupe 33 s 460, JasonTheWeen 36 s 375, DarkViperAU parachute 32 s 1.
- Top FAIL reasons (learn.py): same order as before. Vague claimed-reaction titles 221, caption/clock mismatch 154, no_payoff 147, layout 76 + menu_screen 58.
- Gate skips: 4 in the last 2 h (emiru VOD story, cohhcarnage live 16:40 and 17:05). So the live and VOD pipelines are producing and the gate is working, but nothing reaches posted.jsonl.
- post.json {pre 70, game 45, talk 45}: still owned by the post-mortem and outside this loop's 12–30/18–40 range. Left alone.

### WHAT WORKS
- No change: a visible vehicle mishap plus the streamer's spin line at 30–39 s, with a title that names the physical event.

### APPLIED THIS HOUR
- Nothing (0 of 3 budget), because there was no new evidence. LEARNED.md backed up to backups/.

### WATCHING
- Posting has stalled for about 52.5 h while the gate is still processing moments. The owner should check approvals and the publish service.
- The "cute two-sentence title" (DarkViperAU parachute, 1 view) is still a single data point.
- boast→fail contradiction (ohnePixel 0): no new data.

### BIGGER IDEAS (notes only)
- Same as runs 31–33. Replace the flat ytsearch with clip channels' /shorts tabs or a Data API videoDuration=short search, and run this loop daily while nothing posts.

## 2026-12-11 (hourly run, light)
**Data looked at:** Competitor flat search returned no usable Shorts in the 48 h window (top hit was a 1.16M-view 22 s non-clip "Dogpoo" gameplay upload, not comparable). Our posted.jsonl: last post still 9 Dec 13:39 CET, so posting has been stalled about 2 days. View checks on the last 8 posts: Sweet Anita flight 288, Sweet Anita ambulance fire 586, DarkViperAU car smokes 1339, CohhCarnage wipeout 989 (15 likes), LilyPichu pink coupe 460, Emiru "Couldn't Believe This" 1, Emiru normal bike 4, Emiru mission casualties 0. Gate skips continue (cohhcarnage live, cohhcarnage and vanillamace VOD stories on 11 Dec), so the pipeline is processing but nothing publishes.

### WHAT WORKS
- Unchanged: 28–34 s clips with a named physical event in the title (car smokes, wipeout, ambulance fire) get 500–1300. Vague "Couldn't Believe This" titles get 0–4. This is a second confirmation of the existing AVOID bullet.

### APPLIED THIS HOUR
- Nothing (0 of 3 budget): no new evidence. LEARNED.md backed up to backups/. post.json {70/45/45} is owned by the post-mortem and is outside this loop's range, so it was left alone.

### WATCHING
- Posting stalled about 2 days while the gate keeps skipping. The owner should check approvals and the publish service (the process count shows live/publish still running).
- A full per-post view sweep timed out (yt-dlp is slow today), so only 8 posts were checked.

### BIGGER IDEAS
- Replace the flat ytsearch with the clip channels' /shorts tabs or a Data API videoDuration=short search. While nothing posts, run this loop daily instead of hourly.

## 2026-12-12 00:15 (hourly run, light)
**Data looked at:** Competitor flat searches (4 queries) returned no Shorts of 70 s or less with view counts, so there were no contact sheets. Per-video `yt-dlp -j` calls for our newest posts returned no JSON (empty output, probably throttling or a network block), so no fresh view counts this hour; the last known numbers stand (Emiru car flip 1341, DarkViperAU car smokes 1339, Kai breakfast ~1297). Our posted.jsonl: last upload still 9 Dec 13:39 CET, now about 58 h ago. Top FAIL reasons (learn.py) unchanged: vague "Couldn't Believe This" titles 221, caption/clock mismatch 154, no_payoff 147, layout 76, menu_screen 58. Gate skips: 8 recent (cohhcarnage live and VOD, vanillamace, emiru VOD).

### WHAT WORKS
- Unchanged: a visible vehicle mishap plus the streamer's spin line at 28–39 s, with a title that names the physical event.

### APPLIED THIS HOUR
- Nothing (0 of 3 budget), because there was no new evidence. LEARNED.md backed up to backups/. post.json {70/45/45} is owned by the post-mortem and outside this loop's range, so it was left alone.

### WATCHING
- Posting has stalled about 58 h while the gate keeps skipping. The owner should check approvals and the publish service.
- yt-dlp metadata fetches failed this hour. If that repeats, the view data is stale.

### BIGGER IDEAS
- Replace the flat ytsearch with the clip channels' /shorts tabs or a Data API videoDuration=short search. Run this loop daily while nothing posts.

## 2026-12-12 03:16 (hourly run, light)
**Data looked at:** Competitor searches again gave only a 1.16M-view 22 s non-clip "Dogpoo" gameplay upload and a 0-view 15 s UFO trophy short, so no usable comparison and no contact sheets. Our 13 posts from the last 8 days (yt-dlp worked this time): Emiru car flip 1341, DarkViperAU car smokes 1339, Kai breakfast run 1314, CohhCarnage wipeout 989 (15 likes), Sweet Anita ambulance fire 587, LilyPichu pink coupe 460, JasonTheWeen "That Wasn't Me" 375, Sweet Anita flight 290, DarkViperAU monorail 236, and the vague-title posts ("Couldn't Believe This", "Normal Bike", "Mission Without Casualties") 0-4. Last upload is still 9 Dec, about 3 days ago. Top FAIL reasons (learn.py): vague title 221, caption/clock mismatch 154, no_payoff 147, layout 76, menu_screen 58. The gate is still skipping cohhcarnage, emiru and vanillamace moments.

### WHAT WORKS
- Unchanged: 28-34 s clips with a named physical event in the title (car flip, smoking car, breakfast run) get about 1.3k views; vague titles get 0-4.

### APPLIED THIS HOUR
- Nothing (0 of 3 budget): no new evidence. LEARNED.md backed up. post.json {70/45/45} is owned by the post-mortem, so it was left alone.

### WATCHING
- Posting has stalled for about 3 days while the gate keeps skipping. The owner should check approvals and the publish service.

### BIGGER IDEAS
- Replace the flat ytsearch with the clip channels' /shorts tabs or a Data API videoDuration=short search.

## 2026-12-12 06:14 (hourly run, light)
**Data looked at:** The 4 competitor flat searches (115 rows) again returned only long-form videos, none ≤70 s (for example CaseOh "GTA 6 FULL GAME" 8.8M, "CaseOh's Funniest GTA 6 Moments" 275k at 38 min), so there are no contact sheets. `yt-dlp -j` on our 6 newest posts returned empty output (throttled or blocked, as at 00:15), so there are no fresh view counts. The last known numbers stand: Emiru car flip 1341, DarkViperAU car smokes 1339, Kai breakfast 1314, CohhCarnage wipeout 989. posted.jsonl: the last upload is still JasonTheWeen "That Wasn't Me" from 9 Dec, now about 3.5 days ago. Top FAIL reasons (learn.py) are unchanged: vague title 221, caption/clock mismatch 154, no_payoff 147, layout 76, menu_screen 58. Gate skips today: darkviperau live ×3 and vanillamace live + VOD, all around 05:00–06:00.

### WHAT WORKS
- Unchanged: 28–34 s clips with a visible vehicle mishap, a named physical event in the title and the streamer's line on it (~1.3k views). Vague titles get 0–4.

### APPLIED THIS HOUR
- Nothing (0 of 3 budget): there is no new evidence. LEARNED.md is backed up to backups/LEARNED-20261212-0614.md. post.json {70/45/45} is owned by the post-mortem and is outside this loop's range, so it was left alone.

### WATCHING
- Posting has stalled for about 3.5 days while the gate keeps skipping. Under the freeze (only live + CR desk, max 6/day), the owner should check approvals and the publish service.
- yt-dlp metadata fetches failed in 2 of the last 3 runs, so the view data is getting stale.

### BIGGER IDEAS
- Same as before: replace the flat ytsearch with the clip channels' /shorts tabs or a Data API videoDuration=short search, and run this loop daily while nothing posts.

## 2026-12-12 09:18 (hourly run, light)
**Data looked at:** The 4 flat ytsearch queries (115 rows) again returned no Shorts of 70 s or less. Re-running them with YouTube's "short" filter found three Shorts: "LUCIA CALLS OUT JASON | GTAVI" (989k, 68 s, a hand-animated parody, 1 Dec), "Lucia calling out Jason's autism" (760k, 62 s, 23 Nov) and "Jason Asks Lucia To Insult Him In Spanish" (361k, 43 s, 25 Nov). All three are character-dialogue cutscene or parody content, not streamer clips. The video downloads failed (yt-dlp format fetch), so there are no contact sheets. yt-dlp worked for our 8 newest posts: Emiru car flip 1341, DarkViperAU car smokes 1339, Kai breakfast run 1322 (39 s), CohhCarnage wipeout 989, LilyPichu pink coupe 460, JasonTheWeen "That Wasn't Me" 375, DarkViperAU parachute/ledge 1, and Emiru "Couldn't Believe This" 1. The last upload is still JasonTheWeen on 9 Dec, now about 68 h ago. Top FAIL reasons (learn.py) are unchanged: vague title 221, caption/clock mismatch 154, no_payoff 147, layout 76, menu_screen 58. Gate skips: darkviperau live ×4 (05:34–07:30, one a dark cutscene) and a vanillamace VOD.

### WHAT WORKS
- Unchanged: 30–39 s clips with a visible vehicle mishap, a title that names the physical event and the streamer's line on it get about 1.3k views. Vague titles get 0–4.

### APPLIED THIS HOUR
- Nothing (0 of 3 budget): there is no new evidence. LEARNED.md is backed up to backups/LEARNED-20261212-0918.md. post.json {70/45/45} is owned by the post-mortem and is outside this loop's range, so it was left alone.

### WATCHING
- DarkViperAU "Was Sure He Had a Parachute. The Ledge Disagreed" got 1 view even though it names an event. The joke two-sentence shape may read as vague, or the post may not have been surfaced at all. This is one data point, so it is not yet a contradiction of the "named physical event" rule.
- Posting has stalled for about 68 h under the freeze. The owner should check approvals and the publish service.

### BIGGER IDEAS
- Use the short-filtered search URL (`results?search_query=...&sp=EgIYAQ%253D%253D`) for the competitor step instead of flat ytsearch. It returns real Shorts.
- The biggest GTA 6 Shorts this fortnight are Lucia/Jason banter (360k–990k). Cutscenes stay BLOCKED per the owner, so this is a note only: a streamer *reacting* to a Lucia/Jason line could be a search-desk angle if the owner ever reopens cutscene reactions.

## 2026-12-12 12:17 (hourly run, light)
**Data looked at:** The 4 flat ytsearch queries (115 rows) again returned no Shorts of 70 s or less. The short-filtered search (`sp=EgIYAQ%253D%253D`, 45 rows) found mostly trailers and long clips. The real Shorts were "5 Times That LUCIA Doing JASON'S Voice in GTA 6" (771k, 68 s), "Lucia calling out Jason's autism" (761k, 63 s) and "What happens when Lucia finds out about Mandy?" (1.66M, 82 s, slightly over the limit). There is one contact sheet (the 68 s video). It is a 16:9 compilation of in-game Lucia/Jason dialogue with only the game's own subtitles: no added captions, effects, facecam or flash. The hook is the beach banter. These are cutscene/dialogue clips, which stay BLOCKED for us. Downloads now work with `--js-runtimes node:$(which node)` (yt-dlp found no JS runtime without it). Our posts (yt-dlp -j worked): Kai breakfast run 1324 (10 likes, 39 s), Emiru car flip 1341 (30 s), JasonTheWeen "That Wasn't Me" 375 (36 s), DarkViperAU parachute/ledge 1 (32 s). The last upload is still 9 Dec, about 3 days ago. Top FAIL reasons (learn.py) are unchanged: vague title 221, caption/clock mismatch 154, no_payoff 147, layout 76, menu_screen 58. Gate skips: 0 in the last 2 h; the last ones were the darkviperau live clips (05:34–07:30) and a vanillamace VOD.

### WHAT WORKS
- Unchanged: 30–39 s clips with a visible vehicle mishap or errand, a title that names the event and the streamer's line on it get about 1.3k views. Vague titles get 0–4.

### APPLIED THIS HOUR
- Nothing (0 of 3 budget): there is no new evidence. View counts are the same as at 09:18. LEARNED.md is backed up to backups/LEARNED-20261212-1217.md. post.json {70/45/45} is owned by the post-mortem and is outside this loop's range (game 12–30, talk 18–40), so it was left alone.

### WATCHING
- The DarkViperAU parachute/ledge post is still at 1 view. It is the same post as at 09:18, so it is not a second contradiction of the "named physical event" rule. It is likely not being surfaced at all.
- Posting has stalled for about 3 days under the freeze, and the gate has skipped nothing in the last 2 h, so the live input is quiet. The owner should check approvals and the publish service.

### BIGGER IDEAS
- Give the competitor step `--js-runtimes node` so contact sheets work, or install deno.
- Every top GTA 6 Short this fortnight is landscape character dialogue with game subtitles, not a streamer clip. This is a note only (cutscenes are BLOCKED by the owner).

## 2026-12-12 15:18 (hourly run, light)
**Data looked at:** The 4 flat ytsearch queries (115 rows) again returned only one Short of 70 s or less, a 22 s "Dogpoo" South Park x GTA 6 parody (1.17M). The short-filtered search (`sp=EgIYAQ%253D%253D`, 3 queries) found "Yes Rockstar Actually Thought of This" (Brother Foller, 1.30M, 14.1k likes, 46 s, 21 Nov), "5 Times That LUCIA Doing JASON'S Voice" (772k, 68 s, cutscene compilation, BLOCKED for us) and "Kai Cenat was forced to restart his $1M GTA 6 challenge against iShowSpeed after getting too greedy" (Kai Mafia Updates, 19.8k, 65 s). There is one contact sheet, for the Brother Foller video. It is a 16:9 free-roam gameplay mechanic test, not a cutscene: about 1 s of black with a white text card ("what happens if Jason calls Lucia standing in front of her"), then a static third-person shot of both characters and the phone ringing. The payoff is the in-world reaction. There is no facecam, VFX or flash, only game subtitles. Downloads worked with `--js-runtimes node`; the temp files were deleted. Our posts (yt-dlp -j): Kai breakfast run 1328 (10 likes, 1 comment), Emiru car flip 1341 (7 likes), JasonTheWeen "That Wasn't Me" 375. These are flat compared with 12:17. The last upload is still 9 Dec. Top FAIL reasons (learn.py) are unchanged: vague title 221, caption/clock mismatch 154, no_payoff 147, layout 76, menu_screen 58. Gate skips: the newest is a joe_bartolozzi VOD story (pause/map menu talk); before that, the darkviperau live clips from 05:34–07:30.

### WHAT WORKS
- Unchanged: 30–39 s clips with a visible vehicle mishap or errand, a title that names the event and the streamer's line on it get about 1.3k views. Vague titles get 0–4.

### APPLIED THIS HOUR
- Nothing (0 of 3 budget): our own numbers have not moved and no new posts went out. LEARNED.md is backed up to backups/LEARNED-20261212-1518.md. post.json {70/45/45} is owned by the post-mortem and is outside this loop's range, so it was left alone.

### WATCHING
- First soft contradiction of the "first frame must show gameplay" Adjustment: the 1.3M Brother Foller Short opens on about 1 s of black with a question text card. It is one competitor and a different format (gameplay experiment, no streamer), so no action. Act only if our own clips or a second competitor show the same thing.
- Posting has stalled for about 3.5 days under the freeze. The owner should check approvals and the publish service.

### BIGGER IDEAS
- "What happens if…" free-roam mechanic tests (not cutscenes) are a 1M+ GTA 6 Short format. A streamer doing such an experiment on stream, with the title phrased as the question and the outcome shown, could be a search-desk or jank-lane angle. This is a note only, for the owner.
- Kai Mafia Updates titles a streamer *storyline* across streams ("forced to restart his $1M challenge against iShowSpeed"). A running-challenge arc could suit the VOD story pass.

## 2026-12-12 18:15 (hourly run, light)
**Data looked at:** Flat ytsearch again returned no Shorts of 70 s or less; the short-filtered search (`sp=EgIYAQ%253D%253D`) returned the same set as at 15:18: Brother Foller "Yes Rockstar Actually Thought of This" (1.30M, 47 s), "5 Times That LUCIA Doing JASON'S Voice" (774k, 68 s, cutscene, BLOCKED), "Lucia calling out Jason's autism" (763k, 63 s, cutscene), Kai Mafia Updates restart-challenge (19.9k, 65 s), Caseoh vibing to the GTA 6 radio (912, 35 s). No new top-3, so no contact sheets (already studied at 15:18). Our posts (yt-dlp -j): Kai breakfast run 1328, Emiru car flip 1341, DarkViperAU smoking car 1339, JasonTheWeen "That Wasn't Me" 375; unchanged since 15:18. The last upload is still 9 Dec 13:39 (about 3.2 days). Top FAIL reasons (learn.py) are unchanged: vague title 221, caption/clock mismatch 154, no_payoff 147, layout 76, menu_screen 58. Gate skips: 3 VOD stories at 16:00–16:13 (kaicenat zombie timer run, lacy, caseoh vault heist); the gate is running and refusing.

### WHAT WORKS
- Unchanged: 30–39 s clips with a visible vehicle mishap or errand, a title that names the event and the streamer's line on it get about 1.3k views. Vague titles get 0–4.

### APPLIED THIS HOUR
- Nothing (0 of 3 budget): no new data. LEARNED.md backed up to backups/LEARNED-20261212-*.md. post.json {70/45/45} left alone (post-mortem owned, outside this loop's range).

### WATCHING
- The "first frame must show gameplay" Adjustment still has only one soft contradiction (Brother Foller black frame + text card, 15:18); no second source today.
- Posting stalled about 3.2 days under the freeze; the owner should check approvals and the publish service.

### BIGGER IDEAS
- The flat-search step of this task returns nothing; use the short-filtered URL plus `--js-runtimes node:<path>`.

## 2026-12-18 (hourly run, light)
**Data looked at:** Flat ytsearch again returned no Shorts of 70 s or less. The short-filtered search (`sp=EgIYAQ%253D%253D`, `--js-runtimes node`, 4 queries) returned only 3 Shorts: iShowSpeed x GTA 6 trailer (4.6M, 67 s, official trailer, not a clip), Brother Foller "Yes Rockstar Actually Thought of This" (1.36M, 47 s), Ryder Bp "Funny Moments in GTA 6 | Throwing Basketball" (32k, 55 s). Contact sheets for the last two: Foller = one static scene (Lucia in front of a red car, text overlay "what happens if Jason's wife..." in frame 1, a phone screen in the middle, answer at the end); the first sampled frame shows gameplay plus text, not black. Ryder = silent gameplay, GTA 6 watermark, 55 s of NPC interactions, no streamer.
**Our posts (26 posts, 1 h to 14 d old, YouTube):** median ~660 views. Best: Joe Shrek swamp 1727 (33 h... 133 h old), Kai Breakfast 1454, Emiru barely-a-bump 1341, DarkViper 'hasn't failed' 1339, Jynxzi 1238, carmen 'Good Boy' 1232 (74 h), DarkViper chopper 1218, joe UFO 1177. Zero-view tail: ludwig 45, quin69 6, caseoh bank robbery 0, joe 'worst driver' 0, joe 'dropping this bag' 2, emiru x3 vague 'Couldn't Believe' 0-4. Same pattern as before: specific-event titles reach 1.2k+, vague reaction titles reach 0-4.
**Last post:** carmen, about 74 h ago, so posting is still stalled about 3 days.
**Gate / failures:** read via learn.py and POSTMORTEM, not duplicated here.

### WHAT WORKS
- Unchanged: 26-39 s clips with a named event (flip, crash, errand, UFO, swamp) plus the streamer's line get 1.2k-1.7k views; vague "Couldn't Believe This" titles get 0-4.

### APPLIED THIS HOUR
- Nothing (0 of 3 budget): no new data point that contradicts or adds to current bullets. LEARNED.md backed up to backups/. post.json does not exist in output/live, so left untouched.

### WATCHING
- "First frame must show gameplay" Adjustment: today's Foller sheet shows gameplay plus text on frame 1, so no second contradiction. The earlier note of a black first second stays at one soft contradiction.
- Posting stalled about 3 days; the owner should check approvals and the publish service.

### BIGGER IDEAS
- Foller's format ("What happens if...", one static scene with text card and the answer at the end) is a 1M+ Short; a streamer test of the same question could be a search-desk angle. Note only.
- Step 1 should use the short-filtered URL by default; the plain ytsearch never returns Shorts. Note: `timeout` is not available on this Mac.

## 2026-12-18 18:14 (hourly run)
### DATA
- Competitors (short-filtered search; plain ytsearch returns only long videos): Kai Mafia Updates 'Kai Cenat was forced to restart his $1M GTA 6 challenge against iShowSpeed' 65 s 20.1k; 'Kai Cenat teases next GTA 6 Marathon in Miami' 55 s 15.5k; others <1k. Contact sheets skipped: both top hits are news/text-style recaps, not gameplay-moment clips.
- Ours (yt-dlp, 217 posts, 28 older than 1 h): Joe 'Shrek Swamp' 23 s 1727; Kai 'Breakfast Is On Him' 39 s 1455; Emiru 'Barely a Bump' 30 s 1341; DarkViperAU 'Hasn't Failed as His Car Smokes' 32 s 1339; CaseOh scooter 23 s 1296; Jynxzi 19 s 1238. Posts from 14-15 Dec still at 0-6 (too young or stalled, e.g. Ludwig 4, DarkViper parachute 1, Emiru 'Couldn't Believe This' 1).
- Gate: skipped.jsonl 1628 lines, still filtering heavily; no post since Tue 15 Dec 13:21 CET (about 3 days).
### WHAT WORKS
- 19-39 s clips with a named visible event plus the streamer's own line: 1.2k-1.7k. Vague reaction titles: 0-4.
### APPLIED THIS HOUR
- Nothing (0 of 3 budget): no new data contradicts or adds to current bullets. output/live/post.json does not exist, so not touched.
### WATCHING
- Posting stalled 3 days; owner should check the approvals queue and publish service. Kai Mafia news-style 55-65 s Shorts get 15-20k (already covered by the Kai FOMO adjustment).
### BIGGER IDEAS
- Kai Mafia-style recap Shorts (text headline + a Kai clip) outperform our gameplay moments by 10x; a small 'news recap' lane for Kai/Speed GTA 6 events could be tested. Note only.

## 2026-12-18 21:20 (hourly run)
### DATA
- Competitors: plain ytsearch returned only 3 Shorts (IShowSpeed trailer 67 s 4.6M = official trailer, not a clip; Ryder Bp basketball 32k). Contact sheets skipped: no gameplay-moment clip among them. Short-filtered search not re-run.
- Ours (yt-dlp, 60 newest posts older than 1 h): unchanged top: Joe Shrek Swamp 23 s 1727; Kai Breakfast 39 s 1456; Emiru Barely a Bump 30 s 1341; DarkViperAU smoking car 32 s 1339; CaseOh scooter 23 s 1296. Vague reaction titles 0-4. skipped.jsonl 1628 lines (unchanged since last run). No new posts since 15 Dec.
### WHAT WORKS
- Unchanged: 19-39 s clips with a named visible event plus the streamer's own line, 1.2k-1.7k views.
### APPLIED THIS HOUR
- Nothing (0 of 3 budget): no new data. LEARNED.md and post.json untouched (post.json does not exist).
### WATCHING
- Posting still stalled; owner should check approvals queue and publish service.
### BIGGER IDEAS
- Same as last run: Kai Mafia-style recap lane (note only).

## 2026-12-20 21:30 (scheduled run: Chapter 3 / ending)
### DATA
- Competitors (short-filtered, 6 queries, <=180 s): iShowSpeed 'Finds A HULK-LIKE MONSTER' 5.2M 128 s; Trevor on GTA 6 radio 4.8M 32 s; Lucia steroids vs none 1.8M 138 s; 'What happens when Lucia finds out about Mandy?' 1.8M 82 s; Rosebud orca reactions 1.4M 131 s.
- Contact sheets: Hulk (streamer find: small facecam, one continuous approach, red flash on the reveal, ends just after); steroids (split-screen comparison with text cards, question stated first, end card); 'Shoot Giorgio vs Dardan' 536k (question card in second 1, numbered options, payoff 'same ending'); 'looked FAMILIAR' ending cutscene 261k (film-scene comparison, no gameplay).
- Ours (partial: newest posts only; full fetch was too slow and was stopped): Emiru 'Interest Free Money' 25 s 1109; DarkViperAU parachute 32 s 946 (read as 1 at first check, so young zero-view posts are unreliable); Loserfruit car flip 32 s 739; Ludwig hug 41 s 570; SUV ramp jank 22 s 245; typicalgamer 'Keeps Asking Why His Bike Is Working' 0; sheriffeli 'Asks We Squash Somebody?' 1. Posting has resumed (19-20 Dec).
- Reviewer FAILs (learn.py): title/pin claims what frames do not show, then title mismatch, no payoff. Gate: skipped.jsonl 1734 lines.
### WHAT WORKS
- Named visible events and finds, 25-32 s. Question/quote-only titles with no visible event stayed at 0-1 (both ~1 day old).
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / final mission / Chapter 3 in the title: 0; ending clips waiting for the owner: 2 of 6 holds are ending/spoiler (xQc travel, JasonTheWeen).
- Best ones are choice comparisons ('Shoot X vs Y', 'Save vs Don't Save Fitzroy') and how-tos (vault, clone key, practice safe). Both need our own gameplay; stream reactions cannot copy them.
- Search phrases worth adding (note only): 'gta 6 clone key' / 'key cloner' (364k, 245k, 108k), 'gta 6 bank vault' (557k, 178k), 'shoot giorgio or dardan' (536k).
### APPLIED THIS HOUR
- 1 of 3: new [TRY] bullet 'Name Finds <thing> in GTA 6' for visible discoveries. post.json does not exist; not created.
### WATCHING
- Recheck the two 0-1 view posts after 2 days before drawing anything from them.
### BIGGER IDEAS
- A 'choice comparison' format from own gameplay (question card first, numbered outcomes, verdict last). Note only.

## 2026-12-21 (scheduled run: Chapter 3 / ending)
### DATA
- Competitors (short-filtered, 6 queries incl. safe word, <=180 s): same top list as 20 Dec, nothing new to study, so no contact sheets: iShowSpeed Hulk 5.2M 129 s; Trevor radio 4.8M 32 s; Jason leaves Lucia in prison 1.95M 160 s; Lucia/Mandy 1.8M 82 s; Key Cloner how-to 622k 173 s; 'GTA 6 TRAILER 3 ENDING' 611k 40 s; bank vault how-to 559k 133 s; Shoot Giorgio vs Dardan 539k 116 s.
- Ours (24 newest posts older than 1 h): carmen reptile 26 s 1234; DarkViperAU chopper 25 s 1218; Emiru money 25 s 1109; Darkviper cord 32 s 948; Loserfruit flip 32 s 749; Cohh cliff flip 20 s 669; Ludwig hug 41 s 571; SUV ramp jank 22 s 247; Ludwig police flip 21 s 46; sheriffeli 1; typicalgamer 0; Fuslie 0 (the last three are young or weak). No DE posted.jsonl exists.
- Gate/reviewer rules not re-read (other loops own them).
### WHAT WORKS
- Named visible thing + the streamer's own spin line, 25-26 s: top 3 at 1.1-1.2k.
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in the title: 0. Holds: 5 listed by rights.py, 1 ending/spoiler (JasonTheWeen, 'Ending' in text), 4 cutscene holds. Nothing released by me.
- Best competitors are still choice comparisons and how-tos (key cloner, bank vault, Giorgio vs Dardan); they need our own gameplay. Note only: search phrases 'gta 6 key cloner', 'gta 6 bank vault' (repeat from 20 Dec).
### APPLIED THIS HOUR
- 1 of 3: new [TRY] bullet on the 24-28 s sweet spot for one-visible-thing clips. post.json does not exist; not touched.
### WATCHING
- Vague 'asks / keeps asking' titles (sheriffeli 1, typicalgamer 0, Fuslie 0) still flat but under 2 days old; recheck before acting. Note: yt-dlp needs --js-runtimes node to return anything for our own URLs.
### BIGGER IDEAS
- Same as 20 Dec: a choice-comparison format from own gameplay (note only).

## 2026-12-21 03:20 (scheduled run: Chapter 3 / ending)
### DATA
- Competitors (short-filtered, 6 queries, <=180 s): same top list as earlier today. Only new entries: 'Don't Finish Chapter 3 In GTA 6 Until You Get This Free Car + Garage' 255k 77 s (ZoneX, a warning/tip hook), '$500,000 Per Hour' money method 464k 117 s, safe-cracking and heist-planning how-tos 310-334k. Contact sheets skipped: nothing new to study (all are own-gameplay how-tos or choice comparisons).
- Ours (16 newest posts older than 1 h; the metric fetch was slow, about 3 min): carmen reptile 26 s 1234; DarkViperAU chopper 25 s 1218; Joe UFO find 23 s 1177; Emiru money 25 s 1165; Darkviper cord 32 s 950; Loserfruit flip 32 s 763; Cohh cliff flip 20 s 669; Ludwig hug 41 s 571; 'Breakfast Run Reaction' 32 s 455; SUV ramp jank 22 s 249; Ludwig police flip 21 s 46; Ludwig 'Hops Into a Red Car' 4; Joe 'Dropping This Bag Five Times' 2 (14 h old); sheriffeli 1; typicalgamer 0; Fuslie 0.
- Newest post is 14 h old. skipped.jsonl 1745 lines (+11 since this morning), so the gate is not stalling.
### WHAT WORKS
- Unchanged: named visible event or find + the streamer's own line, 20-32 s, 450-1230 views. Quote-only or 'asks / hops into' titles with no visible event: 0-4.
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in the title: 0. rights.py holds: 10 held clips, of which 1 is ending/spoiler (Joe Minecraft 'Money's Money', flagged as a possible reveal) and the rest are cutscene holds. I released nothing.
- Competitors: still choice comparisons, how-tos and 'don't do X until' tips (all need own gameplay). Search phrases worth adding (note only): 'gta 6 free car garage chapter 3', 'gta 6 safe cracking', 'gta 6 clone key' (repeat).
### APPLIED THIS HOUR
- 0 of 3: no new data contradicts or adds to current bullets. LEARNED.md and post.json untouched (post.json does not exist).
### WATCHING
- 'Hops Into a Red Car' 4, 'Dropping This Bag' 2, sheriffeli 1, typicalgamer 0, Fuslie 0 all fit the vague-title AVOID bullet, but they are 14-39 h old; a first confirmation, not yet a new rule.
### BIGGER IDEAS
- Same as 20 Dec: a choice-comparison / 'don't do X until' tip format from own gameplay (note only).

## 2026-12-21 (scheduled run, later: Chapter 3 / ending)
### DATA
- Competitors (short-filtered, 6 queries incl. clone key, <=180 s): same top list as the earlier runs today (Hulk 5.2M, Trevor radio 4.8M, steroids 1.8M, Mandy 1.8M, Key Cloner 622k, bank vault 560k, Giorgio vs Dardan 544k). Only new entries: 'How To 100% The $10,000,000 Heist ... Chapter 3 Cartel Bank Heist' 286k 164 s, 'Perfect Open the Vault ... 55 Seconds' 182k 164 s, 'GTA 6 Good ending and bad ending' 185k 98 s. All are own-gameplay how-tos or choice comparisons, so no contact sheets.
- Ours (16 newest posts, metrics fetched with xargs -P 8, about 1 min): carmen reptile 26 s 1234; DarkViperAU chopper 25 s 1218; Joe UFO find 23 s 1177; Emiru money 25 s 1172; Darkviper cord 32 s 950; Loserfruit flip 32 s 763; Cohh cliff flip 20 s 669; Ludwig hug 41 s 571; Breakfast Run 32 s 456; SUV ramp 22 s 249; Ludwig police flip 46; Ludwig red car 4; Joe bag 2; sheriffeli 1; typicalgamer 0; Fuslie 0. Identical to 03:20 run, newest post about 17 h old, so nothing is posting right now.
### WHAT WORKS
- Unchanged: named visible event or find + the streamer's own line, 20-32 s.
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in the title: 0. rights.py holds: 11 held clips (xQc 'Ready to Skip the Travel' and 'Red Car Stats', Joe Minecraft are flagged ending/reveal; the rest are cutscene holds). I released nothing.
- Search phrases worth adding (note only): 'gta 6 cartel bank heist 10 million', 'gta 6 vault 55 seconds', 'gta 6 good ending bad ending'.
### APPLIED THIS HOUR
- 0 of 3: no new data. LEARNED.md and post.json untouched (post.json does not exist).
### WATCHING
- Vague-title posts (Ludwig red car 4, Joe bag 2, sheriffeli 1, typicalgamer 0, Fuslie 0) are now 17-40 h old and still flat: second confirmation of the 'name the visible thing' AVOID bullet, which already exists, so no change needed. Posting has been idle ~17 h; the owner may want to check the publish service and approvals queue.
### BIGGER IDEAS
- Same as before: choice-comparison / how-to format from own gameplay (note only).

## 2026-12-21 09:18 (scheduled run, 21 Dec: Chapter 3 / ending)
### DATA
- Competitors (5 short-filtered queries, <=180 s, upload date not checkable from flat results): Trevor radio 4.8M, Lucia/Mandy 1.8M, Leonida Citizen GTA 5 protagonists 1.7M, AronHasFun 'Trailer 3 ending' 611k 40 s, vault how-to 561k, Giorgio vs Dardan 546k, $500k/h 464k, xQc Clips radio 376k, Clone Key 366k, Cartel Bank Heist 100% 286k. New vs earlier runs: only 'Ending cutscene looked familiar' 279k 136 s (RedsDeadBaby) and Rubhen925 'Jason visits Mandy after story' 419k. All own-gameplay how-tos, choice comparisons or cutscene uploads, so no contact sheets (nothing studyable for stream reactions).
- Ours (16 newest posts, metrics via xargs -P 8): carmen reptile 1234; DarkViperAU chopper 1218; Joe UFO 1177; Emiru money 1175; Darkviper cord 950; Loserfruit flip 771; Cohh cliff flip 669; Ludwig hug 571; Breakfast Run 457; SUV ramp 249; Ludwig police flip 46; Ludwig red car 4; Joe bag 2; sheriffeli 1; typicalgamer 0; Fuslie 0. Same numbers as the earlier runs today (newest post ~19 h old, posting idle).
### WHAT WORKS
- Unchanged: named visible event or find + the streamer's own line, 20-32 s.
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in the title: 0. rights.py holds: 12 held clips (1 flagged 'Ending' spoiler: JasonTheWeen water clip; rest cutscene holds). Released nothing.
- Search phrases (note only): 'gta 6 ending cutscene familiar', 'gta 6 cartel bank heist 10 million', 'gta 6 trailer 3 ending'.
### APPLIED THIS HOUR
- 0 of 3: no new data. LEARNED.md untouched; post.json does not exist, not touched.
### WATCHING
- Vague-title posts (red car 4, bag 2, sheriffeli 1, typicalgamer 0, Fuslie 0) remain flat, already covered by an existing AVOID bullet. Posting has been idle ~19 h; owner may want to check the publish service / approvals.
### BIGGER IDEAS
- Same: choice-comparison / how-to format from own gameplay (note only).

## 2026-12-21 (scheduled run, evening: Chapter 3 / ending)
### DATA
- Competitors (6 short-filtered queries incl. heist planning, <=180 s): same top list as the earlier runs today (Hulk 5.2M, Trevor radio 4.8M, Lucia/Mandy 1.8M, vault how-to 562k, Giorgio vs Dardan 548k, $500k/h 464k, Clone Key 366k, Cartel Bank Heist 100% 286k, ZoneX 'Don't Finish Chapter 3 until free car' 255k). New only: 'Practice on the Safe' guides 154-158k, Dan Allen 'Return to Raul's Hideout after the ending' 105k, 'Jason's last words ... Secret Game Over Ending' 88k. All own-gameplay how-tos, choice comparisons or cutscene uploads, so no contact sheets.
- Ours (18 newest posts, metrics via xargs -P 8): carmen reptile 26 s 1234; DarkViperAU chopper 25 s 1218; Joe UFO 23 s 1177; Emiru money 25 s 1175; Darkviper cord 32 s 950; Loserfruit flip 32 s 771; Cohh cliff flip 20 s 669; Ludwig hug 41 s 571; Breakfast Run 32 s 457; SUV ramp 22 s 249; Ludwig police flip 46; Ludwig red car 4; Joe bag 2; sheriffeli 1; typicalgamer 0; Fuslie 0; Quin69 'Couldn't Believe This in Path of Exile 2' 6 (192 h old). Newest, Emiru 'Literally Fine ... Cooties as Her Car Wrecks' 32 s, went up 0.2 h ago (120 views, too young to judge), so posting is running again after ~19 h idle.
### WHAT WORKS
- Unchanged: named visible event or find + the streamer's own line, 20-32 s (top 4 all 23-26 s, 1175-1234 views).
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in the title: 0. rights.py holds: 12 listed (1 flagged 'Ending' spoiler: JasonTheWeen water clip; xQc 'Ready to Skip the Travel' flagged ending/reveal; rest cutscene holds). I released nothing.
- Search phrases (note only): 'gta 6 practice on the safe', 'gta 6 return to raul hideout after ending', 'gta 6 secret game over ending'.
### APPLIED THIS HOUR
- 0 of 3: no new data. LEARNED.md untouched; post.json does not exist, not touched.
### WATCHING
- Vague-title posts (red car 4, bag 2, sheriffeli 1, typicalgamer 0, Fuslie 0, Quin69 6) remain flat; already covered by the existing AVOID bullet. The Quin69 clip is a Path of Exile 2 clip posted to this channel with no GTA content; owner may want to check why it passed the game filter.
### BIGGER IDEAS
- Same: choice-comparison / 'don't do X until' tip format from own gameplay (note only).

## 2026-12-21 (scheduled run, night: Chapter 3 / ending)
### DATA
- Competitors (4 short-filtered queries, <=180 s kept): Hulk 5.2M, Trevor radio 4.8M, Lucia/Mandy 1.8M, vault how-to 562k, Giorgio vs Dardan 550k, $500k/h 465k, AronHasFun trailer-3 ending 612k, Cartel Heist 100% 286k, 'Familiar cutscene' 285k, ZoneX free car 255k. Only new: InfiniteContent 'CaseOh Reacts To Seeing Niko In GTA 6' 1.0M (184 s, just over the cut-off; a streamer reaction to one named, visible in-game thing). No contact sheets: everything else is own-gameplay how-tos, choice comparisons or cutscene uploads, already studied.
- Ours (13 newest, metrics via parallel yt-dlp): carmen reptile 26 s 1234; DarkViperAU chopper 25 s 1218; Emiru money 25 s 1179; Darkviper cord 32 s 950; Loserfruit flip 32 s 796; Ludwig hug 571; Emiru 'Literally Fine' wreck 32 s 523 at 3 h (best new post); SUV ramp 249; Cohh 'Blames Jason' 157 at 2 h; sheriffeli 1; typicalgamer 0; Fuslie 0; Loserfruit 'Promises Backup, Then Wrecks' 0 at 2.6 h (too young). No DE posted.jsonl exists.
### WHAT WORKS
- Unchanged: named visible event + the streamer's own line, 25-32 s; the new Emiru wreck fits it.
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in the title: 0. rights.py holds: 12 held clips (1 'Ending' spoiler: JasonTheWeen water clip; rest cutscene holds). Released nothing.
- Search phrases (note only): 'gta 6 niko reaction', 'gta 6 trailer 3 ending'.
### APPLIED THIS HOUR
- 0 of 3: no new data. LEARNED.md untouched; post.json does not exist, not touched.
### WATCHING
- Vague-title posts (sheriffeli 1, typicalgamer 0, Fuslie 0) stay flat, covered by the existing AVOID bullet. Loserfruit 'Promises Backup, Then Wrecks' (0 at 2.6 h) is a visible-fail title that should be rechecked next run.
### BIGGER IDEAS
- 'Streamer sees a named character/thing' reactions (CaseOh Niko 1.0M) are a title shape for our stream-reaction clips; the existing 'Finds <thing>' bullet covers it. Own-gameplay choice/how-to format remains a note only.

## 2026-12-21 18:20 (scheduled run: Chapter 3 / ending)
### DATA
- Competitors (4 short-filtered queries, <=180 s): same list as the earlier runs today (Trevor radio 4.8M, Lucia/Mandy 1.8M, vault how-to 563k, Giorgio vs Dardan 552k, $500k/h 465k, Cartel Bank Heist 100% 286k, ZoneX free car 255k). New only: Dan Allen 'Jason vs Lucia React to Rosebud Getting Eaten by an Orca' 1.37M (131 s), ScereBro 'Welcome back cutscene after beating the game' 465k, Gustavo Pires 'Good ending and bad ending' 186k. All own-gameplay or cutscene uploads, no contact sheets.
- Ours (14 newest, metrics via xargs -P 8): carmen reptile 26 s 1234; DarkViperAU chopper 25 s 1218; Emiru money 1176; Darkviper cord 950; Loserfruit flip 793; Emiru 'Literally Fine' wreck 32 s 764; Ludwig hug 572; Cohh 'Blames Jason' 363; SUV ramp 249; Ludwig police flip 46; sheriffeli 1; typicalgamer 0; Fuslie 0; Loserfruit 'Promises Backup, Then Wrecks Her Car' 29 s 0.
### WHAT WORKS
- Unchanged: named visible event + streamer's own line, 25-32 s. The Emiru wreck went 523 -> 764 in ~15 h, in line with the 24-28 s sweet-spot bullet.
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in the title: 0. rights.py holds: 12 held clips (1 flagged 'Ending': JasonTheWeen water clip; rest cutscene holds). Released nothing.
- Search phrases (note only): 'gta 6 rosebud orca', 'gta 6 welcome back cutscene after ending', 'gta 6 good ending bad ending'.
### APPLIED THIS HOUR
- 0 of 3: no clear new signal. LEARNED.md untouched (backup copy made); post.json does not exist, not touched.
### WATCHING
- FIRST contradiction of the 'Name Brags/Promises X, Then <visible fail>' TRY bullet: Loserfruit 'Promises Backup, Then Wrecks Her Car' is still 0 after ~15 h, while the 'Says <spin> As Her Car Flips/Wrecks' variants of the same streamer got 764-793. Act only if a second 'Then' title flops next run.
- Vague-title posts (sheriffeli 1, typicalgamer 0, Fuslie 0) remain flat, covered by the existing AVOID bullet.
### BIGGER IDEAS
- Same: own-gameplay choice-comparison / how-to format (note only).

## 2026-12-21 (scheduled run, late evening: Chapter 3 / ending)
### DATA
- Competitors (5 short-filtered queries, <=180 s kept): same top list as earlier today (Hulk 5.2M, Trevor radio 4.8M, Steroids 1.8M, Lucia/Mandy 1.8M, Rosebud orca 1.4M, vault how-to 564k, Giorgio vs Dardan 555k, $500k/h 465k, 'welcome back' cutscene 465k, Jason visits Mandy 420k, Clone Key 367k, 'Ending looked FAMILIAR' 290k, Cartel Bank Heist 100% 286k, ZoneX free car 255k). All own-gameplay how-tos, choice comparisons or cutscene uploads, so no contact sheets (nothing new to study).
- Ours (18 newest unique posts): carmen reptile 26 s 1234; DarkViperAU chopper 25 s 1218; Joe UFO 23 s 1177; Emiru money 25 s 1176; Darkviper cord 32 s 950; Emiru 'Literally Fine' wreck 32 s 874; Loserfruit 'Not Well' flip 32 s 793; Cohh cliff 20 s 669; Ludwig hug 41 s 573; Breakfast Run 32 s 463; Cohh Crouching 32 s 415; SUV ramp 22 s 249; Ludwig police 46; Joe bag 2; sheriffeli 1; typicalgamer 0; Fuslie 0; Loserfruit 'Promises Backup, Then Wrecks' 0.
### WHAT WORKS
- Unchanged: named visible event + streamer's own line, 25-32 s (top 4 are 23-26 s, 1176-1234 views).
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in the title: 0. rights.py holds: 15 held clips (mostly 'suspected story spoiler: ending / big reveal' and cutscene holds, e.g. Emiru side-car, Ludwig 'Three Stars', Fuslie suspect description, xQc red car). Released nothing.
- Search phrases (note only): 'gta 6 rosebud orca', 'gta 6 jason visits mandy', 'gta 6 welcome back cutscene'.
### APPLIED THIS HOUR
- 0 of 3: no new signal. LEARNED.md untouched (backup copy made); post.json does not exist, not touched.
### WATCHING
- 'Then' TRY bullet: still only ONE contradiction (Loserfruit 'Promises Backup, Then Wrecks' 0). The other 'Promises ... Then' title (Breakfast Run, 463) did not flop, so no second contradiction; keep waiting.
- Vague-title posts (sheriffeli 1, typicalgamer 0, Fuslie 0, Joe bag 2) remain flat, covered by the existing AVOID bullet.
### BIGGER IDEAS
- Same: own-gameplay choice-comparison / how-to format (note only).

## 2026-12-22 00:20 (scheduled run: Chapter 3 / ending)
### DATA
- Competitors (6 short-filtered queries incl. 'safe word', <=180 s kept): same top list as 21 Dec (Trevor radio 4.8M, Lucia/Mandy 1.8M, Manni Perez award 740k, AronHasFun trailer-3 ending 612k, vault how-to 564k, Giorgio vs Dardan 556k, $500k/h 465k, Cartel Bank Heist 100% 286k, ZoneX free car 255k). New only: BK4 'Jason shuts Lucia up because his favorite song part starts playing' 584k (cutscene/own gameplay), AFGuidesHD 'Jason Asks Lucia To Insult Him In Spanish' 405k, Travis Scott 'BURN' song preview 528k, 'safe cracking mini game' 335k. All own-gameplay, cutscene or news uploads: no contact sheets.
- Ours: newest post in posted.jsonl is still 21 Dec 13:21 (CohhCarnage crouching), so no posts newer than the last run. Metric fetch (yt-dlp -j per post) hung/timed out this run, so no fresh view counts; the 21 Dec late-evening numbers stand. No DE posted.jsonl exists.
### WHAT WORKS
- Unchanged: named visible event + streamer's own line, 25-32 s.
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in the title: 0. rights.py holds: 17 held clips (cutscene and 'suspected story spoiler: ending / big reveal'). Released nothing.
- Search phrases (note only): 'gta 6 jason lucia insult spanish', 'gta 6 safe cracking mini game', 'gta 6 manni perez best performance'.
### APPLIED THIS HOUR
- 0 of 3: no new posts and no metrics. LEARNED.md untouched (backup copy made); post.json does not exist, not touched.
### WATCHING
- 'Then' TRY bullet: still only ONE contradiction (Loserfruit 'Promises Backup, Then Wrecks' 0); needs a fresh recheck when metrics load.
- Posting looks stalled since 21 Dec 13:21 (about 11 h with nothing posted); possibly a slot/gate issue, check supervisor/publish logs.
### BIGGER IDEAS
- Same: own-gameplay choice-comparison / how-to format (note only).

## 2026-12-22 03:15 (scheduled run: Chapter 3 / ending)
### DATA
- Competitors (5 short-filtered queries, <=180 s kept): same top list again (Trevor radio 4.8M, Lucia/Mandy 1.8M, Rosebud orca 1.4M, vault how-to 566k, Giorgio vs Dardan 558k, xQc Clips radio-host 377k, 'Ending looked FAMILIAR' 295k, Cartel Bank Heist 100% 286k, Jay Dunna perfect vault 188k, TyphoonX safe practice 158k, DarkViperAU Clips cameo 143k, ZelexFPS 'what happened after the ending' 92k). New only: Jay Dunna / TyphoonX / PerfectParadox safe + failsafe how-tos. All own-gameplay guides, choice comparisons or cutscene uploads, so no contact sheets.
- Ours: posted.jsonl still ends at 21 Dec 13:21 (CohhCarnage 'Blames Jason For Crouching' = 427 views). No new posts for ~14 h. Metrics re-fetched for 2 posts only (yt-dlp is slow): Loserfruit 'Promises Backup, Then Wrecks Her Car' still 0 (more than a day old). Other numbers from the 21 Dec late-evening entry stand.
### WHAT WORKS
- Unchanged: named visible event + streamer's own line, 24-32 s.
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in the title: 0. rights.py holds: 19 held clips (cutscene / 'suspected story spoiler'). Released nothing.
- Search phrases (note only): 'gta 6 safe practice cartel heist', 'gta 6 failsafe trigger', 'gta 6 what happened after the ending'.
### APPLIED THIS HOUR
- 0 of 3: no new posts, no new signal. LEARNED.md untouched (backup copy made); post.json does not exist, not touched.
### WATCHING
- 'Then' TRY bullet: still only ONE contradiction (the same Loserfruit post, 0 views); it is a re-read of the same post, not a second flop. Needs a different 'Then' title to fail.
- Posting stalled since 21 Dec 13:21 (about 14 h, hold count rising 15 -> 17 -> 19): check supervisor/publish logs and whether the hold gate or the context gate is starving the queue.
### BIGGER IDEAS
- Same: own-gameplay choice-comparison / how-to format (note only). Safe-cracking / failsafe how-tos are the new Chapter 3 search demand, but need our own gameplay.

## 2026-12-22 06:15 (scheduled run: Chapter 3 / ending)
### DATA
- Competitors (4 of 5 short-filtered queries returned; 'cartel heist' and 'ending reaction' came back empty, <=180 s kept): same top list again (Trevor radio 4.8M, Steroids 1.84M, Lucia/Mandy 1.8M, $500k/h 466k, 'welcome back' cutscene 465k, Jason visits Mandy 421k, Insult in Spanish 406k, safe-cracking mini game 336k, 'Ending looked FAMILIAR' 296k, Cartel Bank Heist 100% 286k, ZoneX free car 256k, Jay Dunna vault 188k). New only: Pool Boy scene choices (113k, 91k), 'Secret Game Over Ending' AFGuidesHD 88k, 'Return to Raul's hideout after the ending' 106k. All own-gameplay guides, choice comparisons or cutscene uploads, so no contact sheets.
- Ours: posted.jsonl still ends 21 Dec 13:21 (CohhCarnage crouching). No new posts in ~17 h, so no new metrics; the 21 Dec numbers stand. No DE posted.jsonl exists. skipped.jsonl is still filling (Emiru, caseoh_, Fuslie CS clips refused by the context gate in the last hours).
### WHAT WORKS
- Unchanged: named visible event + streamer's own line, 24-32 s.
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in the title: 0. rights.py holds: 20 held clips (11 mention ending / spoiler / cutscene reasons). Released nothing.
- Search phrases (note only): 'gta 6 pool boy scene choices', 'gta 6 secret game over ending', 'gta 6 return to raul's hideout after ending'.
### APPLIED THIS HOUR
- 0 of 3: no new posts, no new signal. LEARNED.md untouched (backup copy made); post.json does not exist, not touched.
### WATCHING
- 'Then' TRY bullet: still only ONE contradiction (Loserfruit 'Promises Backup, Then Wrecks' 0); no new data.
- Posting stalled ~17 h (hold count 12 -> 15 -> 17 -> 19 -> 20); the gate/hold queue is likely starving the pipeline: check supervisor/publish logs and whether the context gate is refusing nearly everything (Fuslie CS and non-GTA segments appear in skipped.jsonl).
### BIGGER IDEAS
- Same: own-gameplay choice-comparison / how-to format (note only). Pool Boy / safe-cracking / vault how-tos are the live Chapter 3 search demand but need our own gameplay.

## 2026-12-22 09:15 (scheduled run: Chapter 3 / ending)
### DATA
- Competitors (4 short-filtered queries, <=180 s kept): same list again (Trevor radio 4.8M, iShowSpeed Hulk 5.2M, Lucia/Mandy 1.8M, 'All 5 Endings Explained' 1.79M, Giorgio vs Dardan 562k, vault how-to 567k, $500k/h 466k, 'Ending looked FAMILIAR' 297k). New only: Jason Escape Ending (AFGuidesHD 691k), 'All 16 endings in 3 min' 358k. All own-gameplay guides, choice comparisons or cutscene uploads, so no contact sheets.
- Ours: posted.jsonl still ends 21 Dec ~13:21 (CohhCarnage crouching). No new posts in ~20 h, so no new metrics. skipped.jsonl still filling (no_face on jasontheween VOD, cutscene holds on CaseOh/Zerkaa stories).
### WHAT WORKS
- Unchanged: named visible event + streamer's own line, 24-32 s.
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in title: 0. Ending/cutscene clips stay held; released nothing.
- Search phrases (note only): 'gta 6 jason escape ending', 'gta 6 all endings explained'.
### APPLIED THIS HOUR
- 0 of 3: no new data. LEARNED.md untouched (backup copy made); post.json does not exist, not touched.
### WATCHING
- 'Then' TRY bullet: still ONE contradiction (same Loserfruit post, 0 views).
- Posting stalled ~20 h: owner should check supervisor/publish logs; hold gate (cutscene holds on VOD stories) and context gate (no_face) look like they starve the queue.
### BIGGER IDEAS
- Same: own-gameplay choice-comparison / how-to format (note only).

## 2026-12-22 12:15 (scheduled run: Chapter 3 / ending)
### DATA
- Competitors (4 short-filtered queries, <=180 s kept): same list (iShowSpeed Hulk 5.2M, Trevor radio 4.8M, Lucia/Mandy 1.8M, vault how-to 567k, Giorgio vs Dardan 562k, $500k/h 466k, Clone Key 368k, heist planning 316k, 'Ending looked FAMILIAR' 299k, Cartel Bank Heist 100% 287k, ZoneX free car 256k). New only: 'Trailer 3 ending' 613k, Clone Key how-to, heist-planning prep. All own-gameplay guides, choice comparisons or cutscene uploads, so no contact sheets.
- Ours: posting RESUMED (new post 0.2 h ago: Vanillamace 'GTA 6 Cop AI: ... Never See Her', VOD, too new for metrics). 23 h-old posts: Emiru 'Literally Fine' Cooties car wreck 1036 views (5 likes), CohhCarnage crouching 429, Loserfruit 'Promises Backup, Then Wrecks' 2. rights.py holds still listed (CaseOh gator cutscene held among them); nothing released.
### WHAT WORKS
- Unchanged: named visible event + streamer's own line, 24-32 s. Emiru car-wreck + her own line again best of the day.
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in title: 0. Ending/cutscene clips stay held.
- Search phrases (note only): 'gta 6 clone key', 'gta 6 heist planning prep work', 'gta 6 trailer 3 ending'.
### APPLIED THIS HOUR
- 0 of 3: no new signal. LEARNED.md untouched (backup copy made); post.json does not exist, not touched.
### WATCHING
- 'Then' TRY bullet: still ONE contradiction (same Loserfruit post, now 2 views); needs a different 'Then' title to fail.
- Stall ended; context gate still refusing many VOD stories (Emiru, quin69, caseoh_ in skipped.jsonl).
### BIGGER IDEAS
- Same: own-gameplay choice-comparison / how-to format (note only).

## 2026-12-22 15:15 (scheduled run: Chapter 3 / ending)
### DATA
- Competitors (5 short-filtered queries, <=180 s kept): same list (iShowSpeed Hulk 5.2M, Trevor radio 4.8M, Lucia/Mandy 1.8M, Orca reaction 1.38M, 'Trailer 3 ending' 613k, vault how-to 568k, Giorgio vs Dardan 564k, heist planning 316k, Cartel Bank Heist 100% 287k, ZoneX free car 256k, Jay Dunna vault 190k, safe practice 159k). Nothing new beyond Orca/Dan Allen choice comparisons. All own-gameplay guides, choice comparisons or cutscene uploads, so no contact sheets.
- Ours (views): Emiru 'Literally Fine' Cooties wreck 1039 (27 h), Loserfruit 'Oh, This Is Not Well' car flips 794 (50 h), Vanillamace Cop AI VOD 46 s 559 (3 h, 8 likes, best early like count), CohhCarnage crouching 436 (26 h), Loserfruit 'Promises Backup, Then Wrecks' 2 (27 h), Fuslie phone call with cops 0 (50 h). Emiru 'You Okay?' flip and Loserfruit rifle too new (<3 h). No DE posted.jsonl.
### WHAT WORKS
- Unchanged: named visible crash/flip + streamer's own line, 30-32 s. Vanillamace shows a 46 s VOD story with a named in-game system (Cop AI) can still hold.
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in title: 0. rights.py holds: 20 clips listed (CaseOh gator and Zerkaa flipped car among them, cutscene reasons). Released nothing.
- Search phrases (note only): 'gta 6 orca rosebud reaction', 'gta 6 safe practice cartel heist'.
### APPLIED THIS HOUR
- 0 of 3: no new signal. LEARNED.md untouched (backup copy made); post.json does not exist, not touched.
### WATCHING
- 'Then' TRY bullet: still ONE contradiction (same Loserfruit post, 2 views). The sibling Loserfruit flip with a different title did 794, so the flop may be the title shape or the moment; needs a different 'Then' title to fail before acting.
- Fuslie phone-call clip 0 views at 50 h fits the existing 'name the visible thing' AVOID bullet (no visible event); first sighting of it as a data point, no change.
### BIGGER IDEAS
- Same: own-gameplay choice-comparison / how-to format (note only).

## 2026-12-22 18:15 (scheduled run: Chapter 3 / ending)
### DATA
- Competitors (6 short-filtered queries, <=180 s kept): Trevor radio 4.8M, Lucia/Mandy 1.8M, 'Trailer 3 ending' 613k, Giorgio vs Dardan 566k, 'Welcome back cutscene' 465k, Jason insults in Spanish 407k, safe-cracking how-to 337k, 'Ending looked FAMILIAR' 301k, good/bad ending 186k, Safe Word mansion 148k, Pool Boy choices 114k/91k, Jason game-over ending 88k. All own-gameplay guides, choice comparisons or cutscene uploads, so no contact sheets.
- Ours (views): Emiru Cooties wreck 1043 (30 h), Loserfruit flip 794, Vanillamace Cop AI VOD 46 s 926 (6 h, 8 likes), Loserfruit rifle 698 (5 h), Emiru 'You Okay?' flip 846 (5.6 h), Ludwig shirtless-stranger hug 577, CohhCarnage crouch 437, Loserfruit 'Promises Backup, Then Wrecks' 2, typicalgamer 'Keeps Asking' 0, sheriffeli 'Asks We Squash' 1, Fuslie 0. No DE posted.jsonl. rights.py holds: 20 clips (Emiru Tug/Too Much Baggage held as suspected story spoiler among them), nothing released.
### WHAT WORKS
- Named visible event + streamer's own quoted line, 25-32 s; a 46 s VOD story with a named in-game system (Cop AI) also holds (926).
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in title: 0. Held clips stay held. Search phrases (note only): 'gta 6 jason spanish insult', 'gta 6 safe word pool boy choices', 'gta 6 welcome back cutscene'.
### APPLIED THIS HOUR
- 1 of 3: added AVOID bullet on 'Asks / Keeps Asking' titles (3 new zero-view posts, vs 577-1239 for visible-event/quoted-line titles). Backup made; post.json does not exist, not touched.
### WATCHING
- 'Then' bullet: still ONE contradiction (Loserfruit, 2 views).
### BIGGER IDEAS
- Same: own-gameplay choice-comparison / how-to format (note only).

## 2026-12-22 21:15 (scheduled run: Chapter 3 / ending)
### DATA
- Competitors (5 short-filtered queries, <=180 s kept): iShowSpeed Hulk 5.2M, Trevor radio 4.8M, Lucia/Mandy 1.8M, Orca reaction 1.38M, 'Trailer 3 ending' 613k, Jason/Lucia song 604k, vault how-to 569k, Giorgio vs Dardan 567k, clone key 369k, 'Ending looked FAMILIAR' 302k, Cartel Bank Heist 100% 287k, ZoneX free car 256k, Jay Dunna vault 191k, 'Return to Raul's hideout after ending' 108k, 'Lucia tells Andy after ending' 95k. Mostly own-gameplay guides, choice comparisons or cutscene uploads, so no contact sheets. Only new: DarkViperAU Clips cameo 143k (40 s streamer clip) and post-ending 'what happens if' ideas.
- Ours (views): Emiru Interest Free Money 1240 (57 h), Emiru Cooties 1044, Emiru 'You Okay?' flip 979 (9 h), Darkviper parachute 957 (14 likes, best like count), Vanillamace Cop AI 936, Loserfruit rifle 826, Loserfruit flip 794, Ludwig hug 577, CohhCarnage 437, SUV boardwalk ramp 249; zeros: Loserfruit 'Promises Backup, Then Wrecks' 2, Fuslie phone 0, typicalgamer 'Keeps Asking' 0, sheriffeli 'Asks We Squash' 1. No DE posted.jsonl. rights.py holds: 20 clips (CaseOh gator, Zerkaa flipped car, cutscene reasons), nothing released.
### WHAT WORKS
- Unchanged: named visible event + streamer's own quoted line, 25-32 s. Emiru and Darkviper repeat the pattern (>900 views).
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in title: 0. Held clips stay held. Search phrases (note only): 'gta 6 after the ending return raul hideout', 'gta 6 darkviper cameo'.
### APPLIED THIS HOUR
- 0 of 3: no new signal. LEARNED.md untouched (backup made); post.json does not exist, not touched.
### WATCHING
- 'Then' bullet: still ONE contradiction (Loserfruit, 2 views); no second 'Then' title posted.
### BIGGER IDEAS
- Same: own-gameplay choice-comparison / how-to and post-ending 'what happens if' formats (note only).

## 2026-12-23 00:30 (scheduled run: Chapter 3 / ending)
### DATA
- Competitors (5 short-filtered queries, <=180 s kept): Trevor radio 4.8M, Lucia/Mandy 1.8M, Orca reaction 1.38M, 'Trailer 3 ending' 613k, Jason/Lucia song 607k, Giorgio vs Dardan 569k, Gamers Heroes 'Rob Bank Vaults' 570k (133 s), Cartel Bank Heist 100% 287k, Jay Dunna vault 192k, safe-practice guide 159k, 'Ending looked FAMILIAR' 303k, Ben-Gun 4 outcomes 190k. All own-gameplay guides, choice comparisons or cutscene uploads, so no contact sheets (same set as 22 Dec 21:15).
- Ours (views): Emiru Interest Free Money 1240, Emiru Cooties 1047, Emiru 'You Okay?' 988, Darkviper parachute 957 (14 likes), Vanillamace Cop AI 937, Loserfruit rifle 827, Loserfruit flip 794, Ludwig hug 578, CohhCarnage 439, SUV ramp 249; zeros: Loserfruit 'Promises Backup, Then Wrecks' 2, sheriffeli 1, typicalgamer 0, Fuslie 0. No new posts since last run. rights.py holds: 21 clips (one more than before), nothing released.
### WHAT WORKS
- Unchanged: visible event + streamer's own quoted line, 25-32 s.
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in title: 0. Held clips stay held. Search phrases (note only): 'gta 6 rob bank vaults', 'gta 6 safe practice cartel heist', 'gta 6 finding felipe'.
### APPLIED THIS HOUR
- 0 of 3: no new posts, no new signal. LEARNED.md untouched (backup made); post.json does not exist, not touched.
### WATCHING
- 'Then' bullet: still ONE contradiction (Loserfruit, 2 views); no second 'Then' title posted.
### BIGGER IDEAS
- Same: own-gameplay Cartel Heist vault / safe how-to and choice-comparison formats (note only; need own footage).

## 2026-12-23 03:15 (scheduled run: Chapter 3 / ending)
### DATA
- Competitors (5 short-filtered queries, <=180 s kept): Lucia/Mandy 1.8M, Gamers Heroes 'Rob Bank Vaults' 571k (133 s), Caspahz money method 467k, clone key 370k, Cartel Bank Heist 100% 287k, ZoneX free car 256k, Jay Dunna vault 192k, safe practice 159k, Felipe 124k. Same own-gameplay guides / choice comparisons as the last runs, so no contact sheets.
- Ours: last post is ~14 h old, 454 rows in posted.jsonl, nothing new to measure, so view counts were not refetched (see the 00:30 entry). No DE posted.jsonl. rights.py holds: 21 clips, nothing released.
### WHAT WORKS
- Unchanged: visible event + streamer's own quoted line, 25-32 s.
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in title: 0. Held clips stay held. Search phrases (note only): 'gta 6 make money chapter 3', 'gta 6 clone key'.
### APPLIED THIS HOUR
- 0 of 3: no new posts, no new signal. LEARNED.md untouched (backup made); post.json does not exist, not touched.
### WATCHING
- 'Then' bullet: still ONE contradiction (Loserfruit, 2 views). Posting has been idle ~14 h: check the publisher/gates if it continues.
### BIGGER IDEAS
- Same: own-gameplay Cartel Heist vault / safe how-to and choice-comparison formats (note only; need own footage).

## 2026-12-23 06:15 (scheduled run: Chapter 3 / ending)
### DATA
- Competitors (5 short-filtered queries, <=180 s kept): Trevor radio 4.8M, Lucia/Mandy 1.8M, 'Trailer 3 ending' 613k, Gamers Heroes 'Rob Bank Vaults' 572k (133 s), Giorgio vs Dardan 572k, 'Welcome back cutscene' 465k, xQc radio host 378k, clone key 370k, heist planning guide 319k, Cartel Bank Heist 100% 287k, ZoneX free car 256k. Same own-gameplay guides / choice comparisons / cutscene uploads as the last runs, so no contact sheets. xQc radio reaction (104 s, 378k) again shows in-game radio/TV reactions travel.
- Ours: last post is Tue 22 Dec 13:17 (~17 h idle, 454 rows), so view counts were not refetched. No DE posted.jsonl. rights.py holds: 25 clips (was 21), nothing released.
### WHAT WORKS
- Unchanged: visible event + streamer's own quoted line, 25-32 s.
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in title: 0. Held clips stay held. Search phrases (note only): 'gta 6 heist planning prep work', 'gta 6 welcome back cutscene after beating the game'.
### APPLIED THIS HOUR
- 0 of 3: no new posts, no new signal. LEARNED.md untouched (backup made); post.json does not exist, not touched.
### WATCHING
- 'Then' bullet: still ONE contradiction (Loserfruit, 2 views). Posting idle ~17 h while holds grew 21 -> 25: check the publisher/gates (owner-side, I changed nothing).
### BIGGER IDEAS
- Same: own-gameplay Cartel Heist vault / safe / heist-planning how-to and choice-comparison formats (note only; need own footage).

## 2026-12-23 09:15 (scheduled run: Chapter 3 / ending)
### DATA
- Competitors (5 short-filtered queries, <=180 s kept): Trevor radio 4.8M, Lucia/Mandy 1.8M, Orca/Rosebud 1.4M, Giorgio vs Dardan 572k, Gamers Heroes 'Rob Bank Vaults' 572k (133 s), money method 467k, 'Welcome back cutscene' 465k, xQc radio host 378k, clone key 370k, Cartel Bank Heist 100% 287k, ZoneX free car 256k. Same own-gameplay guides / choice comparisons / cutscene uploads as the last runs, so no contact sheets. xQc radio reaction (104 s, 378k) again supports the in-game radio/TV bullet.
- Ours: last post is Tue 22 Dec ~13:17 (~20 h idle, 454 rows), nothing new to measure, view counts not refetched. No DE posted.jsonl. rights.py holds: still listing held clips (e.g. CaseOh gator clip held as cutscene), nothing released.
### WHAT WORKS
- Unchanged: visible event + streamer's own quoted line, 25-32 s.
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in title: 0. Held clips stay held. Search phrases (note only): 'gta 6 orca rosebud', 'gta 6 radio host' (radio reactions).
### APPLIED THIS HOUR
- 0 of 3: no new posts, no new signal. LEARNED.md untouched (backup made); post.json does not exist, not touched.
### WATCHING
- 'Then' bullet: still ONE contradiction (Loserfruit, 2 views). Posting idle ~20 h while holds keep growing: owner should check the publisher/gates (I changed nothing).
### BIGGER IDEAS
- Same: own-gameplay Cartel Heist vault / safe / heist-planning how-to and choice-comparison formats (note only; need own footage).

## 2026-12-23 12:15 (scheduled run: Chapter 3 / ending)
### DATA
- Competitors (5 short-filtered queries, <=180 s kept): Lucia/Mandy 1.8M, Caspahz money method 467k, 'Welcome back cutscene' 465k, Jason visits Mandy 423k, clone key 371k, 'Ending looked FAMILIAR' 308k, ZoneX free car 256k, Dan Allen 'Andrea crush' 85k, Solo Supra Ch.3 money 81k, SimDEX 'before Chapter 3' 75k. Same own-gameplay guides / choice comparisons / cutscene uploads as the last runs, so no contact sheets.
- Ours: 456 rows, 232 distinct videos; the only new row is Fuslie 'Tells Vicki She Can't Talk' (already measured at 0 views on 22 Dec, re-logged 23 Dec 12:04, so likely a re-upload/log retry). No other new posts, so views not refetched. No DE posted.jsonl. rights.py holds: 25 clips, nothing released.
### WHAT WORKS
- Unchanged: visible event + streamer's own quoted line, 25-32 s.
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in title: 0. Held clips stay held. Search phrases (note only): 'gta 6 jason visits mandy', 'gta 6 things to do before chapter 3'.
### APPLIED THIS HOUR
- 0 of 3: no new signal. LEARNED.md untouched (backup made); post.json does not exist, not touched.
### WATCHING
- 'Then' bullet: still ONE contradiction (Loserfruit, 2 views). Posting nearly idle since 22 Dec 13:17 (one re-logged Fuslie row): owner should check publisher/gates (I changed nothing).
### BIGGER IDEAS
- Same: own-gameplay Cartel Heist vault / safe / heist-planning how-to and choice-comparison formats (note only; need own footage).

## 2026-12-23 15:15 (scheduled run: Chapter 3 / ending)
### DATA
- Competitors (5 short-filtered queries, <=180 s kept): Speed 'HULK-LIKE MONSTER' 5.2M, Trevor radio 4.8M, Lucia/Mandy 1.8M, Orca/Rosebud 1.4M, BK4 'Jason shuts Lucia up' (23 s) 618k, Trailer 3 ending 614k, Giorgio vs Dardan 574k, Gamers Heroes vault 573k, Caspahz money 468k, Jason visits Mandy 423k, 'Ending looked FAMILIAR' 309k, Bryce 100% Cartel Heist 287k, ZoneX free car 256k, Jay Dunna vault in 55 s 195k, TyphoonX safe practice 160k. Same own-gameplay guides / choice comparisons / cutscene uploads as the last runs, so no contact sheets.
- Ours: posting resumed (460 rows, 234 videos; 4 new in the last 26 h). Views: Loserfruit 'Not Even Looking at Me' rifle 27 s 829 (26 h; was 698 at 5 h), Emiru 'Insists She Can Drive With Her Car On Its Side' 27 s 496 (2.5 h, fastest of the batch), Loserfruit 'Replies to Lucia's Texts as Cops Roast Her' 26 s 147 (1.9 h), Fuslie 'Tells Vicki She Can't Talk' 32 s 0 (3.2 h, second measurement, flat again). No DE posted.jsonl. rights.py holds: still listing held clips (CaseOh gator clip held as cutscene), nothing released.
### WHAT WORKS
- Visible wreck/flip in the title + streamer's own line, 26-27 s: Emiru side-car 496 in 2.5 h and Loserfruit rifle 829 match the existing bullets. 'Tells <person>' with no visible event flat like 'Asks'.
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in title: 0. Held clips stay held. Search phrases (note only): 'gta 6 jason shuts lucia up' (23 s reaction-to-song moment, 618k), 'gta 6 vault 55 seconds'.
### APPLIED THIS HOUR
- 0 of 3: new posts agree with existing bullets, no new signal. LEARNED.md untouched (backup made); post.json does not exist, not touched.
### WATCHING
- 'Then' bullet: still ONE contradiction (Loserfruit, 2 views). 'Asks/Keeps Asking' AVOID bullet: Fuslie 'Tells Vicki' flat twice, if another 'Tells <person>' title flops, widen that bullet to 'Tells'.
### BIGGER IDEAS
- Same: own-gameplay Cartel Heist vault / safe / heist-planning how-to and choice-comparison formats (note only; need own footage).

## 2026-12-24 09:55 (scheduled run: Chapter 3 / ending)
### DATA
- Competitors (5 short-filtered queries, <=180 s kept; searches were slow, ~3 min): Speed 'HULK-LIKE MONSTER' 5.2M, Trevor radio 4.8M, Lucia/Mandy 1.8M, Orca/Rosebud 1.4M, 'Lucia doing Jason's voice' 925k, Trailer 3 ending 615k, Jason 'real voice' (28 s) 610k, Giorgio vs Dardan 584k, Gamers Heroes vault 578k, 'Ending looked FAMILIAR' 319k, Bryce 100% Cartel Heist 288k, ZoneX free car 257k. Same own-gameplay guides / choice comparisons / cutscene uploads as the last runs, so no contact sheets. New in the top: CaseOh 'Reacts To Seeing Niko' 1.0M (184 s, just over the cap).
- Ours: posted.jsonl still 460 rows (no new posts since the 23 Dec 15:15 run), so views not refetched. No DE posted.jsonl. rights.py holds: 25 clips, 1/1 cutscene clears left this week, nothing released (e.g. ExtraEmily 'Says Nothing Suspicious Is Happening' held as suspected spoiler).
### WHAT WORKS
- Unchanged: visible event + streamer's own quoted line, 25-32 s.
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in title: 0. Held clips stay held. Search phrases (note only): 'gta 6 jason real voice', 'gta 6 lucia jason voice' (short character-voice moments, 600-900k), 'gta 6 reacts to seeing niko'.
### APPLIED THIS HOUR
- 0 of 3: no new posts, no new signal. LEARNED.md untouched (backup made); post.json does not exist, not touched.
### WATCHING
- 'Then' bullet: still ONE contradiction (Loserfruit, 2 views). 'Tells <person>' widening still waits for another flop. No posting since 23 Dec ~15:00 (~19 h): owner should check publisher/gates (I changed nothing).
### BIGGER IDEAS
- Same: own-gameplay Cartel Heist vault / safe / heist-planning how-to and choice-comparison formats (note only; need own footage).

## 2026-12-24 12:20 (scheduled run: Chapter 3 / ending)
### DATA
- Competitors (5 short-filtered queries, <=180 s kept): Speed 'HULK-LIKE MONSTER' 5.2M, Trevor radio 4.8M, Lucia/Mandy 1.8M, Orca/Rosebud 1.4M, Trailer 3 ending 615k, Jason 'REAL voice' (28 s) 612k, Giorgio vs Dardan 585k, Gamers Heroes vault 578k, Caspahz money 469k, Jason visits Mandy 424k, 'Ending looked FAMILIAR' 320k, Bryce 100% Cartel Heist 288k, ZoneX free car 257k, Jay Dunna vault 55 s 199k, TyphoonX safe 161k. Same own-gameplay guides / choice comparisons / cutscene uploads as the last runs, so no contact sheets.
- Ours: posted.jsonl still 460 rows, last post unchanged since 23 Dec ~15:00 (~21 h idle), so views not refetched. No DE posted.jsonl.
### WHAT WORKS
- Unchanged: visible event + streamer's own quoted line, 25-32 s.
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in title: 0. Held clips stay held (nothing released). Search phrases (note only): 'gta 6 clone key', 'gta 6 jason real voice'.
### APPLIED THIS HOUR
- 0 of 3: no new posts, no new signal. LEARNED.md untouched (backup made); post.json does not exist, not touched.
### WATCHING
- 'Then' bullet: still ONE contradiction (Loserfruit, 2 views). 'Tells <person>' widening waits for another flop. Posting idle ~21 h: owner should check publisher/gates (I changed nothing).
### BIGGER IDEAS
- Same: own-gameplay Cartel Heist vault / safe how-to and choice-comparison formats (note only; need own footage).

## 2026-12-24 15:15 (scheduled run: Chapter 3 / ending)
### DATA
- Competitors (5 short-filtered queries, <=180 s kept): Speed 'HULK-LIKE MONSTER' 5.2M, Trevor radio 4.8M, Lucia/Mandy 1.8M, Orca/Rosebud 1.4M, Jason 'REAL voice' (28 s) 617k, Trailer 3 ending 615k, Giorgio vs Dardan 586k, Gamers Heroes vault 579k, Caspahz money 469k, 'Ending looked FAMILIAR' 321k, Bryce 100% Cartel Heist 288k, ZoneX free car 257k. Same own-gameplay guides / choice comparisons / cutscene uploads as the last runs, so no contact sheets.
- Ours: posting resumed (464 rows, 2 new videos). DarkViperAU 'Walks Up to a Guard in GTA 6 Adventures in Babysitting' 23 s 494 views (3.0 h, 3 likes); ExtraEmily 'Needs the Floorboard Money in GTA 6 Tourist Trap' 24 s 250 views (1.3 h, 1 like). No DE posted.jsonl. rights.py holds: 25 clips, 1/1 cutscene clears left this week, nothing released.
### WHAT WORKS
- Both new posts are 23-24 s, mission name in the title plus a plain visible action, and are far above the ~4 median within hours; consistent with the 24-28 s sweet spot bullet.
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in title: 0 (new posts are Adventures in Babysitting / Tourist Trap missions). Held clips stay held. Search phrases (note only): 'gta 6 jason real voice', 'gta 6 clone key'.
### APPLIED THIS HOUR
- 0 of 3: only two fresh posts, too early (1-3 h) to add a bullet. LEARNED.md untouched (backup made); post.json does not exist, not touched.
### WATCHING
- Possible new bullet if 2+ more mission-name titles ('<Mission> ' after the game name) beat 400 views in 3 h: then add 'mission name in title after the visible action'. 'Then' bullet: still ONE contradiction (Loserfruit, 2 views). 'Tells <person>' widening waits for another flop.
### BIGGER IDEAS
- Same: own-gameplay Cartel Heist vault / safe how-to and choice-comparison formats (note only; need own footage).

## 2026-12-24 19:58 (scheduled run: Chapter 3 / ending)
### DATA
- Competitors (5 short-filtered queries, <=180 s kept): Speed 'HULK-LIKE MONSTER' 5.2M, Trevor radio 4.8M, Lucia actress Game Awards 2.3M, Lucia/Mandy 1.8M, Jason 'shuts Lucia up' (23 s) 636k, Jason 'REAL voice' (28 s) 627k, Trailer 3 ending 615k, Giorgio vs Dardan 588k, Gamers Heroes vault 580k, Caspahz money 469k, Jason visits Mandy 424k, Clone Key how-to 374k, 'Ending looked FAMILIAR' 323k, Bryce 100% Cartel Heist 288k, ZoneX free car 257k. Same own-gameplay guides / choice comparisons / cutscene uploads as the last runs, so no contact sheets. New: Jason 'shuts Lucia up' 23 s cutscene moment.
- Ours: posted.jsonl still 464 rows, last post ~6 h ago. DarkViperAU 'Walks Up to a Guard in GTA 6 Adventures in Babysitting' 23 s now 1010 views (5 likes, 1 comment, ~6 h); ExtraEmily 'Needs the Floorboard Money in GTA 6 Tourist Trap' 24 s 279 views (1 like); Loserfruit 'Replies to Lucia's Texts' 26 s 162 views. No DE posted.jsonl. rights.py holds: 25 clips, 1/1 cutscene clears left this week, nothing released.
### WHAT WORKS
- Mission-name + plain visible action titles at 23-24 s: 1010 and 279 views vs ~4 median (2 posts so far).
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in title: 0. Held clips stay held. Search phrases (note only): 'gta 6 jason shuts lucia up', 'gta 6 jason real voice', 'gta 6 clone key'.
### APPLIED THIS HOUR
- 0 of 3: only 2 mission-title posts so far (1 above 400); LEARNED.md untouched (backup made); post.json does not exist, not touched.
### WATCHING
- Add 'mission name after the visible action in the title' bullet once 1+ more mission-title post beats 400 views in 3 h. 'Then' bullet: still ONE contradiction (Loserfruit). 'Tells <person>' widening waits for another flop. Posting is slow (2 posts in ~21 h): owner may want to check gates (I changed nothing).
### BIGGER IDEAS
- Same: own-gameplay Cartel Heist vault / safe how-to, choice-comparison formats; short character-voice cutscene moments (Jason) need cutscene-clear budget (1/week left).

## 2026-12-24 21:15 (scheduled run: Chapter 3 / ending)
### DATA
- Competitors (5 short-filtered queries, <=180 s kept): Speed 'HULK-LIKE MONSTER' 5.2M, Trevor radio 4.8M, Lucia/Mandy 1.8M, Orca/Rosebud 1.4M, Jason 'REAL voice' (28 s) 631k, Trailer 3 ending 615k, Giorgio vs Dardan 588k, Gamers Heroes vault 580k, Caspahz money 469k, 'Welcome back' cutscene 466k, Jason visits Mandy 424k. Same own-gameplay guides / choice comparisons / cutscene uploads as the last runs, so no contact sheets.
- Ours: posted.jsonl still 464 rows, last post ~7.3 h ago. DarkViperAU 'Walks Up to a Guard in GTA 6 Adventures in Babysitting' 23 s 1019 views (5 likes, 1 comment); ExtraEmily 'Needs the Floorboard Money in GTA 6 Tourist Trap' 24 s 282 views (1 like). No DE posted.jsonl. rights.py holds: 25 clips (e.g. CaseOh gator-in-the-pool held as cutscene), nothing released.
### WHAT WORKS
- Unchanged: mission name + plain visible action at 23-24 s (1019 and 282 vs ~4 median; still only 2 posts).
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in title: 0. Held clips stay held. Search phrases (note only): 'gta 6 jason real voice', 'gta 6 welcome back cutscene'.
### APPLIED THIS HOUR
- 0 of 3: no new posts, no new signal. LEARNED.md untouched (backup made); post.json does not exist, not touched.
### WATCHING
- Mission-name bullet waits for 1+ more mission-title post over 400 views in 3 h. 'Then' bullet: still ONE contradiction (Loserfruit). 'Tells <person>' widening waits for another flop. Posting slow (2 posts in ~30 h): owner may want to check gates (I changed nothing).
### BIGGER IDEAS
- Same: own-gameplay Cartel Heist vault / safe how-to and choice-comparison formats (note only; need own footage).

## 2026-12-25 00:20 (scheduled run: Chapter 3 / ending)
### DATA
- Competitors (5 short-filtered queries, <=180 s kept): Speed 'HULK-LIKE MONSTER' 5.2M, Trevor radio 4.8M, Lucia/Mandy 1.8M, Jason 'REAL voice' (28 s) 641k, Trailer 3 ending 615k, Giorgio vs Dardan 590k, Gamers Heroes vault 581k, Caspahz money 469k, Jason visits Mandy 425k, Clone Key how-to 374k, Bryce 100% Cartel Heist 288k, ZoneX free car 257k, Jay Dunna vault in 55 s 201k. Same own-gameplay guides / choice comparisons / cutscene uploads as the last runs, so no contact sheets.
- Ours: posted.jsonl 466 rows (duplicate row per post). ExtraEmily 'Needs the Floorboard Money in GTA 6 Tourist Trap' 24 s 283 views (1 like, ~10 h); DarkViperAU 'Walks Up to a Guard ... Adventures in Babysitting' 23 s ~1.0k (last read 1019); NEW DarkViperAU 'Who Let DarkViperAU Stand Over a Labrador in GTA 6' 22 s, 26 views at 0.2 h (too early). No DE posted.jsonl. rights.py holds: 25 clips, 1/1 cutscene clears left, nothing released.
### WHAT WORKS
- Unchanged: mission name + plain visible action at 23-24 s (~1.0k and 283 vs ~4 median).
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in title: 0. Held clips stay held. The Labrador post has no mission name, so it is a useful control for the mission-name idea. Search phrases (note only): 'gta 6 jason real voice', 'gta 6 vault 55 seconds'.
### APPLIED THIS HOUR
- 0 of 3: new post is only 0.2 h old; LEARNED.md untouched (backup made); post.json does not exist, not touched.
### WATCHING
- Mission-name bullet waits for 1+ more mission-title post over 400 views in 3 h; compare the no-mission Labrador post at 3 h. 'Then' bullet: still ONE contradiction (Loserfruit). 'Tells <person>' widening waits for another flop. Posting stays slow (3 posts in ~36 h): owner may want to check gates (I changed nothing).
### BIGGER IDEAS
- Same: own-gameplay Cartel Heist vault / safe how-to and choice-comparison formats (note only; need own footage).

## 2026-12-25 03:19 (learning loop, scheduled run: Chapter 3 / ending)
### DATA
- Competitors (5 short-filtered queries + 'hidden charges', <=180 s kept): Trevor radio 4.8M (32 s), Lucia/Mandy 1.8M, 'gta 5 protagonists mentioned' 1.73M (108 s, 29k likes), Orca 1.39M, Jason 'REAL voice' 653k. Contact sheet of the protagonists video (new to this log): the first 6 s are a near-still parked pickup, the camera barely moves for 108 s; the hook is the title's three known names + waiting to hear them (audio only). Needs own gameplay. No other sheets this run; metadata fetched for that video only. Hidden Charges: cell-tower climb how-tos 121k / 53k (own gameplay).
- Ours (latest 20 read): DarkViperAU Labrador 403 at 3.2 h (was 26 at 0.2 h), DarkViperAU 'Babysitting' guard 1028 (15 h), ExtraEmily 'Floorboard Money in Tourist Trap' 283 (13 h). No new post since the Labrador one. Fuslie original _0ztagkia98 is now private (a later .rp1 upload of the same moment exists, 2 views).
- Holds: 25 (14 suspected story spoiler, 11 cutscene), 1/1 cutscene clears left. Context gate: 8 skips in 2 h. Top FAIL classes (all time): other/NSFW buttocks 272, title_mismatch 184, no_payoff 163.
### WHAT WORKS
- Plain visible action + a clear name/animal at 22-27 s keeps landing (403 to 1.2k).
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in title: 0. Held clips stay held. Search phrases (note only): 'gta 6 hidden charges cell tower', 'gta 6 michael franklin trevor mentioned'.
### APPLIED THIS HOUR
- 0 of 3. LEARNED.md unchanged (backup made). post.json does not exist, not touched.
### WATCHING
- Mission-name idea weakened: the no-mission Labrador post hit 403 at 3 h, above the Tourist Trap mission post (283 at ~10 h). Not adding a bullet. 'Then' bullet: still ONE contradiction (Loserfruit).
### BIGGER IDEAS
- Character-mention compilations ('who gets name-dropped') and cell-tower how-tos need own footage (note only).

## 2026-12-25 06:17 (learning loop, scheduled run: Chapter 3 / ending)
### DATA
- Competitors (6 short-filtered queries incl. 'hidden charges', <=180 s kept): Speed 'HULK-LIKE MONSTER' 5.2M, Trevor radio 4.8M, Lucia/Mandy 1.8M, protagonists mentioned 1.73M, Orca 1.4M, Jason 'REAL voice' 663k, Jason 'shuts Lucia up' 645k, vault how-to 582k. Only newly listed here: xQc Clips 'CRIES LAUGHING' at GTA 6 radio host (104 s, 381k; already seen before, fits the TV/radio bullet). Own-gameplay guides, choice comparisons or cutscene uploads otherwise; no contact sheets and no per-video metadata this run.
- Ours (latest 12 read): DarkViperAU Labrador 682 at 6.2 h (403 at 3.2 h), DarkViperAU Babysitting guard 1028 (18 h), ExtraEmily Tourist Trap 290 (16 h). No post since the Labrador one (~6 h). No DE posted.jsonl.
- Holds: 25, 1/1 cutscene clears left, nothing released. Context gate: 1 skip in 2 h. Top FAIL classes (all time): other/NSFW buttocks 272, title_mismatch 184, no_payoff 163.
### WHAT WORKS
- Plain visible thing + streamer name in a 22-27 s cut (Labrador 682, guard 1028).
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in title: 0. Held clips stay held. No new search phrases.
### APPLIED THIS HOUR
- 0 of 3 (no new posts, no new signal). LEARNED.md unchanged (backup made). post.json does not exist, not touched.
### WATCHING
- Mission-name idea: still no bullet (no-mission Labrador 682 at 6 h vs mission posts 1028 and 290). 'Then' bullet: still ONE contradiction (Loserfruit).
### BIGGER IDEAS
- Same: own-gameplay Cartel Heist vault and choice-comparison formats (note only; need own footage).

## 2026-12-25 09:16 (learning loop, scheduled run: Chapter 3 / ending)
### DATA
- Competitors (5 short-filtered queries, <=180 s kept; no separate mission query): Speed 'HULK-LIKE MONSTER' 5.2M, Trevor radio 4.8M, Lucia/Mandy 1.8M, protagonists mentioned 1.73M, Orca 1.4M, Jason 'REAL voice' 671k, Giorgio vs Dardan 593k, vault how-to 583k. Own-gameplay guides, choice comparisons and cutscene uploads dominate. Metadata read for the top 5; no contact sheets made this run.
- Ours (last 3 read): DarkViperAU Labrador 895 at 9.2 h (682 at 6.2 h), DarkViperAU Babysitting guard 1029, ExtraEmily Tourist Trap 293. No post since the Labrador one (~9 h). No DE posted.jsonl.
- Holds: 25 (14 suspected story spoiler), 1/1 cutscene clears left, nothing released. Context gate: no skips logged with a timestamp in the last 2 h.
### WHAT WORKS
- Plain visible thing + streamer name in a 22-27 s cut (guard 1029, Labrador 895).
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in title: 0. Held clips stay held. No new search phrases.
### APPLIED THIS HOUR
- 0 of 3 (no new posts). LEARNED.md unchanged (backup made). post.json does not exist, not touched.
### WATCHING
- Labrador is a question-style title ('Who Let ...') at 895: one data point, fits 'question only as occasional variation'. 'Then' bullet: still ONE contradiction (Loserfruit). No post in ~9 h: owner may want to check gates and the post queue (nothing changed by this run).
### BIGGER IDEAS
- Same: own-gameplay Cartel Heist vault and choice-comparison formats (need own footage).

## 2026-12-25 12:19 (learning loop, scheduled run: Chapter 3 / ending)
### DATA
- Competitors (6 short-filtered queries incl. 'hidden charges', <=180 s kept): Speed 'HULK-LIKE MONSTER' 5.2M (129 s), Trevor radio 4.8M (32 s), Lucia/Mandy 1.8M (82 s), Orca 1.4M (131 s), Trailer 3 ending 616k, Giorgio vs Dardan 594k, vault how-to 583k. Full per-video metadata was not read for this top 5.
- Contact sheets: Trevor radio = one plain boat drive with a minimap, nothing changes on screen; the hook is the title + a known voice on the radio. Orca = cutscene compilation that opens mid-attack on frame 1 and ends on shocked faces. Lucia/Mandy = own gameplay, question as title, a top text card on each step ('finds out' -> 'can meet' -> 'cannot shoot her') that keeps a stranger waiting for the outcome. Usable for us: open mid-action. The rest needs own gameplay. Downloads deleted.
- Ours (latest 5 posts): DarkViperAU Labrador 899 at 12 h (895 at 9 h), Babysitting guard 1029, ExtraEmily Tourist Trap 294, Loserfruit Lucia texts 165 (47 h). New: Joe Bartolozzi 'Island Dreams Reaction' (37 s, mission-first quoted title), under 1 h old, 28 views, not judged yet. No DE posted.jsonl.
- Holds: see 'rights.py holds' (nothing released by this run). Context gate: about 2-3 skips in 2 h (darkviperau). Top FAIL classes (all time): other/NSFW buttocks 272, title_mismatch 184, no_payoff 163.
### WHAT WORKS
- Plain visible thing + streamer name in a 22-27 s cut (guard 1029, Labrador 899).
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in title: 0 ('Island Dreams' is a mission title, counted with the rest). Held clips stay held. No new search phrases.
### APPLIED THIS HOUR
- 0 of 3 (the only new post is too young). LEARNED.md unchanged (backup made). post.json does not exist, not touched.
### WATCHING
- Island Dreams post: the game-first 'Mission Reaction: Name: quote' shape goes against the name-first rule; compare at 3 h+. 'Then' bullet: still ONE contradiction (Loserfruit).
### BIGGER IDEAS
- Step-by-step top text cards on a 'what if' clip (needs own gameplay footage).

## 2026-12-25 15:18 (learning loop, scheduled run: Chapter 3 / ending)
### DATA
- Competitors (5 ending/Chapter 3 queries + 'island dreams', <=180 s kept): Speed 'HULK-LIKE MONSTER' 5.2M (128 s), Trevor radio 4.8M (32 s), Lucia/Mandy 1.8M (81 s), Orca 1.4M (131 s), Jason 'REAL voice' 689k (27 s), Trailer 3 ending 616k, Giorgio vs Dardan 594k, vault how-to 584k.
- Contact sheets (first study): REAL voice = two characters standing and talking, two near-still shots; the hook is only the title's promise. Trailer 3 ending = official trailer footage, not usable. Giorgio vs Dardan = a top text card sets the question on frame 1, one labelled block per choice ('#1', '#2', '#3'), a card states the outcome before the end screen. Own footage or cutscenes only; nothing new for reaction clips. Downloads deleted.
- Ours: DarkViperAU guard 1029 (27 h), Labrador 905 (15 h), Joe Bartolozzi Island Dreams 395 (3.2 h, 7 likes), ExtraEmily 'Asks How She Was Supposed to Know' 379 (1.8 h), ExtraEmily floorboard 295 (25 h), DarkViperAU 'Pleads With a Tree' 0 (2.5 h). No DE posted.jsonl.
- Holds: 25 (nothing released by this run). Top FAIL classes (all time): other/NSFW buttocks 272, title_mismatch 184, no_payoff 163.
### WHAT WORKS
- Plain visible thing + streamer name in a 22-27 s cut (guard 1029, Labrador 905).
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in title: 0. Held clips stay held. No new search phrases.
### APPLIED THIS HOUR
- 0 of 3. LEARNED.md unchanged (backup made). post.json does not exist, not touched.
### WATCHING
- FIRST contradiction of the 'no Asks titles' bullet: ExtraEmily 'Asks How...' 379 at 1.8 h. Act only if a second run confirms (check it at 6 h+, or another Asks post).
- Island Dreams (mission-first quoted title) 395 at 3.2 h, level with Labrador's 403 at the same age: no evidence against name-first yet.
- 'Then' bullet: still ONE contradiction (Loserfruit).
### BIGGER IDEAS
- Labelled choice blocks with a top question card (needs own gameplay footage).

## 2026-12-25 19:32 (learning loop, scheduled run: Chapter 3 / ending)
### DATA
- Competitors (5 ending/Chapter 3 queries + 'pool boy', <=180 s kept): Speed 'HULK-LIKE MONSTER' 5.2M (129 s), Trevor radio 4.8M (32 s), Lucia/Mandy 1.8M (82 s), Orca 1.4M (131 s), 'Lucia calling out Jason' 846k (62 s), Jason 'REAL voice' 700k, Trailer 3 ending 616k, DarkViperAU Clips 'CJ Reference' 604k (32 s).
- Contact sheets (first study): CJ Reference = a train chase that ends on the FAILED screen, then about a third of the clip is the streamer laughing; title names a known older-GTA joke (usable for reaction clips). Vault how-to = own gameplay with map steps (needs own footage). 'Lucia calling out Jason' = one near-still walk with NPC dialogue for 62 s; hook is the title only (nothing to copy). Downloads deleted.
- Ours: DarkViperAU guard 1032 (31 h), Labrador 923 (19 h), Island Dreams 888 (7.4 h, 8 likes), ExtraEmily 'Asks How...' 718 (6 h), ExtraEmily floorboard 296 (30 h), DarkViperAU 'Pleads With a Tree' 0 (6.8 h). No DE posted.jsonl.
- Holds: 25 (14 marked suspected story spoiler; read only, nothing released). Context gate: no skips in the last 2 h. Top FAIL classes (all time): other/NSFW buttocks 272, title_mismatch 184, no_payoff 163.
### WHAT WORKS
- Plain visible thing + streamer name, 19-37 s (guard 1032, Labrador 923, Island Dreams 888).
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in title: 0 ('Island Dreams' is a mission title, counted with the rest). Held clips stay held. No new search phrases.
### APPLIED THIS HOUR
- 1 of 3: narrowed the 'no Asks titles' bullet (contradiction confirmed in a second run). post.json does not exist, not touched.
### WATCHING
- Island Dreams mission-first quoted title 888 at 7.4 h: first data point against name-first for mission clips; need a second.
- 'Then' bullet: still ONE contradiction (Loserfruit). 'Pleads With a Tree' 0 at 6.8 h: check once more before reading anything into it.
### BIGGER IDEAS
- Name a recognised older-GTA joke in the title when a fail matches it (one competitor data point so far).

## 2026-12-25 21:28 (learning loop, scheduled run: Chapter 3 / ending)
### DATA
- Competitors (5 ending/Chapter 3 queries + 'hidden charges', <=180 s kept): Speed 'HULK-LIKE MONSTER' 5.2M (129 s), Trevor radio 4.8M (32 s), Lucia-in-PRISON 1.95M (160 s), Lucia/Mandy 1.8M (82 s), Orca 1.4M (131 s), Jason 'REAL voice' 707k, Trailer 3 ending 616k, Giorgio vs Dardan 596k, vault how-to 585k. New high in list: 'Just One More Score' parody cartoon 405k (20 Dec, 95 s). Metadata read for 3 videos only.
- Contact sheets: Lucia-in-prison (20 Nov, 159 s, 20k likes) = own gameplay + cutscenes, question title, opens on the map screen, ends on Lucia's goodbye text. Parody = original animation. Neither usable for stream reactions. Third sheet (RedsDeadBaby) stopped: download too slow. Downloads deleted.
- Ours (no new post since ~13:00): DarkViperAU guard 1032 (33 h), Labrador 923 (21 h), Island Dreams 909 (9 h, 8 likes), ExtraEmily 'Asks How...' 858 (8 h), ExtraEmily floorboard 296 (31 h), Loserfruit Lucia texts 166 (56 h), DarkViperAU 'Pleads With a Tree' 0 (8.5 h). No DE posted.jsonl.
- Holds: ending/cutscene clips still held (read only, nothing released). Gate skips and FAIL classes not re-read this run.
### WHAT WORKS
- Plain visible thing + streamer name, 19-37 s (guard 1032, Labrador 923, Island Dreams 909).
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in title: 0. No new search phrases.
### APPLIED THIS HOUR
- 0 of 3 (no new posts). LEARNED.md unchanged (backup made). post.json does not exist, not touched.
### WATCHING
- 'Pleads With a Tree' still 0 at 8.5 h: nothing visible happens to name; if it stays 0 at 24 h, check whether the upload was blocked or limited.
- Island Dreams mission-first title 909: still one data point against name-first. 'Then' bullet: still ONE contradiction (Loserfruit).
- No new post in ~8 h (also seen this morning): owner may want to check the post queue.
### BIGGER IDEAS
- None new.

## 2026-12-26 00:18 (learning loop, scheduled run: Chapter 3 / ending)
### DATA
- Competitors (5 ending/Chapter 3 queries + 'heist planning', <=180 s kept): Speed 'HULK-LIKE MONSTER' 5.2M (128 s), Trevor radio 4.8M (32 s), Lucia/Mandy 1.8M (81 s), Jason 'REAL voice' 721k (27 s), Trailer 3 ending 616k (uploaded 28 Aug, outside the 19 Nov window), Giorgio vs Dardan 597k, vault how-to 586k, Clone Key how-to 377k, RedsDeadBaby cutscene 333k, heist planning guide 331k, Bryce 100% heist 288k.
- Contact sheets (360-720p, deleted after): Clone Key = own gameplay, car drive + map screens to a garage payoff; Bryce 100% heist = own gameplay with creator facecam top-left and a running timer; RedsDeadBaby = old-film footage against the ending scene. None gives a new lesson for stream reactions.
- Ours (no new post for ~11 h): Emiru 'You Okay?' 1195, DarkViperAU guard 1032, Loserfruit rifle 1019, Vanillamace Cop AI 989, Labrador 923, Island Dreams 921 (12 h), ExtraEmily 'Asks How...' 860, ExtraEmily floorboard 296, Loserfruit texts 166, Fuslie 3, DarkViperAU 'Pleads With a Tree' 0 (11.5 h). No DE posted.jsonl.
- Post queue: not stalled. publish-en-loop.log says the cap of 3 for this quota day is reached; next reset Sat 09:00 CET.
- Holds: see 'rights.py holds' (read only, nothing released). Top FAIL classes (all time): other/NSFW buttocks 272, title_mismatch 184, no_payoff 163. Context gate: recent skips include menu/barbershop talk and 'nothing happens' walks (correct refusals).
### WHAT WORKS
- Plain visible thing + streamer name, 19-37 s (1.2k, 1.0k, 1.0k).
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in title: 0. Held clips stay held. No new search phrases.
### APPLIED THIS HOUR
- 0 of 3 (no new posts). LEARNED.md unchanged (backup made). post.json does not exist, not touched.
### WATCHING
- 'Pleads With a Tree' 0 at 11.5 h: nothing visible to name (already covered by the weird_world bullet); check once at 24 h for a blocked or limited upload.
- Island Dreams mission-first title 921: still one data point against name-first. 'Then' bullet: still ONE contradiction.
- Earlier "no new post" notes are explained by the daily cap, not a fault.
### BIGGER IDEAS
- None new.

## 2026-12-26 03:18 (learning loop, scheduled run: Chapter 3 / ending)
### DATA
- Competitors (5 ending/Chapter 3 queries + 'island dreams' and 'heist planning', <=180 s kept): Speed 'HULK-LIKE MONSTER' 5.2M (129 s), Trevor radio 4.8M (32 s), Lucia/Mandy 1.9M (82 s), Orca 1.4M (131 s), Jason 'REAL voice' 735k (28 s), Trailer 3 ending 616k (old upload), CJ reference 604k, Giorgio vs Dardan 598k, vault how-to 587k, scuba treasure how-to 498k, money method 471k. Metadata read for 3 videos only.
- Contact sheets (deleted video files after): 'Return to Mandy' (399k, 56 s) = own gameplay, opens on the house at night, walks through the empty flat. Scuba treasure (498k, 76 s) = own gameplay how-to, title card first, map screen mid-way. Free Car + Garage (258k, 77 s) = own gameplay guide, 'DON'T MISS THIS' tag, ends driving the car away. All need our own gameplay; no new lesson for stream reactions.
- Ours (no new post since 25 Dec ~13:00): Emiru Cooties 1258, Emiru 'You Okay?' 1185, side-on car 1195, DarkViperAU guard 1032, Loserfruit rifle 1019, Vanillamace 989, Labrador 923, Island Dreams 921 (15 h), ExtraEmily 'Asks How...' 860, CohhCarnage 448, ExtraEmily floorboard 296, Loserfruit texts 166, Fuslie 3, Loserfruit backup 2, DarkViperAU 'Pleads With a Tree' 0 (14.5 h). No DE posted.jsonl.
- Holds (read only, nothing released): 25 held, 11 for cutscene, 14 with ending/finale/cartel in the hold line. Top FAIL classes: other/NSFW buttocks 272, title_mismatch 184, no_payoff 163. Context gate: recent skips are talk or walking with no clear event.
### WHAT WORKS
- Plain visible thing + streamer name, 19-37 s (about 1.0-1.3k).
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in title: 0. No new search phrases.
### APPLIED THIS HOUR
- 0 of 3 (no new posts, views flat). LEARNED.md unchanged (backup made). post.json does not exist, not touched.
### WATCHING
- 'Pleads With a Tree' 0 at 14.5 h: check once at 24 h for a blocked or limited upload.
- Island Dreams mission-first title 921: still one data point against name-first. 'Then' bullet: still ONE contradiction.
### BIGGER IDEAS
- None new.

## 2026-12-26 06:19 (learning loop, scheduled run: Chapter 3 / ending)
### DATA
- Competitors (5 ending/Chapter 3 queries + 'vault', <=180 s): Speed 'HULK-LIKE MONSTER' 5.2M (129 s), Trevor radio 4.8M (32 s), Lucia/Mandy 1.85M (82 s), Orca 1.4M (131 s), Jason 'REAL voice' 747k (28 s), Trailer 3 ending 616k, Giorgio vs Dardan 599k, vault how-to 587k. Full per-video metadata not read this run.
- Contact sheets (first study, downloads deleted): DarkViperAU Clips 'freedom of choice' 105k (47 s) = opens on a wrecked car at a pond, streamer abandons Jason and drives off, the game answers with an angry text ("why did you ditch me"): a choice with a visible consequence, usable for stream reactions. DarkViperAU Clips 'CAMEO' 146k (39 s) = spoiler-warning card first, cutscene, switches to full-screen facecam at the reaction and ends on the streamer laughing. xQc radio host 382k (104 s) = plain driving with map screens; the hook is the audio and the title.
- Ours (no new post for ~17 h): Emiru interest-free 1260, Emiru Cooties 1258, side-on car 1195, Emiru 'You Okay?' 1183, DarkViperAU guard 1032, Loserfruit rifle 1019, Vanillamace 989, Labrador 925, Island Dreams 921 (18 h), ExtraEmily 'Asks How...' 860, SUV ramp 249, DarkViperAU 'Pleads With a Tree' 0 (17.5 h). One Fuslie lookup failed (skipped). No DE posted.jsonl.
- Holds (read only, nothing released): 25 held; 11 for cutscene, 14 with ending/finale/cartel in the hold line; 1 clear left this week. Top FAIL classes: other/NSFW buttocks 272, title_mismatch 184, no_payoff 163. Gate skips: recent ones include xQc bank/corridor walks and Loserfruit driving.
### WHAT WORKS
- Plain visible thing + streamer name, 22-37 s (1.0-1.3k).
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in title: 0. No new mission names or search phrases.
### APPLIED THIS HOUR
- 0 of 3 (no new posts, views flat). LEARNED.md unchanged (backup made). post.json does not exist, not touched.
### WATCHING
- 'Pleads With a Tree' 0 at 17.5 h: check once after 24 h for a blocked or limited upload.
- Island Dreams mission-first title 921: still one data point against name-first. 'Then' bullet: still ONE contradiction.
### BIGGER IDEAS
- Cut to full-screen facecam for the reaction beat (seen on the CAMEO clip, one data point).
- A "streamer chooses, game answers (text / result screen)" moment type for the context gate (one data point).

## 2026-12-26 09:19 (learning loop, scheduled run: Chapter 3 / ending)
### DATA
- Competitors (5 ending/Chapter 3 queries + 'hidden charges', <=180 s): Speed 'HULK-LIKE MONSTER' 5.2M (129 s), Trevor radio 4.8M (32 s), Lucia/Mandy 1.85M (82 s), Jason 'REAL voice' 756k (28 s), Trailer 3 ending 617k, Giorgio vs Dardan 599k, vault how-to 588k, money method 471k. Metadata read for 3 videos only.
- Contact sheets (first study, deleted after): Giorgio vs Dardan (116 s) = own gameplay, question text on frame 1, numbered choices, answer card at the end. Vault how-to (133 s) = own gameplay with map screens. Good/bad ending (98 s) = cutscene montage, creator facecam at the end. All need own gameplay or cutscene footage; nothing new for stream reactions.
- Ours (no new post for ~20 h; newest 20): Emiru interest-free 1260, Emiru Cooties 1260, side-on car 1195, Emiru 'You Okay?' 1185, DarkViperAU guard 1032, Loserfruit rifle 1019, Labrador 1008 (33 h, 11 likes), Vanillamace 989, Island Dreams 931, ExtraEmily 'Asks How...' 867, Loserfruit flip 795, CohhCarnage 448, floorboard 296, Loserfruit texts 167, 'Pleads With a Tree' 0 (20.6 h). One Fuslie lookup failed. No DE posted.jsonl.
- Holds (read only, nothing released): 'rights.py holds' lists cutscene/ending holds as before. REJECTIONS classes and gate skips not re-read this run.
### WHAT WORKS
- Plain visible thing + streamer name, 22-37 s (0.9-1.3k).
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in title: 0. Best competitor ending Shorts show every choice with a question up front; needs own gameplay. No new search phrases.
### APPLIED THIS HOUR
- 0 of 3 (no new posts, views flat). LEARNED.md unchanged (backup made). post.json does not exist, not touched.
### WATCHING
- 'Pleads With a Tree' 0 at 20.6 h: check once after 24 h for a blocked or limited upload.
- Island Dreams mission-first title 931: still one data point against name-first. 'Then' bullet: still ONE contradiction.
- Daily cap reset was 09:00 CET today; if the next run still sees no new post, check the post queue (publish loop log was not at output/live/publish-en-loop.log this run).
### BIGGER IDEAS
- None new.

## 2026-12-26 12:19 (learning loop, scheduled run: Chapter 3 / ending)
### DATA
- Competitors (5 ending/Chapter 3 queries + 'vault', <=180 s): Speed 'HULK-LIKE MONSTER' 5.2M (129 s), Trevor radio 4.8M (32 s), Lucia/Mandy 1.85M (82 s), Orca 1.4M (131 s), Jason 'REAL voice' 763k (28 s), Trailer 3 ending 617k, Giorgio vs Dardan 600k, vault how-to 589k, money method 471k. Per-video metadata (yt-dlp -j) not read this run.
- Contact sheets (first study, deleted after): Kordell confronts Raul 241k (160 s) = cutscene only, no streamer; nothing usable. 'DarkViperAU Reference in GTA 6?!' 179k (38 s) = opens on a blurred pause menu, in-game phone comments about the streamer, cuts to full-screen facecam for the reaction, ends on them laughing with chat.
- Ours (newest posts): Emiru interest-free / Cooties ~1.26k, side-on car 1195, DarkViperAU guard 1032, Loserfruit rifle 1019, Labrador 1010, Joe Bartolozzi Island Dreams 937 (24 h), ExtraEmily 'Asks How...' 869, floorboard 296, Loserfruit texts 167, Fuslie 3, 'Pleads With a Tree' 0 (23.6 h), Tiger 4 (0.3 h, too new). No DE posted.jsonl.
- Holds (read only, nothing released): 25 held; 11 for cutscene, 14 with ending/finale/cartel in the hold line.
- Gate skips: newest entries are bank/corridor walks and driving (xQc, Loserfruit). Top FAIL classes: other/NSFW buttocks 272, title_mismatch 184, no_payoff 163.
### WHAT WORKS
- Plain visible thing + streamer name, 22-37 s (about 0.9-1.3k).
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in title: none among the newest posts. No new mission names or search phrases.
### APPLIED THIS HOUR
- 0 of 3 (one new post, still too new). LEARNED.md unchanged. post.json does not exist, not touched.
### WATCHING
- 'Pleads With a Tree' 0 at 23.6 h; public metadata still loads. Owner could check Studio for a limit or block.
- Island Dreams mission-first title 937: still one data point against name-first. 'Then' bullet: still ONE contradiction.
- Post queue is moving again (Tiger clip posted around 12:00).
### BIGGER IDEAS
- Full-screen facecam on the reaction beat: second sighting (CAMEO, Reference), both from DarkViperAU Clips, so one channel only.

## 2026-12-26 15:35 (learning loop, scheduled run: Chapter 3 / ending)
### DATA
- Competitors (5 ending/Chapter 3 queries + 'vault', <=180 s): Trevor radio 4.8M (32 s), 'Lucia left in PRISON' 1.95M (160 s), steroids comparison 1.89M (138 s), Lucia/Mandy 1.86M (82 s), Orca 1.4M (131 s), Jason 'REAL voice' 769k (28 s), Trailer 3 ending 617k, Giorgio vs Dardan 601k, vault how-to 589k. Per-video metadata (yt-dlp -j) not read this run.
- Contact sheets: the three made this run (prison, Mandy, steroids) had all been studied before, so nothing new was learned from them; downloads deleted.
- Ours (newest 30 posts): Emiru interest-free / Cooties 1260, carmen reptile 1234, DarkViperAU chopper 1219, side-on car 1195, Emiru 'You Okay?' 1187, DarkViperAU Labrador 1011, Island Dreams 942 (27.5 h), ExtraEmily 'Asks How...' 872, Tiger 144 (3.5 h), Sweet Anita 'Couldn't Believe This' 40 (2.8 h), Emiru seaplane 1 (0.7 h), 'Pleads With a Tree' 0 (26.8 h). One Fuslie lookup failed.
- Holds (read only, nothing released): 'rights.py holds' lists cutscene and ending/spoiler holds, as before. No DE posted.jsonl. Top FAIL classes: other/NSFW 272, title_mismatch 184, no_payoff 163. Newest gate skip: Loserfruit calm driving.
- Network was slow while the live pipeline downloaded; I stopped one stuck lookup of my own.
### WHAT WORKS
- Plain visible thing + streamer name, 23-37 s (0.9-1.3k).
### CHAPTER 3 / ENDING
- Our posts with ending / Cartel Heist / Chapter 3 in title: none among the newest 30. Top ending/choice Shorts need own gameplay. No new mission names or search phrases.
### APPLIED THIS HOUR
- 0 of 3 (the data shows no new weakness that LEARNED.md does not already cover). LEARNED.md unchanged (backup made). post.json does not exist, not touched.
### WATCHING
- 'Pleads With a Tree' 0 after 24 h: owner could check Studio for a limit or block.
- A 'Couldn't Believe This' title shipped on 26 Dec although LEARNED.md says never to title with only the reaction; compare its views at 24 h.
- Island Dreams mission-first title 942: still one data point against name-first. 'Then' bullet: still ONE contradiction.
### BIGGER IDEAS
- Reject "couldn't/can't believe" titles deterministically in the title code, since the written rule alone did not stop one.

## 2026-12-26 22:55 (learning loop, scheduled run: Chapter 3 / ending) - NO DATA
### DATA
- Nothing usable collected. The Mac was on battery (16% at 22:31) and in Maintenance Sleep, so commands stalled for up to an hour. Competitor searches (two attempts) returned 0 lines; our post views, holds, FAIL reasons and gate skips did not come back. No contact sheets.
### WHAT WORKS
- Not re-checked. See the 15:35 entry.
### CHAPTER 3 / ENDING
- Not checked.
### APPLIED THIS HOUR
- Nothing. LEARNED.md and post.json not touched.
### WATCHING
- Unchanged from 15:35.
- Plug in the Mac: the live pipeline cannot run while it sleeps. A yt-dlp group from another session (started about 2 h before 22:15) was also hanging; left alone.
### BIGGER IDEAS
- Give the loop's lookups a hard wall-clock limit (--socket-timeout did not stop the hangs).
- Late correction (same run): the holds, FAIL-reason and gate-skip output did arrive afterwards. 'rights.py holds' printed 76 lines, 15 matching ending/finale/cartel. Top FAIL classes unchanged (other/NSFW 272, title_mismatch 184, no_payoff 163). All 30 view lookups timed out, so there are still no view numbers or competitor data.

## 2026-12-26 18:23 to 2026-12-27 00:00 (learning loop, scheduled run: Chapter 3 / ending; very slow run)
### DATA
- Competitors (5 ending/Chapter 3 queries + 'vault', <=180 s, searched 20:14-23:26): Trevor radio 4.8M (32 s), steroids comparison 1.89M (138 s), Lucia/Mandy 1.86M (82 s), GTA 5 protagonists mentioned 1.74M (108 s), Orca 1.4M (131 s), Jason 'REAL voice' 788k (28 s), Trailer 3 ending 617k, vault how-to 591k, money method 472k, welcome-back cutscene after beating the game 468k (151 s), Jason visits Mandy after the story 427k (109 s).
- Not done this run: per-video metadata and contact sheets (lookups took hours).
- Ours (last 24 posted.jsonl rows, repeats included): side-on car 1195, DarkViperAU guard 1035, Loserfruit rifle 1018, Labrador 1011, Island Dreams 940 (35.5 h), ExtraEmily 'Asks How...' 873, floorboard 296, Tiger 183, Loserfruit texts 167, Sweet Anita 'Couldn't Believe This' 91 (11 h), Emiru seaplane 48 (9 h), Fuslie 3, 'Pleads With a Tree' 0 (35 h). No DE posted.jsonl.
- Holds (read only, nothing released): 25 held, 1 clear left this week. Gate skips: corridor and driving moments (Loserfruit, xQc). Top FAIL classes: other/NSFW 272, title_mismatch 184, no_payoff 163.
### WHAT WORKS
- Plain visible thing + streamer name, 22-37 s (0.9-1.2k).
### CHAPTER 3 / ENDING
- None of the newest posts looked at has ending / Cartel Heist / Chapter 3 in the title. Post-story videos (welcome-back cutscene, visiting Mandy after finishing) now draw 400k+; possible search phrase: 'after finishing story'.
### APPLIED THIS HOUR
- 0 of 3 (no new weakness that LEARNED.md does not already cover). LEARNED.md unchanged (backup made). post.json does not exist, not touched.
### WATCHING
- The run took about 5.5 h instead of under 10 min: yt-dlp lookups crawled or timed out, while a plain request to youtube.com answered in 0.14 s. Many of the pipeline's yt-dlp section downloads were running at once (possibly stuck), and the Mac may also have slept. Nothing was killed. Owner should check this.
- Newest post looked at was about 9 h old at lookup: check the post queue if the next run still sees none newer.
- 'Pleads With a Tree' 0 at 35 h: owner could check Studio for a limit or block.
- 'Couldn't Believe This' title 91 at 11 h, against 0.9-1.2k for visible-thing titles; the existing rule covers it.
- Island Dreams mission-first title 940: still one data point against name-first. 'Then' bullet: still ONE contradiction.
### BIGGER IDEAS
- Reject "couldn't/can't believe" titles in the title code.
- Give pipeline download calls a hard overall time limit so hung yt-dlp processes cannot pile up.
- Process check at the end of this run: 25 yt-dlp processes running (includes any wrapper matches), several more than 5 days old, so hung downloads are piling up.

## 2026-12-27 00:17 to 02:33 (learning loop, scheduled run: Chapter 3 / ending) - NO VIEW DATA
### DATA
- All 6 competitor searches returned 0 lines and all 30 view lookups failed, despite hard per-call time limits. No contact sheets. The run took over 2 h, so the Mac very likely slept during it.
- Battery: 5% at 00:17, 3% at 02:32, not charging.
- Local only: newest posted rows end with Sweet Anita (Breakfast Run) and Emiru seaplane. Holds (read only, nothing released): 'rights.py holds' 76 lines, 15 matching ending/finale/cartel. Top FAIL classes: other/NSFW 272, title_mismatch 184, no_payoff 163, layout 82. Recent gate skips: xQc and Loserfruit driving / corridor / yard moments.
### WHAT WORKS
- Not re-checked. See the 26 Dec 18:23 entry.
### CHAPTER 3 / ENDING
- Not checked.
### APPLIED THIS HOUR
- 0 of 3. LEARNED.md unchanged (backup made). post.json does not exist, not touched.
### WATCHING
- Unchanged.
- Plug in the Mac. It is about to shut down, which stops the live pipeline.
- 50 processes matched 'yt-dlp' at 02:32 (includes wrapper matches). Nothing was killed. Owner should check for hung downloads.
### BIGGER IDEAS
- None new.

## 2026-12-27 08:04 (learning loop, scheduled run: Chapter 3 / ending; view data back)
### DATA
- Competitors (5 ending/Chapter 3 queries + 'vault', <=180 s): Speed 'HULK-LIKE MONSTER' 5.2M (129 s), Trevor radio 4.8M (32 s), steroids comparison 1.89M (138 s), Lucia/Mandy 1.86M (82 s), Jason 'REAL voice' 816k (28 s), Trailer 3 ending 617k, Giorgio vs Dardan 605k, vault how-to 593k, money method 472k, welcome-back cutscene 468k (151 s), 'This Cutscene During the Ending Looked FAMILIAR' 342k (135 s), Chapter 3 bank heist 100% 289k (164 s). Per-video metadata not read (lookups take about 2 min each).
- Contact sheets (first study, downloads deleted): welcome-back = opens on the STORY COMPLETE card, then plain cutscene, no voice-over text; the card and title are the hook. Ending-cutscene comparison = game footage cut against an old film it quotes; needs outside film footage, not usable. Chapter 3 heist = small creator facecam top left over gameplay, mid-action first frame, on-screen money counter and timer, walks through steps to 'Alarm Disabled'; pacing lesson usable (visible goal and counter), format needs own gameplay.
- Ours (14 newest looked up): side-on car 1195, Emiru 'You Okay?' 1187, DarkViperAU guard 1036, Labrador 1018, Island Dreams 1009 (~44 h), ExtraEmily 'Asks How...' 1003, floorboard 297, Tiger 202, Loserfruit texts 167, Sweet Anita 'Couldn't Believe This' 124 (~19 h), Emiru seaplane 48 (~17 h), Loserfruit wreck 2, 'Pleads With a Tree' 0 (~43 h). Cooties 1261. No DE posted.jsonl.
- Holds (read only, nothing released): 25 held, 15 lines match ending/finale/cartel. Top FAIL classes: other/NSFW 272, title_mismatch 184, no_payoff 163. Gate skips: corridor and driving moments.
### WHAT WORKS
- Plain visible thing + streamer name, 19-37 s (about 1.0-1.3k).
### CHAPTER 3 / ENDING
- None of the newest posts has ending / Cartel Heist / Chapter 3 in the title. Strong ones are own-gameplay how-to, comparison or full cutscenes. No new mission names.
### APPLIED THIS HOUR
- 0 of 3 (nothing new that LEARNED.md does not cover). LEARNED.md unchanged (backup made). post.json does not exist, not touched.
### WATCHING
- No new post in about 17 h (last: Emiru seaplane, 26 Dec afternoon). publish.py is running; cause not checked further. Owner should look at the queue.
- Mac was at 2-7% battery but charging at about 07:55. 23 yt-dlp processes still running; nothing killed.
- 'Pleads With a Tree' 0 after 43 h: check Studio for a limit or block.
- 'Then' bullet: still ONE contradiction. Island Dreams mission-first title: still one data point against name-first.
### BIGGER IDEAS
- Reject "couldn't/can't believe" titles in the title code.
- Give pipeline download calls a hard overall time limit.

## 2026-12-27 08:05 (learning loop, scheduled run: Chapter 3 / ending; follows the 08:04 run)
### DATA
- Competitor and our-view data reused from the 08:04 entry (one minute old), not re-collected. No new contact sheets.
- Top-five metadata, skipped at 08:04 (from 2 of the queries): HULK monster 5.24M, 28k likes, 2.3k comments, 128 s; Trevor radio 4.83M, 52k likes, 32 s; Lucia-in-prison choice 1.95M, 20k likes, 6.6k comments, 159 s; Lucia finds out about Mandy 1.86M, 81 s; Giorgio vs Dardan choice 605k, 116 s.
- No post since Emiru seaplane, about 17 h ago.
### WHAT WORKS
- Unchanged: plain visible thing + streamer name, 19-37 s.
### CHAPTER 3 / ENDING
- "What if / choice" videos draw far more comments (6.6k on the prison one); they need own gameplay. No new search phrases.
### APPLIED THIS HOUR
- 0 of 3. LEARNED.md not touched (so no new backup). post.json does not exist, not touched.
### WATCHING
- Posting gap of about 17 h: owner should check the queue.
- Battery 8%, charging.
### BIGGER IDEAS
- None new.

## 2026-12-27 09:56 (learning loop, scheduled run: Chapter 3 / ending) - NO NEW DATA
### DATA
- 6 competitor searches returned 0 lines (100 s limit each); one retry also timed out (45 s). No view lookups or contact sheets. Last good data: the 08:04 entry.
- posted.jsonl last changed 26 Dec 14:52; newest post is still Emiru seaplane.
- Battery 13% and discharging, 17 min estimated. 30 processes matched 'yt-dlp'; nothing killed.
### WHAT WORKS
- Not re-checked. See 08:04.
### CHAPTER 3 / ENDING
- Not checked. No new search phrases.
### APPLIED THIS HOUR
- 0 of 3. LEARNED.md not touched. post.json does not exist, not touched.
### WATCHING
- Plug in the Mac: it was about to run out of power, which stops the live pipeline.
- No new post for about 19 h: check the queue.
### BIGGER IDEAS
- Give pipeline yt-dlp calls a hard overall time limit.

## 2026-12-27 12:39 (learning loop, scheduled run: Chapter 3 / ending) - NO NEW DATA, BATTERY NEARLY EMPTY
### DATA
- Mac at 1% on Battery Power (13% at 09:56). Run cut short to avoid dying mid-write.
- 5 competitor searches were started; output files still empty when checked. No view lookups, contact sheets or rights-holds check.
- posted.jsonl last changed 26 Dec 14:52; newest post is Emiru seaplane. output/youtube/de/posted.jsonl does not exist.
### WHAT WORKS
- Not re-checked. Last good data: 27 Dec 08:04.
### CHAPTER 3 / ENDING
- Not checked.
### APPLIED THIS HOUR
- 0 of 3. LEARNED.md not touched. post.json does not exist, not touched.
### WATCHING
- PLUG IN THE MAC NOW: the live pipeline and these runs stop when it dies.
- No new post in posted.jsonl since 26 Dec: check the queue once powered.
### BIGGER IDEAS
- None new.

## 2026-12-27 15:15 (learning loop, scheduled run: Chapter 3 / ending; view data back, charging)
### DATA
- Competitors (6 queries incl. breakfast run, <=180 s): Speed 'HULK-LIKE MONSTER' 5.2M (129 s), Trevor radio 4.8M (32 s), Lucia-in-prison choice 1.95M, Lucia/Mandy 1.87M, Jason 'REAL voice' 834k (28 s), Trailer 3 ending 618k, Giorgio vs Dardan 607k, vault how-to 595k, money method 473k, 'Run Away With Me' race 445k (77 s), parody 425k, xQc radio 383k (104 s), 'looked FAMILIAR' ending cutscene 343k. Full per-video metadata not fetched.
- Contact sheets (deleted after): money method = own gameplay loop with map screens; xQc radio = one continuous drive, small facecam and chat, only the audio carries it (backs the TV/radio bullet); Run Away With Me = race to the club set to a licensed song (download partly corrupt, first half seen; music makes it unsafe to copy).
- Ours (age, views): side-on car 99 h 1195, 'You Okay?' 123 h 1187, guard 75 h 1036, rifle 122 h 1018, Labrador 63 h 1018, Island Dreams 51 h 1012, 'Asks How...' 50 h 1008, Cop AI 123 h 989, Scooter Woman 2.4 h 388, floorboard 299, Tiger 27 h 221, Sweet Anita 'Couldn't Believe This' 27 h 171, Lucia texts 167, Seaplane 25 h 48, Loserfruit 'Got Your Back' 1 h 5, Fuslie 'Vicki' 99 h 3, 'Pleads With a Tree' 51 h 0, Emiru 'Couldn't Believe This' 1.7 h 0.
- Holds (read only, nothing released): 76 output lines, 15 match ending/finale/cartel. Top FAIL classes: other/NSFW 272, title_mismatch 184, no_payoff 163, layout 82. Recent gate skips: NSFW-adjacent bedroom/shop, no face, police chase/cabin moments.
### WHAT WORKS
- Plain visible thing + streamer name, 19-37 s: eight posts at 989-1195.
### CHAPTER 3 / ENDING
- None of our newest 18 titles is ending or Cartel Heist. The strong competitor ones remain own-gameplay how-to, choice or cutscene videos. No new search phrases.
### APPLIED THIS HOUR
- 0 of 3. LEARNED.md unchanged: the data repeats bullets already there. post.json does not exist, not touched.
### WATCHING
- Three posts went out about 1-2.4 h before this run, so the earlier posting gap has ended.
- Two "Couldn't Believe This" titles posted against the LEARNED.md AVOID bullet: the title code does not enforce it.
- 'Pleads With a Tree' 0 after 51 h and Fuslie 3 after 99 h: check Studio for a limit or block.
- 31 processes matched 'yt-dlp' at run start; nothing killed.
### BIGGER IDEAS
- Reject "couldn't/can't believe" titles in the title code (repeat).

## 2026-12-27 18:20 (learning loop, scheduled run: Chapter 3 / ending)
### DATA
- Competitors (6 queries incl. breakfast run): Trevor radio 4.8M (32 s), Lucia/Mandy 1.87M (81 s), 'All 5 Endings Explained' 1.80M (197 s, over the limit), 'gta 5 protagonists mentioned' 1.74M (107 s), CaseOh sees Niko 1.03M (184 s), Jason escape ending 811k (239 s). Metadata read for Trevor (52k likes, 2.0k comments), Mandy, protagonists (30k likes), Jason 'REAL voice' 842k (27 s, 20 Dec), Asmongold reviews 5.3M.
- Contact sheets (deleted after): protagonists = one static parked truck for 107 s, the audio carries it all; Jason voice = two plain dialogue scenes with subtitles, the audio trick is the hook. Neither has a face or a cut hook. Title states the hidden thing to listen for; fits our radio/TV bullet, format needs own footage.
- Ours (age, views): Cohh 149 h 449, Cop AI 126 h 989, 'You Okay?' 126 h 1187, rifle 125 h 1018, side-on car 102 h 1195, guard 78 h 1036, floorboard 299, Labrador 66 h 1018, Island Dreams 54 h 1012, 'Asks How...' 53 h 1008, Tiger 30 h 224, Sweet Anita 'Couldn't Believe' 30 h 191, Seaplane 27 h 47, Scooter Woman 5.3 h 771, Loserfruit 'Got Your Back' 4 h 5, Emiru 'Couldn't Believe' 4.7 h 0, 'Pleads With a Tree' 54 h 0, Fuslie 3, Loserfruit wreck 150 h no count returned.
- Holds (read only): 76 output lines, 15 match ending/finale/cartel. Top FAIL classes unchanged (other/NSFW 272, title_mismatch 184, no_payoff 163). Gate is still refusing moments in the last hour (cutscene talk, calm driving).
### WHAT WORKS
- Plain visible thing + streamer name, 19-37 s (about 1.0-1.2k; Scooter Woman 771 already at 5 h).
### CHAPTER 3 / ENDING
- Long ending explainers and full cutscenes lead; none fit a stream-reaction clip as is. No new search phrases.
### APPLIED THIS HOUR
- 0 of 3. LEARNED.md not touched (data repeats existing bullets). post.json does not exist, not touched.
### WATCHING
- 'Couldn't Believe This' (0 at 4.7 h) again supports the AVOID bullet; the title code does not enforce it.
- No new post for about 4 h.
- 31 processes matched yt-dlp at run start; the few ages sampled later were under 1 s. Nothing killed.
### BIGGER IDEAS
- Reject "couldn't/can't believe" titles in the title code (repeat).

## 2026-12-27 21:23 (learning loop, scheduled run: Chapter 3 / ending)
### DATA
- Competitors (7 queries incl. heist planning and the end of the road, <=180 s): Speed 'HULK-LIKE MONSTER' 5.2M (129 s), Trevor radio 4.8M (32 s), Lucia/Mandy 1.87M, protagonists mentioned 1.74M, Jason 'REAL voice' 853k, Trailer 3 ending 618k, Giorgio vs Dardan 609k, vault how-to 596k, money method 473k, Bryce Cartel Heist 289k.
- Contact sheets (deleted after): Trailer 3 ending, Giorgio vs Dardan, vault how-to. All three had been studied before (picked before checking the log), so no new lesson.
- Ours (age, views): side-on car 105 h 1195, 'You Okay?' 129 h 1187, rifle 128 h 1018, guard 81 h 1036, Labrador 69 h 1019, Island Dreams 57 h 1013, 'Asks How...' 56 h 1009, Scooter Woman 8 h 887, floorboard 299, Tiger 33 h 240, Sweet Anita 'Couldn't Believe' 33 h 210, Seaplane 31 h 47, Loserfruit 'Got Your Back' 7 h 9, Emiru 'Couldn't Believe' 8 h 0, 'Pleads With a Tree' 57 h 0.
- Gate skips (recent): calm driving/boat rides, cutscene talk, menus, one talk-type skip. Top FAIL classes: other/NSFW 272, title_mismatch 184, no_payoff 163.
### WHAT WORKS
- Plain visible thing + streamer name, 19-37 s (1.0-1.3k).
### CHAPTER 3 / ENDING
- Ending and heist leaders are still own-gameplay guides, choice comparisons or cutscenes. No new search phrases.
- Posted ending/heist clips among the newest 30: none. Holds: see 18:20 entry (read only, nothing released).
### APPLIED THIS HOUR
- 0 of 3. LEARNED.md unchanged. output/live/post.json does not exist; not created.
### WATCHING
- Emiru 'Couldn't Believe This' still 0 at 8 h: the AVOID bullet holds; the title code does not enforce it.
- No new post for about 7 h: check the queue.
### BIGGER IDEAS
- Reject "couldn't/can't believe" titles in the title code (repeat).

## 2026-12-28 12:06 (learning loop, scheduled run: Chapter 3 / ending) - NO NEW DATA, MAC SLEEPING ON BATTERY
### DATA
- Run started 10:34. Competitor searches (6) and view lookups (18, then a retry with a short keep-awake) returned nothing. The sleep log shows Maintenance Sleep on battery during the run; battery 96%; discharging. No contact sheets.
- Local only: newest post is 27 Dec 14:13 loserfruit. Holds (read only, nothing released): 18 held lines listed by rights.py. Top FAIL classes: other/NSFW 272, title_mismatch 184, no_payoff 163, layout 82. Recent gate skips: calm boat ride, impounded car.
### WHAT WORKS
- Not re-checked. Last good data: 27 Dec 21:23.
### CHAPTER 3 / ENDING
- Not checked. No new search phrases.
### APPLIED THIS HOUR
- 0 of 3. LEARNED.md not touched. output/live/post.json does not exist; not created.
### WATCHING
- Plug in the Mac and keep it awake: sleep stalls downloads, and probably the live pipeline too.
- 34 processes matched 'yt-dlp' at the end; many Twitch VOD ones are days old (up to 7). Nothing of the pipeline's was killed.
### BIGGER IDEAS
- Give pipeline yt-dlp calls a hard overall time limit (repeat).

## 2026-12-28 13:25 (learning loop, scheduled 12:07 run) - NO NEW DATA AGAIN, MAC SLEEPING ON BATTERY
### DATA
- Competitor searches (7) returned nothing by 13:52; the Mac slept on battery (95%) for long stretches. Stopped them. No contact sheets, no view lookups.
- Local only: newest post seen in posted.jsonl is DarkViperAU "Insists He Can Park Wherever He Wants". Holds read only (55 lines of rights.py output), nothing released.
### WHAT WORKS
- Not re-checked. Last good data: 27 Dec 21:23.
### CHAPTER 3 / ENDING
- Not checked. No new search phrases.
### APPLIED THIS HOUR
- 0 of 3. LEARNED.md not touched. output/live/post.json does not exist; not created.
### WATCHING
- Second run in a row without data: plug in the Mac and keep it awake.
- 34 processes matched 'yt-dlp' at run start; none of the pipeline's were killed.
### BIGGER IDEAS
- Give pipeline yt-dlp calls a hard overall time limit (repeat).

## 2026-12-28 16:00 (learning loop, scheduled 15:07 run: Chapter 3 / ending) - data is back, on battery
### DATA
- Competitors (7 queries, <=180 s): Speed 'HULK-LIKE MONSTER' 5.2M (129 s), Trevor radio 4.8M (32 s), Lucia/Mandy 1.88M, Rosebud/orca 1.41M (131 s), Jason 'REAL voice' 899k, Trailer 3 ending 618k, Giorgio vs Dardan 614k, vault how-to 600k, Bryce 100% Cartel Heist 290k. Upload dates and full metadata not re-checked this run.
- Contact sheets (deleted after): Skull Mask how-to (86 s, 65k): the mask fills the first frame, then map and steps. Lucia/Andy after the ending (94 s, 104k): one unbroken bike ride, a text card in frame 1 gives the premise. Vault practice guide (60 s, 165k): map marker first, then the task. All own gameplay; the usable lesson (show the named thing in frame 1) is already covered.
- Ours (age, views): 'Literally Fine' 172 h 1278, side-on car 123 h 1195, 'You Okay?' 147 h 1187, guard 100 h 1038, Labrador 88 h 1028, rifle 147 h 1018, Island Dreams 76 h 1016, 'Asks How...' 75 h 1012, Scooter Woman 27 h 894, Sweet Anita 'Couldn't Believe' 51 h 315, Park Wherever 3 h 304, floorboard 303, Tiger 52 h 290, Loserfruit 'Got Your Back' 26 h 9, Fuslie 3, Emiru 'Couldn't Believe' 27 h 0, 'Pleads With a Tree' 75 h 0. No DE results in the newest 22.
- Holds (read only, nothing released): 11 lines of rights.py output mention ending/finale/cartel. Top FAIL classes: other/NSFW 272, title_mismatch 184, no_payoff 163, layout 82. Gate skips: slow boat ride, impounded car, no face.
### WHAT WORKS
- Plain visible thing or own quoted line + streamer name, 19-37 s (about 1.0-1.3k).
### CHAPTER 3 / ENDING
- New: 'Emiru Talks Down a Guard in GTA 6 The Cartel Heist' posted today 14:54, under 1 h old, not counted yet. Compare it next runs.
- Leaders are still own-gameplay guides, choice comparisons and cutscenes. No new search phrases.
### APPLIED THIS HOUR
- 0 of 3. LEARNED.md unchanged: the data matches existing bullets. output/live/post.json does not exist; not created.
### WATCHING
- Emiru 'Couldn't Believe This' still 0 at 27 h: the AVOID bullet holds; the title code does not enforce it.
- Three posts at 0-9 views ('Pleads With a Tree', Fuslie, 'Got Your Back'): check Studio for a limit.
- Mac was on battery (93%); searches took minutes. Plug it in and keep it awake.
### BIGGER IDEAS
- Reject "couldn't/can't believe" titles in the title code (repeat).

## 2026-12-28 18:20 (learning loop, scheduled 18:14 run: Chapter 3 / ending) - PARTIAL, on battery 35%
### DATA
- Competitors: only the Cartel Heist side returned (<=180 s, upload dates not checked): Gamers Heroes 'You Don't Need Yasmani - How To Rob Bank Vaults' 600k (133 s), Bryce '100% The $10,000,000 Heist (And Save Nicole)' 290k, Abyss Breakdown cutscene 'Kordell confronts Raul' 258k, Jay Dunna 'PERFECTLY Open the Vault' 219k, TyphoonX safe practice guide 165k. The four ending / Chapter 3 queries returned nothing. No full metadata, no contact sheets.
- Our views: not fetched (all lookups timed out). Newest posts include 'Emiru Talks Down a Guard in GTA 6 The Cartel Heist' and DarkViperAU 'Insists He Can Park Wherever He Wants'. No DE posted file.
- Read only: 11 lines of rights.py holds mention ending/finale/cartel (nothing released). Top FAIL classes: other 273, title_mismatch 184, no_payoff 163, layout 82. Newest gate skips are ohnepixel/xQc VOD stories.
### WHAT WORKS
- Not re-checked. Last view data: 16:00 entry.
### CHAPTER 3 / ENDING
- Heist how-to (vault, 100%, save Nicole) still leads; needs our own gameplay. No new search phrases.
### APPLIED THIS HOUR
- 0 of 3. LEARNED.md not touched. output/live/post.json does not exist; not created.
### WATCHING
- Plug in the Mac: 35%, about 1 h left. The pipeline stops if it runs out.
- Compare views of the Cartel Heist post next run.
### BIGGER IDEAS
- Give pipeline yt-dlp calls a hard overall time limit (repeat).

## 2026-12-28 21:20 (learning loop, scheduled run: Chapter 3 / ending) - PARTIAL, battery 6% and discharging
### DATA
- Competitors (7 queries, <=180 s, upload dates and full metadata not checked): Trevor radio 4.84M (32 s), Lucia finds out about Mandy 1.88M (82 s), GTA 5 protagonists 1.74M, Jason 'REAL voice' 910k (28 s), Trailer 3 ending 618k, Giorgio vs Dardan all choices 615k (116 s), vault how-to 601k, scuba treasure how-to 522k (76 s), Bryce 100% Cartel Heist 290k, ending cutscene 'looked FAMILIAR' 349k. No contact sheets (battery).
- Our views: all 22 lookups timed out. Gate skips: xQc, ohnepixel and fuslie VOD stories.
- Holds (read only, nothing released): 9 lines of rights.py output mention ending/finale/cartel. Top FAIL classes: other 273, title_mismatch 184, no_payoff 163, layout 82.
### WHAT WORKS
- Not re-checked. Last view data: 28 Dec 16:00 entry.
### CHAPTER 3 / ENDING
- Leaders are still choice comparisons, how-tos and cutscenes (own gameplay). No new search phrases.
### APPLIED THIS HOUR
- 0 of 3. LEARNED.md not touched. output/live/post.json does not exist; not created.
### WATCHING
- PLUG IN THE MAC: about 10 minutes of battery left at 21:2x. The whole pipeline stops when it dies.
- Cartel Heist post views still not compared.
### BIGGER IDEAS
- Give pipeline yt-dlp calls a hard overall time limit (repeat).

## 2026-12-29 00:30 (learning loop, scheduled run: Chapter 3 / ending) - data is back, on AC (80%)
### DATA
- Competitors (5 queries, <=180 s; no separate mission query): Speed 'HULK-LIKE MONSTER' 5.25M (128 s, 19 Nov), Trevor radio 4.84M (32 s, 19 Nov), Mandy 1.88M (81 s, 23 Nov), Jason 'REAL voice' 916k (27 s, 20 Dec). 'Lucia Gets NERVOUS' 2.49M is a 2025 upload, excluded.
- Contact sheets (deleted after): Jason voice: static two-shot dialogue with subtitles, the title carries the hook. Trevor radio: calm boat ride, the payoff is all audio (a known character on the radio). Mandy: frame 1 text card states the what-if, more cards guide the run. All own gameplay.
- Ours (views, age): 'Literally Fine' 1278 (180 h), side-on car 1197, 'You Okay?' 1187, guard 1041, Labrador 1029, Island Dreams 1020, rifle 1018, 'Asks How...' 1018, cop AI 991, Scooter Woman 896 (35 h), Park Wherever 576 (11 h), Emiru Cartel Heist 553 (9 h), crouch 449, Sweet Anita 'Couldn't Believe' 330, floorboard 307, Tiger 290, Loserfruit texts 167, C4 81 (under 1 h), seaplane 47 (57 h), 'Got Your Back' 9, Fuslie 3, Emiru 'Couldn't Believe' 0 (35 h), 'Pleads With a Tree' 0 (84 h). DE results not checked (no de folder).
- Holds (read only, nothing released): 8 lines of rights.py holds mention ending/finale/cartel. Top FAIL classes: other 273, title_mismatch 184, no_payoff 163, layout 82. Latest gate skips: xQc, ohnepixel, fuslie VOD stories.
### WHAT WORKS
- Plain visible thing or own quoted line + streamer name, 19-37 s (about 1.0-1.3k).
### CHAPTER 3 / ENDING
- Cartel Heist post 553 at 9 h: on pace, compare again at 24 h+. The rest of the leaders are how-tos, choice comparisons and cutscenes (own gameplay). No new search phrases.
### APPLIED THIS HOUR
- 0 of 3. LEARNED.md not touched: the data matches existing bullets. output/live/post.json does not exist; not created.
### WATCHING
- Posts stuck at 0-9 views ('Couldn't Believe', 'Pleads With a Tree', Fuslie, 'Got Your Back'): check Studio for a limit.
- Single-video lookups took 3+ minutes each today; searches were fast. Earlier "timed out" runs may only have been impatient.
### BIGGER IDEAS
- Reject "couldn't/can't believe" titles in the title code (repeat).
- For view checks, use yt-dlp -j in the background and wait 4 min.

## 2026-12-29 04:16 (learning loop, scheduled 03:07 run: Chapter 3 / ending) - NO NEW DATA, battery 23% and discharging
### DATA
- Competitors: 6 search queries (incl. Breakfast Run) returned nothing in over 25 min; 5 single-video view lookups also returned nothing. youtube.com answered curl in 0.3 s, so the hang is inside yt-dlp (its processes used about 0.5 s CPU in 31 min). Load about 9. My own hung lookups were stopped.
- Ours: views not fetched. Newest posts include C4 Despawned, Cartel Heist guard, Park Wherever. Last figures: 00:30 entry.
- Holds (read only, nothing released): 7 lines of rights.py holds mention ending/finale/cartel. Newest gate skips are DarkViperAU live moments.
### WHAT WORKS
- Not re-checked.
### CHAPTER 3 / ENDING
- Not re-checked. No new search phrases.
### APPLIED THIS HOUR
- 0 of 3. LEARNED.md not touched. output/live/post.json does not exist; not created.
### WATCHING
- PLUG IN THE MAC (battery 23%). The pipeline stops when it dies.
- Cartel Heist post views still to compare at 24 h+.
- Several pipeline yt-dlp downloads (360p sections) have been running for 1 to 8 days: hung, left alone.
### BIGGER IDEAS
- Give pipeline yt-dlp calls a hard overall time limit (repeat, now with hung processes days old).

## 2026-12-29 09:56 (learning loop, scheduled 06:07 run started 08:57: Chapter 3 / ending) - NO NEW DATA, battery 15% and discharging
### DATA
- Competitors: 6 search queries (incl. Breakfast Run) returned nothing in about an hour. No metadata, no contact sheets.
- Ours: 22 view lookups returned nothing. Newest posts: DarkViperAU 'Thinks His C4 Despawned', Emiru 'Talks Down a Guard' (Cartel Heist). Last figures: 00:30 entry.
- Holds (read only, nothing released): 6 lines of rights.py holds mention ending/finale/cartel. Top FAIL classes: other 273, title_mismatch 184, no_payoff 163, layout 82. Newest gate skips are DarkViperAU moments.
### WHAT WORKS
- Not re-checked.
### CHAPTER 3 / ENDING
- Not re-checked. No new search phrases.
### APPLIED THIS HOUR
- 0 of 3. LEARNED.md not touched. output/live/post.json does not exist; not created.
### WATCHING
- PLUG IN THE MAC (battery 15%). The pipeline stops when it dies.
- Cartel Heist post views still to compare at 24 h+.
- Second run in a row with no data.
### BIGGER IDEAS
- Give yt-dlp calls a hard overall time limit (repeat).

## 2026-12-29 12:28 (learning loop, scheduled 09:07 run started 10:43) - data is back, battery 12% and discharging
### DATA
- Competitors (6 queries incl. Breakfast Run, <=180 s; upload dates and full metadata not checked): Trevor radio 4.85M (32 s), Lucia finds out about Mandy 1.89M (82 s), Jason 'REAL voice' 934k (28 s), Giorgio vs Dardan all choices 619k (116 s), Trailer 3 ending 619k, vault how-to 604k, $500k/h money method 475k, Cartel Heist 100% guide 291k. No contact sheets (battery).
- Ours (8 newest): Scooter Woman 1018, Park Wherever 682 (was 576), Cartel Heist guard 636 (was 553), Sweet Anita 'Couldn't Believe' 338, C4 144 (was 81), seaplane 47, 'Got Your Back' 9, Emiru 'Couldn't Believe' 0. Older posts, DE and VI channels not checked.
- Holds (read only, nothing released): 6 lines of rights.py holds mention ending/finale/cartel. Newest gate skips are DarkViperAU live and VOD moments. REJECTIONS/POSTMORTEM not re-read.
### WHAT WORKS
- Named visible thing or action + streamer name, about 25 s (about 0.6-1.0k).
### CHAPTER 3 / ENDING
- Cartel Heist post 636: mid-field, below the best plain-mishap posts. One post only. Leaders are still choice comparisons, how-tos and cutscenes (own gameplay). No new search phrases.
### APPLIED THIS HOUR
- 0 of 3. LEARNED.md not touched: the data matches existing bullets. output/live/post.json does not exist; not created.
### WATCHING
- PLUG IN THE MAC (battery 12%). The pipeline stops when it dies.
- yt-dlp works but is very slow (searches and view lookups took many minutes). The empty 04:16 and 09:56 runs were probably this, not a block.
### BIGGER IDEAS
- Reject "couldn't/can't believe" titles in the title code (repeat).

## 2026-12-29 16:2x (learning loop, scheduled 15:07 run started 16:16: Chapter 3 / ending) - battery 3% and discharging
### DATA
- Competitors (6 queries incl. Breakfast Run, <=180 s; upload dates and full metadata not checked, no contact sheets): iShowSpeed monster 5.25M (129 s), Trevor radio 4.85M (32 s), Jason left in prison what-if 1.95M, Lucia finds out about Mandy 1.89M, Jason 'REAL voice' 941k, Giorgio vs Dardan all choices 621k, Trailer 3 ending 619k, vault how-to 605k, welcome-back cutscene after finishing the game 469k, Cartel Heist 100% guide 291k.
- Ours, 10 newest (views, age; arrived after the entry was written): Scooter Woman 1016 (52 h), Park Wherever 735 (27 h), Cartel Heist guard 659 (26 h), Sweet Anita 'Couldn't Believe' 338, Emiru bombs/helicopter 322 (4 h), C4 144 (17 h), seaplane 47, 'Got Your Back' 9, Emiru 'Couldn't Believe' 0 (51 h), DarkViperAU 'Couldn't Believe' 0 (3 h). Cartel Heist at 26 h is mid-field. DE and VI channels not checked.
- Holds (read only, nothing released): 6 lines of rights.py holds mention ending/finale/cartel. Top FAIL classes: other 273, title_mismatch 184, no_payoff 163, layout 82. Newest gate skips are DarkViperAU live and VOD moments.
### WHAT WORKS
- No change from the 12:28 entry.
### CHAPTER 3 / ENDING
- Leaders are still choice comparisons, how-tos and cutscenes (own gameplay). No new search phrases.
### APPLIED THIS HOUR
- 0 of 3. LEARNED.md not touched. output/live/post.json does not exist; not created.
### WATCHING
- PLUG IN THE MAC NOW (battery 3%). The pipeline stops when it dies.
- Newest post is 'DarkViperAU Couldn't Believe This', the title shape LEARNED.md already says to avoid. posted.jsonl marks recent uploads processing "timeout": check Studio.
### BIGGER IDEAS
- Reject "couldn't/can't believe" titles in the title code (repeat).

## 2026-12-29 18:49 (learning loop, scheduled 18:07 run: Chapter 3 / ending) - battery 2% and discharging
### DATA
- Competitors (6 queries incl. Heist Planning, <=180 s; upload dates and full metadata not checked, no contact sheets): Trevor radio 4.85M (32 s), Lucia finds out about Mandy 1.89M (82 s), Jason 'REAL voice' 944k (28 s), Giorgio vs Dardan all choices 621k, Trailer 3 ending 619k, $500k/h money method 475k, heist planning how-to 347k, $10M heist 100% 291k, free car + garage before finishing Chapter 3 260k.
- Ours (views): Park Wherever 741, Cartel Heist guard 672, Emiru bombs/helicopter 322, C4 136, 'Got Your Back' 9, DarkViperAU 'Couldn't Believe' 0. DE and VI channels not checked.
- Holds (read only, nothing released): 6 lines of rights.py holds mention ending/finale/cartel. Top FAIL classes: other 273, title_mismatch 184, no_payoff 163, layout 82. Newest gate skips are DarkViperAU live and VOD moments.
### WHAT WORKS
- No change from the 12:28 entry.
### CHAPTER 3 / ENDING
- Cartel Heist post mid-to-high among the newest posts. Leaders are still choice comparisons and how-tos (own gameplay). No new search phrases.
### APPLIED THIS HOUR
- 0 of 3. LEARNED.md not touched. output/live/post.json does not exist; not created.
### WATCHING
- PLUG IN THE MAC NOW (battery 2%, about 6 minutes). The pipeline stops when it dies.
- 'DarkViperAU Couldn't Believe This' still at 0: the title shape LEARNED.md says to avoid.
### BIGGER IDEAS
- Reject "couldn't/can't believe" titles in the title code (repeat).

## 2026-12-29 21:30 (learning loop, scheduled run: Chapter 3 / ending) - on AC again, battery 27% and charging
### DATA
- Competitors (6 queries incl. Heist Planning, <=180 s; upload dates and full metadata not checked, no contact sheets): iShowSpeed monster 5.25M (129 s), Trevor radio 4.85M (32 s), Lucia finds out about Mandy 1.89M (82 s), Jason 'REAL voice' 949k (28 s), Lucia performance award 746k, Giorgio vs Dardan all choices 622k, Trailer 3 ending 619k.
- Ours (views): Park Wherever 754, Cartel Heist guard 673, Emiru bombs/helicopter 401 (was 322), C4 136, 'Got Your Back' 9, DarkViperAU 'Couldn't Believe' 0. Older posts and VI not checked; no DE posted.jsonl found.
- Holds (read only, nothing released): 6 lines of rights.py holds mention ending/finale/cartel. REJECTIONS/POSTMORTEM/skips not re-read.
### WHAT WORKS
- Named visible thing or action + streamer name (about 0.4-0.75k on the newest posts).
### CHAPTER 3 / ENDING
- One Cartel Heist post at 673, among our better recent ones. Leaders are choice comparisons, cutscenes and streamer finds. No new search phrases.
### APPLIED THIS HOUR
- 0 of 3. LEARNED.md not touched: data matches existing bullets. output/live/post.json does not exist; not created.
### WATCHING
- Power is back; keep the Mac plugged in.
- 'DarkViperAU Couldn't Believe This' still at 0, as the AVOID bullet predicts.
- Six yt-dlp searches in parallel hit a 300 s limit and returned nothing; one alone took 162 s. Run fewer at once with a 500 s limit.
### BIGGER IDEAS
- Reject "couldn't/can't believe" titles in the title code (repeat).

## 2026-12-30 00:19 (learning loop, scheduled run: Chapter 3 / ending) - on AC, battery 100%
### DATA
- Competitors (6 queries incl. Pool Boy, <=180 s; upload dates and full metadata not checked): iShowSpeed monster 5.25M (129 s), Trevor radio 4.85M (32 s), Lucia finds out about Mandy 1.89M (82 s), GTA 5 protagonists 1.74M, Orca reaction 1.42M, Jason 'REAL voice' 954k (28 s), Giorgio vs Dardan 624k, Trailer 3 ending 620k, vault how-to 607k. No contact sheets: the top ones are already studied or are own-gameplay / parody.
- Ours (views, age): Couldn't Believe (DarkViperAU) 0 (11 h), Emiru bombs/helicopter 401 (12 h), C4 136 (24 h), Cartel Heist guard 673 (33 h), Park Wherever 758 (35 h), Scooter Woman 1016 (59 h), Tiger 290 (84 h), ExtraEmily 'How She Was Supposed to Know' 1020, Island Dreams reaction (Joe Bartolozzi) 1022 (108 h), Labrador 1029 (120 h), 'Got Your Back' 9, Emiru 'Couldn't Believe' 0, tree plea 0. DE and VI channels not checked.
- Holds (read only, nothing released): 5 lines of rights.py holds mention ending/finale/cartel. Top FAIL classes: other 273, title_mismatch 184, no_payoff 163, layout 82. Newest gate skips are DarkViperAU live and VOD moments. POSTMORTEM not re-read.
### WHAT WORKS
- Streamer name + a concrete visible thing or action, 19-37 s (about 0.7-1.0k at 35 h+). Vague titles sit at 0.
### CHAPTER 3 / ENDING
- One Cartel Heist post at 673, a bit below our best plain mishaps (about 1.0k). Leaders are still choice comparisons and how-tos (own gameplay). No new search phrases.
### APPLIED THIS HOUR
- 0 of 3. LEARNED.md not touched: data matches existing bullets. output/live/post.json does not exist; not created.
### WATCHING
- Mission-name search titles: Island Dreams reaction 1022, one post; compare the next ones before writing a bullet.
- 'Couldn't Believe' titles are still being posted (DarkViperAU, 0 views).
### BIGGER IDEAS
- Reject "couldn't/can't believe" titles in the title code (repeat).

## 2026-12-30 03:19 (learning loop, scheduled run: Chapter 3 / ending) - on AC, battery 100%
### DATA
- Competitors (6 queries incl. Hidden Charges, <=180 s; upload dates, full metadata and contact sheets skipped): iShowSpeed monster 5.25M (129 s), Trevor radio 4.85M (32 s), Lucia finds out about Mandy 1.89M (82 s), Jason 'REAL voice' 960k (28 s), Giorgio vs Dardan 625k, Trailer 3 ending 620k, vault how-to 607k.
- Ours (8 newest, views): Emiru 'Jason in the Car!' police car heist 243 (3 h), DarkViperAU 'Couldn't Believe' 0 (14 h), Emiru bombs/helicopter 423, C4 136, Cartel Heist guard 681, Park Wherever 772, 'Got Your Back' 9, Emiru 'Couldn't Believe' 0. DE and VI channels not checked.
- Holds (read only, nothing released): 6 lines of rights.py holds mention ending/finale/cartel. Newest gate skips are cinna VOD moments. REJECTIONS/POSTMORTEM not re-read.
### WHAT WORKS
- Unchanged: streamer name + a concrete visible thing or action, about 25 s. Both 'Couldn't Believe' posts sit at 0.
### CHAPTER 3 / ENDING
- One Cartel Heist post at 681, close behind our best plain mishaps. Leaders are choice comparisons, how-tos and streamer finds. No new search phrases.
### APPLIED THIS HOUR
- 0 of 3. LEARNED.md not touched: data matches existing bullets. output/live/post.json does not exist; not created.
### WATCHING
- Mission-name search titles (Island Dreams reaction 1022): still one post.
### BIGGER IDEAS
- Reject "couldn't/can't believe" titles in the title code (repeat).

## 2026-12-30 06:18 (learning loop, scheduled run: Chapter 3 / ending) - on AC, battery 100%
### DATA
- Competitors (6 queries incl. Safe Word, <=180 s; upload dates and full metadata not checked): iShowSpeed monster 5.25M (129 s), Trevor radio 4.85M (32 s), Jason left in prison what-if 1.95M (160 s), Lucia finds out about Mandy 1.89M (82 s), Jason 'REAL voice' 965k (28 s), Giorgio vs Dardan 626k, Trailer 3 ending 620k, vault how-to 608k, $500k/h money method 476k, Lucia Spanish insult 431k (44 s).
- Contact sheets (deleted after): prison what-if opens on the map with the mission marker and ends on Lucia's readable goodbye text; money method is in-scene steps plus map; Spanish insult is one unbroken walk-and-talk with subtitles. All own gameplay; the usable point (end on a readable in-game payoff) is already covered by the result-screen bullet.
- Ours (views, upload date): Emiru police car heist 254 (29 Dec), Emiru bombs/helicopter 426, DarkViperAU 'Couldn't Believe' 0 (29 Dec), C4 139, Park Wherever 778, Cartel Heist guard 699, Scooter Woman 1016, Tiger 290, Sweet Anita 'Couldn't Believe' Breakfast Run 340 (43 s), Seaplane 46, Emiru 'Couldn't Believe' 0, 'Got Your Back' 9. No DE posted.jsonl found; VI not checked.
- Holds (read only, nothing released): 4 lines of rights.py holds mention ending/finale/cartel. Top FAIL classes include layout 82, menu_screen 67, spoiler 55, nsfw 50. Newest gate skips are DarkViperAU and cinna moments.
### WHAT WORKS
- Unchanged: streamer name + a concrete visible thing or action, about 25 s.
### CHAPTER 3 / ENDING
- Cartel Heist guard post 699, close behind our best mishaps. Leaders are own-gameplay choices and how-tos. No new search phrases.
### APPLIED THIS HOUR
- 0 of 3. LEARNED.md not touched: data matches existing bullets. output/live/post.json does not exist; not created.
### WATCHING
- Sweet Anita 'Couldn't Believe' with a mission name got 340; the other two such titles got 0. Still below named-thing titles, so the AVOID bullet stays.
### BIGGER IDEAS
- Reject "couldn't/can't believe" titles in the title code (repeat).

## 2026-12-30 09:19 (learning loop, scheduled run: Chapter 3 / ending) - on AC, battery 100%
### DATA
- Competitors (6 queries incl. Run Away With Me, <=180 s; all finished in about 1 min): iShowSpeed monster 5.25M (129 s), Trevor radio 4.86M (32 s), Lucia finds out about Mandy 1.90M (82 s), Jason 'REAL voice' 969k (28 s), Giorgio vs Dardan 627k, Trailer 3 ending 620k, vault how-to 609k.
- Contact sheets (deleted after): welcome-back cutscene after the game (469k, 151 s, 22 Nov) opens on the readable STORY COMPLETE screen; ending film-reference (357k, 135 s, 16 Dec) cuts the game ending against old film scenes under a "did you know" hook; Run Away With Me race (460k, 77 s, 22 Nov) is a music drive with a dead "thanks for watching" tail. All need own gameplay or other footage.
- Ours (views, age): Emiru police car heist 404 (9 h), DarkViperAU 'Couldn't Believe' 0 (20 h), Emiru bombs/helicopter 430 (21 h), C4 139 (33 h), Cartel Heist guard 713 (42 h), Park Wherever 783 (44 h), Scooter Woman 1016, ExtraEmily 'How She Was Supposed to Know' 1023, Island Dreams reaction 1022, Labrador 1029, 'Got Your Back' 9, Emiru 'Couldn't Believe' 0, tree plea 0. DE and VI not checked.
- Holds (read only, nothing released): 4 lines of rights.py holds mention ending/finale/cartel. Top FAIL classes: other 274, title_mismatch 184, no_payoff 163, layout 82. Newest gate skips are DarkViperAU and cinna moments. POSTMORTEM not re-read.
### WHAT WORKS
- Unchanged: streamer name + a concrete visible thing or action, 19-37 s (about 0.7-1.0k at 40 h+).
### CHAPTER 3 / ENDING
- One Chapter 3 post in the newest set (Cartel Heist guard 713), a bit below our best mishaps; no ending post. Leaders are own-gameplay cutscenes, choices and how-tos. No new search phrases.
### APPLIED THIS HOUR
- 0 of 3. LEARNED.md not touched: data matches existing bullets. output/live/post.json does not exist; not created.
### WATCHING
- Mission-name search titles (Island Dreams reaction 1022): still one post.
### BIGGER IDEAS
- Reject "couldn't/can't believe" titles in the title code (repeat).

## 2026-12-30 12:18 (learning loop, scheduled run: Chapter 3 / ending) - on battery, 92%
### DATA
- Competitors (6 queries incl. Heist Planning, <=180 s): iShowSpeed monster 5.25M (129 s), Trevor radio 4.86M (32 s), Lucia finds out about Mandy 1.90M (82 s), GTA 5 protagonists 1.74M, Jason 'REAL voice' 972k (28 s), Giorgio vs Dardan 628k, Trailer 3 ending 620k, vault how-to 610k. Full metadata not fetched.
- Contact sheets (deleted after): "Don't Finish Chapter 3 Until You Get This Free Car" (260k, 77 s, 21 Nov): driving shot, 'DON'T MISS THIS' label, then each step to the garage and a drive away. "100% the $10M Heist" (291k, 164 s, 22 Nov): gameplay with a small reaction face in the corner and a run timer. "Shoot Giorgio vs Spare Him, all 4 outcomes" (197k, 129 s, 21 Nov): finale cutscenes only. All need own gameplay.
- Ours (views, age): Emiru police car heist 427 (12 h), DarkViperAU 'Couldn't Believe' 0 (23 h), Emiru bombs/helicopter 436 (24 h), C4 139 (36 h), Cartel Heist guard 714 (45 h), Park Wherever 785 (47 h), 'Got Your Back' 9, Emiru 'Couldn't Believe' 0, Scooter Woman 1016 (71 h), Seaplane 46, Sweet Anita Breakfast Run 343, Tiger 290, ExtraEmily Tourist Trap 1023 (119 h), tree plea 0. Orca Plan post under 1 h, not counted. DE and VI not checked.
- Holds (read only, nothing released): 4 lines of rights.py holds mention ending/finale/cartel. Top FAIL classes: other 274, title_mismatch 184, no_payoff 163, layout 82. Newest gate skips are DarkViperAU and cinna moments. POSTMORTEM not re-read.
### WHAT WORKS
- Unchanged: streamer name + a concrete visible thing or action, 19-26 s (about 0.4-1.0k).
### CHAPTER 3 / ENDING
- Counted apart: one Chapter 3 finale post (Cartel Heist guard 714), no ending post; the rest of the newest set tops out at 1023. Leaders are how-tos and outcome comparisons (own gameplay). No new search phrases.
### APPLIED THIS HOUR
- 0 of 3. LEARNED.md not touched: data matches existing bullets. output/live/post.json does not exist; not created.
### WATCHING
- The Mac is on battery again; plug it in so the loops keep running.
### BIGGER IDEAS
- Reject "couldn't/can't believe" titles in the title code (repeat).

## 2026-12-30 15:2x (learning loop, scheduled run: Chapter 3 / ending) - on battery, 32%
### DATA
- Competitors (6 queries incl. What Comes Around, <=180 s): iShowSpeed monster 5.25M (129 s), Trevor radio 4.86M (32 s), Lucia finds out about Mandy 1.90M (82 s), Jason 'REAL voice' 975k (28 s), Giorgio vs Dardan 629k, Trailer 3 ending 620k, money method 476k, clone key how-to 388k. Full metadata not fetched.
- Contact sheets (deleted after): NickEh30 'finally got his karma in GTA 6 ending' (121k, 60 s, 30 Nov) is a stream reaction: full-screen ending cutscene with a small shocked facecam on the left throughout; Lucia Tells Andy (109k, 94 s) is one bike ride with a text hook on the first frame; Kordell confronts Raul (272k, 160 s) is a raw cutscene. Only the first fits our stream clips, and ending clips stay held.
- Ours (views, age): CohhCarnage dog 510 (2 h), Emiru container crash 372 (1 h), Orca Plan 0 (3 h), Emiru police car heist 537 (15 h), DarkViperAU 'Couldn't Believe' 0 (25 h), Emiru bombs 445, C4 139, Cartel Heist guard 723 (48 h), Park Wherever 800, Scooter Woman 1016, Labrador 1029, Babysitting guard 1046 (146 h), Island Dreams 1022, ExtraEmily 1023, 'Got Your Back' 9, Emiru 'Couldn't Believe' 1, tree plea 0. DE and VI not checked.
- Holds (read only, nothing released): 4 lines of rights.py holds mention ending/finale/cartel. Top FAIL classes: other 274, title_mismatch 184, no_payoff 163, layout 82. Newest gate skips: DarkViperAU and cinna. POSTMORTEM not re-read.
### WHAT WORKS
- Unchanged: streamer name + a concrete visible thing, own-words lines ('Jason in the Car!', 'We're Friendly'), about 19-32 s.
### CHAPTER 3 / ENDING
- Counted apart: one Cartel Heist post (723), no ending post; our best plain posts reach about 1.0k. No new search phrases.
### APPLIED THIS HOUR
- 0 of 3. LEARNED.md not touched: data matches existing bullets. output/live/post.json does not exist; not created.
### WATCHING
- Battery 32% and discharging (about 2 h left at 15:2x): the loops stop if the Mac is not plugged in.
- Newest recorded live clip file is from 04:14 today; live.py is running, so this may just be quiet streams. Check next run.
### BIGGER IDEAS
- Source of the flat 'Couldn't Believe This' titles: fallback_title() in pipeline/titler.py:325. Better: drop or hold the clip when no verified title exists, or build the fallback from the gate's visible 'beat'. Posts with it got 0, 0, 1 (one with a mission name got 343).

## 2026-12-30 18:2x (learning loop, scheduled run: Chapter 3 / ending) - on AC, battery 36% charging
### DATA
- Competitors (6 queries incl. Security Expert, <=180 s; upload dates checked only for the 3 sheeted): iShowSpeed monster 5.25M (129 s), Trevor radio 4.86M (32 s), Lucia finds out about Mandy 1.90M (82 s), Jason 'REAL voice' 979k (28 s), Giorgio vs Dardan 630k, Trailer 3 ending 620k, vault how-to 611k, Manni L Perez award 747k (Security Expert query, not gameplay).
- Contact sheets (deleted after): perfect vault how-to (229k, 163 s, 27 Nov) ends on a run timer and $10M counter; Finding Felipe (135k, 124 s, 22 Nov) is a raw walk-and-talk cutscene; Return to Raul's hideout after the ending (120k, 100 s, 4 Dec) opens on the map, searches rooms and ends on a subscribe card. All own gameplay; nothing new for stream clips.
- Ours (views, age): CohhCarnage dog "We're Friendly" 899 (6 h), Emiru container crash 705 (5 h), Orca Plan 0 (6 h), Emiru 'Jason in the Car!' 617 (18 h), DarkViperAU 'Couldn't Believe' 0 (29 h), Emiru bombs 448, C4 139 (42 h), Cartel Heist guard 726 (51 h), Park Wherever 800, Scooter Woman 1016, Labrador 1029 (138 h), Island Dreams 1022, ExtraEmily 1024, 'Got Your Back' 9, Emiru 'Couldn't Believe' 1, Tree plea 0. DE and VI not checked.
- Holds (read only, nothing released): 4 lines of rights.py holds mention ending/finale/cartel. Top FAIL classes: other 274, title_mismatch 184, no_payoff 163, layout 82. POSTMORTEM unchanged since last read.
### WHAT WORKS
- Streamer name + own-words line or visible mishap, 25-32 s: the two newest (dog quote, container crash) are our fastest starters today.
### CHAPTER 3 / ENDING
- Counted apart: one Cartel Heist post (726), no ending post. Leaders are how-tos and cutscenes (own gameplay). No new search phrases.
### APPLIED THIS HOUR
- 0 of 3. LEARNED.md not touched: data matches existing bullets. output/live/post.json does not exist; not created.
### WATCHING
- Power is back (AC). Live clip files newer than 29 Dec 00:55: 22.
- 'Orca Plan' title names no visible event and has 0 views at 6 h; fits the existing AVOID bullets.
### BIGGER IDEAS
- fallback_title() in pipeline/titler.py still produces 'Couldn't Believe This' titles; drop or hold the clip instead.

## 2026-12-30 21:2x (learning loop, scheduled run: Chapter 3 / ending) - on AC, battery 100%
### DATA
- Competitors (6 queries incl. Pool Boy, <=180 s): iShowSpeed monster 5.25M (129 s), Trevor radio 4.86M (32 s), Lucia finds out about Mandy 1.90M (82 s), Rosebud orca 1.43M (131 s), Manni L Perez award 1.30M (not gameplay), Jason 'REAL voice' 983k (28 s), 'devs knew we'd try this' 705k (65 s), Giorgio vs Dardan 632k. Full metadata fetched for one video only.
- Contact sheet (deleted after): 'GTA 6 developers just knew we'd try this..' (705k, 65 s, 19 Nov): own gameplay, no facecam; a text line on the first frame says what to do ('when you go to Mandy's to collect rent'), then 2 more short lines as she goes to the bathroom and he follows and knocks. Only one new video studied (the other top ones are in earlier entries). Needs own gameplay.
- Ours (views, age): CohhCarnage dog 921 (9 h), Emiru container crash 879 (8 h), Orca Plan 0 (9 h), Emiru 'Jason in the Car!' 676 (21 h), DarkViperAU 'Couldn't Believe' 0 (32 h), Emiru bombs ~450, C4 139 (45 h), Cartel Heist guard 730 (54 h), Park Wherever 800, Scooter Woman 1016, Emiru 'Couldn't Believe' 1, 'Got Your Back' 9. No DE posted.jsonl.
- Holds (read only, nothing released): 4 lines of rights.py holds mention ending/finale/cartel. Top FAIL classes: other 274, title_mismatch 184, no_payoff 163, layout 82. POSTMORTEM-LOG last changed 29 Nov.
### WHAT WORKS
- Unchanged: streamer name + own-words line or visible mishap, 25-32 s (dog quote 921, container crash 879 in under 10 h).
### CHAPTER 3 / ENDING
- Counted apart: one Cartel Heist post (730), no ending post. No new search phrases.
### APPLIED THIS HOUR
- 0 of 3. LEARNED.md not touched: data matches existing bullets. output/live/post.json does not exist; not created.
### WATCHING
- live.py, the publisher and the watchdog are running; watched streamers show as off and no live/ clip file is newer than 12:00 today. Publisher: daily cap of 3 reached, next reset Thu 09:00 CET.
### BIGGER IDEAS
- fallback_title() in pipeline/titler.py still produces 'Couldn't Believe This' titles; drop or hold the clip instead.

## 2026-12-31 00:2x (learning loop, scheduled run: Chapter 3 / ending) - on AC, battery 100%
### DATA
- Competitors (7 queries incl. Hidden Charges and Island Dreams, <=180 s): iShowSpeed monster 5.25M (129 s), Trevor radio 4.86M (32 s), Lucia finds out about Mandy 1.90M (82 s), Jason 'REAL voice' 987k (28 s), Giorgio vs Dardan 634k, Trailer 3 ending 621k, vault how-to 612k, Scuba treasure 534k. Upload dates and full metadata not checked.
- Contact sheets: none new; the leaders checked against the log were already studied or listed earlier.
- Ours (views): CohhCarnage dog 922, Emiru container crash 881, Orca Plan 0, Emiru 'Jason in the Car!' 687, DarkViperAU 'Couldn't Believe' 0, Emiru bombs 461, C4 139, Cartel Heist guard 731, Park Wherever 800, Scooter Woman 1016, Sweet Anita 'Couldn't Believe' 346, Emiru 'Couldn't Believe' 1, 'Got Your Back' 10, Tree plea 0. DE and VI not checked.
- Holds (read only, nothing released): 4 lines of rights.py holds mention ending/finale/cartel. FAIL reasons and gate skips not re-read this run.
### WHAT WORKS
- Unchanged: streamer name + own-words line or visible mishap, 25-32 s.
### CHAPTER 3 / ENDING
- Counted apart: one Cartel Heist post (731), no ending post. No new search phrases.
### APPLIED THIS HOUR
- 0 of 3. LEARNED.md not touched: data matches existing bullets. output/live/post.json does not exist; not created.
### WATCHING
- Views have barely moved since the 21:2x run and no newer post is in posted.jsonl.
### BIGGER IDEAS
- fallback_title() in pipeline/titler.py still produces 'Couldn't Believe This' titles; drop or hold the clip instead (repeat).

## 2026-12-31 03:2x (learning loop, scheduled run: Chapter 3 / ending) - on AC, battery 100%
### DATA
- Competitors (7 queries incl. Safe Word and Heist Planning, <=180 s): iShowSpeed monster 5.25M (129 s), Trevor radio 4.87M (32 s), Lucia finds out about Mandy 1.90M (82 s), Jason 'REAL voice' 992k (28 s), Giorgio vs Dardan 636k, vault how-to 613k, xQc radio reaction 385k (104 s). Upload dates checked only for the 3 sheeted.
- Contact sheets (deleted after): Giorgio vs Dardan (636k, 116 s, 9 Dec) is own gameplay: a text line on frame one states the choice, then each option labelled #1/#2/#3, verdict line, subscribe card. xQc Clips radio (385k, 104 s, 19 Nov) is a stream clip: one uncut drive with the facecam small at left, carried by the in-game radio talk. 'This cutscene looked FAMILIAR' (364k, 135 s, 16 Dec) is a side-by-side with a film: needs outside footage, not for us.
- Ours (views, age): CohhCarnage dog 927 (14 h), Emiru container crash 881 (13 h), Orca Plan 0 (15 h), Emiru 'Jason in the Car!' 691, DarkViperAU 'Couldn't Believe' 0, Emiru bombs 461, C4 139, Cartel Heist guard 731, Park Wherever 800, 'Got Your Back' 10, Sweet Anita 347, Tree plea 0. DE and VI not checked.
- Holds (read only, nothing released): 5 lines of rights.py holds mention ending/finale/cartel (4 last run; one is only 'Ending Up in Water' in a title). Top FAIL classes: other 274, title_mismatch 184, no_payoff 163, layout 82. Newest gate skips: DarkViperAU (nightclub and save-menu scenes).
### WHAT WORKS
- Unchanged: streamer name + own-words line or visible mishap, 25-32 s. The xQc radio hit supports the existing in-game TV/radio bullet.
### CHAPTER 3 / ENDING
- Counted apart: one Cartel Heist post (731), no ending post. Leaders are choice comparisons and how-tos (own gameplay). No new search phrases.
### APPLIED THIS HOUR
- 0 of 3. LEARNED.md not touched: data matches existing bullets. output/live/post.json does not exist; not created.
### WATCHING
- Views of the older posts have stopped moving; no new post since 30 Dec 13:24.
### BIGGER IDEAS
- The 'Ending Up in Water' clip looks held by a plain word match on 'Ending' (not verified in the clip); rights.py could match 'the ending' / 'ending reaction' instead. Owner decides.
- fallback_title() in pipeline/titler.py still produces 'Couldn't Believe This' titles (repeat).

## 2026-12-31 06:2x (learning loop, scheduled run: Chapter 3 / ending) - on AC, battery 100%
### DATA
- Competitors (7 queries incl. Pool Boy and Run Away With Me, <=180 s): Trevor radio 4.87M (32 s), vault how-to 613k (133 s), Bryce 100% Cartel Heist 292k (164 s, 22 Nov), Abyss cutscene 'Kordell confronts Raul' 278k (160 s, 22 Nov), Jay Dunna vault 233k (163 s, 27 Nov). The ending queries added nothing to the top of the list. Upload dates checked for those last three only.
- Contact sheets: none new; earlier log notes cover these leaders.
- Ours (views, age): CohhCarnage dog 928 (18 h), Emiru container crash 881 (17 h), Orca Plan 0 (18 h), Emiru 'Jason in the Car!' 728 (30 h), DarkViperAU 'Couldn't Believe' 0, Emiru bombs 474, C4 139, Cartel Heist guard 731, Park Wherever 800, Scooter Woman 1020, 'Got Your Back' 10, seaplane 46. DE and VI not checked.
- Holds (read only, nothing released): 7 lines of rights.py holds mention ending/finale/cartel (word match, includes titles like 'Ending Up in Water'). Top FAIL classes: other 274, title_mismatch 184, no_payoff 163, layout 82. Gate is still skipping moments from today's Emiru stream and VOD, so live.py ran through the night.
### WHAT WORKS
- Unchanged: streamer name + own-words line or visible mishap, 25-32 s.
### CHAPTER 3 / ENDING
- Counted apart: one Cartel Heist post (731), no ending post. Leaders are vault/heist how-tos and raw cutscenes (own gameplay). No new search phrases.
### APPLIED THIS HOUR
- 0 of 3. LEARNED.md not touched: data matches existing bullets. output/live/post.json does not exist; not created.
### WATCHING
- No new post since 30 Dec 13:24; check after the 09:00 CET daily cap reset.
### BIGGER IDEAS
- fallback_title() in pipeline/titler.py still produces 'Couldn't Believe This' titles; those posts got 0-1 views (repeat).
