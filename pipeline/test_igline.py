#!/usr/bin/env python3
"""Offline checks for igline.py (no LLM calls):  .venv/bin/python pipeline/test_igline.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import igline as L

META = {"title": "Quin69 Says He Was Gone While Chasing Cars In GTA 6 Ocean Beach",
        "banner": "his police car just tilted on its side 😭",
        "caption": "quin69s police car just tilted on its side mid-rant 😭 is gta 6 driving actually that bad?"}


def test_streamer_name_rejected():
    assert not L.ok_line("quin69 car tilted 😭", "quin69")
    assert not L.ok_line("Quin car tilted", "quin69")          # trailing digits stripped
    assert L.ok_line("gta 6 cop car just tilted on its side 😭", "quin69")
    assert L.mentions("cohh really said bad kitty", "cohhcarnage")


def test_grounding():
    assert L.grounded("bro's police car just tilted on its side mid-rant 😭", META)
    assert not L.grounded("gta 6 cop car just tilted on its side and bro kept driving 😭", META)   # 'kept' is new
    assert not L.grounded("bro tilted his car 5 times 😭", META)                                  # number not in clip


def test_fallback_uses_banner_then_title():
    assert L.fallback(META, "quin69") == META["banner"]
    m = {"title": "GTA 6 had him speechless 😭 - DarkViperAU", "banner": "darkviperau is cooked"}
    assert L.fallback(m, "darkviperau") == "GTA 6 had him speechless 😭"


def test_apply_drops_name_and_repeat_keeps_search_tail_and_credit():
    cap = ("Quin69 Says He Was Gone In GTA 6\n"
           "quin69s police car just tilted mid-rant 😭 · gta 6 ocean beach mission\n\n"
           "🎥 quin69 (twitch.tv/quin69)\n#quin69 #gta6")
    out = L.apply(cap, "his police car just tilted on its side 😭", "quin69")
    lines = out.split("\n")
    assert lines[0] == "his police car just tilted on its side 😭"
    assert lines[1] == "gta 6 ocean beach mission"
    assert "🎥 quin69 (twitch.tv/quin69)" in lines and "\n\n\n" not in out


def test_apply_without_line_is_unchanged():
    assert L.apply("A\nB", "", "x") == "A\nB"


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
            print("ok", n)
