#!/usr/bin/env python3
"""Before/after replay of the 20 Nov audit changes on REAL artifacts (no model calls; whisper runs locally).

  .venv/bin/python pipeline/replay_eval.py [--windows 12] [--out research/AUDIT-REPLAY.md]

1. REVIEW POLICY  every clip's first review in output/youtube/review.jsonl re-decided by policy.py. A "repair" is
   resolved with the clip's real second-chance review when one exists; otherwise its outcome is unknown (the old gate
   never tried that repair). Old = what the 3/3 gate did.
2. BOUNDARIES     raw ring-buffer windows (output/live/<day>/<ch>/low/, spike at --pre s): the old fixed window
   (moment-25 .. max(moment+12, reaction floor)) vs boundary.select(). Duration, seconds kept after the payoff,
   reaction completed, late payoffs, mid-sentence ends. These windows were captured with the OLD post-roll (29 s),
   so long candidates are truncated by the buffer: a lower bound for what the new 125 s capture allows.
3. TITLES         grounding.check() on every surviving clip's upload text vs its final-cut transcript + scan.
"""
import argparse, collections, glob, json, os, re, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import policy  # noqa: E402


def review_replay():
    rows = [json.loads(l) for l in open(os.path.join(ROOT, "output", "youtube", "review.jsonl")) if l.strip()]
    by = collections.defaultdict(list)
    for r in rows:
        if r.get("file") and r.get("verdicts") and not r.get("second_chance_pending"):
            by[r["file"]].append(r)
    out = []
    for f, rs in by.items():
        first, last = rs[0], rs[-1]
        d = policy.decide(first["verdicts"], first.get("tech"), legacy=True)
        new, how = d["disposition"], "first review"
        if new == "repair":
            second = next((r for r in rs[1:] if r.get("repaired") or r.get("second_chance")), None)
            if second:
                d2 = policy.decide(second["verdicts"], second.get("tech"), repaired=True, legacy=True)
                new, how = d2["disposition"], "after the real repair"
                d = {**d2, "fixes": d["fixes"]}
            else:
                new, how = "repair?", "repair never tried by the old gate"
        old_rej = [policy.legacy_category(v.get("reason", ""))
                   for v in last["verdicts"].values() if not v.get("pass") and not v.get("skipped") and not v.get("error")]
        out.append({"file": f, "old": "pass" if last.get("passed") else "reject", "new": new, "how": how,
                    "reason": d["reason"], "fixes": d.get("fixes", []),
                    "old_cats": sorted({c for c, _ in old_rej}),
                    "deciding": next((x["category"] for x in d["findings"] if x["severity"] == "BLOCKER"), None)})
    return out


def boundary_replay(n, pre):
    import numpy as np
    import boundary, render_seam as rs
    files = sorted(glob.glob(os.path.join(ROOT, "output", "live", "2026-11-2*", "*", "low", "*_s[3-9]*.mp4")),
                   key=lambda p: -int(re.search(r"_s(\d+)", p).group(1)))
    picked, seen = [], collections.Counter()
    for p in files:  # spread over streamers
        ch = p.split(os.sep)[-3]
        if seen[ch] < 2:
            picked.append(p)
            seen[ch] += 1
        if len(picked) >= n:
            break
    out = []
    for p in picked:
        total = float(rs.sh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]))
        tmp = tempfile.mkdtemp(prefix="replay_")
        words = rs.transcribe(p, 0.0, total, tmp)
        env = rs.audio_rms(p, 0.0, total)
        moment = rs.find_moment(env, pre, total)
        floor, react = rs.reaction_floor(env, moment, total)
        # OLD: fixed window, its end only moved to the reaction floor (no sentence / late-payoff / replay checks)
        olo, ohi = max(0.0, moment - 25), min(total, max(moment + 12, floor))
        d = boundary.select(words, env, total, anchor=pre, moment=moment, floor=floor)
        lo, hi = d["window"]
        db = boundary.db_curve(env)
        base = boundary.baseline(db, d["payoff"])
        late = d["late_payoffs"]
        rend = max([boundary.reaction_end(db, t, total, base) for t in [d["payoff"]] + [t for t, _ in late]])
        row = {"file": os.path.relpath(p, ROOT), "len": round(total, 1), "moment": round(moment, 1),
               "old": [round(olo, 1), round(ohi, 1)], "new": [lo, hi], "selected": d["selected"],
               "old_after": round(ohi - moment, 1), "new_after": round(hi - moment, 1),
               "late": [t for t, _ in late], "reaction_end": round(rend, 1),
               "old_mid": boundary.mid_sentence(ohi, words), "new_mid": boundary.mid_sentence(hi, words),
               "old_react_done": ohi >= rend - 0.2, "new_react_done": hi >= rend - 0.2,
               "old_late_in": all(olo <= t <= ohi - 1 for t, _ in late), "new_late_in": all(lo <= t <= hi - 1 for t, _ in late),
               "truncated": "truncated_by_buffer" in next(c for c in d["candidates"] if c["verdict"] == "won")["flags"],
               "fallback": d["fallback"], "rationale": d["rationale"]}
        out.append(row)
        print(f"{row['file']}: old {row['old']} new {row['new']} ({d['selected']}) after {row['old_after']}->{row['new_after']}s "
              f"mid {row['old_mid']}->{row['new_mid']} react {row['old_react_done']}->{row['new_react_done']}", flush=True)
    return out


def title_replay():
    import grounding, topic
    out = []
    for rj in sorted(glob.glob(os.path.join(ROOT, "output", "**", "*.review.json"), recursive=True)):
        base = rj[: -len(".review.json")]
        if not os.path.exists(base + ".txt"):
            continue
        txt = open(base + ".txt", encoding="utf-8").read()
        fields = {k: (re.search(rf"^{k.upper()}:\s*(.+)$", txt, re.M) or [None, ""])[1].strip() for k in grounding.FIELDS}
        streamer = (re.search(r"^🎥 @(.+)$", txt, re.M) or [None, ""])[1].strip() or base.split(os.sep)[-2]
        d = json.load(open(rj))
        scan = ((d.get("meta") or {}).get("titler") or {}).get("scan", "")
        cat = topic.clip_category(base + ".mp4", streamer)
        g = grounding.check(fields, d.get("words") or [], streamer, cat, scan)
        fixed = dict(fields)
        for f in g["bad_fields"]:
            if f in fixed:
                fixed[f] = grounding.fallback(f, streamer, cat, d.get("words") or [])
        g2 = grounding.check(fixed, d.get("words") or [], streamer, cat, scan)
        out.append({"file": os.path.relpath(base + ".mp4", ROOT), "title": fields["title"], "coverage": g["coverage"],
                    "violations": [(v["field"], v["kind"], v["claim"]) for v in g["violations"]],
                    "has_scan": bool(scan), "after_ok": g2["ok"], "after_coverage": g2["coverage"],
                    "after_title": fixed["title"]})
    return out


def pct(a, b):
    return f"{100 * a / b:.0f}%" if b else "–"


def report(rv, bd, tt):
    L = ["# Audit replay (20 Nov): before / after on real artifacts", "",
         "Generated by `pipeline/replay_eval.py` (no model calls). Old = the 3/3 gate + fixed cut; new = policy.py + "
         "boundary.py + grounding.py with the defaults in `config/clipping.json`.", ""]
    n = len(rv)
    old = collections.Counter(r["old"] for r in rv)
    new = collections.Counter(r["new"] for r in rv)
    L += ["## 1. Review policy on every reviewed clip", "",
          f"{n} clips. Old gate: {old['pass']} passed, {old['reject']} rejected (and deleted 3 min later).", "",
          "| new disposition | clips | share |", "|---|---|---|"]
    for k in ("approve", "hold", "repair?", "reject", "error"):
        if new.get(k):
            L.append(f"| {k} | {new[k]} | {pct(new[k], n)} |")
    L += ["", "`repair?` = the policy sends the clip to a targeted repair (retitle / fallback window / recut / captions / "
          "no-cam) that the old gate never attempted, so its final outcome is unknown; it is no longer deleted outright.", ""]
    flips = [r for r in rv if r["old"] == "pass" and r["new"] in ("reject",)]
    L += [f"Regressions (old pass -> new reject): {len(flips)}"] + [f"- {r['file']}: {r['reason'][:160]}" for r in flips]
    held_pass = [r for r in rv if r["old"] == "pass" and r["new"] == "hold"]
    L += [f"Old pass -> new hold (waits for the owner instead of auto-posting): {len(held_pass)}"]
    L += [f"- {os.path.basename(r['file'])}: {r['reason'][:160]}" for r in held_pass[:6]]
    L += ["", "### Rejection rate by reason", "", "| reason class | old: clips rejected with this reason | new: rejected | new: repair/hold instead |",
          "|---|---|---|---|"]
    cats = collections.Counter(c for r in rv if r["old"] == "reject" for c in r["old_cats"])
    for c, k in cats.most_common():
        rej = sum(1 for r in rv if r["old"] == "reject" and c in r["old_cats"] and r["new"] == "reject")
        other = sum(1 for r in rv if r["old"] == "reject" and c in r["old_cats"] and r["new"] in ("hold", "repair?", "approve"))
        L.append(f"| {c} | {k} | {rej} | {other} |")
    dec = collections.Counter(r["deciding"] or "-" for r in rv if r["new"] == "reject")
    L += ["", "New rejections by deciding BLOCKER: " + ", ".join(f"{k} {v}" for k, v in dec.most_common()), ""]
    if bd:
        m = len(bd)
        avg = lambda k, i: sum((r[k][1] - r[k][0]) for r in bd) / m
        L += ["## 2. Boundary selection on raw buffer windows", "",
              f"{m} raw windows (99 s each, spike at 70 s, captured with the OLD 29 s post-roll), highest score per streamer.", "",
              "| metric | old fixed window | new selection |", "|---|---|---|",
              f"| avg raw window length (before silence trim) | {avg('old', 0):.1f} s | {avg('new', 0):.1f} s |",
              f"| avg seconds kept after the moment | {sum(r['old_after'] for r in bd)/m:.1f} s | {sum(r['new_after'] for r in bd)/m:.1f} s |",
              f"| reaction completed (audio back to baseline) | {pct(sum(r['old_react_done'] for r in bd), m)} | {pct(sum(r['new_react_done'] for r in bd), m)} |",
              f"| windows with a late payoff that is included | {sum(r['old_late_in'] for r in bd if r['late'])}/{sum(1 for r in bd if r['late'])} | {sum(r['new_late_in'] for r in bd if r['late'])}/{sum(1 for r in bd if r['late'])} |",
              f"| ends mid-sentence | {sum(r['old_mid'] for r in bd)}/{m} | {sum(r['new_mid'] for r in bd)}/{m} |",
              f"| chosen end limited by the old 29 s buffer | – | {sum(r['truncated'] for r in bd)}/{m} |", "",
              "| clip | old | new (winner) | after moment old→new | late payoffs |", "|---|---|---|---|---|"]
        for r in bd:
            L.append(f"| {r['file'].split('/')[-3]}/{os.path.basename(r['file'])} | {r['old'][0]}–{r['old'][1]} | "
                     f"{r['new'][0]}–{r['new'][1]} ({r['selected']}) | {r['old_after']}→{r['new_after']} s | "
                     f"{', '.join(f'{t:.0f}s' for t in r['late']) or '–'} |")
        L.append("")
    if tt:
        k = len(tt)
        bad = [t for t in tt if t["violations"]]
        L += ["## 3. Title / metadata grounding on surviving clips", "",
              f"{k} clips on disk (all passed the old gate). Claim-word evidence coverage (transcript + frame scan of the "
              f"final cut): avg {sum(t['coverage'] for t in tt)/k:.0%}. Clips with a grounding violation: {len(bad)}.", ""]
        for t in bad:
            L.append(f"- {t['file']}: “{t['title']}” → {t['violations']} → fallback “{t['after_title']}” "
                     f"(grounded after: {t['after_ok']})")
        L.append("")
    return "\n".join(L)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--windows", type=int, default=12)
    ap.add_argument("--pre", type=float, default=70.0)
    ap.add_argument("--out", default=os.path.join(ROOT, "research", "AUDIT-REPLAY.md"))
    a = ap.parse_args()
    rv = review_replay()
    tt = title_replay()
    bd = boundary_replay(a.windows, a.pre) if a.windows else []
    md = report(rv, bd, tt)
    open(a.out, "w", encoding="utf-8").write(md + "\n")
    json.dump({"review": rv, "boundary": bd, "titles": tt},
              open(os.path.join(ROOT, "output", "analytics", "audit-replay.json"), "w"), indent=1, default=str)
    print(md)


if __name__ == "__main__":
    main()
