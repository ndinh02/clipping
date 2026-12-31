# Direction for 2027 (written 28 Dec 2026)

## Where the channel stands (our own logs)

- YouTube views gained per day: about 1,500-3,000, flat, with quiet days near 300-500. No sharp drop.
- Views by posting week: 19.5k (16 Nov, launch), 11.1k, 10.5k, 8.1k, 8.7k, 12.1k (21 Dec). Older weeks had longer to collect.
- Posts of the last 14 days: median 583 views. The 2 Jan bar is 150.
- Traffic, 29 Nov - 27 Dec: Shorts feed 34.2k, YouTube search 9.9k, everything else about 1.2k.
- Revenue: none. All 6 Content Rewards records are `off_topic` (never submitted).

## What changed outside

- **YouTube, 1 Oct 2026** ([TeamYouTube post](https://support.google.com/youtube/thread/470890423)): the Shorts feed gives
  less reach to channels that mainly re-upload other creators' videos without their own commentary, unique edits or
  storytelling. Cutting, captioning and titling someone's stream is close to that description. The post names the
  Shorts feed only, not search.
  - The channel started after this date, so our data has no before/after. Treat it as the ceiling, not a proven cause.
- **Instagram, 30 Apr 2026** (third-party reports, not checked at source): accounts that mostly repost are no longer
  recommended to non-followers.
- **Campaign money** ([Content Rewards list](https://contentrewards.com/articles/which-streamers-allow-clipping), data to
  26 Dec): no official GTA 6 campaign; the Kai GTA 6 pool stopped taking clips on 24 Nov; several $2/1k campaigns are
  paused. Lacy has a $25k pool listed.
- **GTA 6 Online**: no official date. Reports point to about mid-2027 at the earliest.
- **Early 2027 releases** (third-party calendars, dates vary): Stranger Than Heaven 15 Jan, Metro 2039 4 Feb, Tomb Raider:
  Legacy of Atlantis 12 Feb, Fable 23 Feb.

## Owner decision, 30 Dec: run without me

The owner does not want to take part. The proposal and the 4-week test below are **not going ahead**: both need
the owner's voice and attention.

- Posting: YouTube Shorts and Instagram Reels, automatic.
- Off: TikTok drafts (needed a tap on Post), Content Rewards submit alerts (needed a manual submit, so no campaign income).
- Held clips are never posted; they delete themselves after 12 h (ending clips after 7 days).
- Streamer posting stops 1 Feb 2027 unless the owner renews `config/rights.json`.
- After a Mac restart the pipeline starts itself at login (`tools/com.clipping.autostart.plist`). Someone still has to
  log in.
- Still manual: that login and expired sign-ins.

## Proposed (not adopted): fewer clips, each with something of ours in it

1. **Own take on every Short.** Your voice (or your face) adds a setup, a verdict or a comparison. A template voiceover
   that only describes the screen is what the policy calls a minor change. 1-2 a day.
2. **Search first.** Titles and topics that people type ("breakfast run" variants are our biggest search terms). Search is
   not named by the feed change.
3. **One story format a week.** "5 ways players broke X", with narration. `pipeline/ranking.py` can build the cut; it is
   no longer scheduled.
4. **Licensed first** when a campaign accepts our platforms.
5. **One new game in February** (Fable is the biggest), tried for two weeks next to GTA 6.

## 4-week test (4-31 Jan)

| arm | posts | judge at |
|---|---|---|
| with your commentary | 1 a day | 72 h feed views, 7 d search views |
| current auto clips | 2 a day | same |

Keep commentary if its median is at least 1.5x the auto arm with 20+ posts each. If neither arm beats 150, apply the
2 Jan rule from `research/ROAST-ROOM-2026-12-03.md`.

Not built yet: mixing a recorded voice track into the render.

## Removed or switched off on 28 Dec

| what | why |
|---|---|
| `gta6-gameplay` lane, Topic Radar | 6 posts, median 5.5 views; nothing rendered since 15 Dec; radar gave the same 80 candidates daily |
| ranking service (code kept) | none of its compilations was ever posted |
| `small-streamers` lane | 2 posts; no new clips since 19 Dec |
| `casual-shorts` lane | 1 clip ever |
| overflow service (file kept, used for its title filter) | 1 post, 8 views; 5% passed review |
| repost service (file kept, queued reposts held) | 3 posted, median 9 views; a repost is a re-upload. Also holds `repost.py rescue` uploads |
| jank clips | YouTube median 3 views on 7 posts |
| typicalgamer, nickmercs, angryginge13 | 0-9% hit rate |
| dsshadow, promptreplay, searchaudit, searchdemand | one-off or never-used tools |

Code is in git history. Uncommitted work from before the cleanup is saved in `backups/pre-cleanup-2026-12-28/`.

## Dates

- **31 Jan 2027:** the `accepted_risk` records for the 27 kept streamers expire (extended 28 Dec, owner decision). The
  dropped and small streamers still expire 31 Dec.
- **2 Jan:** the freeze decision.
