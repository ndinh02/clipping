#!/usr/bin/env python3
"""Offline checks for publish.pick(): fresh clips beat equal old ones, reposts only as the day's last upload (24 Dec).
  .venv/bin/python pipeline/test_publish_pick.py"""
import json, os, sys, tempfile, time
from types import SimpleNamespace
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import publish as P  # noqa: E402

TMP = tempfile.mkdtemp()
A = SimpleNamespace(launch=False, max_streak=0, gap=35, daily_max=3)


def clip(name, gate, age_days, streamer="s", repost=False):
    f = os.path.join(TMP, name + (".rp1.mp4" if repost else ".mp4"))
    open(f, "w").close()
    json.dump({"gate": {"score": gate}, "review": {"score": 7}}, open(os.path.splitext(f)[0] + ".decision.json", "w"))
    return {"file": f, "score": 80, "ready": time.time() - age_days * 86400, "streamer": streamer}


def setup(posts_today=0, reposts_today=0):
    P._repost_cfg = lambda: {"max_per_quota_day": 1, "last_slot_only": True}   # the shipped config has reposts off
    P.posts = lambda: []
    P.posts_today = lambda: posts_today
    P.reposts_today = lambda: reposts_today
    P.streak = lambda: (None, 0)
    P._streamer_last_post = lambda: {}
    P.desk_posts_today = lambda: 0
    P.desk_slots = lambda: 0
    P.desk_target = lambda c: False
    P.is_vod = lambda c: False
    P.is_gameplay = lambda c: False
    P.last_post_time = lambda: 0


def picked(rows):
    c, _ = P.pick([(x, True) for x in rows], A)
    return os.path.basename(c["file"]) if c else None


def test_fresh_beats_old_near_tie():
    setup()
    old, fresh = clip("old", 8.0, 12), clip("fresh", 7.0, 0.2)
    assert picked([old, fresh]) == "fresh.mp4"       # 8.0 - 3.0 = 5.0 < 7.0


def test_clearly_better_recent_clip_still_wins():
    setup()
    good, fresh = clip("good", 9.0, 2), clip("fresh", 6.5, 0.2)
    assert picked([good, fresh]) == "good.mp4"       # 9.0 - 0.5 = 8.5 > 6.5


def test_repost_never_takes_an_early_slot():
    setup(posts_today=0)
    rp, fresh = clip("rp", 9.9, 0, repost=True), clip("fresh", 5.0, 0)
    assert picked([rp, fresh]) == "fresh.mp4"
    setup(posts_today=1)
    assert picked([rp, fresh]) == "fresh.mp4"


def test_repost_waits_even_when_the_window_cap_is_one():
    setup(posts_today=0)
    a, P_a = SimpleNamespace(launch=False, max_streak=0, gap=35, daily_max=1), None
    rp, fresh = clip("rp", 9.9, 0, repost=True), clip("fresh", 5.0, 0)
    c, _ = P.pick([(x, True) for x in (rp, fresh)], a)
    assert os.path.basename(c["file"]) == "fresh.mp4"


def test_repost_may_be_the_last_upload_once():
    setup(posts_today=2)
    rp, fresh = clip("rp", 9.9, 0, repost=True), clip("fresh", 5.0, 0)
    assert picked([rp, fresh]) == "rp.rp1.mp4"
    setup(posts_today=2, reposts_today=1)
    assert picked([rp, fresh]) == "fresh.mp4"


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn(); print("ok  ", name)
            except Exception as e:
                fails += 1; print("FAIL", name, type(e).__name__, e)
    sys.exit(1 if fails else 0)
