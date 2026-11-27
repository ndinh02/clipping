# The GTA 6 niche: what people search for, and how to repeat the Breakfast Run hit (27 Nov 2026)

Sources (raw data in this folder):
- `08-topic-sweep.txt`: YouTube Studio → Insights → Research, 20 topic searches of about 185 Shorts each.
- `09-autocomplete-themes.txt` and `suggest/raw.json`: YouTube autocomplete for 51 seeds × a–z (7,602 real search phrases).
- `06`/`07`: competitor outliers. `02`/`03`: your own search terms.
- Web news for context: price, PC, 30 FPS, NickEh30, N3on, endings.

---

## 1. Feed and search: two different engines

| | **Shorts feed** (algorithm) | **YouTube search** (people looking) |
|---|---|---|
| Your share | 64.6% of views | 33.3% of views, almost all from ONE Short |
| Who decides | YouTube shows the Short to strangers and watches if they swipe | The viewer types a phrase and picks a result |
| What wins | ≥ 60–70% "stayed to watch" | The title matches the phrase, and the thumbnail wins the click (yours: 8.6%) |
| Lifespan | 1–3 days, then dead | Keeps going for weeks. The Breakfast Run Short is still the most-watched on the channel 8 days later (1.5K in 48 h) |
| Who watches | Random gamers scrolling | People who already care about that exact moment, so 95% stay |

You can't control the feed. You can control search, because you choose which **phrase** to sit on.

## 2. Why Breakfast Run worked (now with numbers)

1. **It's a mission people search by name.** Your own Studio data proves it: 5K search views, and a long-form cutscene upload got 514K in 7 days. *Correction (later the same day):* an earlier draft said autocomplete showed it 7× bigger than any other mission. That score was inflated because "breakfast run" was one of my own seed phrases. Without those seeds, the missions people type after "gta 6" are about level: Hidden Charges, Pool Boy, Run Away With Me, Island Dreams and Heist Planning (about 40–52 each). The "Moses" searches are about registering cars, and "Flower in a Hurricane" / "Burn It Down" are songs.
2. **It's also a Trailer 1 scene**: the Bonnie-and-Clyde diner robbery that people have rewatched since 2023. Autocomplete shows people searching "gta 6 robbery scene" and "gta 6 ending bonnie and clyde". That's the nostalgia trigger you suspected.
3. **People search for it with "reaction"**: "breakfast run gta 6 reaction" is the #2 suggestion after the plain name. Your title had the mission name plus a streamer's reaction, and nothing else in the Shorts shelf did.
4. **Little competition in Shorts.** Long-form uploads own the plain search (a 514K cutscene video). The Shorts shelf had 3–1.6K-view entries, and yours was the only one with a **human face**.

**The formula:** a highly searched named moment, plus "reaction" in the title, plus a face-and-scene thumbnail, plus a Shorts shelf nobody else has filled yet.

## 3. What people are actually searching for (the whole niche)

Ranked by Studio Research median views (what a typical Short on that topic gets) and by autocomplete demand:

| Theme | Median Short | What people type (autocomplete) | Why they stop |
|---|---|---|---|
| **Drama / controversy** | **337K** | delayed reaction, leak, banned, price leak, "lucia drama", "relationship drama" | Outrage and gossip. Years of delays, the 2022 hacker leak, now the 30 FPS lock, no PC version and a $79.99 price |
| **Streamer reaction** | **151K** | reaction mashup, trailer 1 reaction, ending reaction, price reaction, delayed reaction kai cenat | "How did *he* react?" People relive the moment through someone else's emotion |
| **Trailer** | **150K** | trailer 1/2 reaction, trailer reaction mashup, trailer vs game, shower scene, kiss scene, "run away with me" | Nostalgia. They watched those trailers for 3 years |
| **Lucia** | **131K** (most small-channel hits: 35) | lucia shower, lucia cheating, lucia arrested, lucia leaves jason, lucia drama | Character attachment, romance, gossip |
| **Price / PC / FPS** | 114K / 65K | price reaction, price meme, "why is gta 6 30 fps", pc release date, size gb | Money and frustration. Everyone has an opinion |
| **Hate / expectations** | 101K | "gta 6 is overhyped", expectations vs reality | Debate |
| **Nostalgia / realism** | 93K | gta 5 vs gta 6, "13 years apart", sad edit | Growing up with GTA. 71% of your viewers are 25+ |
| **Ending** | 78K | ending reaction, sad ending reaction, endings all, "no surrender", "swim for it", "jason escapes", "lucia jumps", "bonnie and clyde", speed/kai ending | Emotion (Speed cried) and spoiler curiosity |
| **Cutscene / mission** | 78K / 72K | cutscenes reaction mashup, mission names, "mission passed theme" | Searchable names = evergreen traffic |
| **NPC / funny / easter egg** | 59K / 40K / 38K | npc interaction, funny moments streamers, secrets | Feed content, rarely searched by name |
| **Bugs / glitches** | **35K (lowest)**, only 2 small-channel hits | money glitch, lucia glitch, crash physics | Low value for you unless it's a famous glitch |

Things searchable **right now** (from the news):
- **30 FPS lock**: Rockstar says even the PS5 Pro can't do 60.
- **No PC date**: Take-Two DMCA'd 3,007 fake PC-port repos.
- **$79.99 price**: an "overhyped" debate. This figure is unverified.
- **Endings**: Speed cried after a 52-hour run, and a viral "Jason and Lucia die" ending is circulating.
- **NickEh30**: the "family friendly" streamer going full chaos, with backlash and Fortnite-skin rumours.
- **N3on lookalike in the game**: autocomplete shows "why is neon in gta 6" and "neon in gta 6 speed reaction".

## 4. The insight that matters most

**Small channels win when they sit on a named emotional moment that people already know.** Examples:
- "pov: you complete gta 6 but what a cost": 485 subs, 574K in 23 h
- "Lucia Tells Jason to TAKE A SHOWER!": 443 subs, 1.0M
- "GTA 6 Has 5 Endings. Only One Saves Them Both": 819 subs, 1.2M
- "Speed ACTUALLY CRIED after finishing": 2K subs, 3.2M

Generic gameplay chaos ("he crashed", "he drifted") is what everyone posts. The feed decides those, and they top out around 1K views for you.

## 5. How to get more Breakfast-Run-level videos

> **Rights check (RULES.md §6):** Rockstar's video policy targets videos that show the **ending**, cutscene/plot compilations and major story reveals. Our rules say never post a clip where the cutscene is the content, and never title a clip "ending" or "story". So targets 1, 2 (when the scene is a cutscene) and 4 below go against the current rules and stay off until the owner decides. Breakfast Run was safe because it is **gameplay** (the robbery he plays), not a cutscene. Mashups (5) also break the "one scene" review rule.
>
> **In the pipeline now (27 Nov):** `config/search_terms.json` → `search_boost`. A VOD moment that just missed the score line is rendered anyway when its mission card shows it's inside a searched mission: Breakfast Run +15; Hidden Charges, Island Dreams, Heist Planning, Pool Boy and Run Away With Me +10; a tail of +5. The description now also carries "gta 6 \<mission\> reaction".

### A. Build a "search target list" and only clip moments that hit a phrase on it
Next targets, in order of demand × your access (you have VODs of these streamers):
1. **Ending reactions.** Use every streamer you clip and name the ending: "JasonTheWeen Reacts To The Sad Ending In GTA 6", "Agent 00 GTA 6 Ending Reaction (No Surrender)". Phrases: *gta 6 ending reaction*, *gta 6 sad ending reaction*, *<streamer> gta 6 ending*.
2. **Trailer scenes in-game, with the reaction.** Shower scene, kiss scene, "Run Away With Me", the yacht, the skydive, the hotel, the first scene. Phrase: *gta 6 <scene> reaction*. Put **TRAILER** on the thumbnail. That label is your proven 8.6% CTR.
3. **Next named missions after Breakfast Run:** Pool Boy, Moses, Hidden Charges, Run Away With Me, Island Dreams, Heist Planning, Flower in a Hurricane, Burn It Down. Title shape: `GTA 6 <Mission> … reaction - <streamer>`.
4. **Story shocks:** Jason gets shot, Jason & Lucia break up, Lucia arrested, Lucia leaves Jason, the house fire. These are searched by name and full of emotion.
5. **Reaction mashups.** A missing format with proven demand: *gta 6 reaction mashup*, *gta 6 cutscenes reaction mashup*, *ending reaction mashup*. Make one Short with 2–3 of your streamers reacting to the **same** scene (Jason vs Agent 00 vs ohnePixel at the ending). Nobody small owns this, and you already have the VODs.
6. **Drama reactions:** a streamer reacting to the price, 30 FPS, the PC delay or N3on in the game. Phrases: *gta 6 price reaction*, *gta 6 30 fps*, *neon in gta 6 reaction*.

### B. Package every search Short the same way
- **Title:** `GTA 6 <exact searched name> <reaction or emotion> - <streamer>`. Put the searched words first.
- **Thumbnail / first frame:** streamer face on top, iconic scene below, one word (TRAILER / ENDING / mission name).
- **Description:** repeat the phrase plus 2–3 variants people type ("breakfast run gta 6 reaction", "gta vi breakfast run", plus misspellings).
- **Speed:** be the first Short with a face on that phrase. Search is first come, first ranked.

### C. Keep the feed clips, but make them search-friendly
Chaos clips still feed the algorithm. Add the place, mission or character name when it's on screen (already in `missionwatch.py` / `searchname.py`).

### D. What to stop
- Bug/glitch clips with no famous name (35K median, lowest of all).
- Generic "GTA 6 had X speechless" titles.
- Long clips over 60 s.

## 6. Caveats
- Studio Research views are the **top** results per topic, so they show what success looks like, not what an average post gets.
- Autocomplete shows what people type, not exact volumes.
- The price and review details come from news sites and are not official.
- One hit is a strong signal, not proof. Test each target with 3–5 Shorts before scaling.

Sources: [ghacks: 30 FPS on every console](https://www.ghacks.net/2026/11/19/gta-vi-launches-at-30-fps-on-every-console-and-rockstar-says-the-ps5-pro-is-not-powerful-enough/) · [Notebookcheck: 30 FPS accusation](https://www.notebookcheck.net/Rockstar-accused-of-artificially-holding-GTA-6-performance-back-to-30-FPS.1457669.0.html) · [Tom's Hardware: DMCA on PC ports](https://www.tomshardware.com/video-games/pc-gaming/take-two-wipes-out-3-007-gta-6-pc-port-repos-from-github-in-massive-dmca-crackdown-as-ai-tools-fuel-wave-of-unofficial-builds) · [shattered.io: $79.99 debate](https://shattered.io/gta-6-79-99-price-overhyped-debate-2026/) · [esports.gg: Speed cries after 52 h](https://esports.gg/news/grand-theft-auto-6/ishowspeed-gta-6-livestream-52-hour-marathon-completion/) · [gtabase: endings explained](https://www.gtabase.com/gta-6/articles/gta-6-endings-explained) · [Primetimer: viral death ending](https://www.primetimer.com/news/ending-makes-me-wanna-cry-internet-reacts-to-the-viral-post-claiming-lucia-and-jason-die-in-gta-6-ending) · [X trending: NickEh30 backlash](https://x.com/i/trending/2124052049947926890) · [wisevoter: NickEh30 skin claim](https://wisevoter.com/world/2026/11/27/leaker-claims-epic-disabled-nickeh30-fortnite-skin) · [Dexerto: N3on lookalike](https://www.dexerto.com/gta/ishowspeed-and-kai-cenat-shocked-as-gta-6-appears-to-feature-n3on-lookalike-3403397/) · [beebom: GTA 6 cameos](https://beebom.com/gta-6-cameos/)
