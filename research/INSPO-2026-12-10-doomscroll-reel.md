# Inspo 10 Dec: "Fact or Hype?" reel about a /doomscroll Claude skill

Source: https://www.instagram.com/reel/DgxfwEiIAED/ (itstundeanthony, credits @alassafi.ai; 101 s;
1.3K likes, 335 comments after 5 h). Watched frame by frame in the browser (no audio), so the notes below
come from what is on screen.

## What the reel shows
- A tool called **treg** ("OpenRouter for Tools", X handle @treg_ai) ships a `/doomscroll` skill for Claude:
  "Name a topic + a time window, get the posts worth seeing" across **X, TikTok, YouTube, Reddit, Hacker News
  and Product Hunt** at once, with `--since 1w` style windows. Open source per the launch post.
- The launch post's demo is **our niche**: "My agent watched 272 GTA-6 tips & easter eggs for $0.02".
  Its #1 result card: "Secret money stash", 14K views.
- In the reel the creator runs it in Claude on "trending TikTok videos": it returns a ranked list, each with
  view count, link and a one-line "why it's big", then opens the top ones.

## Lessons for us

1. **Demand data beyond YouTube autocomplete (tool, for the 2 Jan decision).**
   `pipeline/searchdemand.py` only sees YouTube autocomplete; Reddit is blocked on the pending Data API
   request; TikTok/IG have no demand feed at all. A cross-platform "GTA 6, last 7 days, ranked by views" scan
   is exactly the missing input for `config/search_terms.json` and the search desk.
   Caveats: third-party paid service (price is the poster's own claim), unverified, needs an account/key
   the owner would create. Only topic queries would leave the machine, no account data.
   **Not wired in: freeze until 2 Jan (only live + CR desk run).** Proposed for the 2 Jan review: one manual
   trial run ("GTA 6 easter eggs / tips / funny moments, since 1w") compared against that week's searchdemand
   sweep; adopt only if it surfaces clippable themes the sweep misses.

2. **"Tips / easter eggs / secret stash" is a live demand theme.** Matches the search-first strategy: these
   are `clip` verdicts in searchdemand (Easter egg / glitch), not blocked endings. When a streamer finds a
   hidden item, money stash or easter egg on screen, that is a search-desk candidate with a searchable phrase.

3. **Comment prompt that works without a title question.** The whole reel carries a fixed
   "☐ FACT or ☐ HYPE" overlay: a one-word answer anyone can type. Our 30 Nov data says flat statement
   titles beat questions, so keep titles flat and put the binary question in the **pinned comment / IG
   caption** instead (e.g. "Skill or luck?", "Real GTA 6 or mod?"). Do NOT copy the "Comment 'cc' for the
   guide" gate: most of its 335 comments are "cc" from a DM-automation giveaway; we have nothing to send,
   and it reads as engagement bait.

4. **Confirms existing rules, nothing new:** first frame already shows the payoff (the "GTA 6 came out last
   night" post + hook text at 0.3 s), creator face over screen = our split layout.
