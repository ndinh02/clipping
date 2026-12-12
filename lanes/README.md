# Lanes

One shared engine, one folder per type of clip. Turn on only the lanes you need.

```
pipeline/                 shared engine: footage I/O (vod.py), boundary, moment gate, render_seam, titler,
                          3-agent review, rights gate, publishers, panel, perf/learning. Every lane uses it.
lanes/<name>/lane.json    the lane's manifest
lanes/<name>/config.json  overrides over config/clipping.json, only for this lane's processes (optional)
lanes/<name>/topic.json   overrides over config/topic.json, only for this lane's processes (optional)
lanes/<name>/*.py         the lane's own entry points
```

| lane | on by default | services | what it makes |
|---|---|---|---|
| `streamer` | yes | live, overflow, stories, farm, vod, missions | live reaction clips from the watchlist, overflow, story Shorts, VOD catch-up, jank |
| `content-rewards` | yes | crsubmit | 30-min submit alerts for posted Shorts in a joined campaign |
| `gta6-gameplay` | yes | gameplay, radar | GTA 6 scene reactions, gameplay problems, funny + relatable moments from any English VOD (viewer clips = signal, see `gameplay.py`); `radar` = Topic Radar, below |
| `search` | yes | searchdesk | Search desk (30 Nov): clips chosen from what people search (Breakfast Run, crash physics, glitches, UFO, tier-2 missions), targets in `config/search_terms.json` `gta6.search_desk`; locates footage (`missionscan.py locate/probe`), renders via `produce.py` with the target so titles lead with the phrase; `publish.py` posts desk clips first (`slots_per_day`). `searchdesk.py status` |
| `small-streamers` | yes | small | 1 Dec: game-only clips (no facecam, format `small_gameplay`) from SMALLER GTA 6 streamers: live streams with 15-1500 viewers become candidates, `small.py approve LOGIN --by NAME` writes the rights record, then their VODs are cut. 2 Dec: search first: `smallsearch.py` reads the game's mission cards in each VOD (missionscan probe/locate) and maps viewer-clip titles to the search-desk phrases (Breakfast Run, Crash Physics, Cop AI, NPC AI, Heist, Easter eggs...); those moments render first in format `small_search` (YouTube only, searched mission stamped, phrase leads the title when grounded), at most `search.non_search_max` views-picked moments after them. Streamer always tagged: `twitch.tv/<login>` on screen + `🎥 @login` in every caption. `small.py candidates` / `status`, `smallsearch.py status` |
| `casual-shorts` | no | casual-shorts | ≤35-second GTA 6 music reactions and funny gameplay; music-confirmed clips are TikTok-only |

Core services run whatever lanes are on: review, panel, cleanup, perf, repost, publish-&lt;account&gt;, instagram, tiktok.

## Topic Radar (gameplay lane, 27 Nov)

`pipeline/topicradar.py` (config `config/topic_radar.json`) reads local exports only: Studio search terms, research
outliers, saved autocomplete, viewer-clip titles. It writes a daily snapshot plus `output/topic-radar/daily-report.md`.
Nothing is boosted until you approve it:

```
.venv/bin/python pipeline/topicradar.py snapshot --force     # rebuild now (service does it every 24 h)
.venv/bin/python pipeline/topicradar.py approve <id>          # needs 2+ evidence sources, else --force
.venv/bin/python pipeline/topicradar.py learn / apply <id>    # real views -> raise/lower proposals, applied by hand
```

An approved topic gives gameplay moments whose viewer-clip titles hold 2+ of its words a capped boost (max 10 ->
ratio +1). Ranking only: context gate, review and rights gate are unchanged. Spoiler/ending/cutscene topics are
blocked. Mission names are `covered` (the mission hunter already boosts them). Leaks, price, hardware and mods
topics are dropped.

## Turn lanes on

```bash
./launch.sh lanes                                   # list lanes + services
LANES="gta6-gameplay" ./launch.sh                   # only the gameplay lane (+ core)
LANES="streamer gta6-gameplay" ./launch.sh          # two lanes
./launch.sh                                         # default lanes (streamer + content-rewards + gta6-gameplay + search)
./launch.sh start gameplay                          # add one lane service to a running launch
```

Lanes are folders, not git branches: a fix to the engine reaches every lane at once, and lanes never drift apart.

## How "separate env" works

Every lane service is started as `CLIP_LANE=<lane>` (launch.sh → `pipeline/lanes.py exec <service>`). With that set:

- `clipcfg` merges `lanes/<lane>/config.json` over `config/clipping.json` (other lanes never see it)
- `topic.py` merges `lanes/<lane>/topic.json` over `config/topic.json` (e.g. GTA 6 only for this lane)
- the lane writes clips to its own `clip_logs`; publish/review read every lane's logs from the manifests

## lane.json

```json
{
  "title": "one line",
  "default": false,
  "services": {
    "<service>": {"script": "lanes/<name>/x.py", "args": ["watch"], "nice": 15}
  },
  "inputs": {"anything the lane's code reads": "..."},
  "clip_logs": ["output/<name>/clips.jsonl"]
}
```

`"shell": true` marks a service launch.sh runs itself (`live`, `vod`). `"pattern"` overrides the pgrep regex.

## New lane

1. `mkdir lanes/<name>` with `lane.json` (+ `config.json` / `topic.json` if it needs its own settings)
2. Entry point: start with the 4-line header from `lanes/gta6-gameplay/gameplay.py` (puts `pipeline/` on the path)
3. Log clips to the lane's `clip_logs` in the same row shape as `output/live/clips.jsonl` and they go through review + posting
