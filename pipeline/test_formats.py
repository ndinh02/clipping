#!/usr/bin/env python3
"""Offline checks for the 30 Nov clip format presets (render_seam.py --format), the 3 s stamp, the auto-route, the
review notes and the 25-44 voice filler ban:  .venv/bin/python pipeline/test_formats.py"""
import argparse, json, os, shutil, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import clipcfg, render_seam as R, review, titlestyle  # noqa: E402

WORDS = [{"s": 0.5, "e": 0.9, "w": "look"}, {"s": 1.0, "e": 1.4, "w": "at"}, {"s": 1.5, "e": 2.0, "w": "this"}]
SHOTS = [[0.0, 10.0, "stack"]]


def args(**kw):
    base = dict(game_only=False, cam="10,10,300,200", chat_jumps=None, meme=False)
    base.update(kw)
    return argparse.Namespace(**base)


def speech_events(ass):
    return [ln for ln in ass.splitlines() if ln.startswith("Dialogue: 1,")]  # layer 1 = speech captions


def test_presets_in_config():
    f = clipcfg.get("formats")
    for name in ("feed_short", "easter_egg", "jank", "search_mission"):
        assert isinstance(f.get(name), dict), name
    assert f.get("skip_talk_clips") is True  # the 29 Nov toggles live next to the presets


def test_easter_egg_preset_flags():
    fp = R.format_preset("easter_egg")
    assert fp["name"] == "easter_egg" and fp["game_only"] and not fp["captions"] and not fp["tease"]
    assert not fp["flashes"] and fp["banner_mode"] == "context_3s" and fp["title_mode"] == "game_only"


def test_easter_egg_args_game_only_no_chat_jumps():
    a = args()
    R.apply_format_args(a, R.format_preset("easter_egg"))
    assert a.game_only and a.cam == "none" and a.chat_jumps == 0.0 and not a.meme


def test_jank_preset_turns_on_meme():
    a = args()
    R.apply_format_args(a, R.format_preset("jank"))
    assert a.meme and a.game_only and a.cam == "none"


def test_feed_short_legacy_and_unknown_change_nothing():
    for name in ("feed_short", "default", None, "nonsense"):
        a = args()
        fp = R.format_preset(name)
        R.apply_format_args(a, fp)
        assert fp["name"] == "feed_short" and not a.game_only and a.cam != "none" and a.chat_jumps is None
    assert R.format_preset("nonsense")["captions"] is True


def test_search_mission_boundary_override():
    fp = R.format_preset("search_mission")
    assert fp["captions"] and fp["tease"] and fp["stamp"] and not fp["game_only"]
    assert fp["boundary"]["target_len"] == 36.0 and fp["boundary"]["final_max"] == 48.0
    assert fp["boundary"]["min_setup"] == 6.0 and fp["boundary"]["final_max_extended"] == 48.0
    fs = R.format_preset("feed_short")["boundary"]
    assert (fs["target_len"], fs["final_max"], fs["final_max_extended"], fs["min_setup"]) == (24.0, 32.0, 32.0, 4.0)
    assert R.format_preset("jank")["boundary"]["final_max"] == 22.0
    assert R.format_preset("easter_egg")["boundary"]["final_max"] == 30.0
    b = clipcfg.get("boundary")
    assert b["target_len"] == 26.0 and b["final_max"] == 38.0 and b["min_setup"] == 4.0  # feed-first default


def test_no_captions_but_stamp():
    ass = R.build_ass(WORDS, [], SHOTS, 10.0, "", "x", 0, live=True, captions=False, stamp="GTA 6 · Bigfoot")
    assert not speech_events(ass), "speech captions burned with captions=False"
    st = [ln for ln in ass.splitlines() if "Bigfoot" in ln]
    assert len(st) == 1 and st[0].startswith("Dialogue: 5,0:00:00.00,0:00:03.00,Banner")


def test_captions_still_on_by_default():
    ass = R.build_ass(WORDS, [], SHOTS, 10.0, "", "x", 0, live=True)
    assert len(speech_events(ass)) == 3


def test_stamp_over_tease_shortens_body_stamp():
    assert R.stamp_window(None) == R.STAMP_S
    assert R.stamp_window({"len": 1.5}) == 1.5
    assert R.stamp_window({"len": 2.8}) == 1.0


def test_format_stamp_picks_the_right_name():
    mission = {"term": "Breakfast Run", "kind": "mission", "source": "card", "game": "GTA 6"}
    egg = {"term": "Bigfoot", "kind": "sidequest", "source": "scan", "game": "GTA 6"}
    assert R.format_stamp(R.format_preset("search_mission"), mission, egg) == "GTA 6 · Breakfast Run"
    assert R.format_stamp(R.format_preset("easter_egg"), mission, egg) == "GTA 6 · Bigfoot"
    assert R.format_stamp(R.format_preset("easter_egg"), {}, {}, "the swamp thing") == "the swamp thing"
    assert R.format_stamp(R.format_preset("feed_short"), mission, egg) == ""
    end = {"term": "No Surrender", "kind": "ending", "game": "GTA 6"}
    assert R.format_stamp(R.format_preset("search_mission"), end, {}) == ""  # endings are never stamped


def test_search_hit_finds_sidequest_and_card():
    import searchname
    sec = searchname._section("") or {}
    sq = next(iter(sec.get("sidequests") or []), None)
    name = sq["term"] if isinstance(sq, dict) else sq
    assert name, "no sidequests in config/search_terms.json"
    hit = R.search_hit("", None, {"beat": f"the player finds {name} out in the swamp"}, "", [])
    assert hit.get("kind") == "sidequest" and hit["term"] == name, hit
    assert R.search_hit("", None, {"beat": "he drives to the gas station"}, "", []) == {}


def _boosted_mission():
    import searchname
    sec = searchname._section("") or {}
    missions = {(m["term"] if isinstance(m, dict) else m) for m in sec.get("missions") or []}
    term = next((t for t, p in (sec.get("search_boost") or {}).items() if p > 0 and t in missions), "Breakfast Run")
    return {"term": term, "kind": "mission", "source": "card", "game": sec.get("game", "GTA 6")}


def test_choose_format_waterfall():
    egg = {"term": "Bigfoot", "kind": "sidequest", "source": "scan", "game": "GTA 6"}
    mission = _boosted_mission()
    weird = {"kind": "weird_world", "legible": 9}
    # 1. explicit --format wins over everything
    assert R.choose_format(weird, egg, False, True, "search_mission") == "search_mission"
    # 2. jank: meme render, or weird_world with legible >= 8 (not 7)
    assert R.choose_format({}, {}, True, True) == "jank"
    assert R.choose_format(weird, mission, True, False) == "jank"
    assert R.choose_format({"kind": "weird_world", "legible": 7}, {}, True, False) == "feed_short"
    # 3. easter_egg: a sidequest name, or no usable facecam
    assert R.choose_format({}, egg, True, False) == "easter_egg"
    assert R.choose_format({}, mission, False, False) == "easter_egg"
    # 4. search_mission: a boosted mission, or a trailer callback (with a facecam)
    assert R.choose_format({}, mission, True, False) == "search_mission"
    assert R.choose_format({"trailer_callback": True}, {}, True, False) == "search_mission"
    unboosted = {**mission, "term": "Some Unsearched Mission"}
    assert R.choose_format({}, unboosted, True, False) == "feed_short"
    # 5. everything else with a facecam
    assert R.choose_format({"kind": "crash_fail", "legible": 9}, {}, True, False) == "feed_short"


def test_kit_keeps_format_through_rerender():
    o = R.kit_ass_opts({"format": "easter_egg", "stamp": "GTA 6 · Bigfoot", "tease": None}, "/x/a.mp4")
    assert o["captions"] is False and o["stamp"] == "GTA 6 · Bigfoot" and o["stamp_len"] == R.STAMP_S
    assert R.kit_ass_opts({}, "/x/a.mp4")["captions"] is True  # older kits: default format
    assert R.kit_format({}, "/x/a_jk.mp4") == "jank"


def test_review_easter_egg_note_and_no_captions_repair():
    d = tempfile.mkdtemp()
    try:
        f = os.path.join(d, "clip.mp4")
        open(f, "wb").close()
        json.dump({"format": "easter_egg"}, open(os.path.join(d, "clip.review.json"), "w"))
        assert review.clip_format(f) == "easter_egg"
        note = review.fmt_note(f)
        assert review.EASTER_EGG_NOTE in note and review.NOCAM_NOTE in note
        assert review.no_captions(f) and review.no_cam(f)
        assert review.rerender_fixes(f, {}, {"captions"}) == ""
        g = os.path.join(d, "plain.mp4")
        open(g, "wb").close()
        assert review.clip_format(g) == "feed_short" and review.EASTER_EGG_NOTE not in review.fmt_note(g)
        assert not review.no_captions(g)
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_vod_story_lengths_follow_feed_target():
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lanes", "streamer"))
    import vodstory
    assert vodstory.story_range() == (16.0, 32.0, 24.0)
    assert vodstory.story_range(search=True) == (28.0, 48.0, 36.0)
    assert vodstory.story_range(game_only=True) == (15.0, 30.0, 22.0)
    words = [{"s": float(i), "e": float(i) + 0.8, "w": "w"} for i in range(80)]
    cuts = vodstory.clean_cuts([[0, 20], [25, 45], [50, 70]], words, 80, cap=vodstory.story_range()[1])
    assert sum(b - a for a, b in cuts) <= 32.0 + 0.01


def _clip(d, name, rec):
    f = os.path.join(d, name)
    open(f, "wb").close()
    json.dump(rec, open(os.path.splitext(f)[0] + ".decision.json", "w"))
    return f


def test_platform_fit_rules():
    import platformfit as PF
    d = tempfile.mkdtemp()
    try:
        sm = _clip(d, "sm.mp4", {"format": "search_mission", "legible": 9})
        jk = _clip(d, "jk.mp4", {"format": "jank"})
        eg = _clip(d, "eg.mp4", {"format": "easter_egg"})
        good = _clip(d, "good.mp4", {"format": "feed_short", "legible": 8})
        weak = _clip(d, "weak.mp4", {"format": "feed_short", "gate": {"legible": 5}})
        old = _clip(d, "old.mp4", {"format": "default", "gate": {"legible": 9}})
        unk = _clip(d, "unk.mp4", {})
        rk = _clip(d, "rk.mp4", {"format": "ranking"})
        for p in ("instagram", "tiktok"):
            assert not PF.fits(sm, p, secs=20)[0], p
            assert PF.fits(jk, p, secs=20)[0] and PF.fits(eg, p, secs=25)[0]
            assert PF.fits(good, p, secs=28)[0] and not PF.fits(good, p, secs=40)[0]  # max_secs 35
            assert not PF.fits(weak, p, secs=20)[0] and PF.fits(old, p, secs=20)[0]
            assert not PF.fits(unk, p, secs=20)[0]  # never scored by the gate -> stays off the feed apps
        assert not PF.fits(rk, "instagram", secs=52)[0]
        assert PF.fits(rk, "tiktok", secs=52)[0] and not PF.fits(rk, "tiktok", secs=57)[0]
        assert PF.fits(sm, "youtube", secs=48)[0]
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_publish_ig_due_skips_search_mission():
    import time as _t
    import publish_ig as IG, rights, ownergate
    d = tempfile.mkdtemp()
    saved = (IG.yt_posted, IG.ig_posted, rights.gate_safe, ownergate.allowed)
    try:
        sm = _clip(d, "sm.mp4", {"format": "search_mission", "legible": 9})
        jk = _clip(d, "jk.mp4", {"format": "jank"})
        now = _t.time()
        IG.yt_posted = lambda acc: {f: {"file": f, "at": now - 60, "title": "t"} for f in (sm, jk)}
        IG.ig_posted = lambda: {}
        rights.gate_safe = lambda *a_, **k: {"ok": True}
        ownergate.allowed = lambda *a_, **k: True
        a = argparse.Namespace(follow="en", max_age=0, delay=0, max_secs=35, overflow=False, pick="newest",
                               min_priority=0)
        files = [r["file"] for r in IG.due(a)]
        assert files == [jk], files
    finally:
        IG.yt_posted, IG.ig_posted, rights.gate_safe, ownergate.allowed = saved
        shutil.rmtree(d, ignore_errors=True)


def _owner_tmp(d):
    import ownergate
    saved = (ownergate.PATH, ownergate.STATE, dict(ownergate._cache))
    ownergate.PATH, ownergate.STATE = os.path.join(d, "owner-gate.json"), d
    ownergate._cache.update(mtime=None, d={})
    return saved


def _owner_restore(saved):
    import ownergate
    ownergate.PATH, ownergate.STATE = saved[0], saved[1]
    ownergate._cache.clear(); ownergate._cache.update(saved[2])


def test_owner_force_beats_format_rule():
    """Panel tick on a platform the format rule skips = the owner's pick: format_ok lets it through."""
    import publish_ig as IG, ownergate
    d = tempfile.mkdtemp()
    saved = _owner_tmp(d)
    try:
        weak = _clip(d, "weak.mp4", {"format": "feed_short", "legible": 5})
        r = {"file": weak, "video": weak}
        IG.video_secs, vs = (lambda p: 30.0), IG.video_secs
        try:
            assert not IG.format_ok(r, "tiktok")
            ownergate.set_force(weak, {"tiktok": True})
            ownergate._cache["mtime"] = None
            assert ownergate.forced(weak, "tiktok") and IG.format_ok(r, "tiktok")
            assert not IG.format_ok(r, "instagram")   # forced per platform, not everywhere
            ownergate.set_force(weak, {"tiktok": False})
            ownergate._cache["mtime"] = None
            assert not ownergate.forced(weak, "tiktok")
        finally:
            IG.video_secs = vs
    finally:
        _owner_restore(saved)
        shutil.rmtree(d, ignore_errors=True)


def test_instagram_force_keeps_upload_limit():
    import publish_ig as IG, ownergate
    d = tempfile.mkdtemp()
    saved, vs = _owner_tmp(d), IG.video_secs
    try:
        f = _clip(d, "long.mp4", {"format": "feed_short", "legible": 8})
        a = argparse.Namespace(max_secs=35)
        IG.video_secs = lambda p: 40.0
        assert IG.too_long(a, f, f)
        ownergate.set_force(f, {"instagram": True})
        ownergate._cache["mtime"] = None
        assert not IG.too_long(a, f, f)              # owner's pick passes the 35 s rule
        IG.video_secs = lambda p: 50.0
        assert IG.too_long(a, f, f)                  # ...but never the ~43 s upload limit
    finally:
        IG.video_secs = vs
        _owner_restore(saved)
        shutil.rmtree(d, ignore_errors=True)


def test_global_platform_switch():
    import ownergate
    d = tempfile.mkdtemp()
    saved = _owner_tmp(d)
    try:
        f = os.path.join(d, "x.mp4")
        assert ownergate.allowed(f, "tiktok") and all(ownergate.platforms().values())
        ownergate.set_platform("tiktok", False)
        ownergate._cache["mtime"] = None
        assert not ownergate.allowed(f, "tiktok") and ownergate.allowed(f, "instagram")
        assert ownergate.blocked(f, "tiktok") is None   # ranking.py pool is not emptied by the global switch
        ownergate.set_platform("tiktok", True)
        ownergate._cache["mtime"] = None
        assert ownergate.allowed(f, "tiktok") and "_platforms" not in ownergate.load()
    finally:
        _owner_restore(saved)
        shutil.rmtree(d, ignore_errors=True)


def test_filler_slang_ban():
    assert titlestyle.filler("Bro Was NOT Ready For This GTA 6 Cop 😭") == ["bro was"]
    assert titlestyle.filler("ahh he got left speechless")
    assert not titlestyle.filler("One Pistol, No Armor: Jason Takes On The Whole Precinct in GTA 6")
    probs = titlestyle.problems("Kai Cenat Was Left Speechless in GTA 6", [], "Kai Cenat", "GTA 6")
    assert any("filler" in p for p in probs)
    assert "Gen Z" not in titlestyle.VOICE and "25-44" in titlestyle.VOICE


if __name__ == "__main__":
    fails = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("ok  ", name)
            except Exception as e:
                fails += 1
                print("FAIL", name, type(e).__name__, e)
    sys.exit(1 if fails else 0)
