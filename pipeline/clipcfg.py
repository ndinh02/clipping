"""Tunable clip-pipeline settings: config/clipping.json merged over the defaults below.

  import clipcfg; clipcfg.get("boundary")["presets"]      # re-reads the file when it changed (no restart needed)
  .venv/bin/python pipeline/clipcfg.py                     # print the effective config

Every threshold the boundary selector (boundary.py), the context gate (moment.py), the reviewer policy (policy.py)
and the rule learner (learn.py) uses lives here, so tuning never needs a code change.
"""
import copy, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.environ.get("CLIP_CONFIG", os.path.join(ROOT, "config", "clipping.json"))

DEFAULTS = {
    "capture": {"pre": 70, "post": 125, "post_talk": 125},
    "boundary": {
        "presets": {"short": {"pre": 20, "post": 45}, "normal": {"pre": 40, "post": 75},
                    "extended": {"pre": 60, "post": 120}},
        "min_setup": 8.0, "react_pad": 1.5, "react_max_after": 45.0, "start_slack": 6.0, "late_payoff_db": 3.0,
        "target_len": 50.0, "final_max": 58.0, "final_max_extended": 90.0,
        "weights": {"setup": 1.5, "escalation": 0.8, "payoff": 2.5, "reaction": 2.0, "continuity": 2.0,
                    "clean_end": 1.5, "dead_air": 0.8, "length": 1.0, "story": 1.0},
    },
    "moment": {"hard_min": 4.0},
    "tease": {"enabled": True, "len": 1.5, "lead": 0.3, "min_len": 0.8, "min_payoff_s": 8.0,
              "skip_types": ["talk"], "skip_kinds": ["talk", "idle", "story", "roast_take"]},
    "posting": {"window": "", "slots": [], "slot_min": 240, "jitter_min": 4},
    "instagram": {"story": True},
    "cleanup": {"shrink_after_h": 24, "shrink_width": 640, "delete_below_score": 30, "delete_after_days": 3,
                "keep_days": 0},
    "review": {"approve_min_score": 6.0, "consensus_min": 2,
               "reviewer_weights": {"visual": 1.0, "text": 1.0, "sense": 1.0},
               "auto_post_split": False, "hold_expire_h": 12, "require_evidence": True,
               "frames_max": 36, "frame_every_s": 1.5},
    "learning": {"auto_enable": False, "min_support": 5, "min_streamers": 3, "max_counter_rate": 0.25},
}

_cache = {"mtime": None, "cfg": None}


def _merge(base, over):
    out = copy.deepcopy(base)
    for k, v in (over or {}).items():
        if k.startswith("_"):
            continue
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


def load(path=None):
    """The whole effective config (defaults + file). A broken file never breaks the pipeline: defaults win."""
    p = path or PATH
    try:
        m = os.path.getmtime(p)
    except OSError:
        return copy.deepcopy(DEFAULTS)
    if path is None and _cache["mtime"] == m and _cache["cfg"] is not None:
        return copy.deepcopy(_cache["cfg"])
    try:
        cfg = _merge(DEFAULTS, json.load(open(p, encoding="utf-8")))
    except (OSError, ValueError):
        cfg = copy.deepcopy(DEFAULTS)
    if path is None:
        _cache.update(mtime=m, cfg=cfg)
    return copy.deepcopy(cfg)


def get(section):
    return load()[section]


if __name__ == "__main__":
    print(json.dumps(load(), indent=1))
