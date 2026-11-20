#!/bin/zsh
# One command for launch day. Keeps the Mac awake, runs live.py, restarts it if it ever crashes.
#   ./start-live.sh                         -> default watchlist below
#   ./start-live.sh ludwig xqc yt:IShowSpeed -> your own list (order = priority)
#   MAX=3 MIN_SCORE=60 ./start-live.sh      -> fewer slots / stricter gate (default 50)
#   QUALITY=720p60,720p,best ./start-live.sh -> slow/unstable internet (half the bandwidth per stream)
#   MAX_LAG_MIN=40 (default)        -> moments still unrendered after 40 min are dropped
#   LANGS= ./start-live.sh                  -> no DE versions (default: de for clips scoring >= LANG_MIN, 70)
# Stop: Ctrl-C (twice if it is between restarts).
cd "${0:A:h}"
# Order = priority (research/AUDIENCE.md, 18 Nov): Tier A = big Shorts fan bases, Tier B = big GTA 6 streams,
# then the German group (max NATIVE_MAX slot, clips go to the DE channel), then the rest. Ludwig: VOD catch-up instead.
CHANNELS=("$@")
(( $#CHANNELS )) || CHANNELS=(kaicenat yt:IShowSpeed caseoh_ trymacs montanablack88 zarbex xqc theburntpeanut typicalgamer lacy jasontheween darkviperau ohnepixel nickmercs tfue angryginge13 agent00 zerkaa cohhcarnage hutchmf quin69 plaqueboymax ludwig)
NATIVE=${NATIVE-trymacs,montanablack88,zarbex}   # German streamers: one slot, always translated
mkdir -p output/live/logs
LOG=output/live/logs/live-$(date +%Y%m%d-%H%M).log

cleanup() {
  pkill -f 'streamlink --twitch-disable-ads --stdout' >/dev/null 2>&1
  pkill -f 'sub-langs live_chat -o .*/ytchat_' >/dev/null 2>&1
}
trap 'cleanup; exit 0' INT TERM

caffeinate -dimsu -w $$ &   # no sleep (display, idle, disk, system) while this script runs
echo "log: $LOG"
while true; do
  cleanup   # recorders run in their own process group, so clear leftovers from a crashed run
  .venv/bin/python pipeline/live.py $CHANNELS --max ${MAX:-4} --min-score ${MIN_SCORE:-50} \
    --langs "${LANGS-de}" --lang-min-score ${LANG_MIN:-70} \
    --native "$NATIVE" --native-max ${NATIVE_MAX:-1} 2>&1 | tee -a "$LOG"
  echo "$(date +%T) live.py exited, restarting in 10 s (Ctrl-C to stop)" | tee -a "$LOG"
  sleep 10
done
