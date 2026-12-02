#!/usr/bin/env python3
"""Prompt replay (2 Dec): try a change to a reviewer prompt on clips we ALREADY posted and score it against their real
views, before it goes live. The idea is borrowed from Harness² (google-research/harness2): propose an edit, run old and
new on the same tasks, keep only what the evidence supports. We have something Harness² doesn't: ground truth (views).

  .venv/bin/python pipeline/promptreplay.py cases                       # the replay set and why clips were left out
  .venv/bin/python pipeline/promptreplay.py history                     # scores the reviewer gave back then (free)
  .venv/bin/python pipeline/promptreplay.py run baseline [--limit 20] [--samples 1] [--jobs 4]
  .venv/bin/python pipeline/promptreplay.py run sense-story-arc
  .venv/bin/python pipeline/promptreplay.py compare baseline sense-story-arc
  .venv/bin/python pipeline/promptreplay.py show sense-story-arc        # the full prompt for one clip, edits applied

TARGET: the SENSE reviewer (review.sense_agent, "is it worth posting"). It is text-only, so a replay needs no frames
and no paid vision call: one Haiku call per clip via llm.ask, like the live gate.

VARIANTS: config/prompt-variants/<name>.json
  {"target": "sense", "note": "why", "edits": [{"find": "old text", "replace": "new text"}, {"append": "extra rule"}]}
'baseline' = no edits. The prompt is always built by review.sense_agent as the code stands today, so baseline IS the
live prompt and a variant is edits on top of it. A 'find' that is no longer in the prompt stops the run, so a stale
variant never quietly runs as baseline. 'append' goes right before the reply-format block.

INPUTS per clip (what the live reviewer saw, minus leaks): transcript + chat from CLIP.review.json, upload text CLIP.txt,
the visual reviewer's saved description of the frames, the clip row's chat numbers. The owner's panel note is left out
(it was often written after posting = it knows the outcome). The music-detector line is left out. Nothing is written to
review.jsonl, learn.py, approved.txt or any sidecar; results go to output/promptreplay/<variant>.jsonl (resumable).

METRICS (same clips for every variant; a clip counts once, its samples averaged):
  auc      P(a hit's quality > a non-hit's quality), ties count half. 0.5 = coin flip.
  rho      Spearman of quality vs the clip's view percentile inside its own account (EN and DE views differ a lot)
  lost     hits the variant FAILS: winners the gate would now throw away (every clip here passed the gate once)
  dead_ok  dead clips (<= perf.dead_views) the variant still PASSES
compare: paired bootstrap of the auc difference over the same clips, 90% interval. ~100 clips is a small set: only a
difference whose interval stays clear of 0 is worth acting on.
LIMITS: views also depend on posting hour, streamer and how crowded the slot was, which the reviewer can't see. A prompt
can only win on what is inside the clip, so expect modest AUCs; what matters is the DIFFERENCE between variants.
"""
import argparse, hashlib, json, os, random, re, statistics, sys, time
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
OUT = os.path.join(ROOT, "output", "promptreplay")
VARIANTS = os.path.join(ROOT, "config", "prompt-variants")
REVIEWS = os.path.join(ROOT, "output", "youtube", "review.jsonl")
STATS = os.path.join(ROOT, "output", "perf", "stats.json")


def jl(p):
    try:
        return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]
    except OSError:
        return []


# ---------------------------------------------------------------- the replay set

def cases():
    """(cases, skipped counts). A case = a settled public YouTube post with a saved review we can rebuild the input from."""
    import clipcfg
    pc = clipcfg.get("perf")
    stats = json.load(open(STATS, encoding="utf-8"))
    last = {}  # the last review of each file whose sense AND visual reviewers both answered
    for r in jl(REVIEWS):
        v = r.get("verdicts") or {}
        if r.get("file") and (v.get("sense") or {}).get("verdict") and not v["sense"].get("error") \
                and (v.get("visual") or {}).get("what_happens"):
            last[r["file"]] = r
    out, skip, now = [], {}, time.time()
    for k, p in stats.items():
        why = ("not youtube" if p.get("platform") != "youtube" else
               "not public" if p.get("privacy") not in (None, "public") else
               "not settled" if now - p["posted"] < pc["settle_h"] * 3600 else
               "no saved review" if p.get("file") not in last else
               "no CLIP.review.json" if not os.path.exists(os.path.splitext(p["file"])[0] + ".review.json") else None)
        if why:
            skip[why] = skip.get(why, 0) + 1
            continue
        out.append({"key": k, "file": p["file"], "acc": p["acc"], "views": p["views"], "title": p.get("title", ""),
                    "hit": p["views"] >= pc["hit_views"], "dead": p["views"] <= pc["dead_views"], "rev": last[p["file"]]})
    for acc in {c["acc"] for c in out}:  # view percentile inside the account
        cs = sorted((c for c in out if c["acc"] == acc), key=lambda c: c["views"])
        for c, r in zip(cs, ranks([c["views"] for c in cs])):
            c["pct"] = (r - 1) / max(1, len(cs) - 1)
    out.sort(key=lambda c: c["key"])
    return out, skip


# ---------------------------------------------------------------- prompts

class _Got(Exception):
    pass


_review = None


def review_mod():
    """review.py with its model call swapped for a capture and the owner note switched off (it leaks the outcome)."""
    global _review
    if _review is None:
        import review
        def capture(prompt, cwd, kind="text"):
            raise _Got(prompt)
        review.ask_text = capture
        review.owner_note_of = lambda f: ""
        _review = review
    return _review


_clips = None


def clip_row(f):
    """The clip's row from the clip logs (chat score, spike z, ratio, pipeline score), as the live gate gets it."""
    global _clips
    if _clips is None:
        import perf
        _clips = perf.clip_index()
    return _clips.get(f) or {}


def live_prompt(c):
    R = review_mod()
    f = c["file"]
    tr, _caps, chat = R.transcript(f, None)
    row = clip_row(f)
    seen = c["rev"]["verdicts"]["visual"]["what_happens"]
    try:
        R.sense_agent(f, None, tr, chat, R.sidecars(f), row, seen)
    except _Got as g:
        return g.args[0]
    raise RuntimeError("sense_agent did not ask the model")


def load_variant(name):
    if name == "baseline":
        return {"target": "sense", "edits": []}
    v = json.load(open(os.path.join(VARIANTS, name + ".json"), encoding="utf-8"))
    if v.get("target", "sense") != "sense":
        sys.exit(f"{name}: only target 'sense' is supported so far")
    return v


def apply(prompt, variant, name=""):
    for e in variant.get("edits", []):
        if "find" in e:
            if e["find"] not in prompt:
                raise SystemExit(f"variant {name}: text not in today's prompt (stale edit?): {e['find'][:80]!r}")
            prompt = prompt.replace(e["find"], e.get("replace", ""))
        elif "append" in e:
            i = prompt.rfind("Reply with ONLY this JSON")
            prompt = (prompt[:i] + e["append"].rstrip() + "\n" + prompt[i:]) if i >= 0 else prompt + "\n" + e["append"]
    return prompt


# ---------------------------------------------------------------- run

def run(name, limit=None, samples=1, jobs=4):
    import llm
    R = review_mod()
    var = load_variant(name)
    cs, _ = cases()
    cs = cs[:limit] if limit else cs
    clip_row("")  # load the clip index once, before the worker threads
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name + ".jsonl")
    done = {(r["file"], r["sample"], r["phash"]) for r in jl(path) if "quality" in r}

    def one(c, s):
        p = apply(live_prompt(c), var, name)
        h = hashlib.sha1(p.encode()).hexdigest()[:12]
        if (c["file"], s, h) in done:
            return None
        t0 = time.time()
        try:
            out, backend = llm.ask(p, timeout=180, ok=R._parses)
            d = R.parse(out)
            rec = {"quality": d.get("quality"), "pass": d["pass"], "reason": d["reason"], "why": d.get("why"),
                   "backend": backend}
        except Exception as e:
            rec = {"error": str(e)[:300]}
        rec.update(file=c["file"], sample=s, phash=h, secs=round(time.time() - t0, 1), t=time.time())
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec) + "\n")
        return rec

    todo = [(c, s) for c in cs for s in range(samples)]
    print(f"{name}: {len(cs)} clips x {samples} sample(s), {len(done)} already done -> {path}")
    errs = 0
    with ThreadPoolExecutor(jobs) as ex:
        for i, rec in enumerate(ex.map(lambda a: one(*a), todo), 1):
            if rec and "error" in rec:
                errs += 1
                print(f"  error: {rec['error'][:160]}")
                if errs >= 3 and errs == i:
                    sys.exit("first 3 calls all failed: stopping (is `claude -p` signed in?)")
            if i % 10 == 0:
                print(f"  {i}/{len(todo)}")
    print(f"done, {errs} error(s). Next: promptreplay.py compare baseline {name}")


# ---------------------------------------------------------------- metrics

def ranks(xs):
    order = sorted(range(len(xs)), key=lambda i: xs[i])
    r = [0.0] * len(xs)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and xs[order[j + 1]] == xs[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def spearman(a, b):
    if len(a) < 3:
        return float("nan")
    ra, rb = ranks(a), ranks(b)
    ma, mb = statistics.mean(ra), statistics.mean(rb)
    num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    den = (sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb)) ** 0.5
    return num / den if den else float("nan")


def auc(q, hit):
    pos = [x for x, h in zip(q, hit) if h]
    neg = [x for x, h in zip(q, hit) if not h]
    if not pos or not neg:
        return float("nan")
    return sum(1.0 if p > n else 0.5 if p == n else 0.0 for p in pos for n in neg) / (len(pos) * len(neg))


def scored(name):
    """{file: {"q": mean quality, "pass": majority pass}} for one variant; 'history' = the scores given back then."""
    if name == "history":
        cs, _ = cases()
        out = {}
        for c in cs:
            s = c["rev"]["verdicts"]["sense"]
            q = s.get("quality", s.get("score"))
            if q is not None:
                out[c["file"]] = {"q": float(q), "pass": bool(s.get("pass"))}
        return out
    by = {}
    for r in jl(os.path.join(OUT, name + ".jsonl")):
        if r.get("quality") is not None:
            by.setdefault(r["file"], []).append(r)
    return {f: {"q": statistics.mean(x["quality"] for x in rs), "pass": sum(x["pass"] for x in rs) * 2 > len(rs)}
            for f, rs in by.items()}


def metrics(cs, sc):
    cs = [c for c in cs if c["file"] in sc]
    q = [sc[c["file"]]["q"] for c in cs]
    return {"n": len(cs), "hits": sum(c["hit"] for c in cs), "auc": auc(q, [c["hit"] for c in cs]),
            "rho": spearman(q, [c["pct"] for c in cs]),
            "lost": sum(1 for c in cs if c["hit"] and not sc[c["file"]]["pass"]),
            "dead_ok": sum(1 for c in cs if c["dead"] and sc[c["file"]]["pass"]),
            "dead": sum(c["dead"] for c in cs)}


def line(name, m):
    return (f"{name:<24} n={m['n']:<4} hits={m['hits']:<3} auc={m['auc']:.3f}  rho={m['rho']:+.3f}  "
            f"lost hits={m['lost']}/{m['hits']}  dead passed={m['dead_ok']}/{m['dead']}")


def compare(names, reps=2000):
    cs, _ = cases()
    scs = {n: scored(n) for n in names}
    common = [c for c in cs if all(c["file"] in s for s in scs.values())]
    if not common:
        sys.exit("no clip has a score in every variant yet: run them first")
    print(f"{len(common)} clips scored by every variant ({sum(c['hit'] for c in common)} hits)\n")
    for n in names:
        print(line(n, metrics(common, scs[n])))
    base = names[0]
    rnd = random.Random(7)
    for n in names[1:]:
        diffs = []
        for _ in range(reps):
            smp = [rnd.choice(common) for _ in common]
            a = auc([scs[n][c["file"]]["q"] for c in smp], [c["hit"] for c in smp])
            b = auc([scs[base][c["file"]]["q"] for c in smp], [c["hit"] for c in smp])
            if a == a and b == b:
                diffs.append(a - b)
        diffs.sort()
        lo, hi = diffs[int(0.05 * len(diffs))], diffs[int(0.95 * len(diffs)) - 1]
        call = "BETTER" if lo > 0 else "WORSE" if hi < 0 else "no clear difference"
        print(f"\n{n} vs {base}: auc {statistics.mean(diffs):+.3f} (90% {lo:+.3f} .. {hi:+.3f}) -> {call}")
        moved = sorted(common, key=lambda c: -abs(scs[n][c["file"]]["q"] - scs[base][c["file"]]["q"]))[:5]
        print("  biggest moves:")
        for c in moved:
            print(f"    {scs[base][c['file']]['q']:>4.1f} -> {scs[n][c['file']]['q']:>4.1f}  {c['views']:>6} views  "
                  f"{c['title'][:60]}")


# ---------------------------------------------------------------- cli

def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("cases")
    sub.add_parser("history")
    r = sub.add_parser("run")
    r.add_argument("variant")
    r.add_argument("--limit", type=int)
    r.add_argument("--samples", type=int, default=1)
    r.add_argument("--jobs", type=int, default=4)
    c = sub.add_parser("compare")
    c.add_argument("variants", nargs="+")
    s = sub.add_parser("show")
    s.add_argument("variant")
    s.add_argument("--clip", type=int, default=0, help="index into the replay set")
    a = ap.parse_args()
    if a.cmd == "cases":
        cs, skip = cases()
        by = {}
        for x in cs:
            by.setdefault(x["acc"], []).append(x)
        for acc, xs in sorted(by.items()):
            print(f"{acc}: {len(xs)} clips, {sum(x['hit'] for x in xs)} hits, {sum(x['dead'] for x in xs)} dead")
        print("left out:", ", ".join(f"{k} {v}" for k, v in sorted(skip.items(), key=lambda kv: -kv[1])))
    elif a.cmd == "history":
        cs, _ = cases()
        print("scores the SENSE reviewer gave when each clip was reviewed (older prompts, GLM and Haiku mixed):")
        print(line("history", metrics(cs, scored("history"))))
    elif a.cmd == "run":
        run(a.variant, a.limit, a.samples, a.jobs)
    elif a.cmd == "compare":
        compare(a.variants)
    elif a.cmd == "show":
        cs, _ = cases()
        print(apply(live_prompt(cs[a.clip]), load_variant(a.variant), a.variant))


if __name__ == "__main__":
    main()
