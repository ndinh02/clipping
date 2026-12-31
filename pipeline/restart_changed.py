#!/usr/bin/env python3
"""Restart only the services running old code (30 Nov).

launch.sh: "To restart a service after a code change, kill ONLY its .venv/bin/python process; its loop brings it back.
Never start a second copy by hand." This finds which ones need it: for every service in output/live/loops/services,
its running Python process, the local modules it imports (transitively, pipeline/ + its own folder), and whether any
of those files changed after the process started. Renders (vod.py, render_seam.py, produce worker) start fresh per
job, so they never need this.

  .venv/bin/python pipeline/restart_changed.py              what is stale (changes nothing)
  .venv/bin/python pipeline/restart_changed.py --restart    SIGTERM the stale ones; their loops restart them
  .venv/bin/python pipeline/restart_changed.py --restart --skip publish-en review
Live recording (live) is never restarted unless --include-live: a restart loses the recording in progress.
A service listed but not running (e.g. a new lane service) needs: ./launch.sh start <svc>
"""
import argparse, ast, datetime as dt, os, re, signal, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import lanes  # noqa: E402

SERVICES = os.path.join(ROOT, "output", "live", "loops", "services")
CORE = {   # mirrors launch.sh svc_running
    "panel": r"^\.venv/bin/python pipeline/panel\.py",
    "review": r"^\.venv/bin/python pipeline/review\.py watch",
    "cleanup": r"pipeline/cleanup\.py watch",
    "perf": r"^\.venv/bin/python pipeline/perf\.py watch",
    "repost": r"^\.venv/bin/python pipeline/repost\.py watch",
    "instagram": r"^\.venv/bin/python pipeline/publish_ig\.py watch",
    "tiktok": r"^\.venv/bin/python pipeline/publish_tiktok\.py watch",
    "live": r"^\.venv/bin/python lanes/streamer/live\.py",
}
SKIP_ALWAYS = {"vod"}   # a shell loop that runs vod.py per job (fresh code every job)


def pattern(svc):
    if svc in CORE:
        return CORE[svc]
    if svc.startswith("publish-"):
        return rf"^\.venv/bin/python pipeline/publish\.py watch --launch --account {re.escape(svc[8:])}$"
    try:
        return lanes.pattern(svc)
    except SystemExit:
        return None


def procs():
    """[(pid, start epoch, argv string)] of this repo's .venv Python processes."""
    r = subprocess.run(["ps", "-axo", "pid=,lstart=,command="], capture_output=True, text=True)
    out = []
    for ln in r.stdout.splitlines():
        m = re.match(r"\s*(\d+)\s+(\w{3} \w{3}\s+\d+ [\d:]{8} \d{4})\s+(.*)$", ln)
        if m and m.group(3).startswith(".venv/bin/python "):
            t = dt.datetime.strptime(re.sub(r"\s+", " ", m.group(2)), "%a %b %d %H:%M:%S %Y").timestamp()
            out.append((int(m.group(1)), t, m.group(3)))
    return out


def local_imports(script, _seen=None):
    """Local .py files a script loads: itself + pipeline/ and same-folder modules it imports, transitively."""
    seen = _seen if _seen is not None else set()
    path = os.path.abspath(script)
    if path in seen or not os.path.exists(path):
        return seen
    seen.add(path)
    try:
        tree = ast.parse(open(path, encoding="utf-8").read())
    except (OSError, SyntaxError, ValueError):
        return seen
    names = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            names |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.module and not n.level:
            names.add(n.module.split(".")[0])
    for name in names:
        for d in (os.path.dirname(path), HERE):
            f = os.path.join(d, name + ".py")
            if os.path.exists(f):
                local_imports(f, seen)
                break
    return seen


def status(skip=(), include_live=False):
    try:
        svcs = [s.strip() for s in open(SERVICES) if s.strip()]
    except OSError:
        sys.exit(f"no {SERVICES}: is launch.sh running?")
    ps = procs()
    rows = []
    for svc in svcs:
        if svc in SKIP_ALWAYS:
            continue
        pat = pattern(svc)
        if not pat:
            rows.append({"svc": svc, "state": "unknown pattern"})
            continue
        mine = [p for p in ps if re.search(pat, p[2])]
        if not mine:
            rows.append({"svc": svc, "state": "not running", "hint": f"./launch.sh start {svc}"})
            continue
        for pid, t0, cmd in mine:
            script = os.path.join(ROOT, cmd.split()[1])
            files = local_imports(script)
            newer = sorted((os.path.getmtime(f), os.path.relpath(f, ROOT)) for f in files if os.path.getmtime(f) > t0)
            state = "stale" if newer else "current"
            if state == "stale" and (svc in skip or (svc == "live" and not include_live)):
                state = "stale (skipped)"
            rows.append({"svc": svc, "pid": pid, "state": state, "started": dt.datetime.fromtimestamp(t0),
                         "changed": [f for _, f in newer]})
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--restart", action="store_true", help="SIGTERM the stale services (their loops restart them)")
    ap.add_argument("--skip", nargs="*", default=[], help="services to leave alone")
    ap.add_argument("--include-live", action="store_true", help="also restart live recording (loses the recording)")
    a = ap.parse_args()
    rows = status(set(a.skip), a.include_live)
    for r in rows:
        line = f"{r['svc']:13} {r['state']:16}"
        if r.get("pid"):
            line += f" pid {r['pid']:<6} since {r['started']:%d %b %H:%M}"
        if r.get("changed"):
            line += "  changed: " + ", ".join(r["changed"][:4]) + (" …" if len(r["changed"]) > 4 else "")
        if r.get("hint"):
            line += f"  → {r['hint']}"
        print(line)
    stale = [r for r in rows if r["state"] == "stale"]
    if not a.restart:
        print(f"\n{len(stale)} stale" + (" (add --restart to restart them)" if stale else ""))
        return
    for r in stale:
        try:
            os.kill(r["pid"], signal.SIGTERM)
            print(f"restarting {r['svc']} (SIGTERM {r['pid']}): its loop brings it back in ~5 s")
        except ProcessLookupError:
            print(f"{r['svc']}: pid {r['pid']} already gone")
    want = {r["svc"] for r in stale}
    if not want:
        return
    import time
    deadline = time.time() + 30   # loops restart 5 s after the exit; confirm instead of reporting a false 'down'
    while time.time() < deadline:
        time.sleep(3)
        back = {r["svc"] for r in status(set(a.skip), a.include_live) if r["svc"] in want and r["state"] == "current"}
        if back == want:
            print(f"all {len(want)} back on current code")
            return
    print("still not back after 30 s: " + ", ".join(sorted(want - back)) + " (check output/live/logs/<svc>-loop.log)")


if __name__ == "__main__":
    main()
