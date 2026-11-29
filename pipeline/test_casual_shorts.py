#!/usr/bin/env python3
"""Offline checks for the TikTok-only casual-shorts routing."""
import importlib.util
import json
import os
import sys
import tempfile
import types

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import policy
import publish
import publish_ig


def casual_module():
    path = os.path.join(ROOT, "lanes", "casual-shorts", "casual.py")
    spec = importlib.util.spec_from_file_location("test_casual_lane", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def check(ok, msg):
    if not ok:
        raise AssertionError(msg)
    print("PASS", msg)


def test_tiktok_marker_excludes_youtube():
    with tempfile.TemporaryDirectory() as d:
        clip = os.path.join(d, "clip.mp4")
        open(clip, "wb").close()
        open(os.path.splitext(clip)[0] + ".tiktok_only", "w").write("{}\n")
        check(publish.tiktok_only({"file": clip}), "marker excludes clip from YouTube")
        check(publish.tiktok_only({"file": clip, "tiktok_only": True}), "row marker is accepted")


def test_unrouted_casual_row_is_held_from_youtube():
    row = {"file": os.path.join(ROOT, "output", "casual", "x.mp4")}
    check(publish.awaiting_lane_routing(row), "unrouted casual row is held from publishers")
    row["casual_routed"] = True
    check(not publish.awaiting_lane_routing(row), "completed casual routing releases the row")


def test_music_is_preference_for_tiktok_only():
    verdicts = {"text": {"verdict": "FAIL", "pass": False, "reason": "song at 2-20s",
                           "findings": [{"severity": "FIXABLE", "category": "copyright_music", "at": "2-20s",
                                         "evidence": "radio song"}]}}
    d = policy.decide(verdicts, {"duration_s": 30, "tiktok_only": True})
    finding = next(x for x in d["findings"] if x["category"] == "copyright_music")
    check(finding["severity"] == policy.PREFERENCE, "TikTok-only music does not block review")


def test_tiktok_marker_excludes_instagram_overflow():
    """The IG overflow path uses review status, not YouTube's queue, so test it directly."""
    with tempfile.TemporaryDirectory() as d:
        old_yt = publish_ig.YT
        try:
            publish_ig.YT = os.path.join(d, "youtube")
            os.makedirs(publish_ig.YT)
            clip = os.path.join(d, "music.mp4")
            open(clip, "wb").close()
            open(os.path.splitext(clip)[0] + ".tiktok_only", "w").write("{}\n")
            open(os.path.join(publish_ig.YT, "approved.txt"), "w").write(clip + "\n")
            args = type("Args", (), {"follow": "en", "overflow_age": 12, "max_secs": 0})()
            check(publish_ig.overflow(args, set(), {}) == [], "marker excludes clip from Instagram overflow")
        finally:
            publish_ig.YT = old_yt


def test_unfinished_casual_row_is_recovered_idempotently():
    """A render row left by an interrupted worker is styled and routed on the next pass."""
    casual = casual_module()
    with tempfile.TemporaryDirectory() as d:
        old_log, old_cfg, old_module = casual.LOG, casual.cfg, sys.modules.get("musicdetect")
        try:
            clip = os.path.join(d, "music.mp4")
            open(clip, "wb").close()
            casual.LOG = os.path.join(d, "clips.jsonl")
            casual.cfg = lambda: {"music_ratio": 0.3}
            with open(casual.LOG, "w", encoding="utf-8") as fh:
                fh.write(json.dumps({"file": clip, "bucket": "music", "streamer": "creator"}) + "\n")
            scans = []
            sys.modules["musicdetect"] = types.SimpleNamespace(scan=lambda path: scans.append(path) or {
                "ratio": 0.5, "music_s": 12.0, "spans": [[1.0, 13.0]],
            })
            check(casual.finish_rows() == 1, "recovery marks an interrupted music render")
            row = json.loads(open(casual.LOG, encoding="utf-8").read())
            check(row["casual_routed"] and row["tiktok_only"], "recovery persists routing state in the log")
            check(os.path.exists(os.path.splitext(clip)[0] + ".tiktok_only"), "recovery writes durable marker")
            casual.finish_rows()
            check(scans == [clip], "completed routing is not reprocessed")
        finally:
            casual.LOG = old_log
            casual.cfg = old_cfg
            if old_module is None:
                sys.modules.pop("musicdetect", None)
            else:
                sys.modules["musicdetect"] = old_module


if __name__ == "__main__":
    test_tiktok_marker_excludes_youtube()
    test_unrouted_casual_row_is_held_from_youtube()
    test_music_is_preference_for_tiktok_only()
    test_tiktok_marker_excludes_instagram_overflow()
    test_unfinished_casual_row_is_recovered_idempotently()
