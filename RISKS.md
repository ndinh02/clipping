# Peak-hour risks (written 18 Nov 2026, before the US unlock)

✅ = guard is in the pipeline now · 👤 = you need to do it · ⚠️ = known gap, no fix yet

Run `.venv/bin/python pipeline/preflight.py` before each peak (≈ 01:00 CET and ≈ 20:30 CET). It checks every item marked "preflight".

## 1. Our machine and network
| Risk | What happens at peak | Prevention |
|---|---|---|
| **Unstable internet** (measured **5 → 52 Mbps** within a minute, 18 Nov 12:45) | Recorders stall, the buffer has holes, clips cut into black. Everyone streaming GTA 6 at home makes it worse. | ✅ preflight measures it. ✅ `QUALITY=720p60,720p,best ./start-live.sh` halves bandwidth. 👤 Use Ethernet or sit next to the router. Use `MAX=2` if preflight shows < 25 Mbps. |
| **MacBook Air throttles** (no fan): 4 recorders + Whisper + renders | Renders slow down, the queue grows, and clips arrive an hour late, after the moment is old news. | ✅ preflight shows the CPU speed limit. ✅ **Moments not rendered within 40 min are dropped** (`MAX_LAG_MIN`). Best scores render first. 👤 Hard surface, lid open, `MAX=3` if it gets hot. |
| **Mac sleeps or restarts** | Everything stops overnight. | ✅ `caffeinate` in start-live.sh, auto-restart of live.py. 👤 **Don't close the lid.** 👤 **Turn off automatic macOS updates tonight** (System Settings → General → Software Update → Automatic updates). An overnight update restart kills the run. |
| Disk full | Recorders and renders fail. | ✅ preflight (174 GB free now). Sources are deleted after each render. |

## 2. Text models: z.ai (main) and Claude (backup)
| Risk | What happens | Prevention |
|---|---|---|
| **z.ai rate limit or outage.** Each clip makes up to 2 calls (EN meta + DE translation), ~60 calls/h at peak | Banners and titles fall back to Claude Haiku (13 s instead of 1 s). | ✅ automatic fallback (llm.py). ✅ preflight tests both. |
| **Both models down** | Before: empty title/tags → upload titled with the banner or "GTA 6 moment". | ✅ **New:** fallback title `{streamer} in GTA 6 😭`, tags `#streamer #gta6funny #gta6 #twitch` and a caption. The clip still renders and posts, just with a weaker hook. |
| **Claude Pro limit used up by Claude Code.** The Haiku backup (`claude -p`) shares your Pro 5-hour budget with this chat | If you work with me heavily during the peak and z.ai then fails, the backup is also gone. | 👤 **Don't run long Claude Code sessions 01:30–09:00 CET and 21:00–05:00 CET.** Short fixes only. z.ai carries the load. |
| `claude` CLI asks for login or update in the background | The backup hangs until it times out (120 s per clip). | ✅ preflight runs a real Haiku call. |
| z.ai key sits in `~/.zshrc` (`claudia`) | If you edit or rename that function, z.ai silently stops. | 👤 Leave `claudia()` as it is this week, or put `ZAI_API_KEY` in `.env`. |

## 3. Claude Code itself (me)
| Risk | Prevention |
|---|---|
| **An edit of mine breaks a file live.py is using.** Every render starts `render_seam.py` fresh, so a bad edit breaks *all* following renders immediately. | ✅ Backup taken: `backups/pipeline-before-risk-guards-*.tar.gz`. Rule for peak hours: I only change files after `py_compile` + a test render on `research/facecam/jynxzi_vod.mp4`. Rollback: `tar xzf backups/<file>.tar.gz`. |
| **I report something as done that isn't wired up.** Example found today: titles were written into `TITLE`, but publish.py uploaded the `BANNER`. | ✅ Fixed (TITLE is uploaded now). Before peak, run `publish.py run --dry-run` and read the titles yourself. |
| **My numbers are general knowledge, not measured on your channel.** US peak hours and "~100 uploads/day" quota are examples. | ✅ quotaExceeded/uploadLimitExceeded pause the watcher until 09:00 CET. 👤 After a week, check Studio → Analytics → audience times, plus Google Cloud → APIs → YouTube Data API → Quotas. |
| The chat session ends, compacts or hits limits mid-peak | Nothing depends on me. live.py, publish.py and start-live.sh are plain scripts. |

## 4. YouTube
| Risk | What happens | Prevention |
|---|---|---|
| **Sign-in expires.** If the Google Cloud OAuth consent screen is in "Testing" mode, refresh tokens die after **7 days** (≈ 25 Nov, mid long-tail). | Before: the upload watcher crashed and stayed dead. | ✅ **New:** the watcher survives errors, logs "❌ sign-in expired → publish.py auth" and retries every 10 min. ✅ preflight tests each account's sign-in (en ✅, de ✅). 👤 Google Cloud Console → OAuth consent screen → **Publish app** (works without verification for your own account), or re-auth every 6 days. |
| Uploads forced to private (unaudited API project) | Clips are invisible. | ✅ Checked: your last upload went **public**. publish.py warns if it ever goes private. |
| **Spam signals**: a new channel posting 30 near-identical Shorts in 8 h | Upload limit, or videos held for review / limited reach. | ✅ gap ≥ 10 min, caps, max 3 in a row from one streamer. 👤 **Phone-verify each channel** (higher upload limits). Keep caps as set; don't raise them on day 1. |
| Network or API error during an upload | Before: a crash. | ✅ retries ×5 for the upload, and the watcher now keeps running. Posted clips are deduped via posted.jsonl. |

## 5. Content and rights
| Risk | What happens | Prevention |
|---|---|---|
| **GTA 6 in-game radio** (licensed songs) is audible | Content ID claim → no monetization, maybe blocked in some countries. | ⚠️ No automatic fix yet. 👤 Check Studio → Content → "Copyright" after the first 10 uploads. If claims pile up, I can add music detection to duck the game audio (future). |
| **Story spoilers / cutscenes** (Take-Two removes them, 3 strikes = channel gone) | Strike. | ✅ RULES.md: reactions and chaos, no cutscene-led clips, no spoiler titles. ⚠️ Sleep mode posts unreviewed (score ≥ 75). 👤 Use sleep mode only for streamers you trust not to rush the story. |
| Streamer copyright (Germany: no fair use) | Takedown. | See RULES.md. Credit, link and transformation (chat, banner, story cut) are on every clip. |
| Rivet campaign clips posted without `#ad #Werbung` | Legal (UWG) + campaign rejection. | ✅ `--ad` flag adds the label automatically. |

## 6. Sources
| Risk | Prevention |
|---|---|
| Big GTA streamers on **Kick** (e.g. Adin Ross) | ⚠️ Not supported (Twitch and YouTube only). Skip them. |
| Twitch ad breaks / purple screen at the start | ✅ `--twitch-disable-ads`. |
| Speed's YouTube chat replay is off | ✅ live.py reads the live chat (30 s delayed). |
| Watchlist streamer goes offline | ✅ The slot is freed and the next live GTA 6 stream takes it (top-4 picker). |

## Quick checklist before each peak
1. `.venv/bin/python pipeline/preflight.py` → everything ✅ (speed < 25 Mbps → `QUALITY=720p60,720p,best`, `MAX=2`)
2. Ethernet or close to the router, plugged in, lid open, auto-updates off
3. `publish.py status --launch` → right window, cap not used up
4. `publish.py run --dry-run` → read the titles
5. Close Claude Code (or keep it to short questions)
