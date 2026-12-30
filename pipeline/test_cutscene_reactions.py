#!/usr/bin/env python3
"""Offline checks for the 29 Nov trailer-callback cutscene lane + pronouns:  .venv/bin/python pipeline/test_cutscene_reactions.py"""
import os, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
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
    moment.endings_on = lambda: False  # config story_focus.endings off
    cfg()
    d = moment.judge({"score": 10, "cutscene": True, "trailer_callback": True, "spoiler": True, "why": "the ending"})
    assert d.get("skip", "").startswith("story spoiler")


def test_ending_focus_renders_but_holds():
    moment.endings_on = lambda: True
    d = moment.judge({"score": 8, "cutscene": True, "spoiler": True, "why": "his reaction to the ending"})
    assert not d.get("skip") and d["hold"] == "spoiler" and d["score"] == 8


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


def test_ending_word_is_the_game_ending():
    """23 Dec: 'Ending Up in Water' / 'rear-ending' / 'ending his life' held ordinary clips as endings."""
    rx = clipcfg.ENDING_RX
    for t in ("Speed Reacts To The Ending", "Final Mission Reaction", "Lacy chose the worst ending possible"):
        assert rx.search(t), t
    for t in ("JasonTheWeen Blames the Co-Driver After Ending Up in Water", "Rear-ending everybody and their mother",
              "tip on how to restart right after ending his life"):
        assert not rx.search(t), t


def test_desk_ending_target_ignores_stream_titles():
    """23 Dec: Twitch clips carry the stream title ('BEATING GTA VI ... BEST ENDING'), which queued 18 unrelated moments."""
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "lanes", "search"))
    import json, searchdesk
    t = next(x for x in json.load(open(os.path.join(os.path.dirname(HERE), "config", "search_terms.json")))
             ["gta6"]["search_desk"]["targets"] if x["id"] == "ending-reaction")
    stream = "BEATING GTA VI RIGHT NOW BEST ENDING INCOMING GIVING AWAY GAME CODES EVERY HOUR"
    mom = lambda at, titles, views: {"vod": "1", "t": at, "streamer": "ludwig", "views": views, "kind": "viewer",
                                     "title": titles[0], "titles": titles, "game_id": "g"}
    idx = {"gta6": "g", "moments": [mom(100, ["Glaze", stream], 118), mom(900, ["pool shot", stream], 111),
                                    mom(2000, ["speed reaction to the GTA 6 ending is unreal"], 255),
                                    mom(3000, ["w ending"], 7), mom(4000, ["Rear-ending everybody"], 57)]}
    got = [c["t"] for c in searchdesk.candidates(t, idx, {})]
    assert got == [2000], got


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
