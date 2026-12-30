# Clipping System: GTA 6 Live + Campaign Runner

Deadline: **Thu 19 Nov 2026** (GTA 6 launch). All times are in **Germany time (CET)**.

## 00. One command (added 18 Nov, combines everything below)
```
./launch.sh                      # preflight → live (start-live.sh) → YouTube watchers (en, de) → VOD catch-up worker
./launch.sh status               # what runs, posting window/cap per channel, VOD queue, last log lines
./launch.sh vod <url> [streamer] # queue a missed stream; the worker renders it at low CPU priority (+ DE)
./launch.sh approve              # review queue per channel → publish.py approve <clip> [--account de]
```
Ctrl-C once stops everything. Stops if preflight isn't READY (`FORCE=1` overrides). Skip parts with `NO_LIVE=1 / NO_POST=1 / NO_VOD=1`; choose channels with `POST_ACCOUNTS="en de"` (default: every account that is signed in). The start-live.sh settings (`MAX`, `MIN_SCORE`, `LANGS`, `NATIVE`, …) and a custom watchlist pass straight through. Logs: `output/live/logs/` (live-*, publish-<acct>-*, vod-*). VOD results: `output/vod/queue.done` / `queue.failed`.
Posting is still gated: in `mode awake` only clips you approve go up; `mode sleep` auto-posts score ≥ 75.
Instagram and TikTok are automated (see *Instagram auto-posting* and *TikTok auto-sending* below). Not automated yet: Twitch VOD chat (needs TwitchDownloaderCLI in `tools/twitchdl/`; YouTube VODs work).

## 0. Launch-day runbook (live first, VOD in the background)
**Today 18 Nov, 12:00 CET = NZ unlock.** xQc's title says "GTA 6 at 6AM EST" (12:00 CET); IShowSpeed's YouTube event shows "begins in 17 h" (≈02:00 CET Thu). Use today as the real dress rehearsal.

1. **11:40** Plug in power, close heavy apps, Wi-Fi strong (179 Mbps measured; 4 streams need ~30).
2. `.venv/bin/python pipeline/preflight.py` → must say READY.
3. `./start-live.sh` (Terminal, leave it open). Default watchlist, in priority order (why: [research/AUDIENCE.md](research/AUDIENCE.md)):
   - **Tier A** (big Shorts fan bases): `kaicenat yt:IShowSpeed caseoh_`
   - **German group** (max **1 slot**, `NATIVE_MAX=`; every clip also gets a DE render, auto-posts only to the DE channel): `trymacs montanablack88 zarbex xrohat pietsmiet`
   - **Tier B** (biggest English GTA 6 streams on 18 Nov): `xqc theburntpeanut typicalgamer lacy jasontheween darkviperau ohnepixel`
   - then `jynxzi zackrawrr plaqueboymax ludwig`. Ludwig is mainly for VOD catch-up now: few fan reposts, nobody searches "ludwig gta 6".
   - Every 2 min it records the **top 4 live** channels, **GTA 6 streams first** (category or title), then list order. Offline or non-GTA ones wait; a slot frees when a stream ends. No German slot: `NATIVE= ./start-live.sh`.
   - A chat/audio spike is an **anchor**, not a cut (20 Nov audit): ~125 s after it, 70 s before + 125 s after are cut from the 4-min buffer, scored, and below 35 go to `low/` without render. Renders run one at a time, **best score first**; `boundary.py` then picks the real edges (see §2c). Clip ready ≈ 4–5 min after the moment (was ≈ 90 s; the post-roll wait is the price of not cutting the payoff off).
   - Crash → restarts after 10 s. Mac stays awake while it runs. Log: `output/live/logs/`.
   - Busy day with a long queue: `MIN_SCORE=50 ./start-live.sh`. Fewer streams: `MAX=3`.
4. Clips: `output/live/<day>/<streamer>/<time>.mp4` + `.txt` (title, banner, caption, tags) + `.thumb.jpg`. Review on the phone (spoilers!), then post / `publish.py approve`.
5. **Background VOD catch-up** (second Terminal tab, while live runs, low CPU until it renders):
   `.venv/bin/python pipeline/vod.py <VOD url> --top 8` for streams that ended or didn't get a slot. Run it while live renders are idle; add `--no-render` to only cut + score and render later.

## 1. Launch timeline (researched 16 Nov)
| When (CET) | What | Why it matters |
|---|---|---|
| **Wed 18 Nov, 12:00** | New Zealand unlocks first (11:00 UTC). IShowSpeed reportedly travelled to NZ to play at that unlock. | The **first gameplay on earth**. Clips posted here have zero competition. Use it as the live test. |
| Thu 19 Nov, 00:00 | Germany / central Europe unlocks (midnight local) | German streamers go live. This feeds the DE account. |
| Thu 19 Nov, 01:00 | UK unlocks | UK streamers |
| Thu 19 Nov, 05:00 | YouTube 24h GTA 6 launch event pre-show (11 PM ET, 30+ creators) | Huge volume on YouTube Live |
| **Thu 19 Nov, 06:00** | **US unlock** (midnight ET; PS Store uses one US-wide timestamp, so West Coast also starts at 9 PM PT) | **Main event.** Kai Cenat (100% marathon), Adin Ross, and others start. Peak live window runs 06:00 to ~20:00 CET. |

Facts: PS5 and Xbox Series only. No PC and no GTA Online at launch, so the game is story mode only.
Ludwig: the user saw him announce a GTA 6 marathon in his own video (news sites haven't covered it yet). He is **priority #1 on the watchlist**: long marathon = hours of clip material. His start time is still unknown, so discovery auto-detects when he goes live.

## 2. Pipeline (each stage, its blocker, and the fix)
```
DISCOVER → CAPTURE → DETECT → CUT → TRANSCRIBE → EDIT/RENDER → REVIEW → STORE → PUBLISH → SUBMIT → TRACK
```
| # | Stage | How (cheapest path) | Blocker | Resolution |
|---|---|---|---|---|
| 1 | Discover | Twitch Helix `Get Streams?game_id=<GTA VI>` every 60 s, plus a manual watchlist. Pick the top N by viewers that are **inside a paying campaign**. | Needs a Twitch dev app (Client ID/Secret) | You create it at dev.twitch.tv (5 min, free) |
| 2 | Capture | `streamlink` per channel → ffmpeg 10 s segments in a **rolling 3-min ring buffer** in /tmp. About 50 MB per stream on disk, deleted automatically. | Bandwidth (≈4 Mbps per 720p stream). MacBook Air is fanless. | Max **4 streams at once** at 720p. Use the hardware encoder. Plug in power, `caffeinate`, lid open. |
| 3 | Detect | **No AI needed.** (a) Chat velocity spike via anonymous Twitch IRC + emote words (KEKW, LUL, 💀, "CLIP IT", W/L). (b) Audio loudness spike. (c) Twitch's own viewer-made clips via `Get Clips` sorted by views in the last 30 min. This is free crowd-sourced detection. | False positives | Score = chat z-score + loudness + clip-view velocity. Only score ≥ threshold goes forward. |
| 4 | Cut | From the ring buffer, take the 45 s before and 15 s after the spike | Spike happens before chat reacts (5–10 s delay) | Offset cut window −8 s |
| 5 | Transcribe | `mlx-whisper` locally on Apple Silicon (free). About 5–10 s per clip. | Not installed | `pip install mlx-whisper` (I do this) |
| 6 | Edit/Render | ffmpeg + ASS karaoke captions per STYLE.md. Layout auto-pick. Hook text written by Claude. | Style is v0 until your reference arrives | Send the YouTube reference link → lock v1 |
| 7 | Review | Local review page or Telegram bot on your phone: ✅ / ❌ / edit hook | You must be awake for the main window | Review is **mandatory** (spoilers, bans). Takes 10 s per clip. |
| 8 | Store | Google Drive for desktop in **Stream mode** → `GDrive/Clipping/{date}/{streamer}/` | Not installed | You install it and sign in (I can't enter your password) |
| 9 | Publish | Phase 1: post from your phone (Drive app → TikTok/IG). Phase 2: Instagram Graph API + a scheduler. | TikTok API is **private-only until app audit** (takes weeks) | Manual TikTok posting this week. Automate IG/YT later. |
| 10 | Submit | Paste the post URL into Content Rewards / clipping.net | Platforms have no public submit API | Manual, or I drive the browser with your approval |
| 11 | Track | Log every clip → views at 1h/6h/24h | — | A simple CSV/Sheet. Doubles down on hooks that work. |

## 2c. Decision flow (20 Nov audit: boundaries, grounded text, calibrated review)
All thresholds live in `config/clipping.json` (no code change to tune; `pipeline/clipcfg.py` prints the effective values).
1. **Anchor → candidates** (`pipeline/boundary.py`). The spike only marks *where*; the capture keeps 70 s before / 125 s after. Candidates: `short` (−20/+45 s), `normal` (−40/+75), `extended` (−60/+120) around the anchor, the context gate's window, the meta writer's START/END and `tight` (the old fixed window). Each is refined: start on a sentence start with ≥ 8 s setup; end past every included payoff's reaction, never mid-sentence, never during a loud reaction, never right after a replay cue, a second big peak just after the end is pulled in. Score 0–10 = setup, escalation, payoff, reaction, continuity, clean end, dead air, length, story overlap. Best wins; a safer/longer **fallback** is stored. Clips may run to 90 s (`final_max_extended`) when the story needs it, else 58 s.
2. **Context gate = ranking, not a veto** (`moment.py`). Only nudity, mostly-menus or "nothing happens" (score < `moment.hard_min` 4) skip a render; vague/not-visible concerns are recorded as `soft` and the clip still renders.
3. **Text written last, grounded** (`titler.py` → `grounding.py`). Writer gets the final-cut transcript with timestamps, the frame scan of the final cut and fixed facts (streamer, category, source). A deterministic check then flags: wrong streamer, wrong game, teased/unshown outcomes, quotes not in the cut, claims only found in trimmed footage, translations with different names/numbers. Flagged fields get a simple true line (his own sentence, or the reaction title).
4. **Review with severities** (`review.py` + `policy.py`). Reviewers see ~36 time-labelled frames, a per-second loudness track and the aligned transcript, and must report findings as BLOCKER / FIXABLE / PREFERENCE with a timestamp/field + evidence. Safety BLOCKERs (nudity, slur, doxx, self-harm, spoiler) reject as before; other BLOCKERs must be verified (ffmpeg, grounding or 2 reviewers). FIXABLE → one targeted repair (retitle, fallback window re-render, recut, captions, no-cam, drop DE) + re-review; still there → **hold** (kept for you, never auto-posted, deleted after 12 h unless approved). PREFERENCE never vetoes. Approve when quality ≥ 6 or ≥ 2 PASS; a split decision auto-posts only with `review.auto_post_split: true` (default off: it waits in the panel as "policy OK · your call").
5. **Safe learning** (`learn.py`). Only BLOCKER/FIXABLE findings rank rules; new distilled/post-mortem rules are **proposals** (`learn.py proposals`, `enable ID`, `disable ID`) measured against later clips; nothing enters a prompt until enabled. Post-mortem may only lengthen the capture window.
6. **Decision record** beside every clip: `CLIP.decision.json` (trigger, all candidates + why they won/lost, final edges, title evidence map, each reviewer's severity-tagged findings, disposition). Panel: "ⓘ why" on each card. Deleted clips keep theirs in `output/youtube/decisions/`.
Tests: `pipeline/test_clip_decisions.py`, `pipeline/test_reaction_floor.py`. Replay on real artifacts: `pipeline/replay_eval.py` → `research/AUDIT-REPLAY.md`.

## 2b. Score gate + VOD catch-up (added 18 Nov, ported from Clippy)
**Score gate (live.py).** Every chat spike gets a moment score 0–100 *before* rendering: chat (max 60: spike ratio + share of reacting messages) + audio (max 40: loudest half-second 16 s before → 2 s after the spike vs the clip's loud-talking level). Below `--min-score` (default 35) the raw 51 s clip goes to `output/live/<day>/<streamer>/low/<time>_sNN.mp4` with **no render and no Haiku call**. The score is logged in `clips.jsonl`. Forced `--test-clip` clips skip the gate. Raise the bar on busy days: `--min-score 50`.

**VOD catch-up (pipeline/vod.py).** For streams you missed (Ludwig overnight, Rivet recordings):
```
.venv/bin/python pipeline/vod.py https://www.twitch.tv/videos/<id> --top 8
.venv/bin/python pipeline/vod.py "https://www.youtube.com/watch?v=<id>" --streamer ludwig --top 8
```
It reads the whole chat, finds spikes with the same detector as live, downloads **only** the 51 s around the best ones (yt-dlp `--download-sections`), scores them, and renders the winners with render_seam.py. Output: `output/vod/<id>/`. `--no-render` = cut + score only; `--from/--to` (seconds) = part of the VOD. Tested 18 Nov on a 4.5 h Ludwig stream: chat scan < 1 s, about 40 s per section download, about 75 s per render.
Twitch VOD chat needs **TwitchDownloaderCLI** in `tools/twitchdl/` (one-time install, see the setup note in the 18 Nov chat). YouTube needs nothing extra.

## 3. Campaign track (runs overnight, independent of GTA)
**Rivet Live** (Content Rewards): $3 CPM on TikTok + IG, min $3, max $100 per clip, $940 of $1,000 budget left.
Rules: 30–60 s vertical, **one CTA per clip split 50:50** (sign up for Rivet Live / download the app), hook in 1–2 s, subtitles always, TikTok-native. No match guarantees, no NSFW, no competitor digs.
**Ad label (always, unless the brief says otherwise):** render with `render_seam.py … --ad` (or `vod.py <url> --ad` for Rivet recordings). That puts `#ad #Werbung` at the start of the caption and adds an AD line to the `.txt`. When posting, also turn on TikTok's "Content disclosure → Branded content" toggle or Instagram's "Paid partnership" label. See RULES.md §7.
Source footage and 1 requirement are only visible **after you join** (you must click Join and accept the terms yourself).
Overnight job: download Rivet recordings → detect moments → render 2 CTA variants → Drive → morning review.

**clipping.net**: the dashboard needs your login (the in-app browser was blocked from opening it). Tell me which campaign you mean, or allow the site, so I can read its rules.

## 4. The money question (read this)
- Random GTA 6 clips of streamers **do not pay by themselves.** Content Rewards and clipping.net only pay for **campaigns** (a streamer or brand funds a budget). → On Wednesday, check which **streamers with active clipping campaigns** will stream GTA 6, and point the pipeline at *them*.
- Without a campaign, GTA 6 clips build **your own accounts** (followers, later Creator Rewards). That is still valuable on launch day, when demand peaks.
- Rockstar's policy removes **isolated cutscene / story-spoiler videos**, especially monetized ones. → Clip **streamer reactions and gameplay chaos**, never raw cutscenes or the ending.
- Hundreds of clippers will post the same moments. You win on **speed (<10 min after the moment)** plus **a better hook** plus **transformative editing**. Raw re-uploads get "unoriginal content" suppression.

### Platform payouts (own accounts)
- **YouTube Shorts**: needs YPP (1,000 subs + 10M Shorts views in 90 days). Plain streamer clips count as **"reused content"**. That can demonetize the *whole channel*, and since Oct 2026 Shorts also gets less reach. → Every clip needs our own layer: hook text, edits, captions, commentary/context. Third-party-claimed Shorts over 60 s are not monetizable → keep GTA clips **under 60 s**.
- **TikTok Creator Rewards**: needs 10k followers and videos **over 1 min**, original content. Not reachable this week.
- **Instagram**: no general Reels payout in Germany (only invite bonuses).
- So in launch week the real money is **campaigns**. Own-account money comes months later, and launch week is when you build the audience for it.

### Student status (international student, residence permit for study)
Not legal advice. Check this with the International Office / Studierendenwerk advice (free).
- **Visa first**: a study residence permit usually allows *employment* (140 full days), but **self-employment needs approval from the Ausländerbehörde**. Look at the Zusatzblatt of your eAT card: "Selbständige Tätigkeit nicht gestattet" means you must ask before you earn. Unapproved self-employment can risk the permit. This matters more than the tax.
- **Gewerbe**: legally you register when the activity *starts*, not after the first payout. Registering late is an administrative offence (fine possible). In practice, small late registrations are usually just processed.
- **Tax**: below the basic allowance (~€12k/year total income) no income tax. Kleinunternehmer rule = no VAT under €25k revenue. Keep every payout receipt from day 1.
- Safe order: email the Ausländerbehörde now → register the Gewerbe once allowed → withdraw payouts. Earnings can usually sit in the platform balance meanwhile.

## 5. Languages
Use separate accounts per language (EN main, DE second), not 2 subtitle tracks on one video. The algorithm pushes by audience language. Claude translates the hook and captions. DE streamers (Thu 00:00) are native DE content.
TikTok and IG auto-translate captions, so do multi-language only where it is cheap (it is automatic in the pipeline).

## 6. Cost (minimal setup)
| Item | Cost |
|---|---|
| streamlink, ffmpeg, yt-dlp, mlx-whisper, Python | €0 (open source) |
| Twitch API | €0 |
| Google Drive | €0 (15 GB free if raws are deleted daily). 100 GB = ~€2/month if needed |
| Claude for hooks/captions | Your Pro plan (manual batches) or a small API key with a €5 cap for full automation |
| Posting scheduler | €0 this week (manual) |
| **Total this week** | **€0–7** |
Note: Claude Pro has usage windows. The live pipeline must be **plain scripts** that run without me. I'm only needed for setup, fixes, and caption batches. Don't plan on a Claude session running for 24 h.

## 7. What I need from you (ordered by priority)
1. **YouTube reference link(s)** of the editing style you love, plus the zip of old edits (tools only).
2. **Twitch dev app**: create it at dev.twitch.tv/console (redirect `http://localhost:3000`). Put the ID/secret into `~/Documents/Clipping/.env` yourself.
3. **Google Drive for desktop**: install it, sign in, choose Stream files.
4. **Join Rivet Live** on Content Rewards (you accept the terms) and open clipping.net for me.
5. **Posting accounts**: TikTok + IG (EN; DE optional). Warm them up now: post 1–2 normal GTA clips and engage for 15 min per day.
6. OK to install: `streamlink`, `mlx-whisper`, Python libs (into a venv in this folder).
7. Optional: Anthropic API key (€5 cap) for unattended captions. Optional: Telegram bot token for phone review.
8. Thursday: Mac plugged in, on Ethernet/strong Wi-Fi, and you awake 06:00–14:00 CET to approve clips.

## 8. Build plan to Thursday
- **Mon night**: research ✅, style v0 ✅, workflow ✅. Waiting on items 1–4.
- **Tue**: install tools → build discover/capture/detect/render → **test live on GTA V RP streams** (live right now, same game style). Rivet overnight run.
- **Wed morning**: full dry run end to end; Drive sync; review flow on phone.
- **Wed 12:00**: NZ unlock, the first real run.
- **Thu 00:00 → 20:00**: production. EU streamers first, then the US wave at 06:00.

Sources: Forbes/TechTimes/PlayStation-store reports on unlock time; Streams Charts (YouTube 24h event); Sportskeeda (Kai Cenat 100% marathon, streamer lineup); Beebom (Ludwig's comments); Insider Gaming / finalboss.io (Rockstar spoiler policy); Twitch dev forums (Create Clip limits).

## 9. YouTube auto-posting → @liveshorts_gamez000 (added 18 Nov)
`pipeline/publish.py` uploads finished clips as Shorts and then sets each clip's `.thumb.jpg` (from thumbs.py) as the custom thumbnail. It reads the clip logs from live.py and vod.py, so new clips are picked up automatically. Clips posted once are never posted again (`output/youtube/posted.jsonl`).

**One-time setup (≈10 min, you do it, it's free):**
1. console.cloud.google.com → new project "clipping" → *APIs & Services → Library* → enable **YouTube Data API v3**.
2. *OAuth consent screen* → External → add your Google account as a **Test user**.
3. *Credentials → Create credentials → OAuth client ID → Desktop app* → download the JSON → save as `~/Documents/Clipping/.secrets/youtube_client_secret.json`.
4. youtube.com/verify on the channel (phone verification, needed for custom thumbnails).
5. `.venv/bin/python pipeline/publish.py auth` → sign in in the browser and **pick the @liveshorts_gamez000 channel**. The script refuses to post to any other channel.

**Daily use:**
```
.venv/bin/python pipeline/publish.py queue              # what's waiting
.venv/bin/python pipeline/publish.py approve all        # or approve <clip.mp4> ...
caffeinate -i .venv/bin/python pipeline/publish.py watch            # posts approved clips, 15 min apart, max 20/day
caffeinate -i .venv/bin/python pipeline/publish.py watch --auto --min-score 60   # hands-free (no spoiler review!)
```
Title = BANNER + `#shorts`, description = CAPTION + credit + tags, category Gaming, not made for kids. `--dry-run` shows everything without signing in.

**Known limits:**
- **API audit:** YouTube can lock uploads from an *unaudited* Google Cloud project to **private**. The script warns when that happens. The fix is the free "YouTube API Services audit" form, which takes days. Google's docs disagree on whether this still applies in 2026, so do one test upload first.
- **Shorts thumbnails:** custom Shorts thumbnails rolled out from July 2026, YPP channels first. If YouTube refuses with a 403, the video still goes live with an auto frame and the script stops retrying thumbnails for that run.
- **Quota:** roughly 100 uploads per day per project by default. It resets at 09:00 CET. The script's own cap counts per *quota day* (09:00 → 09:00 CET), not per calendar day.

**GTA 6 launch run (30–60 h, one channel):**
```
caffeinate -i .venv/bin/python pipeline/publish.py watch --launch   # leave running the whole launch
.venv/bin/python pipeline/publish.py status --launch                # window, cap used, next slot, streak
.venv/bin/python pipeline/publish.py mode sleep                     # before bed: auto-post score ≥ 75, ≥ 35 min apart
.venv/bin/python pipeline/publish.py mode awake                     # back: approved clips only
```
`--launch` reads `output/youtube/schedule.json` every loop (edit it live, times in CET):

| Window (CET) | Gap | Cap per quota day |
|---|---|---|
| Wed 09:00 → Thu 01:30 pre-launch | 25 min | 10 (saves budget for the peak) |
| Thu 01:30 → 09:00 **PEAK** (Speed, US unlock) | 10 min | 30 (same quota day as pre-launch) |
| Thu 09:00 → 21:00 launch day (EU) | 15 min | 12 |
| Thu 21:00 → Fri 05:00 **launch day US PEAK** | 10 min | 26 |
| Fri 05:00 → 09:00 US West Coast | 20 min | 30 |
| **Every day Fri 20 → Mon 30 Nov** (quota day 09:00 → 09:00): | | |
| 09:00 → 15:00 EU day / US asleep | 45 min | 3 |
| 15:00 → 21:00 US morning + EU evening (Sat/Sun: until 18:00) | 30 min | 7 |
| 21:00 → 05:00 **US PEAK** (Sat/Sun: from 18:00) | 12 min | 20 |
| 05:00 → 09:00 US West Coast late | 25 min | 24 |

Caps are cumulative within a quota day, so ~70% of each day's uploads land in the US evening (US = biggest Shorts market, highest CPM). US 18–23 h ET = 00–05 h CET; weekends start earlier. These peak hours are general platform knowledge, not measured on our channel yet. After ~1 week, check YouTube Studio → Analytics → "When your viewers are on YouTube" and edit `schedule.json`. Old file: `schedule.pre-uspeak.json`.

**Before each peak, read [RISKS.md](RISKS.md)** and run its 5-step checklist.

## Saturation: everyone posts GTA 6 (added 18 Nov)
On launch week, thousands of clippers post the same streamers under `#gta6`. What we do about it:
1. **Speed is our edge.** Live pipeline → post within 10–20 min of the moment. Manual clippers need 1–2 h. In the first hours after a moment, the clip with the moment gets the views; later ones are duplicates.
2. **Niche hashtags carry it, `#gta6` only once.** render_seam writes exactly `#streamer #gta6<moment> #gta6 #gaming|#twitch`, where the moment tag is e.g. `#gta6glitch #gta6npc #gta6police #gta6fail #gta6physics`. No `#fyp/#viral`.
3. **Searchable titles.** `quote... - Streamer`. From day 3–5, people search "gta 6 <streamer>" / "<streamer> funny moments".
4. **Don't look like a repost.** Chat jumps, black-screen chat, banner and story cut (STYLE v3–v5) make the clip different from the 50 raw reposts of the same moment, and count as transformation for YouTube's reused-content rule.
5. **Pick moments others skip.** Big clippers all cut the same top 3 moments per stream. The `talk` type (streamer says something wild, not GTA) and smaller GTA streamers (top-4 recorder) face less competition.
6. **Ranking compilations** ("ranking GTA 6 day-1 moments 😭", v4 candidate) are a format, not a moment, so they can't be duplicated by a faster clipper.
7. **DE account:** far fewer clippers in German. Same clip, translated render, near-empty competition. Give it the native streamers via `accounts.json → streamers`.
8. **Read the flood.** If a clip of the same moment is already above ~100k views when ours is ready, post it anyway only if our edit adds something (chat, story). Otherwise skip it and wait for the next moment.

**DE channel (`--account de`):** every command takes `--account` (default `en`). Each account has its own sign-in (`.secrets/youtube_token_<acct>.json`), approval list and posted log (`output/youtube/<acct>/`), and cap. Sleep mode and the launch schedule are shared.
```
.venv/bin/python pipeline/publish.py auth --account de          # pick the German channel; the account locks to it
caffeinate -i .venv/bin/python pipeline/publish.py watch --launch --account de   # one watch per account, own terminal tab
.venv/bin/python pipeline/publish.py approve --account de <clip.mp4>
```
Settings live in `output/youtube/accounts.json`. DE has `"streamers": ["trymacs", "montanablack88", "zarbex", "xrohat", "pietsmiet"]` (set 18 Nov), so auto and sleep mode post those native-language streamers there. **Streamers listed under one account are never auto-posted on another** (EN skips the German ones; approve by hand to override).
- **No clip goes to two channels.** A clip already posted on one account is skipped on the others, unless a translated version exists.
- **Translated versions:** if `CLIP.de.mp4` (+ `CLIP.de.txt`, `CLIP.de.thumb.jpg`) sits next to a clip, the DE account uploads that instead. They come from render_seam.py, see "DE renders" below.
- **In auto and sleep mode, DE only posts** translated versions or clips from its `streamers` list. English renders reach them only when you approve them by hand.
- A sign-in refuses a channel that already belongs to another account.
- **All accounts share one Google project's quota** (~100 uploads/day). With three channels, keep the combined caps under that.

Guards: at most 3 uploads in a row from one streamer (`--max-streak`). If only that streamer has clips ready, the next one waits twice the gap. Auto and sleep mode never post clips without a moment score or older than 6 h (`--max-age`). Clips you approved by hand always qualify.

**DE renders (added 18 Nov).** The same cut and shots as the English clip, with a translated banner, spoken subtitles, emphasis words, end card ("JETZT LIVE") and sidecar (title, caption, tags, pin). One z.ai/Haiku call (~5 s), plus one ffmpeg pass. Chat messages stay as they were typed.
- `start-live.sh` does it by default: `--langs de` for clips scoring ≥ 70 (`LANG_MIN=60`, or `LANGS=` to switch it off). The English render saves a kit (`CLIP.kit/`, the cut plus the plan). A second worker renders `CLIP.de.mp4` and its thumbnail from that kit **only while no English render is waiting**, then deletes the kit. English clips are never slowed down.
- VOD catch-up: `vod.py ... --langs de` renders the version right after each English clip.
- By hand: `render_seam.py SRC ... --out X.mp4 --langs de`, or `render_seam.py --from-kit X.kit --langs de`.
- If a translation comes back incomplete, the DE version is skipped. The DE channel then never auto-posts an English clip in its place.


## Taken from Clippy (added 18 Nov, 15:00)
Three ideas from Cuong's Clippy (github.com/ancuong1610/Clippy), now in render_seam.py, so live, VOD and DE renders all get them:
1. **Chat safety filter** (`pipeline/chatfilter.py`): before chat is drawn or sent to the AI, it drops lines with slurs (EN + DE, leetspeak and spaced-out spellings too), sexual content, links, emails, phone numbers, addresses, dox talk, and copy-paste walls over 200 chars. It also drops lines from users whose name is a slur. The render log prints `chat filter: dropped N unsafe msg(s)`. Self-test: `.venv/bin/python pipeline/chatfilter.py`.
2. **Name fixes in captions:** the existing AI call also returns `FIXES: fortnight>Fortnite, lucha>Lucia`, applied to the subtitle words. It only applies to one-word mistakes that are actually in the transcript, never to common words. Log line: `caption fixes: …`.
3. **TikTok / Instagram caption files:** every render writes `CLIP.tiktok.txt` (searchable title + 4 tags, ≤150 chars + credit) and `CLIP.ig.txt` (title, caption, credit, tags), plus `CLIP.de.tiktok.txt` etc. for translations. Open them on the phone and paste. Ad clips get the label and the branded-content reminder.
Backups: `backups/render_seam-before-chatfilter-1455.py`.

## Taken from Clippy, round 2 (added 23 Nov)
Re-audit of Clippy at `238979d`: `research/CLIPPY-ISSUES-3.md`. Ported, all tunable in `config/clipping.json`:
1. **Judge fields** (`moment.py`, same single Haiku call): the context gate also returns `payoff_pts`, `stakes`, `legible`, `surprise` (0-10), `kind` (crash_fail, stunt, weird_world, rage, scare, roast_take, story, first_time, action, cutscene, talk, idle), `cutscene` and `streamer_caused`. A cutscene he didn't cause is capped at score 6: it still renders but ranks below gameplay. They're saved in `CLIP.decision.json` → `gate` and `CLIP.review.json` → `meta.brief`.
2. **Cold-open tease** (`render_seam.py`, section `tease`): the Short opens with 1.5 s of build-up that ends 0.3 s before the impact, then plays from its start. The impact is the gate's `beat_at`, refined to the sharpest loudness rise in the cut's audio, so there's no extra model call. It's skipped for talk, story and cutscene clips, when there's no clear impact, or when the payoff is less than 8 s into the clip. It's applied in `final_render`, so EN, DE and review re-renders all get it. The render log prints `tease: …`, and `CLIP.decision.json` → `final.tease` records it. `CLIP.review.json` is shifted onto the video's clock.
3. **Posting time** (`publish.py`, section `posting`): an optional `window`, an optional **slot test** (`slots`: each posting day, 06:00-06:00 CET, uses the next slot in turn) and a random 0-`jitter_min` wait before each upload. `publish.py status` shows them. `posted.jsonl` records the slot.
4. **Instagram Story** with every Reel (`publish_ig.py`, `instagram.story`, `--no-story`). A failed Story never fails the Reel. Log: `output/instagram/stories.jsonl`.
5. **Disk cleanup** (`pipeline/cleanup.py`, launch.sh service `cleanup`): below-bar raw windows in `*/low/` were 150 GB on 23 Nov. Score < 30 and older than 3 d → deleted. The rest, older than 24 h → shrunk to 640 px (about 7x smaller) and kept for `replay_eval.py`. Dry run: `.venv/bin/python pipeline/cleanup.py`. Start it: `./launch.sh start cleanup`.
6. **Analytics** (`analytics.py report`): new quality tables by kind, legibility, tease vs no tease, post hour (CET) and slot.

## Content Rewards 30-minute submit desk (added 20 Nov)
**Off since 30 Dec** (owner: run without me), and so are the TikTok drafts. To bring the desk back: `./launch.sh start crsubmit`.

Content Rewards only takes a post if its URL is submitted **within 30 min of publishing** (terms §7.12), and it has no creator API. So `pipeline/crsubmit.py` does not submit for you; it makes sure you don't miss the window. `launch.sh` runs it as the `crsubmit` service (`NO_CR=1` skips it; `./launch.sh start crsubmit` adds it to a running pipeline).
- When a Short from a mapped streamer is processed and **public** on YouTube: macOS alert with sound, Short URL on the clipboard, campaign page opened. Second alert at 10 min left. At 30 min it is marked MISSED. Private uploads are flagged as not submittable.
- Config `output/contentrewards/campaigns.json`: streamer → campaign. **Nothing alerts until you set `"joined": true`** on a campaign you joined. One streamer = one campaign (a post can go to only one campaign, §7.11).
- After you submit: `.venv/bin/python pipeline/crsubmit.py done <url|id>` (or `done all`). `crsubmit.py next` copies the most urgent URL again; `status` shows countdowns (also in `./launch.sh status`).

## Instagram auto-posting (added 20 Nov)
`pipeline/publish_ig.py` posts Reels through Instagram's **official** Content Publishing API (no browser bots, which break Instagram's terms and get accounts blocked). It mirrors YouTube: every clip the `en` YouTube account has published **public** in the last 12 h goes out as a Reel with its `CLIP.ig.txt` caption (max 5 hashtags, Instagram's cap). Pace: one per 20 min, max 20 per 24 h (`--gap`, `--daily-max`; Instagram's own API cap is 100/24 h). Never posts a clip twice. `launch.sh` runs it as the `instagram` service as soon as `.secrets/instagram.json` exists (`NO_IG=1` skips it); `./launch.sh start instagram` adds it to a running pipeline.

**One-time setup (you, ~20 min; Meta needs your own login, so Claude can't do this part):**
1. Instagram app → Settings → Account type and tools → switch to a **Professional account** (Creator is fine).
2. developers.facebook.com → Create app → use case "Manage messaging & content on Instagram". The app must belong to a business portfolio (Meta creates one if asked). Development mode is enough.
3. **New apps (Unified login, Meta's default since late 2026, no Facebook Page needed):** Use cases → Instagram → Customize → "API setup with Unified login" →
   a. *Configure your app* → Create new configuration (defaults are fine; `instagram_content_publish` must be ticked) → Redirect URL: any HTTPS URL you own → Save.
   b. *Generate access tokens* → Add account → invite your account as **Instagram Tester**; accept it at instagram.com → Settings → Website permissions → Apps and websites → Tester invites.
   c. Generate token → copy it (shown once; system-user token, never expires).
   d. `.venv/bin/python pipeline/publish_ig.py auth` → answer **1** → paste the token (hidden).
4. **Older apps (Graph API Explorer):** link a Facebook Page, get a User Token with `instagram_basic`, `instagram_content_publish`, `pages_show_list`, `pages_read_engagement`, run `auth`, answer **2**, paste App ID + App Secret + token. It is swapped for a non-expiring Page token.
5. Either way the token lands in `.secrets/instagram.json` (chmod 600). Steps 3a/4 can also skip ads/messaging/comments permissions: posting only needs `instagram_basic` + `instagram_content_publish`.
6. Check: `publish_ig.py check` (account + API posts used), `publish_ig.py queue`, `publish_ig.py run --dry-run`.

**Tested 20 Nov (first real post worked):** this account's upload is rejected above ~43 s (`ProcessingFailedError`), so `publish_ig.py` skips clips over `--max-secs 42` (0 = no limit; try it if Meta lifts the limit). The upload goes to the `uri` Meta returns with the container (API v27.0).

Content Rewards: add `"instagram"` to `"accounts"` in `output/contentrewards/campaigns.json` and Reels get the same 30-min submit alerts (an IG Reel and a YouTube Short of the same clip are two separate posts).

**Instagram cover + Content Rewards views gate (added 20 Nov):**
- Each Reel gets the big-text YouTube cover (`CLIP.thumb.jpg`) burned onto its first frame (1/30 s), so the profile grid and Reels tab show it. `--no-cover` turns it off. Cached copies live in `output/instagram/covered/` (safe to delete).
- You cannot wait for a clip to go viral before submitting: Content Rewards only takes a URL within 30 min of publishing. So `campaigns.json` has `"min_views"` per campaign (0 = alert on every post) and `"check_after_min"` (default 8). The desk reads the Reel's views about once a minute after that and alerts the moment it reaches `min_views`; under it at 2 min left → marked `below`, no alert. `"accounts": ["instagram"]` = only Reels count (add `"en"` for Shorts).
- Control map: YouTube = `NO_POST=1` / `./launch.sh stop publish-en`; Instagram = `NO_IG=1` / `./launch.sh stop instagram` (+ `--gap`, `--daily-max`, `--max-secs`); Content Rewards = `NO_CR=1`, `"joined"` and `"min_views"` in `campaigns.json` (re-read every 15 s, no restart).

## TikTok auto-sending (added 24 Nov, from Clippy)
`pipeline/publish_tiktok.py` sends clips through TikTok's **official** Content Posting API, the way Clippy does it. It mirrors YouTube exactly like Instagram: every clip the `en` account published **public** in the last 12 h, newest first, never twice, never a repost of a clip TikTok already has. `launch.sh` runs it as the `tiktok` service once `.secrets/tiktok.json` exists (`NO_TT=1` skips it; `./launch.sh start tiktok` adds it to a running pipeline).

**How a clip reaches TikTok (`tiktok.mode` in `config/clipping.json`):**
- `draft` (default): the video lands in the TikTok app's **inbox**. The caption (`CLIP.tiktok.txt` + up to 2 trend tags) goes to your phone through [ntfy](https://ntfy.sh) and shows as a Mac notification. Posting = open TikTok → inbox notification → paste caption → Post. TikTok only lets apps it has **audited** post publicly, so this is the only way to get public posts until then.
- `direct`: posts by itself (needs the `video.publish` scope). Before the audit TikTok only accepts `privacy: "SELF_ONLY"` (only you see it). After the audit passes, set `privacy` to `"PUBLIC_TO_EVERYONE"` and `mode` to `"direct"`; no code change.
- Ad clips: `direct` sets TikTok's branded-content toggle; `draft` adds the "turn on Content disclosure → Branded content" reminder to the phone push.
- Pace: one per 45 min, max 6 per 24 h (`--gap`, `--daily-max`). Clippy landed on 3–5/day; more near-identical clips a day cuts reach.
- The big-text cover goes onto the first frame like on Instagram (`--no-cover` turns it off).

**Trend tags (Clippy):** once a week (or daily during a launch), open TikTok Creator Search Insights, pick the 2 searches with the most views / fastest rise, and run `.venv/bin/python pipeline/publish_tiktok.py tags "#tag1" "#tag2" --source "where from"`. They're added to every TikTok caption for 3 days, then `tiktok.search_tags` is used (empty = none). `tags` with nothing clears them.

**One-time setup:**
1. developers.tiktok.com → Manage apps → Connect an app. Add the products **Login Kit** and **Content Posting API** (and **Display API** for stats). Platform: Desktop (or Web).
2. Login Kit → Redirect URI: `http://localhost:8791/callback/` (Desktop apps may only use localhost / 127.0.0.1 with a port; the script catches the redirect). Type it at `auth` exactly as registered, trailing slash included.
3. Scopes: `user.info.basic` + `video.upload` (both come with the two products). `video.list` (stats) needs Display API, `video.publish` needs Direct Post; ask for them with `auth --scopes …`. In sandbox mode add your TikTok account as a target user.
4. Pick a hard-to-guess ntfy topic, subscribe to it in the ntfy phone app, and put it in `.env` as `NTFY_TOPIC=…` or in `tiktok.ntfy_topic`. Anyone who knows the topic can read the captions (public text anyway), nothing else goes there.
5. `.venv/bin/python pipeline/publish_tiktok.py auth` → client key, client secret (hidden), redirect URI → approve in the browser. Direct mode: `auth --scopes user.info.basic,video.upload,video.publish,video.list`.
6. `publish_tiktok.py check` (account, scopes, which privacy levels TikTok allows you), then `run --dry-run` to see the next captions.
The access token lasts 2 h and refreshes itself (TikTok hands out a new refresh token each time; it is saved). If the service is off for 180 days, run `auth` again. Secrets live in `.secrets/tiktok.json` (chmod 600). Log: `output/tiktok/posted.jsonl`.

**Stats:** `perf.py` pulls TikTok views / likes / comments / shares every 6 h along with YouTube and Instagram (`publish_tiktok.py stats` prints them now). A draft gets its TikTok id only when you tap Post, so posts are matched to their clip by caption, same as Clippy.

**Controls:** `NO_TT=1` / `./launch.sh stop tiktok`; `--gap`, `--daily-max`, `--max-age`; `tiktok.mode` / `privacy` / `search_tags` in `config/clipping.json` (read on every send).

## What works: real views → lessons (perf.py, 24 Nov)
`pipeline/perf.py` runs as the `perf` service (`NO_PERF=1` skips it). Every 6 h it pulls the real numbers (YouTube EN + DE: views, likes, length, copyright blocks, age restriction; Instagram: views, reach, avg watch time), joins every post with what the pipeline knew (streamer, source, trigger, score, moment kind, length, posting hour ET, how many uploads in the 2 h before, title shape, tease) and compares hits (100+ views) with dead posts (≤5) once a post is a day old. Every 12 h the cheap LLM writes a "why" over winners vs dead posts.
- Panel 📊 tab → **📈 What works**: totals per platform, alerts (blocked / age-restricted videos), lessons with **✓ enable**. Full tables: `research/PERFORMANCE.md`.
- Lessons are proposals until you enable them (`perf.py enable ID` works too). Enabled ones go to `output/perf/applied.json`, which `clipcfg.py` merges over `config/clipping.json`, so they take effect without a restart:
  clip length cap (`boundary.final_max_extended`), per-streamer score bar (`perf.streamer_adjust`, live.py), score floor (`perf.score_floor`, live.py), posting window (`posting.window`), titler examples from your own winning titles (`perf.title_examples`).
- `perf.auto_enable` (off) would apply lessons backed by ≥ `perf.auto_min_n` posts by itself.
- Upload titles/descriptions now star strong swears (`publish.py clean_text`): a title with "fuck" came back age-restricted (no Shorts feed).

## Second chance for dead Shorts (repost.py, 24 Nov)
**Off since 28 Dec 2026** (`research/DIRECTION-2027.md`): the service is not started and `repost.max_per_quota_day` 0 holds queued reposts, rescue reposts included. Reminders now come from the `cleanup` service.
The `repost` service (`NO_REPOST=1` skips it) runs once a day at `repost.run_at` (10:00 CET). From perf.py's real numbers it picks EN Shorts ≥ 48 h old with ≤ 20 views (not copyright-blocked, not a streamer whose bar a lesson raised, clip score ≥ the floor, never twice, video file still on disk), best score first, max 3 a day, and fixes each one up:
trim to 56 s around the payoff if longer than 58 s · 1.5 s cold-open tease of the payoff · new title / caption / pin / thumbnail (titler sees the channel's winning titles) · swears starred at upload. The burned-in banner stays (old render kits are gone).
The repost (`CLIP.rp1.mp4`) is approved for EN and only released inside `repost.window` (12:00–18:00 CET = 6–12 ET, the channel's best bucket), 90 min apart; a missed slot rolls to the next day. Instagram never gets a second copy. `repost.hide_original` is ON (24 Nov): within 10 min of a repost going live, its original is set PRIVATE (reversible in Studio). That needs a second EN sign-in that may edit privacy, done once with `.venv/bin/python pipeline/repost.py auth` (token `.secrets/youtube_token_manage.json`; the upload token stays upload+readonly). Without it the service just logs a reminder.
`repost.py plan` (dry run) · `repost.py status` · settings in config/clipping.json "repost".

## Continuity: farm VODs when the big streamers are quiet (vodstory.py watch, 24 Nov)
Every `stories` check (20 min), after the ended-stream pass: if **every watchlist streamer is offline**, or some are live but **no clip worth rendering came out for `backlog.quiet_min` (90) min**, it farms `backlog.per_pass` (2) story contexts from their GTA VODs of the last `backlog.days` (7), best viewer-clip contexts first, round-robin across streamers, already-done contexts skipped. Streamers with a raised bar (`perf.streamer_adjust` > 0, e.g. kaicenat) are left out. Turn off with `"backlog": {"enabled": false}` in config/clipping.json.

## Reminders
`config/clipping.json` → `"reminders": [{"text": ..., "due": "YYYY-MM-DD HH:MM"}]` (CET). When due: a red ⏰ chip in the panel top bar (click **done** to clear it) and a macOS notification every 6 h from the `cleanup` service.


## Copyright music + blocked uploads (24 Nov)
- `pipeline/musicdetect.py`: PANNs MobileNetV1 AudioSet tagger (`pipeline/models/panns/`, 23.6 MB, runs on CPU in ~1-2 s per Short). review.py adds its music spans to the reviewers' facts (`tech.music_s / music_ratio / music_spans`); policy.py turns a > 60 s clip with music under at least half of it into a `copyright_music` BLOCKER (repair: recut). Off switch: `MUSIC_DETECT=0`. Check a file: `.venv/bin/python pipeline/musicdetect.py CLIP.mp4`.
- Reviewers: a recognizable song under most of the clip = `copyright_music` (BLOCKER > 60 s, else FIXABLE); an unmasked swear in TITLE/BANNER/THUMBNAIL = `profanity_text` (FIXABLE). `pipeline/profanity.py` masks swears in the banner, thumbnail and upload text.
- The 58 s cap now also cuts the tail (render_seam.cap_segments), so Shorts no longer post at 1:25-2:21.
- Blocked upload: `.venv/bin/python pipeline/repost.py rescue CLIP.mp4 VIDEO_ID START END "why"` reposts only the musicless part (queued after the day's reposts) and deletes the blocked original once the new one is live; `repost.py delete VIDEO_ID "why"` deletes outright. Both need the manage sign-in (`repost.py auth`) and log to `output/repost/deleted.jsonl`.
