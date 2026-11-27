#!/bin/zsh
# ONE command for the whole pipeline, end to end:
#   Lanes (lanes/<name>/lane.json, see lanes/README.md): one shared engine (pipeline/) + one folder per type of clip.
#   Only the lanes you turn on run; core services (review, posting, panel, cleanup, perf, repost) always run.
#   LANES="gta6-gameplay" ./launch.sh              only the GTA 6 gameplay lane (+ core)
#   LANES="streamer content-rewards gta6-gameplay" ./launch.sh   the current default set (or choose any enabled lanes)
#   ./launch.sh lanes                              list lanes and their services
#
#   preflight → live record/detect/score/render/translate/thumbnail (lanes/streamer/start-live.sh)
#             → YouTube auto-post, one watcher per signed-in account (publish.py watch --launch)
#             → VOD catch-up worker (reads output/vod/queue.txt, low priority)
#
#   ./launch.sh                 start everything (Ctrl-C once stops everything)
#   ./launch.sh status          what's running, posting windows, queues, last log lines
#   ./launch.sh vod <url> [streamer]   queue a VOD for catch-up (works while launch.sh runs)
#   ./launch.sh approve         list the review queue (then: publish.py approve <clip> / all)
#   ./launch.sh panel           only the live panel (watch + approve in the browser): http://localhost:8790
#
#   Restart loops (overnight safety): every service (live, review, overflow, panel, vod, publish-<acct>) runs in its
#   own detached loop that restarts it 5 s after any exit, and a supervisor re-spawns any loop that dies (the loops
#   re-spawn the supervisor too). Each loop keeps the Mac awake. To restart a service after a code change, kill ONLY
#   its .venv/bin/python process; its loop brings it back. Never start a second copy by hand.
#   ./launch.sh loops           start supervisor + all loops (adopts already-running services, no duplicates)
#   ./launch.sh stop [svc]      stop a service and its loop (no svc: stop everything incl. supervisor)
#   ./launch.sh start <svc>     put a stopped service back under a loop
#
#   The live panel starts with everything else and is reachable from your phone on the same Wi-Fi
#   (link with a secret key: ./launch.sh status). PANEL_LAN=0 keeps it Mac-only; NO_PANEL=1 skips it.
#
#   FORCE=1 ./launch.sh         start even if preflight reports problems
#   NO_LIVE=1 / NO_POST=1 / NO_VOD=1 ./launch.sh   skip a part (NO_<SERVICE>=1 for any service; NO_CR=1: no Content Rewards submit alerts, NO_IG=1: no Instagram, NO_TT=1: no TikTok)
#   POST_ACCOUNTS="en de"       which YouTube accounts post (default: every account with a sign-in + channel)
#   All start-live.sh knobs pass through: MAX, MIN_SCORE, QUALITY, LANGS, LANG_MIN, NATIVE, NATIVE_MAX, and a watchlist:
#   ./launch.sh kaicenat yt:IShowSpeed xqc
cd "${0:A:h}"
PY=.venv/bin/python
LOGDIR=output/live/logs; QUEUE=output/vod/queue.txt
mkdir -p $LOGDIR output/vod; touch $QUEUE
STAMP=$(date +%Y%m%d-%H%M)
[[ "${PANEL_LAN:-1}" != 0 ]] && PANEL_FLAG=--lan || PANEL_FLAG=

accounts() {   # accounts with a saved sign-in and a channel in accounts.json
  $PY - <<'EOF'
import json, os
a = json.load(open("output/youtube/accounts.json"))
for k, v in a.items():
    tok = ".secrets/youtube_token.json" if k == "en" else f".secrets/youtube_token_{k}.json"
    if v.get("channel") and os.path.exists(tok):
        print(k)
EOF
}

panel_port_busy() { lsof -nP -iTCP:8790 -sTCP:LISTEN >/dev/null 2>&1 }

# ── restart loops ───────────────────────────────────────────────────────────────────────────────────────────────
LOOPDIR=output/live/loops; mkdir -p output/live/loops
GRACE=75   # s a loop waits before starting a service it did not run itself (lets older wrappers restart it first)
pid_alive() { [[ -f $1 ]] && kill -0 $(cat $1) 2>/dev/null }
loop_alive() { pid_alive $LOOPDIR/$1.pid }
sup_alive() { pid_alive $LOOPDIR/supervisor.pid }
services() {   # enabled services; launch.sh writes the file, default = everything
  if [[ -f $LOOPDIR/services ]]; then cat $LOOPDIR/services
  else $PY pipeline/lanes.py services ${=LANES-}; [[ -f .secrets/instagram.json ]] && echo instagram; [[ -f .secrets/tiktok.json ]] && echo tiktok; for a in ${=POST_ACCOUNTS:-$(accounts)}; do echo publish-$a; done; fi
}
svc_running() {   # is the service itself up (no matter who started it)?
  case $1 in
    panel)     panel_port_busy ;;
    review)    pgrep -f '^\.venv/bin/python pipeline/review\.py watch' >/dev/null ;;
    cleanup)   pgrep -f 'pipeline/cleanup\.py watch' >/dev/null ;;
    perf)      pgrep -f '^\.venv/bin/python pipeline/perf\.py watch' >/dev/null ;;
    repost)    pgrep -f '^\.venv/bin/python pipeline/repost\.py watch' >/dev/null ;;
    instagram) pgrep -f '^\.venv/bin/python pipeline/publish_ig\.py watch' >/dev/null ;;
    tiktok)    pgrep -f '^\.venv/bin/python pipeline/publish_tiktok\.py watch' >/dev/null ;;
    publish-*) pgrep -f "^\.venv/bin/python pipeline/publish\.py watch --launch --account ${1#publish-}\$" >/dev/null ;;
    live)      pgrep -f 'start-live\.sh' >/dev/null || pgrep -f '^\.venv/bin/python lanes/streamer/live\.py' >/dev/null ;;
    vod)       # the VOD worker is a shell loop; a launch.sh from before 18 Nov 22:40 runs it inline (main + subshells)
               (( $(pgrep -f '^/bin/zsh \./launch\.sh$' | wc -l) >= 2 )) ;;
    *)         lane_pat $1 && pgrep -f "$REPLY" >/dev/null ;;   # any lane service (lanes/*/lane.json)
  esac
}
vod_worker() {   # one URL at a time from the queue, low CPU priority so live renders win
  while true; do
    line=$(grep -m1 -v '^\s*$' $QUEUE)
    if [[ -n "$line" ]]; then
      url=${line%% *}; who=${${line#* }:#$url}
      { grep -vxF "$line" $QUEUE > $QUEUE.tmp; mv $QUEUE.tmp $QUEUE; }
      echo "$(date +%T) VOD start: $url"
      CLIP_LANE=streamer nice -n 15 $PY pipeline/vod.py "$url" ${who:+--streamer} ${who:+$who} --top ${VOD_TOP:-8} --langs "${LANGS-}" \
        && echo "$line" >> output/vod/queue.done \
        || { echo "$line" >> output/vod/queue.failed; echo "$(date +%T) VOD failed: $url (see above)"; }
    fi
    sleep 60
  done
}
svc_cmd() {   # run the service in the foreground
  case $1 in
    panel)     $PY pipeline/panel.py $PANEL_FLAG ;;
    review)    $PY pipeline/review.py watch ;;
    cleanup)   nice -n 18 $PY pipeline/cleanup.py watch --limit 30 ;;   # shrink/delete below-bar low/ raws hourly (23 Nov)
    perf)      nice -n 15 $PY pipeline/perf.py watch ;;   # real views -> what works -> lesson proposals (24 Nov)
    repost)    nice -n 15 $PY pipeline/repost.py watch ;;   # daily: dead Shorts fixed up + reposted in the best window (24 Nov)
    instagram) $PY pipeline/publish_ig.py watch ;;   # Reels: mirrors public YouTube posts (20 Nov)
    tiktok)    $PY pipeline/publish_tiktok.py watch ;;   # TikTok inbox drafts + caption to phone (24 Nov, from Clippy)
    publish-*) $PY pipeline/publish.py watch --launch --account ${1#publish-} ;;
    live)      ./lanes/streamer/start-live.sh ${=$(cat $LOOPDIR/live-args 2>/dev/null)} ;;
    vod)       vod_worker ;;
    *)         $PY pipeline/lanes.py exec $1 ;;   # lane services from lanes/*/lane.json: overflow, stories, farm, missions, crsubmit, gameplay...
  esac
}
spawn_loop() {   # $1 service, $2 "now" = skip the grace wait
  loop_alive $1 && return
  nohup zsh ./launch.sh _loop $1 $2 >> $LOGDIR/$1-loop.log 2>&1 < /dev/null &!
}
spawn_supervisor() {
  sup_alive && return
  nohup zsh ./launch.sh _supervise >> $LOGDIR/supervisor.log 2>&1 < /dev/null &!
}
stop_svc() {   # stop one service and its loop
  loop_alive $1 && kill $(cat $LOOPDIR/$1.pid) 2>/dev/null; rm -f "output/live/loops/${1:-none}.pid"
  case $1 in
    panel)     pkill -f '^\.venv/bin/python pipeline/panel\.py' ;;
    review)    pkill -f '^\.venv/bin/python pipeline/review\.py watch' ;;
    farm)      pkill -f 'lanes/streamer/vodstory\.py farm' ;;
    cleanup)   pkill -f 'pipeline/cleanup\.py watch' ;;
    perf)      pkill -f '^\.venv/bin/python pipeline/perf\.py watch' ;;
    repost)    pkill -f '^\.venv/bin/python pipeline/repost\.py watch' ;;
    instagram) pkill -f '^\.venv/bin/python pipeline/publish_ig\.py watch' ;;
    tiktok)    pkill -f '^\.venv/bin/python pipeline/publish_tiktok\.py watch' ;;
    publish-*) pkill -f "^\.venv/bin/python pipeline/publish\.py watch --launch --account ${1#publish-}\$" ;;
    live)      pkill -TERM -f '^/bin/zsh \./lanes/streamer/start-live\.sh'; pkill -f '^\.venv/bin/python lanes/streamer/live\.py'
               pkill -f 'streamlink --twitch-disable-ads --stdout'; pkill -f 'sub-langs live_chat -o .*/ytchat_' ;;
    vod)       pkill -f 'pipeline/vod\.py' ;;
    *)         lane_pat $1 && pkill -f "$REPLY" ;;
  esac
}
typeset -gA LANE_PATS
lane_pat() {   # pgrep regex of a lane service -> $REPLY (cached per process; lane.json declares it)
  [[ -n "${LANE_PATS[$1]}" ]] || LANE_PATS[$1]=$($PY pipeline/lanes.py pattern $1 2>/dev/null) || return 1
  REPLY=${LANE_PATS[$1]}; [[ -n "$REPLY" ]]
}
loop_env() {   # start-live.sh / vod knobs saved by launch.sh, so loops spawned later by the supervisor use them too
  [[ -f $LOOPDIR/env ]] && source $LOOPDIR/env
  [[ "${PANEL_LAN:-1}" != 0 ]] && PANEL_FLAG=--lan || PANEL_FLAG=
}

phone_link() {  # same Wi-Fi only; the key is made by panel.py --lan
  echo "http://$(ipconfig getifaddr en0 || ipconfig getifaddr en1):8790/?k=$(cat .secrets/panel_key.txt 2>/dev/null)"
}

case "$1" in
  status)
    echo "── processes"
    L=${LANES:-$(sed -n "s/^export LANES=//p" $LOOPDIR/env 2>/dev/null | tr -d "'")}
    echo "── lanes: ${L:-default ($($PY -c 'import sys; sys.path.insert(0, "pipeline"); import lanes; print(" ".join(lanes.default_lanes()))'))}"
    pgrep -fl "lanes/streamer/live.py" >/dev/null && echo "live      ✅ running" || echo "live      ❌ not running"
    for acct in ${=POST_ACCOUNTS:-$(accounts)}; do
      pgrep -f "publish.py watch .*--account $acct" >/dev/null && echo "post [$acct] ✅ running" || echo "post [$acct] ❌ not running"
    done
    pgrep -f "pipeline/review.py watch" >/dev/null && echo "review    ✅ running" || echo "review    ❌ not running"
    pgrep -f "lanes/streamer/overflow.py watch" >/dev/null && echo "overflow  ✅ running" || echo "overflow  ❌ not running"
    $PY pipeline/review.py status --limit 8
    pgrep -f "pipeline/vod.py" >/dev/null && echo "vod       ⏳ rendering" || echo "vod       idle"
    panel_port_busy && echo "panel     ✅ http://localhost:8790" || echo "panel     ❌ not running (./launch.sh panel)"
    echo "── restart loops"
    sup_alive && echo "supervisor 🔁 on (pid $(cat $LOOPDIR/supervisor.pid))" || echo "supervisor ⚠️  OFF (./launch.sh loops)"
    for s in $(services); do
      printf "%-12s %s  %s\n" $s "$(loop_alive $s && echo '🔁 loop' || echo '⚠️  no loop')" "$(svc_running $s && echo '✅ up' || echo '❌ down')"
    done
    pgrep -f "pipeline/panel.py --lan" >/dev/null && echo "phone     📱 $(phone_link)"
    [[ -f .secrets/instagram.json ]] && { echo "── Instagram"; $PY pipeline/publish_ig.py queue; }
    [[ -f .secrets/tiktok.json ]] && { echo "── TikTok"; $PY pipeline/publish_tiktok.py queue; }
    services | grep -qx crsubmit && { echo "── Content Rewards"; CLIP_LANE=content-rewards $PY lanes/content-rewards/crsubmit.py status; }
    services | grep -qx gameplay && { echo "── GTA 6 gameplay"; $PY lanes/gta6-gameplay/gameplay.py status; }
    echo "── VOD queue: $(grep -cv '^\s*$' $QUEUE) waiting"; grep -v '^\s*$' $QUEUE | head -5
    for acct in ${=POST_ACCOUNTS:-$(accounts)}; do echo "── YouTube [$acct]"; $PY pipeline/publish.py status --launch --account $acct; done
    echo "── last log lines"; for f in $(ls -t $LOGDIR/*.log 2>/dev/null | head -4); do echo "[$f]"; tail -3 $f; done
    exit 0 ;;
  lanes)
    $PY pipeline/lanes.py list; exit 0 ;;
  vod)
    [[ -z "$2" ]] && { echo "usage: ./launch.sh vod <url> [streamer]"; exit 1; }
    echo "$2 ${3:-}" >> $QUEUE; echo "queued: $2 (${3:-auto streamer})"; exit 0 ;;
  panel)
    [[ -f $LOOPDIR/services ]] && ! grep -qx panel $LOOPDIR/services && echo panel >> $LOOPDIR/services
    spawn_loop panel now; spawn_supervisor
    echo "panel     → restart loop on → http://localhost:8790 (log: $LOGDIR/panel-loop.log)"
    [[ -n "$PANEL_FLAG" ]] && echo "phone     → $(phone_link)"; exit 0 ;;
  loops)
    for s in $(services); do spawn_loop $s; done; spawn_supervisor
    sleep 2; exec zsh ./launch.sh status ;;
  start)
    [[ -z "$2" ]] && { echo "usage: ./launch.sh start <svc>"; exit 1; }
    [[ -f $LOOPDIR/services ]] || services > $LOOPDIR/services
    grep -qx "$2" $LOOPDIR/services || echo "$2" >> $LOOPDIR/services
    spawn_loop $2 now; spawn_supervisor; echo "$2 → restart loop on"; exit 0 ;;
  stop)
    if [[ -n "$2" ]]; then   # one service: take it off the list so the supervisor leaves it stopped
      [[ -f $LOOPDIR/services ]] || services > $LOOPDIR/services
      grep -vx "$2" $LOOPDIR/services > $LOOPDIR/services.tmp; mv $LOOPDIR/services.tmp $LOOPDIR/services
      stop_svc $2; echo "$2 stopped (./launch.sh start $2 brings it back)"; exit 0
    fi
    sup_alive && kill $(cat $LOOPDIR/supervisor.pid); rm -f output/live/loops/supervisor.pid
    for f in output/live/loops/*.pid(N); do stop_svc ${f:t:r}; done
    for s in $(services); do stop_svc $s; done
    echo "everything stopped"; exit 0 ;;
  _panel_loop)   # old name (18 Nov 22:31), kept so an old copy re-spawned by hand still works
    exec zsh ./launch.sh _loop panel now ;;
  _loop)   # internal: keep service $2 up forever
    S=$2; loop_env
    loop_alive $S && exit 0
    echo $$ > $LOOPDIR/$S.pid
    caffeinate -imsu -w $$ &!
    [[ "$3" == now ]] && own=1 || own=0
    echo "$(date +%T) [$S] loop on (pid $$)"
    while true; do
      spawn_supervisor
      services | grep -qx $S || { echo "$(date +%T) [$S] no longer in services, loop ends"; exit 0; }
      if svc_running $S; then own=0; sleep 10; continue; fi
      if (( ! own )); then   # someone else ran it: give their wrapper time to restart it before we do
        w=0; while (( w < GRACE )) && ! svc_running $S; do sleep 5; (( w += 5 )); done
        svc_running $S && continue
      fi
      echo "$(date +%T) [$S] starting"
      svc_cmd $S
      echo "$(date +%T) [$S] exited ($?), restarting in 5 s"; own=1; sleep 5
    done ;;
  _supervise)   # internal: re-spawn any loop that died
    sup_alive && exit 0
    echo $$ > $LOOPDIR/supervisor.pid; sleep 1
    [[ "$(cat $LOOPDIR/supervisor.pid)" == $$ ]] || exit 0
    caffeinate -imsu -w $$ &!
    echo "$(date +%T) supervisor on (pid $$)"
    while true; do
      for s in $(services); do
        loop_alive $s || { echo "$(date +%T) loop [$s] missing → re-spawned"; spawn_loop $s; }
      done
      sleep 30
    done ;;
  approve)
    for acct in ${=POST_ACCOUNTS:-$(accounts)}; do echo "── [$acct]"; $PY pipeline/publish.py queue --account $acct; done
    echo "\napprove with: $PY pipeline/publish.py approve <clip.mp4> [--account de]   (or 'approve all')"
    exit 0 ;;
esac

# ── 1. preflight
echo "── preflight"
$PY pipeline/preflight.py | tee $LOGDIR/preflight-$STAMP.log
if ! tail -1 $LOGDIR/preflight-$STAMP.log | grep -q READY && [[ -z "$FORCE" ]]; then
  echo "Preflight not READY. Fix the ❌ lines, or start anyway with: FORCE=1 ./launch.sh"; exit 1
fi

stop_all() {
  echo "\n$(date +%T) stopping everything…"
  zsh ./launch.sh stop
  exit 0
}
trap stop_all INT TERM
caffeinate -dimsu -w $$ &

# ── 2..5. every service in its own restart loop + supervisor (see header). Saved so later re-spawns match this launch.
{ for v in LANES MAX MIN_SCORE QUALITY LANGS LANG_MIN NATIVE NATIVE_MAX MAX_LAG_MIN VOD_TOP PANEL_LAN; do
    (( ${(P)+v} )) && echo "export $v=${(qq)${(P)v}}"
  done } > $LOOPDIR/env
print -l -- "$@" > $LOOPDIR/live-args
OLD_SERVICES=$(cat $LOOPDIR/services 2>/dev/null)
{ for svc in $($PY pipeline/lanes.py services ${=LANES-}); do   # core + the active lanes' services
    flag=NO_${(U)svc}; [[ $svc == crsubmit ]] && flag=NO_CR
    [[ -z "${(P)flag}" ]] && echo $svc
  done
  [[ -z "$NO_POST" ]] && for acct in ${=POST_ACCOUNTS:-$(accounts)}; do echo publish-$acct; done
  [[ -z "$NO_IG" && -f .secrets/instagram.json ]] && echo instagram
  [[ -z "$NO_TT" && -f .secrets/tiktok.json ]] && echo tiktok } > $LOOPDIR/services
for s in ${(f)OLD_SERVICES}; do   # switching lanes: stop what the previous launch ran and this one does not
  grep -qx -- "$s" $LOOPDIR/services || { stop_svc $s; echo "$s → stopped (not in LANES=${LANES:-default})"; }
done
for s in $(services); do spawn_loop $s now; echo "$s → restart loop on (log: $LOGDIR/$s-loop.log)"; done
spawn_supervisor
[[ -n "$PANEL_FLAG" ]] && grep -qx panel $LOOPDIR/services && echo "phone     → $(phone_link)"
grep -qx panel $LOOPDIR/services && { sleep 2; open http://localhost:8790 2>/dev/null; }

echo "\nAll running. Watch + approve in the panel: http://localhost:8790  (or: $PY pipeline/publish.py approve <clip>)"
echo "Before bed: $PY pipeline/publish.py mode sleep   ·   status: ./launch.sh status   ·   Ctrl-C or ./launch.sh stop stops everything"
echo "Closing this terminal does NOT stop anything: the restart loops keep running."
while true; do sleep 3600; done   # loops run detached; this only keeps Ctrl-C (= stop everything) working
