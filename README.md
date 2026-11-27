# Clipping

**A machine that watches livestreams for you, cuts out the funny or crazy bits, and turns them into vertical Shorts.**

You give it a list of streamers (Twitch or YouTube). While they're live, it records the last few minutes of each stream. When chat explodes or the audio spikes, it saves that moment, transcribes it, finds where the moment really starts and ends, and renders a 9:16 clip with captions, a title and a thumbnail. AI reviewers check every clip before it can go out. Clips that pass can be posted to YouTube Shorts, Instagram Reels and TikTok, either automatically or after you tap "approve" on your phone.

It also works on finished streams (VODs). Paste a link and it finds the best moments in hours of footage.

> ⚠️ **Read the [Warnings](#warnings-read-this-before-you-post-anything) section before you post anything.** Clipping other people's streams is a copyright gray area. This tool won't post a clip unless you tell it you have the right to.

---

## What it does, step by step

```
 find who's live → record → spot a moment → cut → transcribe → render the Short
        → AI review (3 reviewers) → rights check → you approve (or sleep mode) → post → learn from views
```

1. **Find.** Every 2 minutes it checks which streamers on your watchlist are live and records the top few (4 by default).
2. **Record.** Each stream goes into a rolling 4-minute buffer on disk. Old footage is deleted as new footage comes in, so it doesn't fill your drive.
3. **Spot a moment.** A chat spike (lots of `KEKW`, `💀`, "CLIP IT") or a loud audio spike marks a possible moment. No AI is needed for this step.
4. **Cut.** It takes the footage around the spike and works out the real start and end: the setup, the payoff, the reaction. It doesn't just cut a fixed window.
5. **Transcribe.** Whisper runs locally on your Mac (free, private) to get word-by-word captions.
6. **Render.** ffmpeg builds the vertical video: facecam on top, gameplay below, animated captions, a banner, and an end card. A text model writes the title, caption and hashtags. If the clip is inside a GTA 6 mission people search for, the mission name goes into the title and description (see [Search-first clips](#search-first-clips-since-27-nov-2026)).
7. **Review.** Three AI reviewers watch frames and read the transcript. They reject clips that are boring, cut off the payoff, show story spoilers or cutscenes, or have titles that lie about what happens.
8. **Rights check.** A clip is only posted if `config/rights.json` says you're allowed to post that streamer on that platform. The default is **no**.
9. **Post.** Approved clips go out at a steady pace, so the channel doesn't look like a spam bot.
10. **Learn.** It reads back real view counts and adjusts which titles, streamers and clip types it prefers.

Everything can be watched and controlled from a small web panel, including from your phone on the same Wi-Fi.

---

## What you need

### Hardware
- **A Mac with Apple Silicon (M1 or newer).** The transcription uses `mlx-whisper`, which only runs on Apple Silicon. Intel Macs, Windows and Linux are not supported as-is.
- **A good, stable internet connection.** About 4 Mbps per recorded stream at 720p. 25+ Mbps is comfortable for 4 streams. Ethernet beats Wi-Fi.
- **Free disk space.** 20 GB minimum, more if you keep your clips. Recordings are deleted after rendering, but finished clips pile up in `output/`.
- **Power.** Keep the Mac plugged in, lid open. A fanless MacBook Air gets hot and slows down with 4 streams. Use fewer streams (`MAX=2`) if it struggles.

### Software (install these first)
| Tool | What it's for | Install |
|---|---|---|
| Python **3.12** | runs the pipeline | `brew install python@3.12` |
| `ffmpeg` | cutting and rendering video | `brew install ffmpeg` |
| `streamlink` | recording live streams | installed by `requirements.txt`, or `brew install streamlink` |
| `yt-dlp` | downloading VODs and YouTube streams | `brew install yt-dlp` |
| `node` | used by some helpers | `brew install node` |
| `claude` CLI ([Claude Code](https://claude.com/claude-code)) | AI review, backup titles | `npm install -g @anthropic-ai/claude-code`, then run `claude` once to sign in |

No [Homebrew](https://brew.sh)? Install it first.

### Accounts and keys
| What | Needed? | Where to get it | Where it goes |
|---|---|---|---|
| **Twitch developer app** (Client ID + Secret) | **Yes** | [dev.twitch.tv/console](https://dev.twitch.tv/console) → Register Your Application (free, 5 minutes) | `.env` |
| **Claude subscription** (Pro or Max) | **Yes** | claude.ai. The `claude` CLI uses it for reviews | signed in via `claude` |
| **z.ai API key** | Recommended | z.ai. Cheap, fast main text model for titles. Falls back to Claude if missing | `.env` |
| **Google Cloud project with YouTube Data API v3** | Only to post to YouTube | [console.cloud.google.com](https://console.cloud.google.com): create a project, enable "YouTube Data API v3", create an OAuth client (Desktop app), download the JSON | `.secrets/youtube_client_secret.json` |
| **Instagram** sign-in | Optional | see `pipeline/publish_ig.py` | `.secrets/instagram.json` |
| **TikTok** developer app | Optional | see `pipeline/publish_tiktok.py`. Sends drafts to your TikTok inbox; you press post in the app | `.secrets/tiktok.json` |
| **ntfy** topic | Optional | [ntfy.sh](https://ntfy.sh), free phone push notifications | `.env` |

`.env` and `.secrets/` are in `.gitignore`. **Never commit them.**

---

## Setup (first time)

**1. Get the code and install Python packages**
```bash
git clone https://github.com/ndinh02/clipping.git
cd clipping
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
```
This pulls in Whisper, PyTorch and OpenCV, so it's a big download (a few GB). The Whisper model itself downloads on the first transcription.

**2. Create `.env`** in the project folder:
```bash
TWITCH_CLIENT_ID=your_client_id
TWITCH_CLIENT_SECRET=your_client_secret
ZAI_API_KEY=your_zai_key        # optional but recommended
NTFY_TOPIC=some-long-random-name   # optional, for phone alerts
```

**3. Sign in to YouTube** (skip if you don't post to YouTube)
```bash
mkdir -p .secrets
# put the OAuth JSON you downloaded at .secrets/youtube_client_secret.json, then:
.venv/bin/python pipeline/publish.py auth
```
A browser opens. Sign in with the Google account that owns the channel. For a second channel: `publish.py auth --account de` (accounts are listed in `output/youtube/accounts.json`).

> In Google Cloud, if your OAuth consent screen is in **"Testing"** mode, the sign-in **expires after 7 days**. Go to OAuth consent screen → **Publish app** to avoid that (no verification needed for your own account), or re-run `auth` every week.

**4. Set your watchlist and rights**
- **Watchlist:** `lanes/streamer/lane.json` → `"watchlist"`. Order = priority. Twitch logins as-is, YouTube channels as `yt:Name`.
- **Rights:** `config/rights.json`. Add one record per streamer you're allowed to post (see [Warnings](#warnings-read-this-before-you-post-anything)). Without a record, clips are made but **never posted**, so keep the watchlist and the records in step: drop a streamer from the watchlist (and the farm's `output/vod/stories/farm.json`) rather than leaving them without a record. Check with:
  ```bash
  .venv/bin/python pipeline/rights.py status
  ```
- **Optional game focus:** copy `config/topic.example.json` to `config/topic.json` to favour one game (e.g. GTA 6). `"only": true` records only that game.

**5. Run the preflight check**
```bash
.venv/bin/python pipeline/preflight.py
```
It checks tools, keys, the Claude CLI, Whisper, fonts, disk space, power and network speed in about 20 seconds. Fix anything marked ❌ until it says **READY**.

---

## Everyday use

**Start everything:**
```bash
./launch.sh
```
That one command runs the preflight check, the live recorder, the review gate, the posting watchers, the VOD worker and the web panel. Every part restarts itself if it crashes, and the Mac is kept awake. Press **Ctrl-C once** to stop everything.

**Useful commands:**
```bash
./launch.sh status                      # what's running, posting windows, queues, panel link
./launch.sh vod <url> [streamer]        # queue a finished stream (VOD) for clipping
./launch.sh approve                     # list clips waiting for your approval
./launch.sh stop                        # stop everything
./launch.sh kaicenat xqc yt:IShowSpeed  # use a different watchlist just this once
```

**Approve clips:**
```bash
.venv/bin/python pipeline/publish.py queue          # what's waiting
.venv/bin/python pipeline/publish.py approve all    # or: approve <clip.mp4>
```
Or use the panel at **http://localhost:8790**. The link for your phone (it includes a secret key) is shown by `./launch.sh status`.

**Posting modes:**
- `publish.py mode awake`: only clips **you** approve go up (default, safest).
- `publish.py mode sleep`: auto-posts clips scoring ≥ 75, at a slower pace, while you sleep. Unreviewed by a human, so see the spoiler warning below.

**Handy switches** (put them in front of `./launch.sh`):
| Switch | Effect |
|---|---|
| `MAX=2` | record at most 2 streams at once (slow internet or hot Mac) |
| `MIN_SCORE=50` | only render stronger moments |
| `QUALITY=720p60,720p,best` | lower recording quality, less bandwidth |
| `NO_POST=1` | make clips but don't post anything |
| `NO_LIVE=1` / `NO_VOD=1` | skip live recording / VOD worker |
| `NO_IG=1` / `NO_TT=1` | skip Instagram / TikTok |
| `NO_PANEL=1`, `PANEL_LAN=0` | no panel / panel only on this Mac |
| `LANES="gta6-gameplay"` | run a different lane (see below) |
| `FORCE=1` | start even if preflight complains |

**Where the clips end up:** `output/live/<day>/<streamer>/<time>.mp4`, with a `.txt` next to it (title, banner, caption, hashtags) and a `.thumb.jpg`. Logs are in `output/live/logs/`.

---

## Lanes (kinds of clips)

Each folder in `lanes/` is one kind of clip job, described by its `lane.json`:

| Lane | On by default | What it makes |
|---|---|---|
| `streamer` | ✅ | Live reactions from your watchlist, popular Twitch clips to fill gaps, VOD catch-up, story Shorts from finished playthroughs, game "jank" clips |
| `content-rewards` | ✅ | Watches your posted Shorts and alerts you within the 30-minute window to submit them to a Content Rewards campaign you joined |
| `gta6-gameplay` | ✅ | Gameplay-first GTA 6 clips from any English VOD (streamers with a rights record): a mission he's playing and his reaction, where people get stuck, funny and relatable moments. Never cutscenes, endings or story reveals. Viewer clips that only carry the stream's title are ignored. |
| `casual-shorts` | ❌ | ≤35-second GTA 6 music reactions and funny gameplay. Detector-confirmed music clips are TikTok-only; other approved clips can go to both platforms. |

Pick lanes with `LANES="streamer content-rewards" ./launch.sh`. With no `LANES`, every lane marked "on by default" runs: `streamer`, `content-rewards`, and `gta6-gameplay`.

---

## Search-first clips (since 27 Nov 2026)

The channel's best Short got **98% of its views from YouTube search**: people typed "gta 6 breakfast run", the name of a story mission. Feed-only clips top out around 1K views. So the pipeline now aims at moments people **search for by name**, and packages every upload so it can be found. Research behind this: `research/yt-studio-2026-11-27/` (`NICHE-DEEP-DIVE.md`).

| Piece | What it does | Where |
|---|---|---|
| Search names | Mission, place and side-character names people type into YouTube. A clip grounded in one gets the name in its title and description. | `config/search_terms.json`, `pipeline/searchname.py` |
| Mission cards | Reads the pink mission title card off the stream or VOD (OCR), so a clip knows which mission it's in. | `pipeline/missionwatch.py` |
| Search boost | A moment that just missed the score line is still made if it's inside a searched mission: Breakfast Run +15; Hidden Charges, Island Dreams, Heist Planning, Pool Boy, Run Away With Me +10; a tail +5. Edit `search_boost` to change it. | `config/search_terms.json`, `pipeline/vod.py` |
| Mission hunter (titles) | Finds Twitch viewer clips whose title names a mission. Feeds the farm and gameplay-lane ranking. Rare in practice (3 of 66K cached clips). | `pipeline/missionhunt.py` |
| Mission hunter (OCR) | Service `missionscan`: reads the farm's VODs for mission title cards *before* moments are picked. For each of a VOD's 12 best clip contexts it reads the context plus up to 25 min before it, stopping at the first card. That gives mission spans (card → MISSION PASSED, next card or 40 min). A farm context or gameplay moment inside a searched mission gets its search boost. About 70 s per 5 VOD minutes, niced, best contexts first. Shares its cache with mission cards. | `pipeline/missionscan.py`, `output/vod/stories/missionscan.json` |
| Upload packaging | Description adds "gta 6 \<mission\> reaction". Hashtags add `#gtavi #gta6clips`. Keyword tags carry the search phrases. | `pipeline/publish.py` |
| Thumbnail | For split-layout clips, the clip's own frame (face on top, game below), with a 1–3 word label naming the moment: the mission, a quoted shout ("NEON!"), or words from the checked title. | `pipeline/thumbs.py` |

```bash
.venv/bin/python pipeline/missionhunt.py --generic      # which cached viewer clips name a mission
.venv/bin/python pipeline/missionscan.py plan           # OCR hunter: which contexts still need their mission read
.venv/bin/python pipeline/missionscan.py scan --chunks 12   # one pass (~14 min); `spans` = report from cache only
.venv/bin/python pipeline/searchname.py "BREAKFAST RUN"  # what a piece of on-screen text grounds
.venv/bin/python pipeline/thumbs.py CLIP.mp4 --force     # rebuild one cover (--label "..." to override)
```

**Stays blocked (owner decision, `RULES.md` §6):** ending reactions, cutscene-led clips, story reveals and multi-streamer mashups. Rockstar takes these down, and a takedown is a copyright strike. Risk check: `research/yt-studio-2026-11-27/RISK-ENDINGS-CUTSCENES.md`.

---

## Warnings (read this before you post anything)

### 1. You probably don't own the content
Streams belong to the streamers, and games (and their music) belong to the publishers. **Giving credit is not permission.** In many countries (including Germany) there's no "fair use". Posting someone's stream without permission can get you copyright strikes, and **three strikes deletes a YouTube channel**.

That's why the **rights gate** exists and is **on by default**: nothing is posted unless `config/rights.json` has a record for that streamer + platform + date. Valid reasons are a licence, a clipping campaign you've joined (e.g. the streamer's official Content Rewards campaign), or written permission. There's also `accepted_risk`, which means "I'm posting without permission and I accept that". Use it only if you understand what that means. It never counts for Content Rewards.

### 2. Spoilers and cutscenes get channels removed
Publishers (e.g. Take-Two for GTA) take down story spoilers and cutscenes. The reviewers try to catch them, and flagged clips are put on **manual hold** (`rights.py clear CLIP --by NAME` to release one). But **AI reviewers can miss things.** Sleep mode posts without a human looking. Only use it for streamers you trust not to rush the story.

### 3. Game music gets Content ID claims
In-game radio is licensed music. A music detector tries to catch it, but claims can still happen. Check YouTube Studio → Content → Copyright after your first uploads.

### 4. Don't look like a spam bot
A new channel posting 30 near-identical Shorts in a few hours gets upload limits or reduced reach. The pacing (gap between posts, daily caps, max 3 in a row from one streamer) is there for a reason. **Don't raise the caps on day one.** Phone-verify your YouTube channels to get higher upload limits.

### 5. Ads must be labelled
If a clip is paid for (a campaign, a sponsor), it must say so (`#ad`, `#Werbung` in Germany). The rights record's `disclosure` field adds the label automatically. Don't remove it.

### 6. It uses your Claude subscription
The AI review runs through the `claude` CLI on **your** plan. If you use Claude Code heavily at the same time, you can run out of your usage window, and reviews stop until it resets. During busy streaming hours, keep other Claude sessions short. The 📊 tab in the panel shows what the pipeline is spending.

### 7. Keep your keys secret
`.env` and `.secrets/` hold passwords and sign-in tokens for your channels. Never commit them, never paste them in chat, never put them in a screenshot. The panel link contains a secret key too, so don't share it.

### 8. Your Mac has to stay on
If the Mac sleeps, restarts or loses internet, everything stops. Turn off automatic macOS updates during long runs, don't close the lid, and stay plugged in.

### 9. Twitch and YouTube rules still apply
Recording streams and reading chat must stay within each platform's terms of service. Don't use this to re-upload whole streams, and respect any streamer who asks you to stop clipping them.

**This is a personal project, provided as-is, with no guarantees.** You are responsible for what gets posted from your accounts.

---

## When something goes wrong

| Problem | What to try |
|---|---|
| Preflight says ❌ | Read the line, it tells you what's missing. Fix it, run preflight again. |
| No clips appear | `./launch.sh status`. Is anyone on the watchlist live? Look in `output/live/logs/live-*`. |
| Clips are made but never posted | Most likely the rights gate: `.venv/bin/python pipeline/rights.py clip <clip.mp4>` says why. Also check you're in `mode awake` and approved them. |
| "sign-in expired" in the publish log | `.venv/bin/python pipeline/publish.py auth` (see the 7-day note in Setup). |
| Clips arrive very late or the Mac is hot | Use `MAX=2` or `MIN_SCORE=50`. Moments not rendered within 40 min are dropped automatically. |
| Titles are generic ("Streamer in GTA 6 😭") | Both text models failed. Check `ZAI_API_KEY` and that `claude` is signed in. |
| A service keeps restarting | Look at its log in `output/live/logs/`. To restart one after a code change, kill only its `.venv/bin/python` process; its loop brings it back. **Never start a second copy by hand.** |

---

## Where things are

| Path | What's there |
|---|---|
| `launch.sh` | the one entry point (start, stop, status, restart loops) |
| `lanes/` | the clip jobs and their settings (`lane.json`) |
| `pipeline/` | one Python file per step: `render_seam.py` (rendering), `review.py` (AI review), `rights.py` (rights gate), `publish*.py` (posting), `panel.py` (web panel), `preflight.py`, … |
| `config/` | settings you can change without touching code: `clipping.json` (cut lengths, scoring), `rights.json`, `topic.json`, `search_terms.json` |
| `WORKFLOW.md` | the detailed runbook |
| `RULES.md` | what a good clip is, what's not allowed |
| `STYLE.md` | the editing style (captions, layout) |
| `RISKS.md` | what can go wrong during a big stream night and how it's guarded |
| `research/` | notes, learned rules, post-mortems |
| `output/` | clips, logs, queues (not in git, can get very large) |
