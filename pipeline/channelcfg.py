#!/usr/bin/env python3
"""CHANNEL SETTINGS for the panel's Channels tab (29 Nov, phase 5): read and change the posting knobs that the
publishers really use, with limits, and nothing else.

  YouTube    output/youtube/schedule.json (publish.py re-reads it every loop: live, no restart). The daily plan is a
             set of named windows ("BEST: US morning + EU afternoon" 12-18 ...); editing a window name changes gap and
             cap for every FUTURE window with that name (cap = uploads per YouTube quota day, cumulative).
  Instagram  config/clipping.json instagram.daily_max / gap_min / min_priority / story  (read when publish_ig starts)
  TikTok     config/clipping.json tiktok.daily_max / gap_min / min_priority / max_secs  (read when publish_tiktok starts)

clipping.json is edited in place, key by key, so its hand formatting and comments-as-keys stay as they are; the
result must parse as JSON or nothing is written (a copy of the old file goes to clipping.json.before-panel).
Instagram / TikTok changes need their publisher restarted: restart() does that only while it is idle (its
launch.sh restart loop starts it again within ~5 s).
"""
import json, os, re, subprocess, sys, time
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
CFG = os.path.join(ROOT, "config", "clipping.json")
LOGS = os.path.join(ROOT, "output", "live", "logs")

# key -> (type, min, max, label)
LIMITS = {
    "instagram": {"daily_max": (int, 0, 25, "posts per 24 h"), "gap_min": (int, 20, 1440, "minutes between posts"),
                  "min_priority": (int, 0, 200, "lowest priority that may post"), "story": (bool, None, None, "also post as Story")},
    "tiktok": {"daily_max": (int, 0, 15, "drafts per 24 h"), "gap_min": (int, 30, 1440, "minutes between drafts"),
               "min_priority": (int, 0, 200, "lowest priority that may go"),
               "max_secs": (int, 15, 180, "preferred max length (longer ranks lower)")},
}
YT_LIMITS = {"gap": (5, 240), "cap": (0, 50)}
SERVICES = {"instagram": "pipeline/publish_ig.py watch", "tiktok": "pipeline/publish_tiktok.py watch"}
LOGFILE = {"instagram": "instagram-loop.log", "tiktok": "tiktok-loop.log"}


def _cfg():
    with open(CFG, encoding="utf-8") as fh:
        return json.load(fh)


def _section_span(text, name):
    """(start, end) of the {...} object of top-level key `name` in clipping.json's text."""
    m = re.search(r'\n  "%s"\s*:\s*\{' % re.escape(name), text)
    if not m:
        raise KeyError(f"no '{name}' section in clipping.json")
    i, depth, in_str = m.end() - 1, 0, False
    for j in range(i, len(text)):
        ch = text[j]
        if in_str:
            if ch == "\\":
                continue
            if ch == '"' and text[j - 1] != "\\":
                in_str = False
        elif ch == '"':
            in_str = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return i, j + 1
    raise ValueError(f"unbalanced '{name}' section")


def _set_key(text, section, key, value):
    a, b = _section_span(text, section)
    body = text[a:b]
    lit = json.dumps(value)
    rx = re.compile(r'("%s"\s*:\s*)(-?\d+(?:\.\d+)?|true|false|"[^"]*")' % re.escape(key))
    if rx.search(body):
        body = rx.sub(lambda m: m.group(1) + lit, body, count=1)
    else:   # add it right after the opening brace, in the file's 4-space style
        body = body[0] + f'\n    "{key}": {lit},' + body[1:]
    return text[:a] + body + text[b:]


def validate(platform, values):
    lim = LIMITS[platform]
    out = {}
    for k, v in values.items():
        if k not in lim:
            raise ValueError(f"{platform}.{k} can't be changed here")
        typ, lo, hi, label = lim[k]
        if typ is bool:
            if not isinstance(v, bool):
                raise ValueError(f"{label}: true or false")
            out[k] = v
            continue
        try:
            v = int(round(float(v)))
        except (TypeError, ValueError):
            raise ValueError(f"{label}: a number please")
        if not lo <= v <= hi:
            raise ValueError(f"{label}: between {lo} and {hi}")
        out[k] = v
    return out


def save_platform(platform, values):
    """Write validated instagram/tiktok keys into clipping.json. Returns the changed {key: (old, new)}."""
    vals = validate(platform, values)
    import publish as P
    with P.locked(CFG):
        text = open(CFG, encoding="utf-8").read()
        cur = json.loads(text).get(platform) or {}
        changed = {k: (cur.get(k), v) for k, v in vals.items() if cur.get(k) != v}
        if not changed:
            return {}
        new = text
        for k, (_, v) in changed.items():
            new = _set_key(new, platform, k, v)
        parsed = json.loads(new)   # never write a file that doesn't parse
        assert all(parsed[platform][k] == v for k, (_, v) in changed.items())
        with open(CFG + ".before-panel", "w", encoding="utf-8") as fh:
            fh.write(text)
        tmp = CFG + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.write(new)
        os.replace(tmp, CFG)
    with open(os.path.join(ROOT, "output", "youtube", "settings-changes.jsonl"), "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"ts": time.time(), "platform": platform, "changed": changed}) + "\n")
    return changed


# ---------------------------------------------------------------- YouTube schedule

def youtube_plan(now=None):
    """Future windows grouped by name: [{name, start/end clock, gap, cap, windows}] in daily order."""
    import publish as P
    now = datetime.fromtimestamp(now or time.time(), P.CET)
    groups = {}
    for w in P.load_schedule():
        end = datetime.strptime(w["end"], "%Y-%m-%d %H:%M").replace(tzinfo=P.CET)
        if end <= now:
            continue
        g = groups.setdefault(w["name"], {"name": w["name"], "from": w["start"][11:], "to": w["end"][11:],
                                          "gap": w.get("gap"), "cap": w.get("cap"), "windows": 0,
                                          "first": w["start"], "mixed": False})
        g["windows"] += 1
        if (w.get("gap"), w.get("cap")) != (g["gap"], g["cap"]):
            g["mixed"] = True
    cur = P.window()
    rows = sorted(groups.values(), key=lambda g: g["from"])
    for g in rows:
        g["current"] = bool(cur and cur["name"] == g["name"])
    last = max((w["end"] for w in P.load_schedule()), default=None)
    return {"windows": rows, "until": last, "current": cur and cur["name"]}


def save_youtube(name, gap, cap):
    import publish as P
    try:
        gap, cap = int(gap), int(cap)
    except (TypeError, ValueError):
        raise ValueError("gap and cap must be numbers")
    for k, v in (("gap", gap), ("cap", cap)):
        lo, hi = YT_LIMITS[k]
        if not lo <= v <= hi:
            raise ValueError(f"{k} must be between {lo} and {hi}")
    now = datetime.now(P.CET)
    with P.locked(P.SCHEDULE):
        sched = P.load_schedule()
        n = 0
        for w in sched:
            end = datetime.strptime(w["end"], "%Y-%m-%d %H:%M").replace(tzinfo=P.CET)
            if w["name"] == name and end > now:
                w["gap"], w["cap"] = gap, cap
                n += 1
        if not n:
            raise ValueError(f"no future window called {name!r}")
        tmp = P.SCHEDULE + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(sched, fh, indent=2, ensure_ascii=False)
        os.replace(tmp, P.SCHEDULE)
    with open(os.path.join(ROOT, "output", "youtube", "settings-changes.jsonl"), "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"ts": time.time(), "platform": "youtube", "window": name, "gap": gap, "cap": cap,
                             "windows": n}) + "\n")
    return n


# ---------------------------------------------------------------- read + restart

def read_all():
    c = _cfg()
    out = {"youtube": youtube_plan()}
    for p, lim in LIMITS.items():
        sec = c.get(p) or {}
        out[p] = {"values": {k: sec.get(k) for k in lim},
                  "limits": {k: {"min": lo, "max": hi, "label": lab, "type": "bool" if t is bool else "int"}
                             for k, (t, lo, hi, lab) in lim.items()},
                  "running": subprocess.run(["pgrep", "-f", SERVICES[p]], capture_output=True).returncode == 0,
                  "started": _started(p)}
    out["tiktok"]["mode"] = (c.get("tiktok") or {}).get("mode", "draft")
    out["tiktok"]["privacy"] = (c.get("tiktok") or {}).get("privacy")
    out["cfg_mtime"] = os.path.getmtime(CFG)
    return out


def _started(p):
    """When the running publisher process started (to tell whether it has the saved settings yet)."""
    r = subprocess.run(["pgrep", "-f", SERVICES[p]], capture_output=True, text=True)
    pid = (r.stdout.split() or [None])[0]
    if not pid:
        return None
    r = subprocess.run(["ps", "-o", "etime=", "-p", pid], capture_output=True, text=True)   # [[dd-]hh:]mm:ss
    m = re.match(r"(?:(\d+)-)?(?:(\d+):)?(\d+):(\d+)$", r.stdout.strip())
    if not m:
        return None
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return time.time() - (((d * 24 + h) * 60 + mi) * 60 + s)


def busy(p):
    """True while the publisher is mid-upload: its last log line is an upload start without a result."""
    try:
        lines = open(os.path.join(LOGS, LOGFILE[p]), encoding="utf-8", errors="replace").read().splitlines()[-6:]
    except OSError:
        return False
    for ln in reversed(lines):
        if re.search(r"✅|❌|⚠️|watching|starting|skip|waiting|posted in last|next", ln):
            return False
        if "⬆️" in ln or "uploading" in ln.lower() or "sending" in ln.lower():
            return True
    return False


def restart(p):
    if p not in SERVICES:
        raise ValueError("unknown publisher")
    if busy(p):
        return {"restarted": False, "why": "it is uploading right now: press again in a minute"}
    r = subprocess.run(["pkill", "-f", "^\\.venv/bin/python " + SERVICES[p]], capture_output=True)
    return {"restarted": r.returncode == 0, "why": "" if r.returncode == 0 else "it was not running"}


if __name__ == "__main__":
    print(json.dumps(read_all(), indent=1, default=str)[:3000])
