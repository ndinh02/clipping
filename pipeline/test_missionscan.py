#!/usr/bin/env python3
"""Offline checks for missionscan.py spans (no downloads):  .venv/bin/python pipeline/test_missionscan.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import missionscan as M

ALL = {str(k) for k in range(40)}   # every chunk read


def test_passed_then_replay_is_two_spans():
    s = M.spans([(100, "start", "Breakfast Run"), (900, "end", ""), (1300, "start", "Breakfast Run")], ALL)
    assert [(x["start"], x["end"], x["end_kind"]) for x in s][:1] == [(100, 900, "passed")], s
    assert len(s) == 2 and s[1]["start"] == 1300, s
    gap = [x for x in s if x["start"] <= 1100 <= x["end"]]
    assert not gap, f"time between end card and replay must not be inside the mission: {s}"


def test_repeated_card_while_open_is_one_span():
    s = M.spans([(100, "start", "Pool Boy"), (130, "start", "Pool Boy"), (700, "end", "Pool Boy")], ALL)
    assert len(s) == 1 and (s[0]["start"], s[0]["end"]) == (100, 700), s


def test_next_card_closes_span():
    s = M.spans([(100, "start", "Pipework"), (500, "start", "Lab Fees")], ALL)
    assert (s[0]["end"], s[0]["end_kind"]) == (500, "next"), s


def test_unread_chunk_cuts_span():
    s = M.spans([(100, "start", "Breakfast Run"), (9000, "start", "Dubious Provenance")], {"0", "1"})
    assert (s[0]["end"], s[0]["end_kind"]) == (2 * M.mw.CHUNK, "unread"), s


def test_open_span_capped():
    s = M.spans([(100, "start", "Heist Planning")], ALL)
    assert s[0]["end"] - s[0]["start"] <= M.OPEN_MAX, s


if __name__ == "__main__":
    for n, f in list(globals().items()):
        if n.startswith("test_"):
            f()
            print("ok", n)
