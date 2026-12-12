#!/usr/bin/env python3
"""BOUNDARY SELECTION: a chat/audio spike is an ANCHOR, not a cut. Generate several candidate windows from the
buffered source, refine each one onto story-safe edges, score them, keep the best plus a safer/longer fallback.

Why (owner 20 Nov audit): "spike -> cut 51 s" plus a 1-4 s reaction tail cut good moments short; reviewers then
rejected them for 'ends mid-sentence' / 'payoff cut off' (no_payoff = 2nd most common rejection class).

  candidates  short / normal / extended presets around the anchor (config/clipping.json boundary.presets),
              + the context gate's suggested window (moment.py brief start/end), + the meta writer's START/END,
              + "tight": the old fixed window (moment -25 s .. reaction), refined like the others.
  refine      start: back onto a sentence start, keep >= min_setup s before the payoff
              end:   past the reaction floor of every payoff it includes; a second big peak (late payoff) just after
                     the end is pulled in; never mid-sentence, never during an active (loud) reaction, never right
                     after a replay cue ('run it back', 'watch this', 'replay')
  score 0-10  setup, escalation, payoff, reaction, continuity, clean end, dead air, length, story (brief overlap)
  pick        best score; fallback = best other candidate that holds the winner and ends later

Pure functions on (words, 10 Hz audio envelope); render_seam.py calls select() and stores the decision in the clip's
decision record (decision.py). Dry run on a raw buffer window (spike at --pre seconds):
  .venv/bin/python pipeline/boundary.py output/live/<day>/<ch>/low/<clip>.mp4 [--pre 70]
"""
import json, os, re, sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import clipcfg  # noqa: E402

GAP = 0.6  # a pause this long ends a sentence for cutting purposes
END_PUNCT = re.compile(r"[.?!…][\"'”’)]*$")
REPLAY = re.compile(r"\b(replay|run it back|watch (this|that|it) again|look at (this|that)|clip (it|that)|"
                    r"one more time|again again)\b", re.I)
DANGLING = {"he", "she", "it", "that", "they", "him", "her", "them", "this", "and", "but", "so", "because", "cause",
            "or", "then", "which", "who"}


# ---------- signal helpers ----------

def db_curve(env, smooth=10):
    env = np.asarray(env, np.float32)
    if len(env) == 0:
        return env
    k = min(smooth, max(1, len(env)))
    return 20 * np.log10(np.convolve(env, np.ones(k) / k, mode="same") + 1e-6)


def baseline(db, moment):
    m = int(moment * 10)
    pre = db[max(0, m - 250): max(1, m - 30)]
    return float(np.median(pre)) if len(pre) >= 10 else float(np.percentile(db, 30)) if len(db) else -60.0


def reaction_end(db, t, length, base, calm_s=1.0, over_db=3.0, max_after=45.0):
    """Second after `t` where the 1 s level stays within over_db of `base` for calm_s (cap: t + max_after)."""
    n = len(db)
    need, i0, i1 = int(calm_s * 10), int(t * 10) + 10, min(n, int((t + max_after) * 10))
    run = 0
    for i in range(i0, i1):
        run = run + 1 if db[i] <= base + over_db else 0
        if run >= need:
            return min(length, (i - need + 1) / 10)
    return min(length, i1 / 10 if i1 > i0 else t)


def late_payoffs(db, moment, length, base, drop_db=3.0, search=110.0, min_gap=6.0):
    """Later peaks that are nearly as loud as the moment itself (a second scream, the crash after the chase):
    [(t, db)], each at least min_gap after the previous one. The moment's own reaction is not a late payoff."""
    if len(db) == 0:
        return []
    m = int(moment * 10)
    ref = float(db[max(0, m - 10): m + 11].max()) if m < len(db) else float(db.max())
    thr = max(ref - drop_db, base + 9.0)
    out, last = [], moment
    i, n = int((moment + min_gap) * 10), min(len(db), int((moment + search) * 10))
    while i < n:
        if db[i] >= thr:
            j = min(n, i + 20)
            k = i + int(np.argmax(db[i:j]))
            t = k / 10
            if t - last >= min_gap:
                out.append((round(t, 1), round(float(db[k]), 1)))
                last = t
            i = k + int(min_gap * 10)
        else:
            i += 1
    return out


# ---------- transcript helpers ----------

def _is_end(words, i):
    nxt = words[i + 1]["s"] if i + 1 < len(words) else None
    return bool(END_PUNCT.search(words[i]["w"].strip())) or nxt is None or nxt - words[i]["e"] >= GAP


def sentence_starts(words):
    return [w["s"] for i, w in enumerate(words) if i == 0 or _is_end(words, i - 1)]


def sentence_ends(words):
    return [w["e"] for i, w in enumerate(words) if _is_end(words, i)]


def mid_sentence(t, words):
    """True when a cut at t splits speech: inside a word, or between two words of the same sentence."""
    for i, w in enumerate(words):
        if w["s"] + 0.05 < t < w["e"] - 0.05:
            return True
        if w["e"] <= t + 0.05 and i + 1 < len(words) and words[i + 1]["s"] >= t - 0.05:
            return not _is_end(words, i)
    return False


def snap_start(t, words, slack, floor_t=0.0):
    """Latest sentence start in [t - slack, t + 0.5]; else t moved into the nearest pause before it; else t."""
    st = [s for s in sentence_starts(words) if t - slack <= s <= t + 0.5 and s >= floor_t]
    if st:
        return max(0.0, max(st) - 0.15), "sentence start"
    if not mid_sentence(t, words):
        return t, "pause"
    before = [w["e"] for w in words if w["e"] <= t and w["e"] >= t - slack]
    if before:
        return max(before) + 0.05, "nearest word gap"
    return t, "unsnapped"


def finish_sentence(t, words, limit):
    """End at the first sentence end at or after t (<= limit)."""
    if not mid_sentence(t, words):
        return t
    ends = [e for e in sentence_ends(words) if t - 0.05 <= e <= limit]
    return min(ends) + 0.3 if ends else t


# ---------- candidates ----------

def refine(name, lo, hi, ctx):
    """Move a raw window onto story-safe edges. Returns the candidate dict (window, flags, adjustments)."""
    c, words, db, L = ctx["cfg"], ctx["words"], ctx["db"], ctx["length"]
    pay, base = ctx["payoff"], ctx["base"]
    adj, flags = [], []
    raw = [round(lo, 2), round(hi, 2)]
    lo, hi = max(0.0, lo), min(L, hi)
    # start: enough setup before the payoff, then onto a sentence start
    if lo > pay - c["min_setup"]:
        lo = max(0.0, pay - c["min_setup"])
        adj.append(f"start pulled back to keep {c['min_setup']:.0f}s setup")
    lo2, how = snap_start(lo, words, c["start_slack"])
    if abs(lo2 - lo) > 0.05:
        adj.append(f"start {lo:.1f}->{lo2:.1f} ({how})")
    lo = lo2
    # end: past every payoff it covers, + its reaction
    hold = ctx["floor"]
    included = [pay]
    for t, _ in ctx["late"]:
        if t <= hi + 8.0:  # a late payoff inside the window, or one that lands right after the end
            if t > hi:
                adj.append(f"pulled in late payoff at {t:.1f}s")
            included.append(t)
            hold = max(hold, reaction_end(db, t, L, base, max_after=c["react_max_after"]) + c["react_pad"])
    if hi < hold:
        adj.append(f"end {hi:.1f}->{min(L, hold):.1f} (reaction)")
        hi = min(L, hold)
    # replay cue near the end: the replay itself is the payoff people wait for
    cue = [w for w in words if hi - 8 <= w["s"] <= hi and REPLAY.search(" ".join(
        x["w"] for x in words if w["s"] - 0.1 <= x["s"] <= w["s"] + 1.5))]
    if cue:
        want = min(L, cue[-1]["s"] + 10.0)
        if want > hi:
            adj.append(f"end {hi:.1f}->{want:.1f} (replay cue '{cue[-1]['w']}')")
            hi = want
    # active reaction at the end -> run on until it calms
    if len(db) and int(hi * 10) < len(db) and db[min(len(db) - 1, int(hi * 10))] > base + 6.0:
        calm = reaction_end(db, max(pay, hi - 1.0), L, base, max_after=12.0)
        if calm > hi:
            adj.append(f"end {hi:.1f}->{calm:.1f} (reaction still loud)")
            hi = calm
    # never mid-sentence
    hi2 = finish_sentence(hi, words, min(L, hi + 8.0))
    if hi2 > hi + 0.05:
        adj.append(f"end {hi:.1f}->{hi2:.1f} (finish sentence)")
        hi = hi2
    hi = min(L, hi)
    if hi >= L - 0.2 and (mid_sentence(hi, words) or hold > L):
        flags.append("truncated_by_buffer")
    return {"name": name, "raw": raw, "window": [round(lo, 2), round(hi, 2)], "adjust": adj, "flags": flags,
            "payoffs": [round(x, 1) for x in included], "hold": round(min(L, hold), 2)}


def features(cand, ctx):
    c, words, db, L = ctx["cfg"], ctx["words"], ctx["db"], ctx["length"]
    lo, hi = cand["window"]
    pay, base = ctx["payoff"], ctx["base"]
    flags = cand["flags"]
    f = {}
    setup_s = pay - lo
    setup_words = sum(1 for w in words if lo <= w["s"] < pay - 0.5)
    f["setup"] = 0.0 if setup_s < c["min_setup"] - 0.5 else round(0.6 * min(1, setup_s / 20) + 0.4 * min(1, setup_words / 12), 3)
    sl = lambda a, b: db[max(0, int(a * 10)): max(int(a * 10) + 1, int(b * 10))]
    if len(db):
        rise = float(np.mean(sl(max(lo, pay - 8), pay)) - np.mean(sl(lo, min(pay, lo + 8))))
        f["escalation"] = round(float(np.clip(rise / 6.0, 0, 1)), 3)
    else:
        f["escalation"] = 0.5
    inside = lambda t: lo + 0.5 <= t <= hi - 1.5
    main = 1.0 if inside(pay) else 0.0
    late = [t for t, _ in ctx["late"]]
    late_in = sum(inside(t) for t in late) / len(late) if late else 1.0
    f["payoff"] = round(0.65 * main + 0.35 * late_in * main, 3)
    need = cand["hold"]
    f["reaction"] = 1.0 if hi >= need - 0.1 else round(max(0.0, (hi - pay) / max(0.1, need - pay)), 3)
    start_ok = not mid_sentence(lo, words)
    first = next((w["w"].lower().strip(".,!?'\"") for w in words if w["s"] >= lo - 0.05), "")
    if start_ok and first in DANGLING:
        flags.append(f"starts on '{first}'")
    end_ok = not mid_sentence(hi, words)
    if not start_ok:
        flags.append("starts mid-sentence")
    if not end_ok:
        flags.append("ends mid-sentence")
    f["continuity"] = round(0.5 * start_ok * (0.8 if first in DANGLING else 1.0) + 0.5 * end_ok, 3)
    loud_end = bool(len(db)) and float(np.mean(sl(max(lo, hi - 1.0), hi))) > base + 6.0
    if loud_end:
        flags.append("ends during active reaction")
    cue = any(REPLAY.search(w["w"]) for w in words if hi - 3 <= w["s"] <= hi)
    if cue:
        flags.append("ends right after a replay cue")
    nxt = [t for t in late if hi - 1.5 < t <= hi + 8.0]
    if nxt:
        flags.append(f"ends just before a payoff at {nxt[0]:.1f}s")
    f["clean_end"] = round(max(0.0, 1.0 - 0.6 * loud_end - 0.3 * cue - 0.6 * bool(nxt)), 3)
    span = max(0.1, hi - lo)
    if len(db):
        seg = sl(lo, hi)
        spoken = np.zeros(len(seg), bool)
        for w in words:
            a, b = int((w["s"] - lo) * 10), int((w["e"] - lo) * 10) + 3
            spoken[max(0, a): max(0, b)] = True
        dead = float(np.mean((seg < base - 6.0) & ~spoken)) if len(seg) else 0.0
    else:
        dead = 0.0
    f["dead_air"] = round(1 - min(1.0, dead * 2), 3)
    est = span * (1 - 0.8 * dead)
    tgt, top = c["target_len"], c["final_max_extended"]
    if est < 15:
        f["length"] = 0.6
    elif est <= tgt:
        f["length"] = 1.0
    elif est <= top:
        f["length"] = round(0.4 + 0.6 * (1 - (est - tgt) / max(1.0, top - tgt)), 3)
    else:
        f["length"] = round(max(0.0, 0.4 * (1 - (est - top) / max(20.0, top * 1.5))), 3)
    bw = ctx.get("brief_window")
    if bw:
        ov = max(0.0, min(hi, bw[1]) - max(lo, bw[0]))
        cov = ov / max(0.1, bw[1] - bw[0])
        prec = ov / span
        f["story"] = round(cov * (0.4 + 0.6 * prec), 3)
    else:
        f["story"] = 0.5
    cand["est_len"] = round(est, 1)
    cand["setup_s"], cand["dead_frac"] = round(setup_s, 1), round(dead, 2)
    return f


def score(f, weights):
    tot = sum(weights.get(k, 0) for k in f)
    return round(10 * sum(weights.get(k, 0) * v for k, v in f.items()) / max(1e-6, tot), 2)


def select(words, env, length, anchor=None, moment=None, kind="game", floor=None, brief=None, editor=None, cfg=None):
    """-> decision dict: candidates (all, scored, with why they won/lost), selected window, fallback, cap.

    words: [{"s","e","w"}] window clock; env: 10 Hz RMS envelope of the window (render_seam.audio_rms);
    anchor: chat-spike second (None = audio trigger); moment: the beat (render_seam.find_moment);
    floor: render_seam.reaction_floor; brief: moment.py brief (beat_at/start/end); editor: (lo, hi) from ai_cut."""
    c = dict(clipcfg.get("boundary"))
    c.update(cfg or {})
    words = sorted([w for w in words or [] if "s" in w and "e" in w], key=lambda w: w["s"])
    db = db_curve(env)
    length = float(length)
    if moment is None:
        moment = float(np.argmax(db)) / 10 if len(db) else length / 2
    anchor = float(anchor) if anchor is not None else min(length, moment + 3.0)
    pay = moment
    try:
        bt = float((brief or {}).get("beat_at"))
        if 0 < bt < length and abs(bt - moment) <= 45:
            pay = bt  # the editor SAW the beat land there
    except (TypeError, ValueError):
        pass
    base = baseline(db, pay) if len(db) else -60.0
    floor = float(floor) if floor is not None else min(length, pay + 6.0)
    late_search = min(110.0, max(12.0, float(c["final_max_extended"]) - float(c["min_setup"])))
    late = late_payoffs(db, pay, length, base, c["late_payoff_db"], search=late_search) if len(db) else []
    bw = None
    try:
        bs, be = float((brief or {}).get("start")), float((brief or {}).get("end"))
        if 0 <= bs < be <= length + 1 and be - bs >= 5:
            bw = [bs, min(length, be)]
    except (TypeError, ValueError):
        pass
    ctx = {"cfg": c, "words": words, "db": db, "length": length, "payoff": pay, "base": base, "floor": floor,
           "late": late, "brief_window": bw}
    raws = [(n, anchor - p["pre"], anchor + p["post"]) for n, p in c["presets"].items()]
    if float(c["final_max_extended"]) <= 45.0:
        tgt = float(c["target_len"])
        fit_pre = max(float(c["min_setup"]), min(12.0, tgt * 0.4))
        fit_post = max(8.0, tgt - fit_pre)
        raws.append(("fit", pay - fit_pre, max(floor, pay + fit_post)))
    if bw:
        raws.append(("brief", bw[0], bw[1]))
    if editor:
        raws.append(("editor", float(editor[0]), float(editor[1])))
    # "tight" = the old fixed window (moment -25 s .. reaction floor), refined like every other candidate
    raws.append(("tight", moment - (25 if kind == "game" else 40), max(moment + (12 if kind == "game" else 15), floor)))
    cands, seen = [], []
    for n, lo, hi in raws:
        cd = refine(n, lo, hi, ctx)
        dup = next((x for x in seen if abs(x["window"][0] - cd["window"][0]) < 1.0
                    and abs(x["window"][1] - cd["window"][1]) < 1.0), None)
        if dup:
            dup.setdefault("same_as", []).append(n)
            continue
        cd["features"] = features(cd, ctx)
        cd["score"] = score(cd["features"], c["weights"])
        seen.append(cd)
        cands.append(cd)
    best = max(cands, key=lambda x: x["score"])
    for cd in cands:
        if cd is best:
            cd["verdict"] = "won"
            continue
        gaps = sorted(((best["features"][k] - cd["features"][k]) * c["weights"].get(k, 0), k) for k in cd["features"])
        worst = [k for d, k in gaps[::-1] if d > 0.05][:2]
        cd["verdict"] = (f"lost {cd['score']:.2f} vs {best['score']:.2f}"
                         + (f": weaker {', '.join(worst)}" if worst else "")
                         + (f"; {', '.join(cd['flags'])}" if cd["flags"] else ""))
    lo, hi = best["window"]
    longer = [x for x in cands if x is not best and x["window"][1] > hi + 1.0 and x["window"][0] <= lo + 0.5]
    longer = longer or [x for x in cands if x is not best and x["window"][1] > hi + 1.0]
    fb = max(longer, key=lambda x: x["score"]) if longer else None
    needs_long = best["est_len"] > c["final_max"] or any(t > lo + c["final_max"] for t in best["payoffs"])
    cap = c["final_max_extended"] if needs_long else c["final_max"]
    rat = (f"{best['name']} {lo:.1f}-{hi:.1f}s (score {best['score']:.2f}): setup {best['setup_s']:.0f}s before the "
           f"payoff at {pay:.1f}s, ends {hi - pay:.1f}s after it"
           + (f", includes late payoff(s) {', '.join(f'{t:.0f}s' for t in best['payoffs'][1:])}" if len(best["payoffs"]) > 1 else "")
           + (f"; flags: {', '.join(best['flags'])}" if best["flags"] else "; clean edges"))
    return {"anchor": round(anchor, 2), "moment": round(moment, 2), "payoff": round(pay, 2), "late_payoffs": late,
            "reaction_floor": round(floor, 2), "keep_until": best["hold"], "length": round(length, 2),
            "candidates": cands, "selected": best["name"], "window": [lo, hi], "score": best["score"],
            "fallback": ({"name": fb["name"], "window": fb["window"], "score": fb["score"]} if fb else None),
            "cap": cap, "extended": needs_long, "rationale": rat}


def summary(d):
    """One line per candidate for logs."""
    rows = [f"  {'*' if x['verdict'] == 'won' else ' '} {x['name']:<9} {x['window'][0]:6.1f}-{x['window'][1]:6.1f}s "
            f"score {x['score']:5.2f}  {x['verdict'] if x['verdict'] != 'won' else 'WON'}" for x in d["candidates"]]
    return "\n".join(rows)


def main():
    import argparse, tempfile
    ap = argparse.ArgumentParser()
    ap.add_argument("src")
    ap.add_argument("--pre", type=float, default=70.0, help="spike position in the raw window (live.py capture pre)")
    a = ap.parse_args()
    import render_seam as rs
    total = float(rs.sh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", a.src]))
    tmp = tempfile.mkdtemp(prefix="boundary_")
    words = rs.transcribe(a.src, 0.0, total, tmp)
    env = rs.audio_rms(a.src, 0.0, total)
    moment = rs.find_moment(env, a.pre, total)
    floor, _ = rs.reaction_floor(env, moment, total)
    d = select(words, env, total, anchor=a.pre, moment=moment, floor=floor)
    print(summary(d))
    print(d["rationale"])
    print(json.dumps({k: d[k] for k in ("window", "fallback", "cap", "late_payoffs")}, indent=1))


if __name__ == "__main__":
    main()
