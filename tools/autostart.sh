#!/bin/bash
# Start the pipeline again after a Mac restart (30 Dec). Run by launchd at login: tools/com.clipping.autostart.plist.
#
#   tools/autostart.sh           start the saved services (./launch.sh loops). Does nothing if loops already run.
#   tools/autostart.sh --check   change nothing: test that files, tools and the reviewer sign-in work from here
#
# "Saved services" = output/live/loops/services, so anything stopped with ./launch.sh stop <svc> stays stopped.
set -u
export PATH="$HOME/.local/bin:$(ls -d "$HOME"/.nvm/versions/node/*/bin 2>/dev/null | sort -V | tail -1):/Library/Frameworks/Python.framework/Versions/3.15/bin:/usr/local/bin:/opt/homebrew/bin:/usr/bin:/bin:/usr/sbin:/sbin"
export LANG=C.UTF-8
ulimit -n 4096   # launchd starts jobs with 256 open files; recorders and renders need more
cd "$(dirname "$0")/.." || exit 1
echo "$(date '+%Y-%m-%d %H:%M:%S') autostart ${1:-}"

if [ "${1:-}" = "--check" ]; then
  fail=0
  run() {  # run <name> <command...>
    local name="$1" out; shift
    if out=$("$@" 2>&1); then echo "ok    $name"; else echo "FAIL  $name: $(printf '%s' "$out" | tail -3)"; fail=1; fi
  }
  run "project files" .venv/bin/python -c 'import os
for p in ("config/rights.json", "output/youtube/accounts.json", ".secrets/youtube_token.json"): open(p).read()
p = "output/live/loops/autostart.probe"; open(p, "w").close(); os.remove(p)'
  run "ffmpeg"     ffmpeg -version
  run "yt-dlp"     yt-dlp --version
  # from Python, as live.py runs it (run straight from a shell it is blocked at login, and nothing does that)
  run "streamlink" .venv/bin/python -c 'import subprocess, sys; sys.exit(subprocess.run([".venv/bin/streamlink", "--version"]).returncode)'
  run "node"       node --version
  # called directly, not through llm.claude_lean: a failure here must not mark the reviewers as down
  run "reviewer sign-in" .venv/bin/python -c 'import subprocess, sys
sys.path.insert(0, "pipeline"); import llm
r = subprocess.run(llm.claude_cmd("haiku", "") + ["Reply with OK"], capture_output=True, text=True, timeout=120, stdin=subprocess.DEVNULL)
print(r.stdout[-300:], r.stderr[-300:]); sys.exit(r.returncode)'
  run "launch.sh"  zsh ./launch.sh status
  exit $fail
fi

if pgrep -f 'launch\.sh _(loop|supervise)' >/dev/null; then
  echo "already running, nothing to do"; exit 0
fi
rm -f output/live/loops/*.pid   # left over from before the restart; the numbers may belong to other programs now
exec /bin/zsh ./launch.sh loops
