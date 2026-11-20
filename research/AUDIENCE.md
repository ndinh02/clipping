# Who are we clipping for? Game fans vs streamer fans (measured 18 Nov 2026, ~13:00–14:30 CET)

Data (raw files in `audience/`):
- **Shorts sample:** 196 Shorts with full metadata. These are the top 15–40 of the YouTube `#hashtag/shorts` feeds `#gta6 #gtavi #gta6funny #gta6clips #gta6gameplay #ishowspeed #kaicenat #xqc #caseoh #ludwig`.
- **Search demand:** 201 YouTube search autocomplete suggestions for "gta 6 a…w" (US), plus DE, VN and BR suggestions and "<streamer> gta 6".
- **Live audience:** Twitch Helix, the top 497 live *Grand Theft Auto VI* streams during the NZ unlock (2.36M viewers).
- **Web:** Streams Charts launch article (5.3M+ peak across platforms, preliminary).

The game/streamer split is a keyword classifier (a streamer name or stream/chat/react words means streamer-led), so read it as direction, not precision.

## 1. The two audiences behave differently
| | **Game audience** ("show me GTA 6") | **Streamer audience** ("show me Kai/Speed") |
|---|---|---|
| Shorts feed size | `#gta6` top 40: median **4.0M** views | `#kaicenat` **7.5M**, `#ishowspeed` **4.3M**, `#caseoh` 1.3M · but `#xqc` 68k, `#ludwig` **31k** |
| Is the content GTA? | 100% | **0%** of the top `#kaicenat`/`#ishowspeed` Shorts are GTA, only 1 of 15 for CaseOh. Fans watch the *person*, any topic. |
| Who wins it | Faceless visual channels (many Chinese fan-film / "GTA 6" edits with 20–135M views, no words) | Single-streamer fan channels (Speed Zone Daily: median 97k, SmilyShortz/CaseOh: median 76k, see CHANNELS.md) |
| GTA 6 Shorts in our sample | game-led: n=87, median **1.22M**, 25 views/sub | streamer-led: n=12, median **119k**, 14 views/sub |
| Last 14 days only | game-led: n=49, median **255k**, max 8.9M | streamer-led: n=4, median 24k, max 1.4M |
| Search (YouTube autocomplete, US) | **47%** game info (map, cars, police, physics, first mission, before you buy), 18% trailer/music | **6%**. Only **Kai Cenat** has depth (8 suggestions: reaction, marathon), Speed 1–2. **Ludwig: zero GTA 6 suggestions.** |
| Language | Language-free. Visuals carry it, so it travels worldwide. | Language-bound to the streamer's fans |
| Shelf life | Spikes now, then turns into guides and "things you missed" | As long as the streamer is hot |

**Read:** almost nobody searches or scrolls for "a streamer playing GTA 6". People want **GTA 6 itself**, and streamer fans want **their streamer** regardless of game. GTA 6 + streamer only beats both when the streamer has a big Shorts fan base (Kai, Speed, CaseOh).

## 2. Live viewers right now (Twitch GTA VI, NZ unlock)
2.36M viewers across the top 497 streams. By language: **ru 30% · en 23% · pt 14% · de 11%** · es 7% · fr 4%.
- **Top English:** xqc 87k, theburntpeanut 65k, ohnepixel 43k, typicalgamer 43k, lacy 29k, jasontheween 25k, darkviperau 21k. Of our watchlist, only xqc is in GTA 6 so far. Kai, Speed and Ludwig wait for the US unlock (Thu 06:00) or YouTube.
- **Top German:** trymacs 72k, montanablack88 63k, zarbex 46k, xrohat 33k, pietsmiet 18k. **The DE channel's `streamers` list is still empty.**
- Records (Streams Charts): alanzoka (BR) 245–263k, Windah Basudara (ID) 267k, DjMaRiiO (ES) 113k.

## 3. What to do with it
**EN channel = game-first framing, streamer as the face.** We can't out-volume faceless gameplay channels, and pure gameplay is "reused content" without a streamer layer. So we sell **the game moment**, and the streamer's reaction is our transformation.
1. **Title leads with the game, then the name** for search: `GTA 6 police are insane 😭 - xQc`, not `xQc can't believe this`. Use the autocomplete words: police, NPC, physics, cars, map, wanted, first mission.
2. **Moment selection:** favour `game` spikes where the visual explains itself (crash, police chaos, NPC weirdness, physics). Talk clips only for streamers with a big Shorts fan base.
3. **Streamer tiers for the watchlist:**
   - **Tier A, fan bases plus GTA:** kaicenat, IShowSpeed (yt), caseoh_. Streamer-led titles work here too.
   - **Tier B, big GTA 6 live now, visual chaos:** xqc, theburntpeanut, typicalgamer, lacy, jasontheween, darkviperau, ohnepixel. Use game-led titles.
   - **Lower Ludwig from #1:** his Shorts fan base outside his own channel is small (`#ludwig` median 31k), and no one searches "ludwig gta 6". Keep him for VOD catch-up.
4. **DE channel = streamer-led.** German fans know trymacs, MontanaBlack, Zarbex, xRohat and PietSmiet by name, and few clippers serve German. Put them in `accounts.json → de.streamers` and give one live slot to a German stream.
5. **Weekly check:** after 7 days, compare our own game-led vs streamer-led titles in Studio. This sample is pre-release and partly fake gameplay, so our real numbers decide v2.

## Caveats
- Hashtag feeds show what YouTube ranks on top, not a random sample. The `#gta6` top is pre-release and dominated by fan-made or fake footage. Real gameplay from tomorrow will change who wins.
- The streamer-led GTA 6 sample is small (n=12, only 4 in the last 14 days).
- Autocomplete shows search volume rank, not the Shorts feed. Most Shorts views come from the feed, not search.
- Twitch only. YouTube Live (Speed, the YouTube 24 h event) and Kick (Adin Ross) are not in the language split.
