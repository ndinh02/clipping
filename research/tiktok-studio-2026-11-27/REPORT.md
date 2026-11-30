# @shorties_022: TikTok Studio deep dive (27 Nov 2026)

Sources: TikTok Studio (Posts, per-video Overview/Viewers/Engagement, account Analytics) in Chrome, plus live TikTok search for "gta 6 kai cenat", "gta 6 breakfast run", "gta 6 jasontheween" and "gta 6 funny", and two competitor profiles. The number on search cards is **likes**, not views.

## The account in one paragraph
One public post: Kai Cenat "messy heist" (sent to the inbox 24 Nov, posted 27 Nov at 15:25 CET). **360 views, 4 likes, 0 comments, 0 shares, 0 followers.** 100% of views came from the For You feed. Search, profile and sound traffic were all under 0.1%. Account-level Analytics still shows 0 because it lags about a day.

## Finding 1: the clip lost viewers in the first 2 seconds
| Metric | Value |
|---|---|
| Length | 0:58 |
| Average watch time | **6.6 s** (11% of the clip) |
| Watched full video | **0.3%** |
| Retention note | "Most viewers stopped watching at **0:02**" |
| Likes peak | 0:02 |

TikTok gave it a normal first test batch (about 300–500 For You viewers), and almost all of them swiped before anything happened. On YouTube the same rule shows up as "Feed Shorts only pass at ≥60–70% stayed-to-watch". On TikTok, a 58-second clip with a weak opening can't pass. This was also a weak clip by our own scores: gate **4.0**, review **4.67**.

## Finding 2: the audience was the wrong country
| Country | Share |
|---|---|
| Switzerland | 33.0% |
| Austria | 20.8% |
| Germany | 18.5% |
| UK | 8.9% |
| NL / FR / IT / LT / PL | ~8% |

That's **72% German-speaking (DACH)** for an English Kai Cenat clip. Age: 18–24 42%, 25–34 27%. Gender: 58% male. TikTok seeds a new account's first viewers by **where the phone is, and the account's region and language**. The Studio notifications are in German ("Nimm ein Selfie auf…"), so the account and app are set to German or Swiss. The owner doesn't want German streamers or DE translations ([[streamer-preferences]]), so this traffic is wasted: those viewers don't know Kai and swipe away.

**What to do (in the app, not in code):** set the TikTok app language to English, and post from the phone. The account region itself is fixed at sign-up. If the next ~5 posts are still above 50% DACH, consider whether this account is worth feeding at all versus a fresh account set up in English. Pasting the YouTube caption won't fix this. Geography is what decides the first batch.

## Finding 3: the caption we sent wasn't used
Pushed to the phone: `Kai Cenat Calls A Messy Heist The Smoothest Ever in GTA 6 😂 #kaicenat #gta6heist #gta6 #gaming`
Live on TikTok: `#shortiesupload #kai #cenat #gta #gta6`

TikTok indexes caption text for search, and its "Search queries" panel stays empty when the caption has no words. `#kai #cenat` as two tags matches nothing anyone types. **Paste the pushed caption as is.** The tags that rank in this niche are `#kaicenat #gta6` (not split up), plus the streamer's own tag.

## Finding 4: what wins in GTA 6 TikTok search (27 Nov)
**Streamer clips (search "gta 6 kai cenat" / "gta 6 jasontheween")**
| Likes | Account | Caption | Age |
|---|---|---|---|
| 423.6K | homeofclips | (no caption) | 11-18 |
| **388.5K** | **toakz.clips (538 followers)** | "Kai was about to leave the club… then OG Migos came on 🫡" | 6d |
| 135.5K | subzero.media0 | "Kai Cenat's reaction to free roam after finishing GTA 6 😭💔" | 6d |
| 109.5K | overtime | "Nah that laugh crazy 🤣 #woowop #gta6 #meme #jasontheween" | 15h |
| 76.1K | rtrplug | "No way Kai Cenat found Druski in GTA 6 😭❤️‍🩹" | 11-18 |
| 65.7K | clip.storm60 | "Kai cenat gives Fast and furious vibes in GTA VI 😱" | 4d |
| 62.7K | clippedbydk | (tags only) | 11-18 |
| 38.8K | ebsl43 | "Poor jason feel bad for bro😭💔" | 11-18 |
| 0–50 | ~10 accounts posting today | "JasonTheWeen CLOSED his chat during the GTA 6 FINALE after Jason's final choice…😳💔 #…" | <1d |

**Gameplay / jank (search "gta 6 funny")**
| Likes | Account | Caption |
|---|---|---|
| 264.4K / 127.6K | tanartfact (1.6M followers) | "I literally can't get bored of this game" / tags only |
| 138.5K | farmofclips7 | "hes gone #nickeh30gta6" |
| 109.8K | ladiiscorpio23 | "My fault Lucia 😔" |
| 101.6K / 64.9K | gtaranked | "Funniest GTA 6 fails so far😂" / "Average day in Vice City btw😂" |
| 74.3K | zyferust | "Bro was just tryna live🙏😭" |
| 63.3K | dsiy7 | "straight up bowling" |

**Breakfast Run on TikTok is a gameplay-edit trend, not a reaction search.** The top results are the player's own footage of the mission set to its song: 436K "generational breakfast run", 68.9K "Breakfast run is so goated", 27.1K. No streamer reaction made the top 24. Our YouTube search win doesn't carry over directly.

### What the winners have in common
1. **The caption is a short line in the viewer's voice, not a headline.** Winning captions are 3–10 words and lowercase-ish ("Poor jason feel bad for bro😭💔", "Nah that laugh crazy 🤣", "straight up bowling"). The Title-Case headline style our YouTube pipeline writes ("Kai Cenat Calls A Messy Heist The Smoothest Ever…") is exactly what the 0–50-like accounts posting today use.
2. **Music moments win for streamers.** The biggest small-account hit (538 followers, 388K likes) is Kai in the GTA 6 club when a song drops. Its sibling ("…then OG Pop Smoke came on") is that account's second post. TikTok licenses music, so the risk is different from YouTube Content ID. Today our music detector keeps these clips off YouTube, so they never reach TikTok.
3. **Gameplay-only jank does as well as or better than streamer clips.** Same result as the Instagram audit ([[instagram-strategy]], [[jank-lane]]).
4. **Timing: the streamer-reaction wave peaked at launch (11-18).** Today about ten clip accounts an hour post Kai/Jason GTA 6 clips and get 0–50 likes. Only a distinct moment breaks through, so volume won't help.
5. **Endings dominate the streamer side** ("worst ending", "Speed speechless after the ending"). That lane stays **blocked** (Rockstar strike risk, [[search-first-strategy]]).

## What changes for TikTok (implemented 27 Nov)
- `publish_tiktok.py` now sends **best first**, like Instagram. It ranks by review quality ×10 plus the jank and search bonuses (shared `publish_ig.priority`), **minus a length penalty for clips over `tiktok.max_secs` (35 s)**, and nothing goes out below `tiktok.min_priority`. The 58-s, review-4.67 heist clip now scores **32.7** (46.7 − 14), below the 55 floor, so it would not be sent.
- ⚠️ The TikTok queue is **empty right now** for a different reason. The default-deny rights gate has no valid TikTok rights record for any of the 129 public YouTube clips (ludwig, kaicenat, ohnepixel, …: "no valid rights record … on tiktok"). Until those records exist, nothing is sent, whatever the ranking says.
- Pacing defaults now come from `config tiktok.*`: **3/day, 240 min apart**. A new account that gets several weak clips a day trains TikTok to show it to nobody.
- `queue` shows each clip's priority and the reason for it.

## Not changed (owner's call)
- **App language / region** (Finding 2) is set on the phone.
- **Caption pasting** (Finding 3) is manual in draft mode.
- **Music-moment lane for TikTok only.** Clips that the music detector keeps off YouTube could go to TikTok, but that needs its own rights check. Suggested as a follow-up.
- Endings stay blocked.

## Caveats
One post, 360 views. Findings 1–3 are certain for that post. The "what wins" table is one day's search snapshot (likes, not views), and search results are personalised to this German-region account.
