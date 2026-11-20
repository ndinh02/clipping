# Clippy review: issue drafts for ancuong1610/Clippy

Tested 18 Nov 2026 at commit `6a44f9b`. `uv run pytest`: 36 passed.
Live test (`clipfarm run --test-trigger 100`, ~3 min): kaicenat (Twitch) + ishowspeed (YouTube Live), both playing GTA 6.
Then render, thumbnail, `queue add/approve/list` and `post --dry-run`.
Not tested: `make` (the AI titles step, no OpenRouter key on this Mac) and a real Composio upload (no key).

Each `## Issue` block below is one GitHub issue: the heading is the title, the body follows it.

---

## Issue 1: YouTube chat reader restarts every ~40 s and creates fake spikes
**Labels:** bug, high priority

**What happens.** In `chat.ytdlp_chat`, yt-dlp exits roughly every 40 s on a live stream. The log keeps printing
`youtube chat https://www.youtube.com/@IShowSpeed/live ended/unavailable; retry in 30s`. During the 30 s retry pause
the EWMA baseline decays toward zero. Then the first ~10 s batch after reconnecting is read as a spike.

**Evidence (IShowSpeed, 3 min).** 3 "spikes" (ratio 10.2x, 4.4x, 4.8x). In all 3 clips `chat_timed` has
**0 messages in the 29 s before the spike** and then everything at t=29-30 s. The messages are "hi", "low audio",
"w speed", not reactions. The first one scored **91** (chat 51 + audio 40), so it passes `min_score`,
`min_queue_score` and the chat-column threshold (70), and it would get the chat column.
The detector saw 3 msgs/5 s while the real chat runs at hundreds of messages a minute.

**Fix ideas.**
- Keep one long-running yt-dlp process (or read YouTube's `live_chat` continuation directly); don't wait 30 s between retries.
- Mark the detector "not ready" after a chat gap > N s: reset the warm-up instead of keeping a decayed baseline.
- Test: feed the detector a 30 s gap followed by a burst and assert that no event fires.

## Issue 2: no end-to-end mode: `run` only cuts raw clips
**Labels:** enhancement, high priority

To use Clippy as "one tool an agent invokes", `run → make → queue add → (approve) → post` must chain together.
Right now `run` stops at the raw `.mp4` + `.json`, so every later step has to be started by hand or by an agent
in a loop.

**Proposal.**
- `clipfarm auto` (or `run --make --queue`): for every clip with score ≥ `min_score`, run `make` in a worker queue
  (one at a time, best score first, so 10 channels don't start 10 Whisper jobs at once), then `queue add` with the
  thumbnail, then post on a schedule (see issue 4).
- Agent interface: `--json` output on every command (one JSON object/line, no mixed logs on stdout), stable exit
  codes, and a `clipfarm status --json` (channels live/offline, clips waiting, queue counts, last error).
  An MCP server or a Claude skill on top of that is then trivial.
- `--test-trigger` clips score ~0 (no real spike), so they always go to `low/` and the test never reaches `make`/`queue`.
  Let forced test clips skip the gate so the full path can be tested.

## Issue 3: the posting queue uploads duplicates and never sets the thumbnail
**Labels:** bug

1. **Duplicates.** `queue add` on the same `_short.mp4` twice creates two items, and `post` would upload both
   (reproduced: `queue add … --force` ×2 → 2 approved items, both in `post --dry-run`). Dedupe by source clip
   path or file hash, and keep a `posted` log that `add` checks.
2. **Thumbnail.** `queue add --thumb` copies `thumb.jpg` into the item, but `post_composio` never uploads it. The
   dry-run args have no thumbnail and there is no `thumbnails.set` call. `make` also writes thumbnails that are
   never connected to the queue. Either call YouTube's thumbnails.set (Composio action, if one exists) after the
   upload, or drop the option.

## Issue 4: posting has no spacing, daily cap or channel check
**Labels:** enhancement

`post` uploads everything in `approved/` back to back (2 s apart). On launch day that means 20 Shorts in a minute,
which looks like spam to YouTube and wastes the clips.
- `--gap` minutes between uploads, `--daily-max`, and a max-streak-per-streamer rule; a `watch` mode that posts one
  item per gap.
- `COMPOSIO_USER = "stream-chaos-clips"` is hard-coded. Anyone else using the repo posts through that user id.
  Make it config, and before uploading, check that the connected channel matches a `channel` setting so a clip
  never lands on the wrong channel.
- Handle `quotaExceeded`/`uploadLimitExceeded`: pause until the quota resets instead of moving every remaining item
  to `failed/`.

## Issue 5: recorder doesn't skip Twitch ads
**Labels:** bug

`recorder.py` runs streamlink without `--twitch-disable-ads`. Without Turbo, every (re)connect and every mid-roll
puts ad segments into the buffer, and a spike during an ad cuts the ad into the clip. Add
`--twitch-disable-ads` (streamlink filters the ad segments). Not seen in my 3-minute test; this comes from reading
the code. Our own pipeline uses the flag.

## Issue 6: facecam crop runs past the cam into the streamer's chat overlay
**Labels:** bug, layout

On kaicenat the detected box was `(0.0706, 0.3843, 0.1071, 0.2049)`. Kai's cam ends at about y≈0.50, and his
on-screen chat sits right under it. The stacked Short shows a strip of that chat text under the face
("…ooks good", "…lease put your cam in"). `detect_facecam` seems to expand the face box by a fixed ratio rather
than find the cam rectangle's edges. Fix idea: snap to the cam border (edge/contrast change around the face), or
clamp the expansion where the frame content changes.

## Issue 7: first run downloads ~1.6 GB with no warning; add `clipfarm doctor`
**Labels:** enhancement, setup

- The first `make` downloads `whisper-large-v3-turbo` (~1.6 GB) from Hugging Face before it can transcribe. Here
  the first render took ~8 min. On launch day that would delay the first clips.
- `face.py` downloads YuNet from `opencv_zoo/raw/main/...`: an unpinned branch with no checksum.
- Proposal: `clipfarm doctor` that pre-fetches both models, pins a commit + sha256 for YuNet, and checks ffmpeg,
  streamlink, yt-dlp, `.env` keys (OpenRouter call, Composio connection), disk space, power and bandwidth.
  It reports READY or lists what is missing. It also gives an agent one call to check before `auto`.

## Issue 8: smaller robustness items
**Labels:** bug, minor

- `asyncio.create_task(self.make_clip(ev))` in `Channel.tick` keeps no reference. An exception in `make_clip`
  (ffmpeg, disk full, rename) is only printed as "Task exception was never retrieved", so the clip silently goes
  missing. Keep the tasks in a set and log the errors.
- Spikes while the recorder is offline still write a `.json` with `"video": null` plus an `events.jsonl` line. Skip
  the detector until `rec.live`.
- No game filter: every channel in `channels.toml` is recorded whatever it's playing, and all of them at once
  (the default list has 10). streamlink's `--json` metadata includes `category`/`title`: record only GTA 6 streams
  and cap the slots (e.g. `max_streams = 4` on a MacBook Air).
- `pick_window` accepts windows up to `max_len + 5` = 40 s, but the prompt asks for 15–30 s.
