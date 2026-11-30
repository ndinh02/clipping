#!/usr/bin/env python3
"""OWNER GATE (29 Nov, new panel): the owner's own per-clip decisions, read by every publisher.

  hold     the clip waits: no platform posts it until the owner resumes it (auto/sleep mode included)
  reject   the clip never posts anywhere (reason kept for the learner); restore undoes it
  targets  per-platform switch: {"youtube": bool, "instagram": bool, "tiktok": bool}; a platform set to false skips it
  force    30 Nov: {"tiktok": true}: the owner ticked a platform the format rule (platformfit) would skip; it then
           goes there anyway. It skips ONLY the format / legible fit, never review, rights or the length an API takes.
  _platforms  30 Nov: global switches {"tiktok": false} = no clip posts there until switched back on (live, no restart)

These come on top of the review gate and the rights gate, never instead of them: the owner can only make a clip
post LESS, never skip the 3 reviewers or the rights check. Stored in output/youtube/owner-gate.json
({file: {"hold": {...}, "reject": {...}, "targets": {...}}}); rejections are also appended to owner-rejects.jsonl.

  .venv/bin/python pipeline/ownergate.py status      # what is held / rejected / switched off
"""
import json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
STATE = os.path.join(ROOT, "output", "youtube")
PATH = os.path.join(STATE, "owner-gate.json")
REJECTS = os.path.join(STATE, "owner-rejects.jsonl")
PLATFORMS = ("youtube", "instagram", "tiktok")

_cache = {"mtime": None, "d": {}}


def load():
    try:
        mt = os.path.getmtime(PATH)
    except OSError:
        return {}
    if _cache["mtime"] != mt:
        try:
            with open(PATH, encoding="utf-8") as fh:
                _cache["d"] = json.load(fh) or {}
        except (OSError, ValueError):
            return _cache["d"]  # half-written file: keep the last good copy
        _cache["mtime"] = mt
    return _cache["d"]


def _save(d):
    os.makedirs(STATE, exist_ok=True)
    tmp = PATH + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(d, fh, ensure_ascii=False, indent=1)
    os.replace(tmp, PATH)  # atomic: publishers in other processes never read half a file


def _edit(f, fn):
    import publish as P
    os.makedirs(STATE, exist_ok=True)
    with P.locked(PATH):
        d = dict(load())
        e = dict(d.get(f) or {})
        fn(e)
        e = {k: v for k, v in e.items() if v}
        if e:
            d[f] = e
        else:
            d.pop(f, None)
        _save(d)
    return d.get(f) or {}


def entry(f):
    return load().get(f) or {}


def set_hold(f, on, reason=""):
    def fn(e):
        e["hold"] = {"t": time.time(), "reason": str(reason or "")[:300]} if on else None
    return _edit(f, fn)


def set_reject(f, on, reason=""):
    def fn(e):
        e["reject"] = {"t": time.time(), "reason": str(reason or "")[:300]} if on else None
        if on:
            e["hold"] = None
    out = _edit(f, fn)
    os.makedirs(STATE, exist_ok=True)
    with open(REJECTS, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"ts": time.time(), "file": f, "event": "reject" if on else "restore",
                             "reason": str(reason or "")[:300]}, ensure_ascii=False) + "\n")
    return out


def set_targets(f, targets):
    t = {p: bool(targets.get(p, True)) for p in PLATFORMS}

    def fn(e):
        e["targets"] = None if all(t.values()) else t  # all on = the default, nothing to store
    return _edit(f, fn)


def targets(f):
    t = entry(f).get("targets") or {}
    return {p: bool(t.get(p, True)) for p in PLATFORMS}


def set_force(f, force):
    """force: {platform: bool}; True = post there even though the format rule skips it."""
    def fn(e):
        cur = dict(e.get("force") or {})
        for p, v in (force or {}).items():
            if p in PLATFORMS:
                cur[p] = True if v else None
        e["force"] = {p: True for p, v in cur.items() if v} or None
    return _edit(f, fn)


def forced(f, platform):
    return bool((entry(f).get("force") or {}).get(platform))


def platforms():
    """Global per-platform switches: {"youtube": True, "instagram": True, "tiktok": False}."""
    g = load().get("_platforms") or {}
    return {p: g.get(p) is not False for p in PLATFORMS}


def set_platform(platform, on):
    if platform not in PLATFORMS:
        raise ValueError(f"unknown platform {platform!r}")
    import publish as P
    os.makedirs(STATE, exist_ok=True)
    with P.locked(PATH):
        d = dict(load())
        g = {k: v for k, v in (d.get("_platforms") or {}).items() if v is False and k != platform}
        if not on:
            g[platform] = False
        if g:
            d["_platforms"] = g
        else:
            d.pop("_platforms", None)
        _save(d)
    return platforms()


def blocked(f, platform):
    """Why the owner keeps this clip off `platform`, or None. Also matches a repost/variant by its original file."""
    e = entry(f)
    if e.get("reject"):
        return "rejected by owner" + (f": {e['reject'].get('reason')}" if e["reject"].get("reason") else "")
    if e.get("hold"):
        return "on hold by owner"
    if (e.get("targets") or {}).get(platform) is False:
        return f"owner switched {platform} off"
    return None


def allowed(f, platform):
    """Per-clip owner gate + the global platform switch (ranking.py uses blocked(): a switched-off platform doesn't
    take clips out of the compilation pool)."""
    return platforms().get(platform, True) and blocked(f, platform) is None


def main():
    if sys.argv[1:2] != ["status"]:
        print(__doc__)
        return
    d = load()
    off = [p for p, on in platforms().items() if not on]
    if off:
        print("switched off for every clip:", ", ".join(off))
    if not d:
        print("no owner holds, rejections or platform switches")
    for f, e in sorted((k, v) for k, v in d.items() if not k.startswith("_")):
        print(os.path.relpath(f, ROOT), json.dumps(e, ensure_ascii=False))


if __name__ == "__main__":
    main()
