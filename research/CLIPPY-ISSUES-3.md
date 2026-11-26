# Clippy re-audit #3 (23 Nov 2026): issue drafts for ancuong1610/Clippy

Re-cloned to `vendor/Clippy` at commit `238979d` (22 Nov). Last audit was `3d7aabc` (18 Nov), so this covers 29 commits
(+17.5k lines, most of it the `promo/` Remotion project and vendored skill docs). `uv run pytest`: 75 passed.
Code reading only, no live run.

Posting rule (owner, 20 Nov): the public issues describe only logic and workflow. No game, streamer, channel or
result specifics.

## Internal notes (not posted)

### Status of our open issues
| # | issue | now | evidence |
|---|---|---|---|
| 1 | Relearning harness | PARTLY | `insights.py` pulls YT/IG/TikTok stats + retention, writes a report and appends AI "PROPOSED" lessons to `learnings.md`. Nothing reads `learnings.md`: judge/title prompts don't load it, no promote step, no guardrails/budget. No Shorts-velocity scraping of other channels. |
| 2.1 | YouTube chat warm-up after reconnect | OPEN | `chat.py:108-109` still sleeps 30 s |
| 2.2 | thumbnail never uploaded | OPEN | `post.py:112-114` copies it, no upload call anywhere |
| 2.3 | unpinned model downloads / `doctor` | OPEN | `face.py:17` still `raw/main`, no `doctor` |

### What changed upstream (and what we could borrow)
Ported on 23 Nov (WORKFLOW.md "Taken from Clippy, round 2"): judge fields + cutscene cap, cold-open tease, posting
window/slot/jitter, Instagram Story, low/ cleanup, analytics groups. Not ported: chat-unison bonus (we have no such
bonus to restrict), vision impact refine (audio rise instead, no model cost), trend tags.

| upstream change | we have it? | worth porting? |
|---|---|---|
| Judge v2: sub-scores payoff / stakes / legible / surprise (0-10), `kind`, `payoff_at`, `streamer_caused` | no | **yes**: per-kind analytics + payoff time for the hook |
| Chat-unison bonus only when visual ≥ 80; cutscenes capped at 80 unless streamer caused it (from owner review of 79 clips: 7/35 cutscenes vs 19/31 gameplay approved) | no | yes, as a check in `review.py` sense pass |
| Cold-open hook: 1.5 s tease that ends ~0.3 s before impact; impact found by a 2nd dense-frame vision pass (`judge.impact_time`) | no (our "tease" is title-only) | **yes**: strongest retention idea in the diff |
| Hook banner only for first 4.5 s (`title_until`) | check STYLE.md v7 | maybe |
| Posting window + per-day slot rotation test + random jitter | no | yes for `publish.py` |
| Instagram Story alongside every Reel | no | cheap win for `publish_ig.py` |
| Cleanup: shrink owner-labelled source clips to 640 px instead of deleting (keeps a backtest set) | no | yes |
| Post-hour / kind / variant breakdown in insights | partly (`analytics.py`) | add `kind` + `post_hour` groups |
| TikTok trend tags refreshed daily, campaign hashtags win over defaults | partly | low |

Each `## Issue` block below is one GitHub issue: the heading is the title, the body follows it.

---

## Issue C: Partial multi-platform posts lose the failed platform for good (and can hide the YouTube upload limit)
**Labels:** bug

Since posting goes to several platforms in one pass, an item moves to `posted/` as soon as **any** platform
succeeds (`post.py` `post_composio`: `ok = any(...)`). Three cases fall through:

1. **YouTube fails, another platform succeeds.** The item goes to `posted/`. `manual` explicitly excludes YouTube
   (`p != "youtube"`), and `youtube_pending` is only set when YouTube is *resting*, not when it *failed*. So
   `post --youtube-backlog` never picks it up and the clip is never uploaded to YouTube.
2. **YouTube hits the daily upload limit while another platform succeeds.** `AutoPoster._upload` returns early on
   `done` (any success) before it checks `is_upload_limit`, so the 6 h pause is never set. Every following item
   tries YouTube again, fails the same way, and each one is lost for YouTube as in case 1.
3. **YouTube is resting and every other auto platform fails.** `res["platforms"]` has no success, so the item moves
   to `failed/` while carrying `youtube_pending: true`. `youtube_backlog()` only scans `posted/`, so this clip is
   never uploaded anywhere. The error log then prints `upload failed (None)` because it only reads the YouTube
   error.

### Proposed fix
- Treat every platform the same way: record a per-platform state (`ok` / `pending` / `failed`) in `result.json`
  and set `<platform>_pending` for every failed or resting platform, not only resting YouTube.
- In `_upload`, check `is_upload_limit` on the YouTube result **before** the `done` early return, and pause even
  when another platform succeeded.
- Generalise `youtube_backlog` to a `post --backlog` that scans `posted/` **and** `failed/` for any pending
  platform.
- Log the error of each failed platform, not only YouTube's.

### Acceptance
- [ ] test: YouTube error + Instagram ok → item in `posted/` with `youtube_pending`, picked up by the backlog
- [ ] test: YouTube upload-limit error + Instagram ok → pause file written
- [ ] test: YouTube resting + all others fail → backlog still finds the item

---

## Issue D: Posting-time logic: jitter is used up while idle, and post time is read from a file that gets rewritten
**Labels:** bug, minor

1. **The random delay rarely delays anything.** `wait_reason()` picks `next_at` as soon as the other gates pass,
   even when nothing is waiting, and only clears it after a successful post. With an empty queue the jitter runs
   out while idle, so the next clip posts at once. `next_at` also survives the posting window closing, so the
   first post of the next window or slot lands right at its opening minute. That is the fixed-clock pattern the
   jitter is meant to avoid. Fix: pick `next_at` only when an item is waiting, and clear it whenever the window
   or slot is closed.
2. **The post time is read from `result.json`'s mtime.** `insights.collect()` (`post_hour_berlin`),
   `cleanup.plan()` (age) and `recent_posts()` all read it from there. `youtube_backlog()` rewrites `result.json`
   for an item posted days earlier, which moves its post hour and resets its cleanup age. This matters most for
   the time-slot test, which compares views per post hour. Fix: write `posted_at` (and a per-platform
   `posted_at`) into `result.json` once, and read that.
3. **Insights run after every restart.** `last_insights = 0.0` lives in memory, so every restart of the live run
   pulls analytics again 60 s later and appends a full duplicate snapshot to `insights.jsonl`. Fix: keep the
   last-run timestamp in the queue folder the same way `paused_until` is kept.

---

## Issue E: Close the learning loop: lessons are proposed but never applied (follow-up to #1)
**Labels:** enhancement

`clipfarm insights` now produces exactly the data #1 asked for: per-clip retention, hook retention, kind and
sub-scores. It also appends AI "PROPOSED" lessons to `learnings.md`. Nothing consumes them yet:

- neither the judge prompt nor the title prompt loads `learnings.md` (or a promoted subset of it);
- there is no promote/drop step, so the owner has to edit the prompts or `judge_examples.toml` by hand;
- `Spearman(hype, views)` is computed and then left unused. If the judge doesn't predict reach, nothing flags it.

### Proposed workflow
1. Mark each lesson `keep` / `drop` in `learnings.md`. Add a `clipfarm learn promote` command that moves kept
   lessons into `learned.md`, which the judge and title prompts include (capped, oldest first out).
2. After each insights run, if `Spearman(hype, views)` < 0.2 over at least 15 clips, raise an alert (ntfy) and put
   the top and bottom clips forward as candidates for new `judge_examples.toml` entries with `by = "auto"`. Never
   overwrite `by = "user"` entries.
3. Re-run `scripts/backtest_judge.py` on the labelled set (the 640 px clips that cleanup keeps) before and after a
   prompt change, and refuse the change if agreement with owner labels drops.

### Acceptance
- [ ] promoted lessons appear in the judge and title prompts; dropped ones never do
- [ ] the low-correlation alert fires in a test with shuffled views
- [ ] a prompt change that lowers backtest agreement is rejected

---

## Issue F: Small logic gaps in campaign routing and the cold-open hook
**Labels:** minor

1. **Campaigns never expire.** Channels support `until`, and `run()` skips ended ones. `campaigns.route()` ignores
   campaign end dates, so clips keep getting the logo and required hashtags of a campaign that has ended. Fix:
   honour an `until` on `[[campaign]]` (and the end date `rewards.discover()` already reads), the same way as for
   channels.
2. **The tease can show the payoff.** In `make()`, `hook_at = max(0, tease_end - start - hook_s)`. When the payoff
   comes in the first `hook_s` seconds of the window, the clamp to 0 makes the tease include the impact, which
   gives the ending away. Fix: if `tease_end - start < hook_s`, either shorten the tease to
   `tease_end - start` (and skip it below ~0.7 s) or extend the window start backwards.
3. **Trend tags ignore `queue_dir`.** `post.TRENDING` is hard-coded to `queue/trending_tags.json`.

---

## Comment on #2 (not a new issue)
All three points are still open at `238979d`: the 30 s sleep is at `chat.py:108-109`, nothing uploads the thumbnail,
and the model URL at `face.py:17` points to `raw/main` with no checksum.
