# Clippy re-audit (19 Nov 2026): issue drafts for ancuong1610/Clippy

Re-checked at commit `3d7aabc` (18 Nov, 18:39). The first review (`CLIPPY-ISSUES.md`) was done at `6a44f9b`.
Code reading only, no live run this time.

Internal notes (not posted):

| # | first-review issue | now | evidence |
|---|---|---|---|
| 1 | YouTube chat reconnect → fake spikes | PARTLY | `detector.py:110,153` resets after a 20 s gap; `chat.py:108-109` still sleeps 30 s |
| 2 | no end-to-end mode | MOSTLY | `autopost.py` posts from the queue |
| 3a | duplicate posts | FIXED | `post.py:41,69` |
| 3b | thumbnail never uploaded | OPEN | `post.py:101-103` vs `post_composio` |
| 4 | spacing / cap / channel / quota | FIXED | `autopost.py:6-8,30,59-61`, `post.py:174` |
| 5 | Twitch ads | FIXED | `recorder.py:89` |
| 6 | facecam crop | FIXED | `face.py:83` |
| 7 | first-run download, `doctor` | OPEN | `edit.py:25`, `face.py:23-27` |
| 8 | lost tasks / offline spikes / game filter | FIXED | `__init__.py:87-114`, `recorder.py:36-42` |

Posting rule (owner, 20 Nov): the public issues describe only logic and workflow. No game, streamer, channel or
result specifics.

Each `## Issue` block below is one GitHub issue: the heading is the title, the body follows it.

---

## Issue A: Relearning harness: periodically learn from well-performing Shorts and our own results, then update the judge, title prompt and skills
**Labels:** enhancement

### Problem
Clip quality is decided by static inputs: the judge rubric (`judge.py`), its hand-labelled calibration
(`judge_examples.toml`) and the title prompt (`titles.py`). Nothing reads how a clip performed after upload, and
nothing watches what is working on Shorts right now. What gets views shifts within days, so a judge calibrated
once drifts out of date.

The pieces to close the loop already exist: `judge_examples.toml` is the judge's calibration, and
`queue/posted/*/result.json` stores each uploaded `video_id`.

### Workflow (one run)

```mermaid
flowchart LR
  A[Crawl Shorts<br/>config queries] --> B[Snapshot<br/>views + time]
  B --> C[Rank by<br/>views/hour]
  C --> D[Inspect top N<br/>frames + metadata]
  E[Own posts<br/>stats at 1h/6h/24h] --> F
  D --> F[Distil<br/>one LLM call]
  G[Current LEARNED.md<br/>+ judge examples] --> F
  F --> H{Guardrails<br/>budget, bounds,<br/>protected rules}
  H --> I[Backup + apply]
  I --> J[Append run log]
```

1. **Crawl (no LLM).** Run the search queries from config through yt-dlp flat listings
   (`--flat-playlist --print "%(view_count)s|%(duration)s|%(channel)s|%(title)s|%(url)s"`). Keep results with
   duration ≤ `max_short_s` that were uploaded recently. Append every result with a timestamp to `learn/snapshots.jsonl`.
2. **Rank by velocity, not raw views.** Views per hour between two snapshots show what is still climbing. Raw views
   favour old or official/promo videos that aren't comparable to stream clips. Support an `exclude_channels` list.
3. **Inspect the top N** (default 3): full metadata (`yt-dlp -j --skip-download`), then a low-res download to a temp
   dir and a contact sheet (`ffmpeg -vf "fps=12/DUR,scale=200:-1,tile=6x2" -frames:v 1`). The vision model writes one
   note per clip: the hook in second 1, length, where it ends, captions/FX, and why a stranger would watch it. Delete
   the download straight away and never reuse other channels' files.
4. **Own results.** For each `queue/posted/*/result.json` older than 1 h, read views/likes/comments (YouTube Data API
   `videos.list?part=statistics` with the channel's own OAuth, `yt-dlp -j` as fallback) and snapshot them at about
   1 h, 6 h and 24 h. Join each post with what we know about the clip: judge score, length, source, title pattern, chat mood.
5. **Distil (one LLM call).** Inputs: the top-N notes, the own-results table, the current `learn/LEARNED.md` and
   `judge_examples.toml`. Output: a small structured diff, never a rewritten file.
6. **Guard, apply, log.** Check the diff against the guardrails, back up every file it touches, apply it, and append a
   run entry to `learn/LEARNING-LOG.md`.

### What a run may change (and nothing else)
- `learn/LEARNED.md`: short rules, each tagged with its evidence (`- [TRY: <source>, <numbers>] <rule>`), in two
  sections: `## What works` (protected) and `## Adjustments`. `judge.py` and `titles.py` add this file to their prompts.
- `judge_examples.toml`: append `[[example]]` entries with `by = "relearn"`, built from **own** posts with known
  results. The score comes from the post's percentile against the channel median at 24 h. Owner entries
  (`by = "user"`) are never edited. Cap the relearn entries (e.g. 8) and replace the oldest first.
- Numeric config, with a bounded step per run inside a fixed range (e.g. clip length ± 4 s, judge highlight bar ± 2).
- A project skill (`.claude/skills/<name>/SKILL.md`) regenerated from `LEARNED.md`, so any agent working in the repo
  sees the current lessons.

### Guardrails
- **Change budget:** at most `max_changes` (default 3) rules or examples added, changed or removed per run. Small
  steps every run, no rewrites.
- **Protected rules:** a rule under `## What works` changes only after the data contradicts it in **two separate
  runs**. The first contradiction goes under WATCHING in the log.
- **Safety rules can't be weakened** by the loop (content policy, spoilers, topic filter), whatever the numbers say.
- **Write allowlist:** only `learn/*`, the relearn entries in `judge_examples.toml`, the bounded config keys and
  backups. No code edits, no posting, no restarts, no approving queue items.
- **Minimum data before acting on own stats:** require N posts older than 1 h first. If nearly all recent posts sit at
  about 0 views, the cause is probably distribution (feed eligibility, reused-content status), not clip quality. The run
  must log "distribution problem: check Studio" and **not** retune the judge.
- **One job per loop:** if a rejection-based rule learner is added later, this loop records only what wins views and
  doesn't copy rejection rules.
- **Measure whether it pays off:** log pass rate and median views before/after each applied change. If
  `slowdown_after` runs (e.g. 6) move nothing, double the interval automatically.
- **Cost:** crawling is free, distilling isn't. Crawl every `every_min` (e.g. 60) and distil every
  `distill_every_min` (e.g. 180).

### Run log format (`learn/LEARNING-LOG.md`, one entry per run)
`Data looked at` (top results with views + velocity, own posts with views, judge scores) → `What works` (1-3 lines)
→ `Applied this run` (exact rules/values changed and why) → `Watching` (first contradictions) → `Bigger ideas`
(code-level ideas, notes only, never applied).

### Tooling notes
- `-f "best[height<=720]"` can fail without a JS runtime in yt-dlp. Install deno, keep yt-dlp updated and use
  `bv*[height<=720]+ba/b[height<=720]/b`.
- Call yt-dlp with `subprocess` list args. In a shell, an unquoted `?v=` URL is a glob in zsh and the call fails in a way
  that looks like a bot block.
- Flat listings return likes/comments as `None`. Use `-j` per video, or the Data API for own uploads.

### Proposed shape
- `src/clipfarm/learn.py` + `clipfarm learn [--once] [--dry-run]`. `--dry-run` prints the ranking, the own-results
  table and the diff it would apply.
- `[learn]` in `channels.toml`: `every_min`, `distill_every_min`, `queries`, `exclude_channels`, `max_short_s`,
  `top_n`, `max_changes`, `slowdown_after`, `model`.
- Scheduling: a background task in the `run` asyncio loop, cron/launchd, or a scheduled agent calling
  `clipfarm learn --once`.

### Acceptance
- [ ] `clipfarm learn --once --dry-run` prints the velocity ranking, own post stats and the proposed diff
- [ ] a real run backs up, applies at most `max_changes`, appends a log entry, and never touches `by = "user"` examples
- [ ] `judge.py` and `titles.py` prompts include `learn/LEARNED.md`
- [ ] tests: velocity ranking from two fake snapshots; budget cap; protected rule needs 2 contradictions; numeric
      bounds; "all posts at ~0 views → no retune"; auto-slowdown after N runs with no effect

---

## Issue B: YouTube chat warm-up after reconnects, thumbnails never uploaded, unpinned model downloads
**Labels:** bug, minor

1. **YouTube chat may never finish warming up.** `chat.py:108-109` still waits 30 s after yt-dlp exits. Since the
   chat-gap fix, every gap > 20 s (`detector.py:110`) throws away the baseline and needs a new 60 s warm-up
   (`warmup_s`). In an earlier test, yt-dlp exited about every 40 s on a YouTube live chat. If it still does, the
   detector spends almost all its time warming up and never triggers. Fix ideas: retry after 2-3 s with backoff, and
   keep the old baseline across a short reconnect instead of starting from zero.
2. **Thumbnails are never uploaded.** `queue add --thumb` copies the file (`post.py:101-103`), but `post_composio`
   only calls `YOUTUBE_MULTIPART_UPLOAD_VIDEO`. Either set the thumbnail after upload (check first whether that works
   for Shorts) or drop the option.
3. **Model downloads.** YuNet comes from an unpinned branch URL with no checksum (`face.py:23-27`), and the large
   Whisper model (`edit.py:25`) downloads on the first `make`. A `clipfarm doctor` could pre-fetch and verify both,
   and check ffmpeg/streamlink/yt-dlp/keys.

---

Posted 20 Nov 2026: Issue A = https://github.com/ancuong1610/Clippy/issues/1 , Issue B = https://github.com/ancuong1610/Clippy/issues/2
