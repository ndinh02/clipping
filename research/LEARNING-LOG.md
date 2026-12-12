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
