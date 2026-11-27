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
| `gta6-gameplay` | no | gameplay | GTA 6 scene reactions, gameplay problems, funny + relatable moments from any English VOD (viewer clips = signal, see `gameplay.py`) |

Core services run whatever lanes are on: review, panel, cleanup, perf, repost, publish-&lt;account&gt;, instagram, tiktok.

## Turn lanes on

```bash
./launch.sh lanes                                   # list lanes + services
LANES="gta6-gameplay" ./launch.sh                   # only the gameplay lane (+ core)
LANES="streamer gta6-gameplay" ./launch.sh          # two lanes
./launch.sh                                         # default lanes (streamer + content-rewards)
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
