# Big streamers' own Shorts (measured 18 Nov 2026)

Data: the last 40 Shorts per channel (views via yt-dlp), plus the top 1–3 of each, downloaded and turned into 24-frame contact sheets (`vids/*_sheet.jpg`). Cuts were counted with ffmpeg scene > 0.3.
Raw lists: `*-shorts.json`. Kai Cenat's main channel has no Shorts tab; his Shorts are on **@KaiCenatLive**.

| Channel | Median views | Best Short | Format | Length | Cuts | Chat on screen? |
|---|---|---|---|---|---|---|
| MrBeast | 150M | 1.1B "Who's The Strongest Streamer?" | IRL challenge, small face bubbles as a live scoreboard, tiny 1-word captions | 25 s | 16 | no |
| IShowSpeed | 6.5M | 40M "vs Dude Perfect gauntlet" | One-take IRL run, emoji progress bar at the top (🎯🏀⚽ lights up per station) | 48 s | 0 | no |
| jacksepticeye | 5.1M | 59M "Youtube has a serious problem" | Talking head with a meme cutaway every ~2 s (other creators, logos, fire), one white word with a stroke | 43 s | 23 | no |
| Ludwig | 1.4M | 8M "Just give me a little time…" | (see `../CHANNELS.md`) game top / cam bottom | 23–41 s | 8–15 | no |
| Kai Cenat Live | ~1M | 4M "Kai Cenat & Tyla win…" | Stream/event clip; **one word at a time + `*ACTION*` tags** (`*EATING*`, `*STILL EATING*`, `*NONCHALANT*`, `*AURA FARMING*`, `*STUTTERS*`, `*RUNNING*`) | **12–17 s** | 6 in 17 s | no |
| xQc | 52k | 476k "xQc reacts to Sora AI" | Stacked: cam (with the stream's own chat overlay) on top, the content below on black | 28–44 s | 8 | **only as a small overlay** |

## What this tells us
1. **The "black screen + only chat" style is not in the streamers' own Shorts.** None of the six does it. It's a *clip-channel* style (fan pages that repost stream moments). To copy it exactly I need 2–3 example Shorts or channel links of that style.
2. **Kai Cenat's `*ACTION*` captions** are the most copyable trick: when nobody talks, the caption describes what the person does, in asterisks. That fills silent stretches and adds the joke. → v5 candidate.
3. **Kai/Speed-style length is short:** 12–17 s for stream moments. That supports the v4 "15–20 s loop cut".
4. **jacksepticeye shows how fast cutting works:** a cutaway on every noun (a logo, a person, a meme) roughly every 2 s. That fits talk clips, not gameplay.
5. **Speed/MrBeast use a progress HUD** (emoji bar, face scoreboard) as an open loop. For GTA that's like the ranking list (Kermit format).
