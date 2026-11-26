#!/usr/bin/env python3
"""Per-clip DECISION RECORD, stored beside the clip as CLIP.decision.json and shown in the panel ("why?").

One compact JSON per clip that answers "why does this clip look like this and why was it approved/held/rejected":
  trigger     spike time + signal values (chat ratio, z, score, audio jump, source)
  boundary    every candidate window (short/normal/extended/brief/editor/legacy) with score, flags, why it won/lost,
              the chosen edges + rationale, the fallback, the length cap; boundary_repair when a fallback re-render ran
  final       segments kept, duration, where the moment sits, seconds after the payoff
  metadata    title/banner/caption/pin + the grounding map (each claim -> timestamped transcript/frame evidence)
  gate        the context gate's score/why (moment.py) - ranking input, not a veto
  review      every reviewer's severity-tagged findings, the policy score, disposition + reason (policy.py)
  history     earlier review rounds (second chance)

Writers: render_seam.py (trigger..gate), review.py (review). Never raises.
  .venv/bin/python pipeline/decision.py CLIP.mp4      # print it
"""
import json, os, sys, time


def path_of(clip):
    return os.path.splitext(clip)[0] + ".decision.json"


def read(clip):
    try:
        return json.load(open(path_of(clip), encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _merge(a, b):
    out = dict(a)
    for k, v in b.items():
        out[k] = _merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def update(clip, part):
    """Deep-merge `part` into the clip's record (atomic write). Returns the record."""
    try:
        rec = _merge(read(clip), part)
        rec["clip"], rec["updated"] = os.path.abspath(clip), time.time()
        p = path_of(clip)
        tmp = p + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(rec, fh, ensure_ascii=False, indent=1, default=str)
        os.replace(tmp, p)
        return rec
    except Exception as e:
        print(f"decision record failed ({e})", flush=True)
        return {}


def compact_boundary(sel):
    """The boundary decision without bulky fields, candidates sorted best first."""
    if not sel:
        return {}
    keep = ("name", "raw", "window", "score", "verdict", "flags", "adjust", "payoffs", "est_len", "setup_s",
            "dead_frac", "features", "same_as")
    cands = [{k: c.get(k) for k in keep if c.get(k) is not None} for c in sel.get("candidates") or []]
    return {**{k: sel.get(k) for k in ("selected", "window", "score", "rationale", "fallback", "cap", "extended",
                                         "anchor", "moment", "payoff", "late_payoffs", "reaction_floor", "keep_until")
               if k in sel},
            "candidates": sorted(cands, key=lambda c: -(c.get("score") or 0))}


def add_review(clip, review):
    """Store the latest review section; the previous one moves to history (second chance / owner note rounds)."""
    rec = read(clip)
    hist = rec.get("history") or []
    if rec.get("review"):
        hist = (hist + [rec["review"]])[-5:]
    rec["review"], rec["history"] = review, hist
    try:
        p = path_of(clip)
        rec["clip"], rec["updated"] = os.path.abspath(clip), time.time()
        with open(p + ".tmp", "w", encoding="utf-8") as fh:
            json.dump(rec, fh, ensure_ascii=False, indent=1, default=str)
        os.replace(p + ".tmp", p)
    except Exception as e:
        print(f"decision record (review) failed ({e})", flush=True)
    return rec


if __name__ == "__main__":
    print(json.dumps(read(sys.argv[1]), indent=1, ensure_ascii=False))
