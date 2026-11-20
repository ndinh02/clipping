# Clipping

Live clip pipeline for Twitch/YouTube streams of any kind (any game, Just Chatting, IRL, music…): record, detect moments, render vertical Shorts, review, then auto-post to YouTube/Instagram.

## What gets clipped

Every watchlist stream is treated the same. Each clip is labelled with its stream's category (Twitch `game_name`), and titles, hashtags, reviewer rules and the end card follow that category: game streams get game-first titles (`Minecraft creepers are evil 😭 - xQc`); Just Chatting / IRL clips lead with the streamer and what happens. All of this lives in `pipeline/topic.py`.

To favour one game, for example a big launch, copy `config/topic.example.json` to `config/topic.json`. `focus` and `match` pick the game. `only: true` records only that game. `aliases` shortens long category names.

## Run

```bash
python3.12 -m venv .venv && .venv/bin/pip install -r requirements.txt
./launch.sh            # everything: preflight, live, review, posting, panel
./launch.sh status     # what's running
```

Needs `ffmpeg`, `yt-dlp`, `streamlink`, `node` and the `claude` CLI on PATH, plus `.env` (Twitch/z.ai keys) and `.secrets/` (YouTube/Instagram sign-ins). Neither is in git.

## Layout

- `launch.sh`, `start-live.sh`: entry points and restart loops
- `pipeline/`: one module per stage (`live.py`, `render_seam.py`, `review.py`, `publish.py`, `panel.py`, …)
- `WORKFLOW.md`, `RULES.md`, `STYLE.md`, `RISKS.md`: how the pipeline works and the editing/review rules
- `research/`: notes, learning and post-mortem logs
- `backups/`: snapshots of learned rules
