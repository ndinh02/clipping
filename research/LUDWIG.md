# Ludwig: how his chat writes and reacts (17 Nov 2026)

Source: the YouTube chat replay of "UNBAN FORMS / BEATING JOHN GLEEP" (4.9 h, 5,731 messages, YouTube "top chat" replay, so the real volume is higher), plus 4 spike moments re-watched and transcribed.
Analyzer: `pipeline/yt_chat_analyze.py`. Spikes: `ludwig/Yd9q1Y7Ou7g.spikes.json`.

## Where he streams
- **Twitch (twitch.tv/ludwig) and YouTube (@ludwig) at the same time.** He multistreams; the VOD titles are identical. Our Twitch pipeline works for him as is.
- Layout: full-screen game, a **small facecam bottom-right** (~300×240 of 1080p) and a small chat overlay. The cam is tiny, so the face shots get soft when blown up. Accept it, or use Ludwig's react/"just chatting" segments for face-led clips.

## How his chat writes
- **Short and lowercase**: median 18 characters. Only 9% ALL CAPS and 1% emote-only. It's a text chat, not an emote-spam chat like xQc's or Kai's.
- **Chat is a writers' room.** It invents running bits during the stream and keeps using them:
  - "John Gleep" → "gleeped", "GLEEPAXY", "the Gleepaverse", "GLEEP HIM UP"
  - nicknames: "lud", "luddy", "LEAPIN LUDDDY", "scamwig", "Blackwig"
  - meta jokes: "new meme template just dropped", "need a video essay on this", "GG cam", "F camera"
  - **These coinages are the best hook and caption material we have.**
- **It roasts him affectionately**: "ludz kinda ah at this", "KARMA", "Deserved", "L cheats", "you did best your first try".
- **It backseats and roleplays**: "get the hat", "we believe in you lud", "do the lud skip".
- **Noise to ignore**: trivia/poll answers ("1", "yes", "no"), "hi yt", the Prime-sub copypasta, links, game requests ("OUTER WILDS PLZ").

## What a real moment looks like in chat
In the first ~5 s after the moment, rate jumps 5–16× and the messages turn into **short reactions**:
- **Fail / surprise:** "WHAT / HUH / WOAH / LOL insta win?"
- **Karma:** "KARMA / w / ??? / LEAPIN LUDDDY"
- **Tech fail:** "GG cam / LMFAO / f cam / F camera"
- **Comeback:** "no fucking way / No way / gg / ragebait"
- **Talk bits:** "wtf loll / kinda goated / Easy unban", "D-D-DENIED! / cap"
- Chat lag on the replay is ~0–8 s. The loudest point he speaks lands 1–10 s before the spike, which matches our `find_moment` window (1–16 s back).

## What makes his content funny (for picking clips)
1. **Running bits** across the stream (John Gleep). One clip can pay off a bit set up hours earlier, so the banner has to explain the bit in 1 line.
2. **Self-aware, deadpan commentary on his own failure**: "Operation, become tree.", "the damn Germans who made this are evil".
3. **Interactive formats**: unban forms, trivia, "beat me win $100". Chat answers, he reacts to the answers, and the reaction is the clip, not the question.
4. **Tech/IRL accidents**: the cam broke, black screen. Chat calls these out instantly.
5. **His own Shorts titles** are a half-quote ending in "…" ("Just give me a little time…", "Thanks for the help though I guess…").

## Changes made to the pipeline
- `chat.py` detector, tested by replaying all 5,731 messages: **47 hits → 16 hits (≈3/h)**, and all 16 are real reactions. It drops:
  - number polls and yes/no/trivia answers
  - links, greetings ("hi yt"), game requests
  - spikes with no reaction words (it needs ≥ 2 messages like lmao / wtf / what / huh / no way / F / gg / karma / ??? / HAHA / 💀😭)
  - repeated copypasta
- `render_seam.py` Claude prompt:
  - **"Chat is the writers' room"**: reuse chat's own coinage for the banner when it's funny.
  - A new **TITLE** line in Ludwig's half-quote "…" style, saved in the .txt.
- Test clip: `output/ludwig-test/fcam.mp4`.
  - Banner: "chat is cooking a new meme template 👀"
  - Title: "Throw it out, the damn Germans who made this…"
  - Ready in 80 s.
