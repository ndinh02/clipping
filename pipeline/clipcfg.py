"""Tunable clip-pipeline settings: config/clipping.json merged over the defaults below.

  import clipcfg; clipcfg.get("boundary")["presets"]      # re-reads the file when it changed (no restart needed)
  .venv/bin/python pipeline/clipcfg.py                     # print the effective config

Every threshold the boundary selector (boundary.py), the context gate (moment.py), the reviewer policy (policy.py)
and the rule learner (learn.py) uses lives here, so tuning never needs a code change.
"""
import re
import copy, json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATH = os.environ.get("CLIP_CONFIG", os.path.join(ROOT, "config", "clipping.json"))
# Lanes (lanes/<name>/config.json): a process started for one lane (CLIP_LANE=<name>, set by launch.sh / lanes.py)
# sees config/clipping.json with that lane's overrides merged on top. Core services (CLIP_LANE unset) see the base.
LANE = os.environ.get("CLIP_LANE", "").strip()
LANE_PATH = os.path.join(ROOT, "lanes", LANE, "config.json") if LANE else ""

DEFAULTS = {
    "render": {"layout": "letterbox"},
    "capture": {"pre": 70, "post": 125, "post_talk": 125},
    "boundary": {
        "presets": {"short": {"pre": 20, "post": 45}, "normal": {"pre": 40, "post": 75},
                    "extended": {"pre": 60, "post": 120}},
        "min_setup": 4.0, "react_pad": 1.5, "react_max_after": 45.0, "start_slack": 6.0, "late_payoff_db": 3.0,
        "target_len": 26.0, "final_max": 38.0, "final_max_extended": 90.0,
        "weights": {"setup": 1.5, "escalation": 0.8, "payoff": 2.5, "reaction": 2.0, "continuity": 2.0,
                    "clean_end": 1.5, "dead_air": 0.8, "length": 1.0, "story": 1.0},
    },
    "moment": {"hard_min": 4.0},
    # 29 Nov (PERFORMANCE.md: type=talk and trigger=audio both 0% hit): skipped before rendering
    # 30 Nov: format presets (render_seam.py --format; see config/clipping.json formats._doc_presets)
    "formats": {
        "skip_talk_clips": True, "skip_audio_only_triggers": True,
        "feed_short": {"game_only": False, "captions": True, "tease": True, "banner_mode": "auto", "stamp": False,
                       "flashes": True, "title_mode": "default",
                       "boundary": {"target_len": 24.0, "final_max": 32.0, "final_max_extended": 32.0, "min_setup": 4.0}},
        "easter_egg": {"game_only": True, "captions": False, "tease": False, "banner_mode": "context_3s",
                       "stamp": True, "flashes": False, "title_mode": "game_only",
                       "boundary": {"target_len": 22.0, "final_max": 30.0, "final_max_extended": 30.0}},
        "jank": {"game_only": True, "captions": False, "tease": False, "banner_mode": "meme", "stamp": False,
                 "flashes": False, "title_mode": "jank",
                 "boundary": {"target_len": 15.0, "final_max": 22.0, "final_max_extended": 22.0}},
        "search_mission": {"game_only": False, "captions": True, "tease": True, "banner_mode": "auto", "stamp": True,
                           "flashes": True, "title_mode": "default",
                           "boundary": {"target_len": 36.0, "final_max": 48.0, "final_max_extended": 48.0,
                                        "min_setup": 6.0}},
    },
    "tease": {"enabled": True, "len": 1.5, "lead": 0.3, "min_len": 0.8, "min_payoff_s": 8.0,
              "skip_types": ["talk"], "skip_kinds": ["talk", "idle", "story", "roast_take"]},
    "posting": {"window": "", "slots": [], "slot_min": 240, "jitter_min": 4},
    "instagram": {"story": True},
    # publish_tiktok.py (24 Nov, from Clippy): draft = inbox + caption to phone; direct needs an audited app
    "tiktok": {"mode": "draft", "privacy": "SELF_ONLY", "search_tags": [], "ntfy_topic": "", "click_url": "tiktok://"},
    "cleanup": {"shrink_after_h": 24, "shrink_width": 640, "delete_below_score": 30, "delete_after_days": 3,
                "keep_days": 0},
    "review": {"approve_min_score": 6.0, "consensus_min": 2,
               "reviewer_weights": {"visual": 1.0, "text": 1.0, "sense": 1.0},
               "auto_post_split": False, "hold_expire_h": 12, "require_evidence": True,
               "frames_max": 36, "frame_every_s": 1.5},
    "learning": {"auto_enable": False, "min_support": 5, "min_streamers": 3, "max_counter_rate": 0.25},
    # perf.py (24 Nov): real views -> lessons. streamer_adjust / title_examples are set by ENABLED lessons.
    "perf": {"every_h": 6, "explain_every_h": 12, "settle_h": 24, "hit_views": 100, "dead_views": 5, "min_n": 4,
             "auto_enable": False, "auto_min_n": 8, "streamer_adjust": {}, "score_floor": 0, "title_examples": False},
    # repost.py (24 Nov): dead EN Shorts get a fixed-up second post in the best window, once a day
    "repost": {"enabled": True, "run_at": "10:00", "max_views": 20, "min_age_h": 48, "max_age_days": 10, "per_day": 3,
               "min_score": 50, "window": "12:00-18:00", "gap_min": 90, "hide_original": False},
    # vodstory.py watch (24 Nov): when every watched streamer is offline, or live but quiet (no clip worth posting
    # for quiet_min), farm their recent GTA VODs so the queue never runs dry. per_pass contexts every check.
    # ranking.py watch (2 Dec): the daily 5-to-1 "Ranking GTA 6's Craziest Moments" compilation, built once a day
    "ranking": {"enabled": True, "run_at": "18:00"},
    "backlog": {"enabled": True, "quiet_min": 90, "per_pass": 2, "days": 7, "min_views": 20, "skip_raised": True},
    # panel + service reminders for the owner: [{"text": ..., "due": "YYYY-MM-DD HH:MM" (CET), "done": false}]
    "reminders": [],
}
# Enabled perf.py lessons, merged over the file (owner-approved tuning from real views)
APPLIED = os.path.join(ROOT, "output", "perf", "applied.json")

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
    """The whole effective config (defaults + file + perf lessons + active lane overlay). A broken file never breaks the pipeline: defaults win."""
    p = path or PATH
    try:
        m = (os.path.getmtime(p), os.path.getmtime(APPLIED) if path is None and os.path.exists(APPLIED) else 0,
             os.path.getmtime(LANE_PATH) if path is None and LANE_PATH and os.path.exists(LANE_PATH) else 0)
    except OSError:
        return copy.deepcopy(DEFAULTS)
    if path is None and _cache["mtime"] == m and _cache["cfg"] is not None:
        return copy.deepcopy(_cache["cfg"])
    try:
        cfg = _merge(DEFAULTS, json.load(open(p, encoding="utf-8")))
    except (OSError, ValueError):
        cfg = copy.deepcopy(DEFAULTS)
    if path is None:
        try:
            cfg = _merge(cfg, json.load(open(APPLIED, encoding="utf-8")))
        except (OSError, ValueError):
            pass
        if LANE_PATH:
            try:
                cfg = _merge(cfg, json.load(open(LANE_PATH, encoding="utf-8")))
            except (OSError, ValueError):
                pass
    if path is None:
        _cache.update(mtime=m, cfg=cfg)
    return copy.deepcopy(cfg)


def get(section):
    return load()[section]


# --- story focus (20 Dec, owner): players reached Chapter 3 / the ending, so ending reactions are cut again ---
# not "ending up in water", "rear-ending", "ending his life" (23 Dec: those held ordinary clips as endings)
ENDING_RX = re.compile(r"(?<!rear-)(?<!rear )\b(endings?(?!\s+(?:up|his|her|my|their)\b)|final mission|last mission"
                       r"|beat(s|ing)? the game)\b", re.I)


def endings_on():
    """config story_focus.endings: cut ending / final-mission reactions. They are ALWAYS a manual hold (rights.py)."""
    return bool((load().get("story_focus") or {}).get("endings", False))


def ending_boost():
    return float((load().get("story_focus") or {}).get("ending_boost", 10))


def is_ending(text):
    return endings_on() and bool(ENDING_RX.search(text or ""))


if __name__ == "__main__":
    print(json.dumps(load(), indent=1))


# --- owner reminders (24 Nov): config "reminders" -> panel chip + macOS notification every 6 h while due ---
REMIND_STATE = os.path.join(ROOT, "output", "reminders.json")


def pronoun_note(streamer):
    """29 Nov: a prompt line for streamers listed in config streamer_pronouns ({"she": [...], "they": [...]}).
    Our prompts were written for male streamers ('he', 'bro'); women streamers must never get those. '' = none."""
    s = (streamer or "").lower().lstrip("@")
    for p, logins in (get("streamer_pronouns") or {}).items():
        if p.startswith("_") or not isinstance(logins, list):
            continue
        if s and s in {x.lower() for x in logins}:
            obj = {"she": "she/her", "they": "they/them", "he": "he/him"}.get(p, p)
            return (f"PRONOUNS: {streamer} uses {obj}. Write every title, banner, caption and pin with {obj}; never "
                    f"'he', 'him', 'his', 'bro' or 'man' for her (the examples in this prompt say 'he' only by habit).\n"
                    if p == "she" else f"PRONOUNS: {streamer} uses {obj}; never 'he/his/bro' unless that is {obj}.\n")
    return ""


def due_reminders():
    from datetime import datetime, timedelta, timezone
    now = datetime.now(timezone(timedelta(hours=1))).strftime("%Y-%m-%d %H:%M")
    done = set()
    try:
        done = set(json.load(open(REMIND_STATE)).get("done", []))
    except (OSError, ValueError):
        pass
    return [r for r in get("reminders") if not r.get("done") and r.get("text") not in done and r.get("due", "") <= now]


def reminder_done(text):
    st = {}
    try:
        st = json.load(open(REMIND_STATE))
    except (OSError, ValueError):
        pass
    st["done"] = sorted(set(st.get("done", [])) | {text})
    json.dump(st, open(REMIND_STATE, "w"), indent=1)


def notify_due(every_h=6):
    """macOS banner for due reminders, at most once per every_h hours each."""
    import subprocess, time
    st = {}
    try:
        st = json.load(open(REMIND_STATE))
    except (OSError, ValueError):
        pass
    last = st.setdefault("notified", {})
    for r in due_reminders():
        t = r["text"]
        if time.time() - last.get(t, 0) >= every_h * 3600:
            subprocess.run(["osascript", "-e", f'display notification {json.dumps(t)} with title "Clipping reminder" sound name "Glass"'])
            last[t] = time.time()
    json.dump(st, open(REMIND_STATE, "w"), indent=1)
