# End-to-end workflow and harness

This is the operational map of the repository: how a source becomes a reviewed, rights-cleared post, how each lane plugs into that path, and how to verify changes without making network calls or publishing anything.

## 1. Start with the guardrails

1. Set source, platform, date, territory, commercial-use, and evidence records in `config/rights.json`. The default is deny: a rendered file can exist, but no publisher should release it without a matching record.
2. Set the global editing and publishing policy in `config/clipping.json`. A lane may overlay it through `lanes/<lane>/config.json`; those settings apply only to processes launched with `CLIP_LANE=<lane>`.
3. Set topic matching in `config/topic.json`. A lane can use `lanes/<lane>/topic.json` to make its source and metadata rules specific to that lane.
4. Run `./launch.sh` for the default lanes, or set `LANES="streamer content-rewards gta6-gameplay"` to choose them explicitly. `casual-shorts` remains opt-in.
5. Run `./launch.sh status` after startup. It reports services, queues, posting windows, review state, and lane-specific status.

`launch.sh` runs preflight first. It creates one restart loop per service, writes the active service list to `output/live/loops/services`, and keeps a supervisor running. `pipeline/lanes.py` is the lane registry used by that launcher, not a separate runtime.

## 2. Lanes: source-specific work only

All lanes share the core review, rights, publishing, panel, cleanup, performance, and repost systems. A lane owns only its source discovery, moment selection, lane overlay, and clip log.

| Lane | Default | Source and output | Special rule |
|---|---:|---|---|
| `streamer` | yes | watchlist live capture, overflow viewer clips, queued VODs, story/farm edits → `output/live/` and `output/vod/` | Prioritizes live moments and uses the watchlist from `lanes/streamer/lane.json`. |
| `gta6-gameplay` | yes | English GTA 6 Twitch VODs and viewer clips → `output/gameplay/` | Skips cutscenes, endings, and story spoilers; clusters viewer clips into gameplay moments. |
| `content-rewards` | yes | existing public posts → `output/contentrewards/` | Alerts for a joined campaign’s short submission window; it does not create video. |
| `casual-shorts` | no | music/funny GTA 6 VOD moments → `output/casual/` | Detector-confirmed music is marked TikTok-only; other clips are eligible for normal platform flow. |

Each `lane.json` declares its services and `clip_logs`. `pipeline/lanes.py` exposes those log paths to `publish.py`, which is also how review, performance, and platform queues see a newly added lane. A lane that does not declare its clip log is not integrated.

## 3. Discovery and moment selection

### Streamer lane

1. `lanes/streamer/start-live.sh` starts `live.py` with the active watchlist.
2. `live.py` records the best available live slots, samples Twitch/YouTube chat, detects chat and audio spikes, maintains a ring buffer, and enqueues promising moments by score.
3. `overflow.py` uses viewer-created Twitch clips for live watchlist streams that do not have a recording slot.
4. `pipeline/vod.py` processes manually queued VODs. `vodstory.py` finds finished streams, story contexts, and farm candidates when live supply is quiet. `missionwatch.py` and `missionscan.py` add searchable mission context.

### Gameplay and casual lanes

1. `gameplay.py sources` queries recent GTA 6 archives. It filters blocked creators, low-view VODs, language, and rights eligibility before queueing sources.
2. For a source VOD, it collects viewer clips with `vod_offset`, rejects repeated stream-title clips, classifies titles into buckets, and clusters nearby signals into one moment.
3. It ranks buckets and emits `events.json` for `pipeline/vod.py --events`. The VOD renderer downloads only useful windows, scores them, and sends them to the common render path.
4. `casual-shorts` reuses that selection path with music and funny buckets. Its 35-second lane overlay disables the tease and caps the final duration.
5. After a casual render, `musicdetect.scan` writes a completed routing record to `output/casual/clips.jsonl`. A music hit writes `CLIP.tiktok_only`; this durable marker excludes both YouTube and Instagram. Until `casual_routed` is present, shared review and YouTube publishing hold the row. The casual watcher re-scans any incomplete row after a restart.

## 4. Common edit pipeline

For every candidate, the shared renderer applies the same decision path.

1. `pipeline/score.py` combines source signals into a candidate score. Low-score material remains in `low/` rather than rendering.
2. `pipeline/moment.py` builds context from frames, transcript, chat, and source signal. Hard safety/content failures skip the clip; the rest provide ranking and boundary hints.
3. `pipeline/boundary.py` tries short, normal, extended, and fallback windows. It moves starts to a sentence boundary, keeps setup before the beat, preserves the payoff and reaction floor, and avoids an unfinished end.
4. `pipeline/render_seam.py` produces the vertical edit, captions, metadata sidecars, thumbnail assets, decision record, and optional translated variants. `grounding.py`, `titler.py`, `thumbs.py`, `censor.py`, and `profanity.py` keep output text and imagery aligned with the final cut.
5. The renderer appends a structured row to the lane clip log. This is the handoff from lane-specific work to the shared systems.

Every rendered file has neighboring artifacts. The important ones are `CLIP.txt` (upload metadata), `CLIP.tiktok.txt` and `CLIP.ig.txt` (platform captions), `CLIP.decision.json` (why the cut was selected), `CLIP.review.json` (review inputs/metadata), and `CLIP.thumb.jpg`.

## 5. Review, repair, and rights

1. `pipeline/review.py watch` discovers every lane log and waits for file writes to settle.
2. It samples frames, reads captions/transcript/chat, checks technical properties, scans music, and asks visual, text, and sense reviewers.
3. `pipeline/policy.py` normalizes findings into blocker, fixable, preference, or error. Evidence-backed blockers reject or trigger a targeted repair; unresolved fixables are held for the owner.
4. A repair can recut against the longer boundary fallback, retitle/ground metadata, censor, or retry review. Final review state is append-only in `output/youtube/review.jsonl` and copied into the decision record.
5. `pipeline/rights.py` runs again before a publisher releases anything. It can keep a technically approved clip on hold for missing platform rights, a cutscene, a spoiler risk, or a campaign mismatch.

TikTok-only is routing, not an approval bypass: the clip must still pass review and have TikTok rights. Its expected music is downgraded from a YouTube copyright blocker only for that explicit route.

## 6. Publishing and post-publication flow

### YouTube

`pipeline/publish.py` reads all lane logs, ignores skipped/failed files and TikTok-only markers, applies review and rights gates, chooses an eligible clip, and uploads through the configured account. It logs upload and completion state in `output/youtube/posted.jsonl`. Live material wins over VOD backlog when both are ready; VOD slots, gaps, age, caps, and streamer streaks prevent flooding.

### Instagram

`pipeline/publish_ig.py` first mirrors public YouTube posts. When enabled, its overflow queue may use review-passed files still waiting for YouTube capacity. It always applies Instagram rights and now rejects every `.tiktok_only` marker, so music-cleared casual clips never leak into Reels or Stories. Captions use the IG sidecar and the opening-line helper; pacing and quality priority come from `instagram` settings.

### TikTok

`pipeline/publish_tiktok.py` normally follows public YouTube posts. It additionally takes review-approved TikTok-only casual clips directly from their lane log. It applies TikTok rights, age, priority, duration penalties, daily cap, and gap, then either creates an inbox draft or posts directly according to the configured API mode.

### Campaigns, learning, and maintenance

1. `lanes/content-rewards/crsubmit.py` watches public posted records, confirms rights and campaign/game fit, and alerts while the campaign’s submit window remains open.
2. `pipeline/perf.py` joins posted records with platform metrics and decision/review features, producing learning inputs and performance reporting.
3. `pipeline/learn.py` turns repeated, evidence-backed failures into proposals. It does not silently activate new rules unless configured to do so.
4. `pipeline/repost.py` finds eligible underperforming YouTube Shorts, builds a repaired second version, and releases it only in its own window.
5. `pipeline/cleanup.py` removes or shrinks old low-value raw material. `pipeline/panel.py` exposes queues, states, and manual approvals.

## 7. Harness feature

The executable artifact is `tools/workflow_harness.py`. It is intentionally offline: it never fetches a VOD, asks a model, opens a browser, or uses publishing credentials.

```bash
# Fast lane-manifest, log-discovery, and platform-routing contract check
.venv/bin/python tools/workflow_harness.py --check

# Existing deterministic unit scripts
.venv/bin/python tools/workflow_harness.py --tests

# Recommended pre-merge/pre-enable check: both sets
.venv/bin/python tools/workflow_harness.py --all
```

The harness verifies that every declared service script exists, no service name belongs to two lanes, every lane clip log is discoverable by `publish.py`, at least one default lane is active, and the durable TikTok-only marker is rejected by both YouTube and Instagram routing. `--tests` runs the offline decision, mission scan, casual routing, IG-line, and rights suites without requiring `pytest`.

For media-dependent coverage, run the existing reaction-floor test separately:

```bash
.venv/bin/python pipeline/test_reaction_floor.py
```

Run the harness before enabling `casual-shorts`, after changing a manifest, publisher routing, decision policy, or a core shared module. Then use `./launch.sh status` and each publisher’s `queue`/`--dry-run` command before a live release.

## 8. Failure triage

| Symptom | First checks |
|---|---|
| No new clips | `./launch.sh status`, service loop logs under `output/live/logs/`, source queue/state, and the lane’s rights filter. |
| Clip is rendered but absent from review | Confirm its lane `clip_logs` entry and run `tools/workflow_harness.py --check`. |
| Approved clip is not posted | Check review disposition, rights record for that platform, age/cap/window/streak, and the publisher queue. |
| TikTok-only music is missing from TikTok | Confirm `CLIP.tiktok_only`, a passing review record, TikTok rights, and `publish_tiktok.py queue`. |
| TikTok-only music appears on another platform | Stop the relevant publisher, preserve the marker/log/review records, and run the harness; Instagram and YouTube must reject it. |
| Casual clip is unclassified after interruption | Restart/start the `casual-shorts` service; its recovery pass fills rows missing `casual_routed`. |
