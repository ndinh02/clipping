#!/usr/bin/env python3
"""Offline checks for the 29 Nov trailer-callback cutscene lane + pronouns:  .venv/bin/python pipeline/test_cutscene_reactions.py"""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lanes", "gta6-gameplay"))
import clipcfg, moment, rights  # noqa: E402

ON = {"enabled": True, "max_clears_per_7d": 1, "boost": 10}
_get = clipcfg.get


def cfg(cut=ON, pron=None):
    clipcfg.get = lambda s: (cut if s == "cutscene_reactions" else
                             (pron or {"she": ["emiru"]}) if s == "streamer_pronouns" else _get(s))


def test_trailer_cutscene_not_capped_but_held():
    cfg()
    d = moment.judge({"score": 9, "cutscene": True, "trailer_callback": True, "why": "he recognizes the trailer diner"})
    assert d["score"] == 9 and d.get("nostalgia") and d["hold"] == "cutscene" and not d.get("skip")


def test_plain_cutscene_still_capped():
    cfg()
    d = moment.judge({"score": 9, "cutscene": True, "why": "a scripted scene the chat laughs at"})
    assert d["score"] == moment.CUTSCENE_CAP and d["hold"] == "cutscene" and not d.get("nostalgia")


def test_switch_off_caps_trailer_too():
    cfg({"enabled": False})
    d = moment.judge({"score": 9, "cutscene": True, "trailer_callback": True, "why": "he recognizes the trailer diner"})
    assert d["score"] == moment.CUTSCENE_CAP and not d.get("nostalgia")


def test_spoiler_never_renders():
    cfg()
    d = moment.judge({"score": 10, "cutscene": True, "trailer_callback": True, "spoiler": True, "why": "the ending"})
    assert d.get("skip", "").startswith("story spoiler")


def test_clear_cap_and_spoiler_refusal():
    cfg()
    rights.CLEARS = os.path.join(tempfile.mkdtemp(), "clears.jsonl")
    hold = ["cutscene: the beat is inside a scripted cutscene he did not cause"]
    assert rights.clear_allowed(hold)[0]
    assert not rights.clear_allowed(["suspected story spoiler: the clip's text says 'ending'"])[0]
    open(rights.CLEARS, "w").write('{"ts": %f}\n' % time.time())
    ok, why = rights.clear_allowed(hold)
    assert not ok and "cap 1" in why
    open(rights.CLEARS, "w").write('{"ts": %f}\n' % (time.time() - 8 * 86400))   # a week later: allowed again
    assert rights.clear_allowed(hold)[0]


def test_gameplay_titles():
    cfg()
    import gameplay as G
    G.mission_of = lambda t: {}
    clips = [{"id": "a", "title": "she got chills, it's the TRAILER scene", "video_id": "v"},
             {"id": "b", "title": "the ending cutscene", "video_id": "v"},
             {"id": "c", "title": "watching the cutscene lol", "video_id": "v"},
             {"id": "d", "title": "trailer 2 but he dies", "video_id": "v"}]
    b = G.classify(clips, use_llm=False)
    assert b["a"] == "scene_reaction" and b["b"] == "skip" and b["c"] == "skip" and b["d"] == "skip", b
    cfg({"enabled": False})
    assert not G.nostalgia_title(clips[0]["title"])


def test_pronoun_note():
    cfg()
    assert "she/her" in clipcfg.pronoun_note("Emiru") and clipcfg.pronoun_note("ludwig") == ""


def test_trailer_talk_from_transcript():
    cfg()
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lanes", "streamer"))
    import vodstory as V
    words = [{"w": w, "s": i * 0.5} for i, w in enumerate("okay wait oh my god this is from the trailer guys".split())]
    assert V.trailer_talk(words) == (3.5, "from the trailer"), V.trailer_talk(words)
    assert V.trailer_talk([{"w": w, "s": 0} for w in "drive to the garage".split()]) is None
    cfg({"enabled": False})
    assert V.trailer_talk(words) is None


def test_display_names_in_titles():
    import titler
    assert titler.display_names("sweet_anita Yells In GTA 6", "sweet_anita") == "Sweet Anita Yells In GTA 6"
    assert titler.display_names("🎥 @brookeab", "brookeab") == "🎥 @brookeab"   # credit handle untouched


def test_probation_needs_review_q():
    import json as J, publish
    d = tempfile.mkdtemp()
    f = os.path.join(d, "brookeab", "x.mp4")
    os.makedirs(os.path.dirname(f))
    pc = {"probation": {"min_review_q": 6.0, "streamers": ["brookeab"]}}
    c = {"file": f, "streamer": "brookeab"}
    J.dump({"review": {"score": 5.67}}, open(f[:-4] + ".decision.json", "w"))
    assert not publish.probation_ok(c, pc)
    J.dump({"review": {"score": 6.33}}, open(f[:-4] + ".decision.json", "w"))
    assert publish.probation_ok(c, pc)
    assert publish.probation_ok({"file": f, "streamer": "ludwig"}, pc)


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
    clipcfg.get = _get
    sys.exit(1 if fails else 0)
