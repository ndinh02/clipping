# Why these 6 channels work (measured 17 Nov 2026)

Data: the last 40 Shorts per channel (views), plus the top 2 Shorts of each, downloaded and measured (length, scene cuts, words/min, loudness, first 3 s, frames).
Raw numbers (`measure.json`) and frames (`vids/`) were removed in the 19 Nov cleanup.

| Channel | Subs | Median views | Best Short | Format | Length | Cuts/min |
|---|---|---|---|---|---|---|
| Kermit 2 | 34k | 65k | **35M** | "Ranking best bus moments 😭". A numbered list 1–6 fills in as each moment plays | 61–72 s | 2–4 |
| SammyC_tv | 18k | 15k | **14M** | "This game is called *May I Recline*". A weird game with one clear goal | 28–33 s | 6–15 |
| Speed Zone Daily | 94k | 97k | **31M** | One IShowSpeed moment + trending sound + pinned meme caption | 17–18 s | 0–7 |
| SmilyShortz | 78k | 76k | 1.4M | "CaseOh ranking X 😭". The stream's own tier-list/would-you-rather segment | 55 s | 0–4 |
| Ludwig | 7.1M | 1.4M | 8M | A quote title with "…", game top / cam bottom, meme cutaways | 23–41 s | 8–15 |
| Diary of a CEO | 22M | 190k | 6.3M | The most shocking sentence first, B-roll collage, 210 wpm | 100–135 s | 7–20 |

## What they have in common
1. **Subscribers don't matter.** Channels with 18k and 34k subscribers got 14M and 35M views. Shorts are pushed by retention, not by followers. The results are hit-driven: the median is ~70k, and one in ~10 Shorts explodes. **Volume plus one repeatable format wins.**
2. **One fixed, named format per channel.** "Ranking best ___ moments", "CaseOh ___ 😭", "This game is called ___". The viewer knows the rules in the first second, and the creator never has to invent a new edit.
3. **The premise lands in the first second, spoken or written:**
   - "This game is called May I Recline. We gotta get as close as we can without hitting it."
   - "You have no money… the bank asked for 415 million, 15 days to pay."
   - Never a greeting, never context.
4. **An open loop keeps people watching to the end.** A ranking list with empty slots ("what's #1?"), a measurement counting down (24.17 mm → 0.06 mm), a tier reveal (D … S), a quiz countdown. The payoff always comes in the last seconds, so the loop restarts the video.
5. **Few cuts for streamer content.** The streamer clips cut only 0–4 times a minute. The moment itself carries the video. Fast cutting (15–20 a minute) only shows up in podcast talk (DOAC, Ludwig's game show). **This confirms your feedback: face ↔ game ping-pong doesn't sell.**
6. **A fixed layout: streamer cam on top (25–45%), the action big below.** Kermit, SammyC and SmilyShortz all do this. Only Ludwig flips it (game on top).
7. **Captions:**
   - Clip channels show **one giant word at a time** (white, bold, black stroke) on the seam.
   - Speed Zone instead shows **one pinned white box at the top**: "Bro dropped a new meme 😭💔". That's our banner. ✅
8. **Titles in Gen Z meme voice:**
   - "ahh", "Bro …", "😭🥀💔✌️", plus the streamer's hashtag (#IShowSpeed, #caseoh).
   - Ludwig's own channel uses a half-quote with "…" ("Just give me a little time…") that only makes sense after you watch.
9. **Short reaction clips loop.** Speed Zone's 31M Short is 17 s. A 17 s video watched 1.5× counts as 150% retention, and that's exactly the signal that pushes it.
10. **Comment bait:**
    - Rankings make people argue ("#1 should be…").
    - Speed Zone gets 7,600 comments on one Short.
    - DOAC asks a question in the title.

## What this means for GTA 6 (proposed v4)
| Learn from | Change in our pipeline |
|---|---|
| Kermit 2 (35M) | **New format: "Ranking GTA 6 day-1 moments 😭".** Every 2–3 h, auto-compile the 5–6 best live clips (by chat spike size) into one 60–70 s Short. A numbered list fills in from 5 → 1. Our clip log already has the spike scores, so this is cheap. |
| SammyC | **Premise line in the first second** as the banner: "first time stealing a car in GTA 6", "he tried to outrun 5 stars". Claude writes it from the transcript, as now, but in the "this is ___" premise form. |
| Speed Zone | **Short loop cut (15–20 s)** for pure reaction moments: only the moment plus the reaction, ending on the loudest frame so the loop feels seamless. Two versions per moment: a short loop and a story cut. |
| SmilyShortz / Speed Zone | **One account per streamer niche** ("Ludwig GTA 6 daily"), plus a fixed title template: `{streamer} {what happened} 😭 #gta6 #{streamer}`. The algorithm learns who to show it to. |
| Clip channels | **A caption option: one big word at a time** (stroke, no box) instead of the 4-word karaoke label. A/B test both. |
| All | **Fewer cuts in game clips**: hold the gameplay through the action, put the cam on top as a fixed strip (cam top 30% / game 70%), and use full-screen face/chat only for the reaction. |
| DOAC | **Talk clips start on the most shocking sentence**, even when it comes from the middle (cold open), and then run in order. |

## Risks we've seen
- **YouTube "reused content":** pure re-uploads (Speed Zone style) can lose monetization. Ranking, commentary, chat, banner and story structure count as transformation. The compilation format is the safest.
- **Trending sounds** (Speed Zone) are only safe from the in-app Shorts/TikTok sound library, added at upload time, never burned into the file.
