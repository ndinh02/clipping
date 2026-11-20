# YouTube baseline: how to talk to YouTube viewers (17 Nov 2026)

Data:
- The top 150 comments (sorted by likes) on 9 viral Shorts (Ludwig, Speed Zone, Kermit 2, SammyC, SmilyShortz, Diary of a CEO), 1,350 comments in all.
- Ludwig's YouTube live chat replay (5,731 messages, see `LUDWIG.md`).
- IShowSpeed: chat replay is turned off on all his streams, so his chat can only be read live.

## Live chat ≠ Shorts viewers
| | Live chat (Twitch/YouTube live) | Shorts comment section |
|---|---|---|
| Who | Insiders who watch for hours | **Outsiders** who saw 30 s and don't know the bits |
| Length | ~18 characters ("WHAT", "F cam", "KARMA") | ~44–52 characters, written jokes |
| Language | Inside jokes ("gleeped", "lud", "scamwig") | Relatable framing anyone gets |
| Our use | **Detect** the moment, show it as on-screen proof | **Write** title, banner and pinned comment for this audience |

## The 7 comment types that get the most likes (and how we trigger them)
1. **Relatable POV / "when…"**: "Parents when they see u talking to a female for 0.2 sec" (12k likes). The clip becomes a reaction meme for everyday life. → Clips where the streamer's face is the punchline (clean face shot, held 1–2 s) are POV material.
2. **Quoting a line from the clip**: "'Is he in my lane?' is crazy last words" (9.4k), "'Imagine I get it done' … what the f—" (8.7k). → **The punchline line must be clear and subtitled.** Our karaoke label does this, so never cut the line that chat quotes.
3. **"Bro went from X to Y" exaggeration**: "Bro discovered fire and the next second cooked a 3 michelin star meal" (35k). → Clips with a clear before/after (calm → chaos) give people a template. Our build-up → moment structure fits.
4. **Answering an unanswered question**: Ludwig's quiz Short: "Copper. Has nobody seen the Statue of Liberty?" (20k), plus a long explanation (4.9k). → **Leave the question open**, and ask it in the pinned comment.
5. **Hyper-specific skill praise**: "casually doing a 9 click frame perfect spam 😭" (39k). → For game clips, name what was hard in the caption.
6. **Skeptic / meta**: "the games this guy plays are just made by claude" (30k). Negative comments still push the video. → Don't fight them; they're engagement.
7. **Arguing in the replies**: "Of course he chose meat over vegetables 😭 Edit: stop fighting in the replies gng". → Rankings, "who's right", would-you-rather.

## Creator-side moves we'll copy
- **Pinned comment from our account on every Short.** Only Kermit does it ("Rate the vids guys, with the reason"), and he has the most viewed Short in the set. → `render_seam.py` now writes a **PIN** line: a side to take, a 1–10 rating, or the open question.
- **The banner must make sense to someone who never watched the streamer.** Explain the bit: "this game boss has been bullying him for 3 hours", not "john gleep strikes again". (Added to the Claude prompt.)
- **Title voice on YouTube Shorts:**
  - streamer-native half-quote with "…" (Ludwig)
  - or the "ahh" meme format (`"Oh, you! 😄" ahh reaction ✌️🥀`)
  - always the streamer hashtag: `#IShowSpeed #Shorts`
- **Emoji set that YouTube Gen Z comments use:** 😭 💀 🥀 💔 ✌️ 🙏 🗣️. Max 2 in the title.

## For launch day
- **IShowSpeed has a scheduled YouTube stream "PLAYING GTA 6"**, starting in ~32 h from 17 Nov 18:15 CET, so about **Thu 19 Nov, ~02:00 CET** (approx.).
- **He streams YouTube-only. Our live pipeline only reads Twitch today.** To clip Speed we need:
  - YouTube recording (streamlink supports `youtube.com/@IShowSpeed/live`)
  - YouTube live chat reading (`chat-downloader`, already installed, no API key)
- Ludwig multistreams, so Twitch works for him.
- Twitch API keys (coming later) will let us research Kai Cenat and other Twitch streamers' VOD chat. Twitch blocks that anonymously.
