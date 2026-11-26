# GTA 6 Shorts market: who to target (24 Nov 2026)

Question (owner): the pool of GTA 6 clips is huge. Which streamers can we still get a share of?

## Method

- **Demand:** the #gta6clips, #gtavi, #gta6funny and #gta6 Shorts feeds plus a "gta 6 streamer funny moment" search
  (1,403 Shorts). Views, channel and subscriber counts come from YouTube Data API `videos.list` / `channels.list`
  (about 60 quota units in total). Only Shorts posted on or after 18 Nov count: 863 Shorts, 859 M views.
  A Short is matched to a streamer by name in its title, tags or description.
- **Competition:** a `"<streamer> gta 6 shorts"` search for 30 streamers (relevance top 100, launch week only).
- Caveats: the feeds only show Shorts YouTube already pushes (survivor bias), so their medians (~25k) say "what a
  winner looks like", not what a typical post gets. Search results are capped at 100. Views are as of 24 Nov ~11:00.

## 1. Most winning GTA 6 Shorts have no streamer in them

Of the 863 launch-week Shorts in the feeds, **666 (77 %) name no streamer**: plain gameplay, NPCs, glitches, memes
(median 34.9k views). Streamer clips are 197 of them (23 %). The big pool is gameplay, not streamer clips.

## 2. Streamer clips among the winners (launch week)

| streamer | winning Shorts | total views | from channels < 50k subs | of those ≥ 10k views | best small-channel Short |
|---|---|---|---|---|---|
| ishowspeed | 92 | 141.1 M | 71 | **53** | 3.27 M |
| kaicenat | 36 | 30.9 M | 20 | 16 | 733 k |
| lacy | 23 | 1.9 M | 21 | **14** | 733 k |
| xqc | 19 | 3.5 M | 12 | 8 | 221 k |
| caseoh | 19 | 1.3 M | 19 | **17** | 408 k |
| ohnepixel | 13 | 1.2 M | 10 | 9 | 31 k |
| typicalgamer | 11 | 11.9 M | 8 | 7 | 408 k |
| jynxzi (not on our watchlist) | 11 | 2.0 M | 9 | 6 | 42 k |
| jasontheween | 6 | 0.2 M | 5 | 3 | 26 k |
| theburntpeanut | 5 | 0.4 M | 5 | 5 | 279 k |
| darkviperau, nickmercs | 3 / 2 | 2.7 M / 2.0 M | 0 | 0 | only big channels |
| agent00, ludwig, zerkaa, quin69 | 0–2 | < 25 k | | | almost no demand |

"From channels < 50k subs, ≥ 10k views" is the number that answers "can a small channel like ours get a share".

## 3. Competition (name search, launch week)

Almost every streamer has many tiny clipper channels posting the same moments, and most of them get **1–3 views**
(median for channels < 10k subs: Speed 3, Kai 1, Lacy 1, CaseOh 0, Jason 1). The ones that win are either the
official clip channel (xQc Clips, Speedy Boykins, 93–100 % of the views for those names) or a lucky small channel.
So the moment and the title decide it, not just the streamer.

## 4. Our own channel (perf.py, settled posts)

JasonTheWeen 4 posts / 5,116 views (75 % hits) · CaseOh 2 / 1,324 · Ludwig 17 / 891 · xQc 6 / 201 · **Kai 17 / 4**.

## Decision

**VOD farm (finished Twitch playthroughs):**

| streamer | decision | why |
|---|---|---|
| **lacy** | **target, weight 2.5** | 14 small-channel winners ≥ 10k (up to 733k), VOD inventory 288, no official clip channel. We haven't posted Lacy yet: the first ~6 posts are the test |
| **jasontheween** | **target, weight 3** | our proven best (75 % hits). Low outside demand also means little competition |
| xqc | low, weight 0.5 | demand is real, but "xQc Clips" owns the name search, our 6 posts got 201 views, and one was blocked by Content ID |
| kaicenat | **excluded** | huge demand but 17 of our posts got 4 views: saturated for us |
| agent00 | **excluded** | no demand (0 winners, 2 Shorts in search) |

**Live / later (not in the farm, since they have no finished Twitch VOD):**
- **CaseOh** is the best reachable target on the live side: 17 of his 19 winners came from small channels. He has no
  Twitch archives, so VOD farming him would need his YouTube VODs (cookies).
- **Speed** has the biggest demand by far (53 small-channel winners), but our 2 Speed posts got 0 views, and his VODs
  need cookies. Worth a deliberate test of 5 strong moments.
- **TypicalGamer, TheBurntPeanut, ohnepixel**: reachable mid-size demand. Farm them when they finish.
- **Jynxzi** isn't on the watchlist; 6 small-channel winners. Candidate to add.
- **Idea, not built:** 77 % of the winners are streamer-less gameplay moments. A "game only" line (gameplay crop, no
  facecam, no streamer name) would reach the biggest pool. Needs footage rights thinking (Rockstar Content ID).

Applied: `output/vod/stories/farm.json` → logins lacy, jasontheween, xqc; weights lacy 2.5, jason 3, xqc 0.5;
kaicenat and agent00 excluded. The farm service picks it up on its next pass.

## Gameplay-only clips: Content ID review and test (24 Nov, later)

**What has actually been claimed on our channels:** 3 global blocks and 1 partial block. Every one of them was a
**music label** (UMG, SME, Merlin, WMG) over a song from the GTA 6 in-game radio or the streamer's own music. Every global
block was a 1:33–1:42 clip carrying 37–99 s of the song (research/REJECTIONS.md). **No claim has come from Rockstar
or Take-Two over gameplay.** 666 gameplay-only GTA 6 Shorts are among this week's winners, so gameplay itself is not
being blocked at scale.

**Risk ranking for game-only clips:**
1. **In-game radio / licensed songs:** the real Content ID risk, the same as today. Covered by musicdetect.py and the
   review gate's copyright_music class. Game-only clips keep that gate.
2. **Story cutscenes and big spoilers:** the most likely thing for Rockstar to act on, and review already FAILs story
   spoilers. The farm also skips "ending / finale / credits / dies / betray" stretches.
3. **YouTube "reused content"** (a monetization policy, not Content ID): someone else's footage with little
   transformation. Our clips are edited (multi-cut story, captions, banner, the streamer's commentary audio), and the
   streamer is credited in the description. This matters for YPP, not for views.
4. **Fairness to the streamer:** the footage is still theirs. Game-only removes their face and name from the
   title, but the `🎥 @streamer` credit and twitch link stay in every description.

**Built:** `render_seam.py --game-only` (no facecam layout, no face gate, the titler gets a top-priority "game
event, not the streamer" note, and a leftover "Name:" / "- Name" is stripped from the title and banner). `vodstory.py`
farm streamers listed in farm.json `game_only` get game-only stories, named `*_go.mp4`. perf.py tracks a `format`
bucket (game-only vs facecam).

**Test:** Kai Cenat is back in the farm as **game-only** (weight 1). His facecam clips got 4 views on 17 posts. If
the game-only format escapes that saturated pool, it can extend to other streamers.
