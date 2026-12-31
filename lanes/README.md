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
| `streamer` | yes | live, stories, farm, vod, missions, missionscan | live reaction clips from the watchlist, story Shorts, VOD catch-up |
| `content-rewards` | off | crsubmit | 30-min submit alerts for posted Shorts in a joined campaign |
| `search` | yes | searchdesk | Search desk (30 Nov): clips chosen from what people search (Breakfast Run, crash physics, glitches, UFO, tier-2 missions), targets in `config/search_terms.json` `gta6.search_desk`; locates footage (`missionscan.py locate/probe`), renders via `produce.py` with the target so titles lead with the phrase; `publish.py` posts desk clips first (`slots_per_day`). `searchdesk.py status` |

Core services run whatever lanes are on: review, panel, cleanup, perf, publish-&lt;account&gt;, instagram, tiktok.

## Turn lanes on

```bash
./launch.sh lanes                                   # list lanes + services
LANES="search" ./launch.sh                          # only the search lane (+ core)
LANES="streamer search" ./launch.sh                 # two lanes
./launch.sh                                         # default lanes (streamer + search)
./launch.sh start searchdesk                        # add one lane service to a running launch
```

Lanes are folders, not git branches: a fix to the engine reaches every lane at once, and lanes never drift apart.

## How "separate env" works

Every lane service is started as `CLIP_LANE=<lane>` (launch.sh → `pipeline/lanes.py exec <service>`). With that set:

- `clipcfg` merges `lanes/<lane>/config.json` over `config/clipping.json` (other lanes never see it)
- `topic.py` merges `lanes/<lane>/topic.json` over `config/topic.json` (e.g. GTA 6 only for this lane)
- the lane writes clips to its own `clip_logs`; publish/review read every lane's logs from the manifests

Removed 28 Dec 2026 (in git history): `gta6-gameplay` (with Topic Radar and the ranking service), `small-streamers`,
`casual-shorts`, and the `overflow` and `repost` services. See `research/DIRECTION-2027.md`.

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
2. Entry point: start with the 4-line header from `lanes/search/searchdesk.py` (puts `pipeline/` on the path)
3. Log clips to the lane's `clip_logs` in the same row shape as `output/live/clips.jsonl` and they go through review + posting
