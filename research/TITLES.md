# Titles: what the top GTA 6 streamer Shorts do (24 Nov 2026)

Why: the owner said our titles are "kinda repetitive". They were: of our last 60 titles, **52 start with "GTA 6"**, **56 end in " - Name"**, 30 are quotes, 14 use "had him", 35 use 😭.

Data: YouTube search, 16 queries ("gta 6 kai cenat", "gta 6 ludwig", … "gta 6 streamer funny"), under-4-min filter, ~380 unique results, 17–24 Nov, ranked by views. View counts as YouTube shows them on 24 Nov.

## The streamer clips at the top

| Views | Title |
|---|---|
| 12M | Kai Cenat & IShowSpeed Got The Same GTA 6 Ending! 💔 |
| 4.7M | iShowSpeed Finds A HULK-LIKE MONSTER In GTA 6 😱 |
| 3.7M | Jynxzi Finds Out IShowSpeed Already Beat GTA 6 Without Sleeping! 💀😭 |
| 1.8M | Caseoh Finds The Furry Liberation Army In GTA6 |
| 1.8M | Agent Is Already Doing GTA 6 Cheat Codes To Get More Money! 👀😭 |
| 1.5M | Kai Cenat Got Humbled On GTA VI 😭 |
| 1.3M | Jason And Marlon Got Swatted During Their GTA 6 Marathon😲 |
| 1.0M | Speed Was NOT Ready for GTA 6's Ending 😭 |
| 674K | Kai Cenat Checked Lucia's Phone in GTA 6 |
| 670K | Agent00 Couldn't Hold Eye Contact With Lucia From GTA 6! 😭✌️🥀 |
| 669K | iShowSpeed THROWS A Guy Into A JET ENGINE In GTA 6 💀 |
| 426K | Kai Cenat Found Jimmy Da Santa In GTA 6! 😭🔥 |
| 389K | Kai Cenat Was Shocked That Vapes Were Added To GTA 6! 😭💀 |
| 219K | Kai Cenat Calls The Gym Girl In GTA 6 💀 |
| 207K | Zerkaa Says GTA 6 Is Easily The Best Game 🤯 |
| 142K | CaseOh Stole A Scooter In GTA VI |
| 34K | Kai Tried To Steal The Wrong Car! 😭🙏 |

## What they have in common
1. **Name first, then a verb.** Finds, Got Humbled, Checked, Couldn't, Was Shocked, Calls, Stole, Tried To, Was NOT Ready. Almost none put the game first, and **none end in " - Name"**.
2. **A third-person event, not a quote.** Quote titles are rare near the top. Ludwig's own channel is the exception (his fans know his voice).
3. **One concrete, recognisable noun:** Lucia, the gym girl, Jimmy Da Santa, a scooter, a jet engine, the ending.
4. **The game name sits late** ("… in GTA 6"). It's still there for search.
5. **Title Case**, 35–65 characters.
6. **Emoji vary:** 💔 😱 💀😭 👀😭 😲 ✌️🥀 🔥 🤯 🙏, or none. Never the same one on every post.

## What changed in the pipeline
- `pipeline/titlestyle.py` holds these rules, 8 learned title shapes with real examples, and a variety guard:
  - It reads our last 25 titles.
  - Each clip is offered the 2 shapes we used least lately.
  - The writer sees the last 10 titles and is told not to reuse their opening words, structure or emoji.
  - `problems()` flags a " - Name" ending, "had him", a game-first opener, the same first 3 words as a recent title, too many quotes in a row, and the same emoji 3 times running.
- `titler.py`: the style block replaces the hard-coded "GTA 6 … - Name" shape. A title that still has problems gets one rewrite with the reasons attached.
- `topic.title_shape()` (draft writer), `titlecheck.py` (fact-check rewrites and the quote fallback), the fallback title and the translation prompt no longer force " - Name" or "GTA 6" first.
- `research/LEARNED.md`: the old "start with GTA 6 … end with - Streamer" lesson is replaced.
- Unchanged: the game name must still appear in every game-stream title, and the facts rules (scan/story/transcript) still come first.

Check the mix any time: `.venv/bin/python pipeline/titlestyle.py 60`
