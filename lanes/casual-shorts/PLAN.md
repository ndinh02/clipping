# casual-shorts lane: plan (27 Nov, not built yet)

Source: research/tiktok-studio-2026-11-27/REPORT.md. Owner decision 27 Nov: one lane feeds **both** platforms. Clips without a song go to YouTube + TikTok. **Music-moment clips go to TikTok only**, because Content ID blocked 3 Shorts with songs on 24 Nov.

## What it makes
1. **Music moments.** A song drops in game (club, radio, Breakfast Run's song) and the streamer reacts. Signal: viewer clip titles ("came on", "song", "radio", "vibing", "dancing", artist names), confirmed by `musicdetect.scan` finding a music span that starts inside the moment.
2. **Jank / funny.** Reuses gameplay `funny` moments with casual captions. Don't duplicate the streamer lane's jank.
3. All clips **≤35 s**, with the payoff in the first 2 s.
4. **Caption** = a short lowercase line in the viewer's voice, 3–10 words ("poor jason feel bad for bro😭💔"), plus `#<streamer> #gta6`. No Title-Case headlines. Written to CLIP.tiktok.txt (and the .txt BANNER for YouTube).

## How to build it (reuse, don't fork)
- `lanes/casual-shorts/casual.py`: import `lanes/gta6-gameplay/gameplay.py` helpers (`vod_clips`, `moments`, `pick`, `cut`) and add a `music` bucket regex. Render with `pipeline/vod.py --events … --out output/casual`.
- After rendering, run `musicdetect.scan`. If ratio ≥ 0.3, mark the row `"tiktok_only": true` and write `CLIP.tiktok_only` as a sidecar.
- `pipeline/publish.py`: skip rows/files marked tiktok_only.
- `pipeline/publish_tiktok.py`: `due()` today only follows YouTube-public clips (`IG.yt_posted`). Also take review-approved tiktok_only rows from `output/casual/clips.jsonl`.
- `pipeline/policy.py`: the music BLOCKER only fires on clips over MUSIC_BLOCK_S, so ≤35 s clips pass. Tell the reviewers that a tiktok_only clip's song is not a copyright_music blocker.
- lane.json `default: false` until it's tested.

## Blocker to know about
The TikTok rights gate has no valid TikTok rights record for any streamer, so nothing posts to TikTok until those records exist.
