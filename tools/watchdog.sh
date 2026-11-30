#!/bin/bash
# Outage watchdog (29 Nov): push a phone alert via ntfy.sh when a core pipeline process is down, so the pipeline
# can't silently die for hours. Run by launchd every 15 min (tools/com.clipping.watchdog.plist).
#
# Checks:  live    -> lanes/streamer/live.py          (only if "live" is in output/live/loops/services)
#          publish -> pipeline/publish.py watch       (only if a publish-* service is listed there)
#          WATCH_ALL=1 checks both regardless of the services file (the file is missing -> both are checked).
# Alert:   POST https://ntfy.sh/$NTFY_TOPIC (NTFY_TOPIC read from .env, never sourced), at most once per 60 min
#          (cooldown file output/live/loops/watchdog.last; deleted again once everything is back up).
# Dry run: tools/watchdog.sh --dry-run   (prints what it found, sends nothing, leaves the cooldown alone)
set -u
export PATH="/usr/bin:/bin:/usr/sbin:/sbin:/opt/homebrew/bin:/usr/local/bin"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
LOOPS="$ROOT/output/live/loops"
LAST="$LOOPS/watchdog.last"
SERVICES="$LOOPS/services"
COOLDOWN_S=3600
DRY=0; [ "${1:-}" = "--dry-run" ] && DRY=1

wanted() {  # wanted <service-regex>: should this service be running?
  [ "${WATCH_ALL:-0}" = "1" ] || [ ! -f "$SERVICES" ] && return 0
  grep -Eqx "$1" "$SERVICES"
}

down=()
check() {  # check <name> <service-regex> <pgrep pattern>
  if ! wanted "$2"; then
    echo "skip  $1 (not in services)"
  elif pgrep -f "$3" >/dev/null; then
    echo "ok    $1"
  else
    echo "DOWN  $1"
    down+=("$1")
  fi
}
check "live.py"        "live"       "lanes/streamer/live.py"
check "publish watch"  "publish-.*" "pipeline/publish.py watch"

ts="$(date '+%Y-%m-%d %H:%M:%S')"
if [ ${#down[@]} -eq 0 ]; then
  [ $DRY -eq 0 ] && rm -f "$LAST"
  echo "$ts all up"
  exit 0
fi

msg="Clipping down on $(hostname -s): ${down[*]} (checked $ts). Restart: ./launch.sh"
if [ $DRY -eq 1 ]; then
  echo "$ts DRY RUN, would alert: $msg"
  exit 1
fi
if [ -f "$LAST" ] && [ $(( $(date +%s) - $(stat -f %m "$LAST") )) -lt $COOLDOWN_S ]; then
  echo "$ts still down (${down[*]}), alert already sent < 60 min ago"
  exit 1
fi
topic="$(grep -E '^NTFY_TOPIC=' "$ROOT/.env" 2>/dev/null | head -1 | cut -d= -f2- | tr -d "\"' \r")"
if [ -z "$topic" ]; then
  echo "$ts DOWN (${down[*]}) but no NTFY_TOPIC in .env"
  exit 2
fi
if curl -fsS -m 20 -H "Title: Clipping pipeline down" -H "Priority: high" -H "Tags: warning" \
     --data-binary "$msg" "https://ntfy.sh/$topic" >/dev/null; then
  mkdir -p "$LOOPS" && touch "$LAST"
  echo "$ts alert sent: ${down[*]}"
else
  echo "$ts alert FAILED to send: ${down[*]}"
fi
exit 1
