"""Clip lanes: one shared engine (pipeline/), one folder per kind of clip (lanes/<name>/).

A lane is everything that is specific to ONE type of clip: where its footage comes from, which services run for it,
its config overrides, its topic/game focus and where it logs its clips. The engine (record helpers, boundary,
render_seam, titler, review, publish, panel...) is shared by every lane and never forks.

  lanes/<name>/lane.json     manifest (see lanes/README.md)
  lanes/<name>/config.json   optional overlay over config/clipping.json  (read by clipcfg when CLIP_LANE=<name>)
  lanes/<name>/topic.json    optional overlay over config/topic.json     (read by topic.py when CLIP_LANE=<name>)
  lanes/<name>/*.py          the lane's own entry points

Only the lanes you activate run:  LANES="gta6-gameplay" ./launch.sh   (default: every lane with "default": true)

  .venv/bin/python pipeline/lanes.py list                  every lane, its services, on/off by default
  .venv/bin/python pipeline/lanes.py services [lane ...]   core + lane services to start (launch.sh uses this)
  .venv/bin/python pipeline/lanes.py exec <service>        run a lane service with CLIP_LANE set (launch.sh loops)
  .venv/bin/python pipeline/lanes.py pattern <service>     pgrep regex of a lane service's process
  .venv/bin/python pipeline/lanes.py get <lane> <key.path> print a manifest value (start-live.sh reads the watchlist)
Standard library only: launch.sh calls it often.
"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LANES_DIR = os.path.join(ROOT, "lanes")
PY = ".venv/bin/python"   # relative on purpose: launch.sh's pgrep patterns match "^\.venv/bin/python <script>"

# Shared services every lane feeds (review gate, posting, panel, learning). Started whatever lanes are on;
# launch.sh adds publish-<account>, instagram, tiktok itself (they depend on sign-ins).
CORE_SERVICES = ["review", "panel", "cleanup", "perf", "repost"]


def active():
    """The lane this process belongs to (CLIP_LANE), or '' for core services that serve every lane."""
    return os.environ.get("CLIP_LANE", "").strip()


def all_lanes():
    out = {}
    for d in sorted(os.listdir(LANES_DIR)) if os.path.isdir(LANES_DIR) else []:
        p = os.path.join(LANES_DIR, d, "lane.json")
        if os.path.isfile(p):
            try:
                m = json.load(open(p, encoding="utf-8"))
            except ValueError as e:
                print(f"lanes: broken {p}: {e}", file=sys.stderr)
                continue
            m.setdefault("name", d)
            m["dir"] = os.path.join(LANES_DIR, d)
            out[m["name"]] = m
    return out


def lane(name):
    m = all_lanes().get(name)
    if not m:
        raise SystemExit(f"unknown lane {name!r} (have: {', '.join(all_lanes())})")
    return m


def default_lanes():
    return [n for n, m in all_lanes().items() if m.get("default")]


def overlay(name, kind):
    """A lane's override file (kind = 'config' | 'topic') as a dict, {} when the lane has none."""
    if not name:
        return {}
    m = all_lanes().get(name) or {}
    p = os.path.join(m.get("dir", ""), m.get(kind, f"{kind}.json"))
    try:
        return json.load(open(p, encoding="utf-8")) or {}
    except (OSError, ValueError):
        return {}


def services(names=None):
    """Service names to run for these lanes: core first, then each lane's services (deduped, order kept)."""
    out = list(CORE_SERVICES)
    for n in names or default_lanes():
        for s in lane(n).get("services", {}):
            if s not in out:
                out.append(s)
    return out


def find_service(svc):
    """(lane manifest, service spec) for a lane-declared service. First lane that declares it wins."""
    for m in all_lanes().values():
        spec = m.get("services", {}).get(svc)
        if spec is not None:
            return m, spec
    raise SystemExit(f"no lane declares service {svc!r}")


def argv(svc):
    m, spec = find_service(svc)
    if spec.get("shell"):   # handled by launch.sh itself (live = start-live.sh wrapper, vod = queue worker)
        return None
    cmd = [PY, spec["script"], *spec.get("args", [])]
    return (["nice", "-n", str(spec["nice"])] if spec.get("nice") else []) + cmd


def pattern(svc):
    m, spec = find_service(svc)
    if spec.get("pattern"):
        return spec["pattern"]
    return "^" + re.sub(r"([.^$*+?()\[\]{}|\\])", r"\\\1", " ".join([PY, spec["script"], *spec.get("args", [])]))


def clip_logs():
    """Every lane's clip log (relative paths in lane.json "clip_logs"), for publish.py / review / perf."""
    out = []
    for m in all_lanes().values():
        for p in m.get("clip_logs", []):
            p = os.path.join(ROOT, p)
            if p not in out:
                out.append(p)
    return out


def watchlist(name="streamer"):
    """Twitch logins a lane watches: launch.sh's saved live args (owner override), else the lane's inputs.watchlist."""
    try:
        args = open(os.path.join(ROOT, "output", "live", "loops", "live-args")).read().split()
        ch = [c for c in args if not c.startswith("-")]
        if ch:
            return ch
    except OSError:
        pass
    return list((all_lanes().get(name) or {}).get("inputs", {}).get("watchlist", []))


def _get(d, path):
    for k in path.split("."):
        d = d[k]
    return d


def main(a):
    cmd = a[0] if a else "list"
    if cmd == "list":
        on = set(default_lanes())
        for n, m in all_lanes().items():
            print(f"{n:16} {'on ' if n in on else 'off'}  {m.get('title', '')}")
            print(f"{'':16}      services: {', '.join(m.get('services', {})) or '-'}")
        print(f"{'core':16} on   {', '.join(CORE_SERVICES)} + publish-<account>, instagram, tiktok")
    elif cmd == "services":
        print("\n".join(services(a[1:] or None)))
    elif cmd == "exec":
        m, _ = find_service(a[1])
        cmd = argv(a[1])
        if not cmd:
            raise SystemExit(f"{a[1]} is a shell service, launch.sh runs it")
        os.chdir(ROOT)
        os.environ["CLIP_LANE"] = m["name"]
        os.execvp(cmd[0], cmd)
    elif cmd == "pattern":
        print(pattern(a[1]))
    elif cmd == "lane-of":
        print(find_service(a[1])[0]["name"])
    elif cmd == "get":
        v = _get(lane(a[1]), a[2])
        print(" ".join(map(str, v)) if isinstance(v, list) else (json.dumps(v) if isinstance(v, dict) else v))
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
