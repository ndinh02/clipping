"""Focused tests for the 20 Nov audit: boundary selection, metadata grounding, reviewer severity policy, safe learning.

  .venv/bin/python pipeline/test_clip_decisions.py        # exit 0 = all pass (no model calls, no network)

Synthetic inputs only (10 Hz audio envelopes + word timings), so the tests are fast and deterministic.
Real-footage checks live in pipeline/replay_eval.py.
"""
import json, os, sys, tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import boundary  # noqa: E402
import grounding  # noqa: E402
import policy  # noqa: E402

FAILS = []


def check(name, ok, detail=""):
    print(f"{'PASS' if ok else 'FAIL'}  {name}{('  ' + detail) if detail else ''}", flush=True)
    if not ok:
        FAILS.append(name)


# ---------------------------------------------------------------- synthetic stream

def env_of(length, peaks, base=0.01):
    """10 Hz RMS envelope: quiet talking + loud spans [(t0, t1, level)]."""
    n = int(length * 10)
    rng = np.random.default_rng(0)
    e = base * (1 + 0.2 * rng.random(n))
    for t0, t1, lvl in peaks:
        e[int(t0 * 10): int(t1 * 10)] = lvl
    return e


def words_of(sentences):
    """[(t_start, "words of one sentence.")] -> word dicts, 0.3 s per word."""
    out = []
    for t, text in sentences:
        for i, w in enumerate(text.split()):
            out.append({"s": t + i * 0.3, "e": t + i * 0.3 + 0.25, "w": w})
    return out


CFG = {"presets": {"short": {"pre": 20, "post": 45}, "normal": {"pre": 40, "post": 75},
                   "extended": {"pre": 60, "post": 120}}}


def test_boundary():
    # 1. late payoff: spike at 70 (moment 66), the real payoff (a second scream) at 100, reaction until ~106
    L = 190.0
    env = env_of(L, [(65, 68, 0.3), (100, 106, 0.35)])
    words = words_of([(20, "okay we are going to rob the bank right now."), (40, "watch this I got this."),
                      (64, "oh no no no."), (80, "wait wait he is still behind me."),
                      (99, "NO WAY he crashed into the police."), (108, "bro that is crazy.")])
    d = boundary.select(words, env, L, anchor=70, moment=66, floor=72, cfg=CFG)
    lo, hi = d["window"]
    check("late payoff (second peak at 100 s) is inside the chosen clip", hi >= 106, f"{lo:.1f}-{hi:.1f} {d['selected']}")
    check("clip does not end mid-sentence", not boundary.mid_sentence(hi, words), f"end {hi:.1f}")
    check("clip starts on a sentence start, with setup before the moment", lo <= 66 - 8 and
          not boundary.mid_sentence(lo, words), f"start {lo:.1f}")
    check("every candidate is logged with a score + verdict",
          all("score" in c and c.get("verdict") for c in d["candidates"]) and len(d["candidates"]) >= 3,
          ", ".join(f"{c['name']}={c['score']}" for c in d["candidates"]))
    tight = next((c for c in d["candidates"] if c["name"] == "tight"), None)
    check("the old fixed window's raw end (moment+12) would have cut the late payoff; the refined pick holds it",
          tight is not None and tight["raw"][1] < 100 <= hi, f"tight raw end {tight['raw'][1] if tight else '?'}")

    # 2. raw end lands mid-sentence -> refined to the sentence end
    L = 120.0
    env = env_of(L, [(48, 50, 0.3)])
    words = words_of([(30, "so I told him to go left."), (49, "AH what was that."),
                      (62, "and then the whole car just flipped over the bridge and we died.")])
    c = boundary.refine("t", 30, 63.0, {"cfg": {**boundary.clipcfg.get("boundary"), **CFG}, "words": words,
                                         "db": boundary.db_curve(env), "length": L, "payoff": 49.0,
                                         "base": -40.0, "floor": 55.0, "late": []})
    check("raw end mid-sentence is moved to the sentence end", c["window"][1] >= 62 + 13 * 0.3,
          f"end {c['window'][1]:.1f}; {c['adjust']}")

    # 3. ends during an active (loud) reaction -> runs on until it calms
    env = env_of(L, [(48, 50, 0.3), (55, 70, 0.25)])
    c = boundary.refine("t", 30, 60.0, {"cfg": {**boundary.clipcfg.get("boundary"), **CFG}, "words": [],
                                         "db": boundary.db_curve(env), "length": L, "payoff": 49.0,
                                         "base": float(np.median(boundary.db_curve(env)[:300])), "floor": 55.0,
                                         "late": []})
    check("end during a loud reaction is extended until it calms", c["window"][1] >= 70, f"end {c['window'][1]:.1f}")

    # 4. replay cue right before the end
    words = words_of([(30, "here we go."), (49, "WHAT."), (57, "chat run it back run it back.")])
    c = boundary.refine("t", 30, 59.0, {"cfg": {**boundary.clipcfg.get("boundary"), **CFG}, "words": words,
                                         "db": boundary.db_curve(env_of(L, [(48, 50, 0.3)])), "length": L,
                                         "payoff": 49.0, "base": -40.0, "floor": 55.0, "late": []})
    check("replay cue near the end extends the clip over the replay", c["window"][1] >= 57 + 9, f"{c['adjust']}")

    # 5. simple moment, no late payoff: no padding to 3 minutes, fallback is longer than the winner
    L = 190.0
    env = env_of(L, [(66, 69, 0.3)])
    words = words_of([(50, "let me try this jump."), (60, "okay full speed."), (67, "NOOO."), (72, "I am so bad at this."),
                      (150, "anyway lets go to the store.")])
    d = boundary.select(words, env, L, anchor=70, moment=67, floor=75, cfg=CFG)
    lo, hi = d["window"]
    check("simple moment: chosen clip ends after the reaction but is not padded to the extended window",
          75 <= hi <= 130, f"{lo:.1f}-{hi:.1f} ({d['selected']}, est {next(c['est_len'] for c in d['candidates'] if c['verdict']=='won')}s)")
    fb = d.get("fallback")
    check("a safer/longer fallback window is kept", bool(fb) and fb["window"][1] > hi, f"fallback {fb}")
    check("decision has a human-readable rationale", "setup" in d["rationale"] and "payoff" in d["rationale"],
          d["rationale"][:120])


# ---------------------------------------------------------------- grounding

CUT = words_of([(0.5, "okay I am the best driver in this city."), (6, "watch this."), (9, "oh no the cops are here."),
                (14, "why is he shooting at me.")])
SCAN = ("GAME: city street at night. Events: a police car chases him and he crashes into a pole. "
        "TIMELINE: 0s: driving a red car | 9s: police car behind him | 15s: car hits a pole")


def violations(rep, kind):
    return [v for v in rep["violations"] if v["kind"] == kind]


def test_grounding():
    good = {"title": 'Kai Cenat: "I am the best driver in this city" 😭 GTA 6', "banner": "he swears he can drive",
            "caption": "kai vs the cops in gta 6 😭 who wins?", "pin": "rate his driving 1-10"}
    r = grounding.check(good, CUT, "kaicenat", "Grand Theft Auto VI", SCAN)
    check("grounded text passes (quote in the cut, cops seen + said)", r["ok"], json.dumps(r["violations"])[:200])
    check("claim words map to timestamped evidence", r["coverage"] >= 0.5 and any(
        e.get("t") is not None for c in r["claims"] for e in c.get("evidence") or []), f"coverage {r['coverage']}")

    r = grounding.check({"title": "xQc crashes into the police 😭 GTA 6"}, CUT, "kaicenat", "Grand Theft Auto VI", SCAN)
    check("mismatch: wrong subject (another streamer's name)", bool(violations(r, "wrong_subject")), str(r["violations"])[:160])

    r = grounding.check({"title": "Kai Cenat rage quits Minecraft 😭"}, CUT, "kaicenat", "Grand Theft Auto VI", SCAN)
    check("mismatch: wrong game", bool(violations(r, "wrong_game")), str(r["violations"])[:160])

    r = grounding.check({"title": "Kai Cenat gets arrested in GTA 6 😭"}, CUT, "kaicenat", "Grand Theft Auto VI", SCAN)
    check("mismatch: implied outcome not shown (arrested)", bool(violations(r, "implied_outcome")), str(r["violations"])[:160])
    r = grounding.check({"banner": "he drove fine until this happened"}, CUT, "kaicenat", "Grand Theft Auto VI", SCAN)
    check("mismatch: teaser payoff ('until this happened')", bool(violations(r, "implied_outcome")))

    r = grounding.check({"title": 'Kai Cenat: "nobody can catch me" 😭'}, CUT, "kaicenat", "Grand Theft Auto VI", SCAN)
    check("mismatch: quote not in the final cut", bool(violations(r, "quote_not_in_cut")), str(r["violations"])[:160])

    trimmed = words_of([(-40, "we need to find the helicopter before the heist."), (-30, "nobody can catch me.")])
    r = grounding.check({"title": 'Kai Cenat: "nobody can catch me" 😭', "caption": "the helicopter heist went wrong 😭"},
                        CUT, "kaicenat", "Grand Theft Auto VI", SCAN, trimmed_words=trimmed)
    kinds = [(v["field"], v["claim"]) for v in violations(r, "trimmed_footage")]
    check("mismatch: title/caption based on footage that was trimmed out", any(f == "title" for f, _ in kinds)
          and any(c.startswith("helicopter") for _, c in kinds), str(kinds))

    r = grounding.check({"title": "Kai Cenat crashes after 3 cops chase him 😭"}, CUT, "kaicenat", "Grand Theft Auto VI",
                        SCAN, translations={"de": {"title": "Kai Cenat crasht nach 5 Polizisten 😭"}})
    check("mismatch: translated title with different facts (numbers)", bool(violations(r, "translation_mismatch")))

    fb = {f: grounding.fallback(f, "kaicenat", "Grand Theft Auto VI", CUT, "best driver") for f in grounding.FIELDS}
    r = grounding.check(fb, CUT, "kaicenat", "Grand Theft Auto VI", SCAN)
    check("simple fallback text is itself grounded", r["ok"], f"{fb['title']!r} {r['violations']}")


# ---------------------------------------------------------------- policy

def F(sev, cat, at="12.0s", ev="the car hits the pole at 12 s and the clip ends", issue="problem"):
    return {"severity": sev, "category": cat, "at": at, "evidence": ev, "issue": issue}


def V(ok, q=7, findings=(), reason="x"):
    return {"verdict": "PASS" if ok else "FAIL", "pass": ok, "quality": q, "reason": reason, "findings": list(findings)}


TECH = {"black_s": 0.0, "longest_freeze_s": 0.0, "resolution": "1080,1920", "mean_volume_db": -20}


def test_policy():
    cfg = dict(policy.clipcfg.get("review"))
    d = policy.decide({"visual": V(True), "text": V(True), "sense": V(True)}, TECH, cfg=cfg)
    check("3 clean PASS -> approve", d["disposition"] == "approve", d["reason"])

    d = policy.decide({"visual": V(False, 2, [{"severity": "PREFERENCE", "category": "nsfw", "at": "",
                                              "evidence": "", "issue": "topless dancer"}]),
                       "text": V(True), "sense": V(True)}, TECH, cfg=cfg)
    check("safety (nsfw) from ONE reviewer, even mislabeled + no timestamp -> reject",
          d["disposition"] == "reject" and "nsfw" in d["reason"], d["reason"])

    d = policy.decide({"visual": V(True), "text": V(True),
                       "sense": V(False, 4, [{"severity": "BLOCKER", "category": "humor", "at": "", "evidence": "",
                                              "issue": "not funny"}])}, TECH, cfg=cfg)
    sev = [f["severity"] for f in d["findings"]]
    check("'not funny' (subjective, no evidence) is PREFERENCE, never a veto", sev == ["PREFERENCE"]
          and d["disposition"] in ("approve", "hold"), f"{sev} -> {d['disposition']}")
    check("split decision waits for the owner while auto_post_split is off",
          d["disposition"] == "hold" and d["policy_approved"], d["reason"][:120])
    d2 = policy.decide({"visual": V(True), "text": V(True), "sense": V(False, 4, [F("PREFERENCE", "humor")])},
                       TECH, cfg={**cfg, "auto_post_split": True})
    check("... and is approved when auto_post_split is on", d2["disposition"] == "approve", d2["reason"][:100])

    d = policy.decide({"visual": V(False, 5, [F("BLOCKER", "black_frozen", issue="black screen for 5 s")]),
                       "text": V(True), "sense": V(True)}, TECH, cfg=cfg)
    check("black/frozen claim that ffmpeg contradicts is downgraded (no reject)",
          d["disposition"] != "reject" and d["findings"][0]["severity"] == "FIXABLE", d["reason"][:120])
    black = {**TECH, "black_s": 6.0}
    d = policy.decide({"visual": V(False, 3, [F("BLOCKER", "black_frozen", issue="black 4-10s")]),
                       "text": V(True), "sense": V(True)}, black, cfg=cfg)
    check("verified black footage -> targeted repair (recut)", d["disposition"] == "repair" and "recut" in d["fixes"],
          d["reason"][:100])
    d = policy.decide({"visual": V(False, 3, [F("BLOCKER", "black_frozen", issue="black 4-10s")]),
                       "text": V(True), "sense": V(True)}, black, repaired=True, cfg=cfg)
    check("verified blocker still there after the repair -> reject", d["disposition"] == "reject", d["reason"][:100])

    d = policy.decide({"visual": V(True), "text": V(True),
                       "sense": V(False, 5, [F("FIXABLE", "cut_boundary", "38.5s", "ends on 'and then he' before the crash",
                                               "ends before the payoff")])}, TECH, cfg=cfg)
    check("payoff cut off -> repair with the longer fallback window", d["disposition"] == "repair"
          and d["fixes"] == ["fallback"], str(d["fixes"]))
    d = policy.decide({"visual": V(True), "text": V(True),
                       "sense": V(False, 5, [F("FIXABLE", "cut_boundary", "38.5s", "ends on 'and then he'",
                                               "ends before the payoff")])}, TECH, repaired=True, cfg=cfg)
    check("fixable still there after the repair -> hold (owner decides, nothing deleted)", d["disposition"] == "hold")

    d = policy.decide({"visual": V(True), "text": V(False, 5, [F("BLOCKER", "metadata_contradiction", "TITLE",
                                                                  "title says helicopter", "no helicopter")]),
                       "sense": V(True)}, TECH, cfg=cfg)
    check("single unverified metadata complaint -> FIXABLE retitle", d["disposition"] == "repair"
          and d["fixes"] == ["retitle"] and d["counts"]["blocker"] == 0, str(d["counts"]))
    g = {"bad_fields": ["title"], "violations": [{"field": "title", "kind": "quote_not_in_cut", "claim": "x",
                                                   "detail": "quote is not in the final cut"}]}
    d = policy.decide({"visual": V(True), "text": V(True), "sense": V(True)}, TECH, grounding=g, cfg=cfg)
    check("grounding violation = verified metadata BLOCKER -> retitle repair", d["disposition"] == "repair"
          and d["counts"]["blocker"] >= 1 and "retitle" in d["fixes"], d["reason"][:100])

    d = policy.decide({"visual": V(True, 4), "text": V(False, 3, [F("PREFERENCE", "worth_posting")]),
                       "sense": V(False, 3, [F("PREFERENCE", "humor")])}, TECH, cfg=cfg)
    check("weak but safe (preference only, 1 PASS, low quality) -> hold, not reject", d["disposition"] == "hold",
          d["reason"][:100])

    d = policy.decide({"visual": V(False, 5, [{"severity": "FIXABLE", "category": "layout", "at": "",
                                              "evidence": "", "issue": "weak"}]), "text": V(True), "sense": V(True)},
                      TECH, cfg=cfg)
    check("finding without timestamp/evidence is invalid feedback (PREFERENCE)",
          d["findings"][0]["severity"] == "PREFERENCE" and d["findings"][0]["valid"] is False, d["findings"][0]["note"])

    d = policy.decide({"visual": {"verdict": "FAIL", "pass": False, "error": True, "reason": "reviewer error: timeout"},
                       "text": V(True), "sense": V(True)}, TECH, cfg=cfg)
    check("reviewer error is not a verdict (retry, fail-closed for posting)", d["disposition"] == "error")

    # legacy reasons map to severities
    for reason, want in [("NSFW: topless woman at 12s", "BLOCKER"), ("The transcript ends mid-sentence ('And you')", "FIXABLE"),
                         ("not funny", "PREFERENCE"), ("Bottom half is too dark to read the gameplay", "PREFERENCE")]:
        check(f"legacy reason -> {want}: {reason[:40]}", policy.legacy_category(reason)[1] == want,
              str(policy.legacy_category(reason)))


# ---------------------------------------------------------------- safe learning

def test_learning():
    import learn, clipcfg
    tmp = tempfile.mkdtemp(prefix="learn_test_")
    saved = (learn.NEW_RULES, learn.RULES_MD, learn.SKILL, learn.REJ_LOG, clipcfg.get)
    learn.NEW_RULES, learn.RULES_MD = os.path.join(tmp, "rules.json"), os.path.join(tmp, "REJ.md")
    learn.SKILL, learn.REJ_LOG = os.path.join(tmp, "SKILL.md"), os.path.join(tmp, "rej.jsonl")
    try:
        st = {"rules": [], "pending": [], "proposals": []}
        p = learn.propose(st, "CUT: never end the clip before the crash payoff lands on screen", "test", [])
        json.dump(st, open(learn.NEW_RULES, "w"))
        pref = {"file": "/x/kaicenat/1.mp4", "disposition": "hold",
                "findings": [{"severity": "PREFERENCE", "issue": "the crash payoff is not funny", "evidence": ""}]}
        for i in range(6):
            learn.observe({**pref, "file": f"/x/s{i}/{i}.mp4"})
        p = learn._new_rules()["proposals"][0]
        check("subjective (PREFERENCE) rejections never support a rule", p["support"] == 0 and p["status"] == "proposed")
        hard = {"disposition": "reject", "findings": [{"severity": "FIXABLE", "issue": "clip ends before the crash payoff",
                                                       "evidence": "38s ends on driving, crash payoff after"}]}
        for i in range(6):
            learn.observe({**hard, "file": f"/x/streamer{i % 3}/{i}.mp4"})
        p = learn._new_rules()["proposals"][0]
        check("FIXABLE evidence counts as support, but nothing is enabled while auto_enable is off",
              p["support"] == 6 and p["status"] == "proposed", f"support {p['support']} status {p['status']}")
        check("a proposal is NOT injected into prompts", "never end the clip" not in learn.rules_text())
        base = saved[4]
        clipcfg.get = lambda s: {**base(s), "auto_enable": True} if s == "learning" else base(s)
        learn.observe({**hard, "file": "/x/streamer9/x.mp4"})
        p = learn._new_rules()["proposals"][0]
        check("with auto_enable + enough support across streamers it is enabled", p["status"] == "enabled",
              p.get("why", ""))
        check("an enabled rule reaches the prompts", "never end the clip" in learn.rules_text())
        learn.log_rejections({"file": "/x/a.mp4", "ts": 1, "findings": [
            {"reviewer": "sense", "severity": "PREFERENCE", "issue": "not funny at all", "evidence": ""}]})
        check("preference findings do not rank in the rejection stats", not learn.stats())
    finally:
        learn.NEW_RULES, learn.RULES_MD, learn.SKILL, learn.REJ_LOG, clipcfg.get = saved


if __name__ == "__main__":
    for t in (test_boundary, test_grounding, test_policy, test_learning):
        print(f"\n== {t.__name__}")
        t()
    print("\nALL PASS" if not FAILS else f"\n{len(FAILS)} FAILED: {FAILS}")
    sys.exit(1 if FAILS else 0)
