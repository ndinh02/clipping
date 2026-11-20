# Clipping

Live clip pipeline for Twitch/YouTube streams: record, detect moments, render vertical Shorts, review, then auto-post to YouTube/Instagram.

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
