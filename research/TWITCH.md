# Twitch: what viewers clip (Helix API, top 20 clips per streamer, 18 Oct – 17 Nov 2026)

Tool: `python3 pipeline/twitch_api.py clips <logins> --days 30` (and `live <logins>` for live status). Raw data: `twitch/*_clips.json`.

| Streamer | Top clip (views) | What it is | Main category | GTA 6 relevance |
|---|---|---|---|---|
| CaseOh | **373k** "EGBERT HAS AURA!!" (45 s) | A horror-game character slowly walks at the camera. One spoken line ("Is this Egbert?"), the visual is the joke | Games | High: reacts big to visuals |
| Kai Cenat | **219k** "yoooo" (13 s), 114k "THIS IS CRAZY🤣" (7 s) | IRL / Just Chatting shock moments, very short | Just Chatting, IRL, **GTA V** ("big smoke", "GTA broke Kai") | High: already plays GTA |
| xQc | 37k "NIKOLA TESLA" | Mostly **GTA V RP** ("The Joker returns to Los Santos", "MISSILE", heists) | GTA V (18 of all 98 clips) | Very high: GTA RP main |
| Jynxzi | 31k "stfu" (17 s) | Rage / clutch moments, R6 + Elden Ring | Rainbow Six | Medium |
| Ludwig | 12.6k | His Twitch side is small. **His main audience is YouTube** | Just Chatting | Clip his YouTube or Twitch feed, same stream |

## Patterns
- **Length: median 30 s.** The biggest Kai clips are 7–13 s, so one moment with no setup goes viral. That matches the 15–20 s loop-cut idea.
- **Viewer clip titles come in 3 styles:**
  1. A one-word shout: "yoooo", "MISSILE", "stfu", "clutch"
  2. Narrative, like a headline: "Kai hits his camera man who quits on the spot"
  3. Aura/W language with emojis: "EGBERT HAS AURA!!", "W DEVS W MARKIPLIER CAMEO🔥"
- For Shorts, style 2 is the banner and style 1 is the TikTok caption.
- **The biggest game clip of the month is visual with almost no talk** (CaseOh). Our `game` type with a gameplay-led build-up fits.
- **GTA is already the #2 clipped category** (18 of 98 top clips), before GTA 6 even exists.

## Launch-day watchlist (Twitch)
- `xqc`: GTA RP veteran
- `kaicenat`: biggest reach, already plays GTA
- `caseoh_`: huge visual reactions
- `ludwig`: multistream; YouTube is his main audience
- `jynxzi`
- **IShowSpeed is YouTube-only** (scheduled "PLAYING GTA 6" stream ~Thu 19 Nov ~02:00 CET). He needs YouTube support in `live.py`.
