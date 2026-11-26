"""Legal/compliance tests (25 Nov audit): default-deny rights gate, disclosure, cutscene/spoiler manual hold.

  .venv/bin/python pipeline/test_rights.py        # exit 0 = all pass (no model calls, no network)
"""
import json, os, sys, tempfile
from datetime import date

TMP = tempfile.mkdtemp(prefix="rights_test_")
os.environ["RIGHTS_CONFIG"] = os.path.join(TMP, "rights.json")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rights  # noqa: E402
import decision  # noqa: E402
import moment  # noqa: E402

FAILS = []
TODAY = date(2026, 11, 25)


def check(name, ok, detail=""):
    print(f"{'PASS' if ok else 'FAIL'}  {name}{('  ' + detail) if detail else ''}", flush=True)
    if not ok:
        FAILS.append(name)


def rec(**kw):
    r = {"id": "r1", "streamer": "kaicenat", "basis": "licence", "evidence": "https://example.com/permission",
         "valid_from": "2026-11-01", "valid_until": "2026-11-30", "platforms": ["youtube", "tiktok"],
         "territories": ["DE"], "commercial": True, "approver": "owner", "reviewed_at": "2026-11-20"}
    r.update(kw)
    return r


def cfg(*records, **kw):
    return {"enforce": True, "territory": "DE", "records": list(records), **kw}


def chk(c, streamer="kaicenat", platform="youtube", game="GTA 6"):
    return rights.check(streamer, platform, game, now=TODAY, cfg=c)


# ---------------------------------------------------------------- rights records
check("no records -> deny", not chk(cfg())["ok"])
check("missing config file -> deny", not rights.check("kaicenat", "youtube", cfg=rights.load(os.path.join(TMP, "nope.json")))["ok"])
r = chk(cfg(rec()))
check("valid licence -> allow, record id returned", r["ok"] and r["record"] == "r1", r["reason"])
check("other streamer -> deny", not chk(cfg(rec()), streamer="xqc")["ok"])
check("@handle / yt: prefix normalised", chk(cfg(rec(streamer="@KaiCenat")))["ok"])
check("platform not in record -> deny", not chk(cfg(rec()), platform="instagram")["ok"])
check("expired -> deny", not chk(cfg(rec(valid_until="2026-11-24")))["ok"])
check("not yet valid -> deny", not chk(cfg(rec(valid_from="2026-11-26")))["ok"])
check("territory mismatch -> deny", not chk(cfg(rec(territories=["US"])))["ok"])
check("territory * -> allow", chk(cfg(rec(territories=["*"])))["ok"])
check("no commercial use on monetized platform -> deny", not chk(cfg(rec(commercial=False)))["ok"])
check("non-monetized platform without commercial -> allow",
      chk(cfg(rec(commercial=False), monetized_platforms=["content_rewards"]))["ok"])
check("missing approver -> deny (malformed)", not chk(cfg(rec(approver="")))["ok"])
check("missing evidence -> deny (malformed)", not chk(cfg(rec(evidence="")))["ok"])
check("bad date -> deny (malformed)", not chk(cfg(rec(valid_until="end of month")))["ok"])
check("uncompilable games_allowed regex -> deny (malformed), not a crash",
      not chk(cfg(rec(games_allowed="gta ?(6")))["ok"])
check("uncompilable games_denied regex -> deny (malformed), not a crash",
      not chk(cfg(rec(games_denied="[")))["ok"])
check("campaign without campaign_id -> deny", not chk(cfg(rec(basis="campaign")))["ok"])
check("game allow-list miss -> deny", not chk(cfg(rec(games_allowed="gta ?6")), game="Minecraft")["ok"])
check("unknown game with allow-list -> deny", not chk(cfg(rec(games_allowed="gta ?6")), game="")["ok"])
check("game allow-list hit -> allow", chk(cfg(rec(games_allowed="gta ?6")))["ok"])
check("game deny-list -> deny", not chk(cfg(rec(games_denied="gta")))["ok"])
ar = rec(basis="accepted_risk", platforms=["youtube", "content_rewards"], commercial=False)
check("accepted_risk off by default -> deny", not chk(cfg(ar))["ok"])
check("accepted_risk on -> allow", chk(cfg(ar, allow_accepted_risk=True))["ok"])
check("accepted_risk never covers Content Rewards",
      not chk(cfg(ar, allow_accepted_risk=True), platform="content_rewards")["ok"])
camp = rec(basis="campaign", campaign_id="abc", platforms=["content_rewards", "tiktok"])
r = chk(cfg(camp), platform="content_rewards")
check("campaign record -> allow + ad disclosure forced", r["ok"] and r["disclosure"].get("ad") is True)
check("enforce false -> explicit bypass with reason", chk(cfg(enforce=False))["ok"])

# ---------------------------------------------------------------- disclosure
d = rights.disclose("Kai crashes the jet\n#gta6", {"disclosure": {"ad": True, "hashtags": ["sponsored"], "cta": "Link in bio"}})
check("ad label first", d.startswith("#ad #Werbung"), repr(d[:30]))
check("required hashtag + CTA appended", "#sponsored" in d and d.rstrip().endswith("Link in bio"))
check("no duplicate labels", rights.disclose("#ad #Werbung hi", {"disclosure": {"ad": True}}).count("#ad") == 1)
check("no disclosure -> unchanged", rights.disclose("hi", {"disclosure": {}}) == "hi")

# ---------------------------------------------------------------- cutscene / spoiler manual hold
def clip(name, gate=None, title="Kai crashes a jet into the pier", txt="TITLE: x\nGAME: GTA 6\n"):
    f = os.path.join(TMP, name + ".mp4")
    open(f, "w").close()
    open(os.path.splitext(f)[0] + ".txt", "w").write(txt)
    decision.update(f, {"gate": gate or {}, "metadata": {"title": title}})
    return f


rights.CONFIG = os.environ["RIGHTS_CONFIG"]
json.dump(cfg(rec(valid_from="2020-01-01", valid_until="2099-12-31", territories=["*"])), open(rights.CONFIG, "w"))
ok_clip = clip("gameplay", {"cutscene": False, "kind": "crash_fail"})
check("gameplay clip with valid record -> publisher allows", rights.gate(ok_clip, "youtube", "kaicenat")["ok"])
check("audit trail: matched record stored in decision JSON",
      decision.read(ok_clip).get("rights", {}).get("youtube", {}).get("record") == "r1")
cs = clip("cutscene", {"cutscene": True, "streamer_caused": False, "kind": "cutscene"})
g = rights.gate(cs, "youtube", "kaicenat")
check("non-creator cutscene -> blocked even with a valid record", not g["ok"] and g.get("content_hold"), g["reason"])
check("streamer-caused cutscene -> allowed", rights.gate(clip("cs2", {"cutscene": True, "streamer_caused": True}),
                                                         "youtube", "kaicenat")["ok"])
sp = clip("spoiler", {"kind": "story"}, title="Kai reacts to the GTA 6 ending")
check("suspected spoiler in title -> blocked", not rights.gate(sp, "youtube", "kaicenat")["ok"])
sp2 = clip("spoiler2", {}, txt="TITLE: Kai's final mission twist\nGAME: GTA 6\n")
check("suspected spoiler in sidecar -> blocked", not rights.gate(sp2, "tiktok", "kaicenat")["ok"])
decision.update(cs, {"content_hold": {"cleared_by": "owner", "cleared_at": 1}})
check("owner clearance lifts the content hold", rights.gate(cs, "youtube", "kaicenat")["ok"])
check("clearance does not replace the rights record", not rights.gate(cs, "instagram", "kaicenat")["ok"])

d = moment.judge({"score": 9, "cutscene": True, "why": "a scripted scene the chat laughs at", "verdict": "CLIP"})
check("moment gate marks non-creator cutscene as hold (not just a cap)", d.get("hold") == "cutscene")
d = moment.judge({"score": 9, "cutscene": True, "streamer_caused": True, "why": "he shoots everyone mid-scene"})
check("moment gate: creator-caused cutscene not held", not d.get("hold"))

# ---------------------------------------------------------------- review gate: approve -> hold
import review  # noqa: E402
APPROVE = {"disposition": "approve", "reason": "fine", "score": 8}
d = review.rights_hold({"file": ok_clip, "channel": "kaicenat"}, ok_clip, dict(APPROVE))
check("review: valid record + gameplay stays approve", d["disposition"] == "approve", d.get("reason", ""))
d = review.rights_hold({"file": ok_clip, "channel": "xqc"}, ok_clip, dict(APPROVE))
check("review: no record -> hold", d["disposition"] == "hold" and "rights record" in d["reason"], d["reason"])
cs3 = clip("cutscene3", {"cutscene": True, "streamer_caused": False})
d = review.rights_hold({"file": cs3, "channel": "kaicenat"}, cs3, dict(APPROVE))
check("review: cutscene -> hold", d["disposition"] == "hold" and "cutscene" in d["reason"], d["reason"])
d = review.rights_hold({"file": cs3, "channel": "kaicenat"}, cs3, {"disposition": "reject", "reason": "nsfw"})
check("review: reject stays reject", d["disposition"] == "reject")
check("review: rights per platform stored in decision JSON", set(decision.read(cs3).get("rights", {})) == set(rights.PLATFORMS))

# ---------------------------------------------------------------- gate_safe: fail closed, never raise
_orig_gate = rights.gate
rights.gate = lambda *a, **k: (_ for _ in ()).throw(RuntimeError("boom"))  # simulate a broken check
check("gate_safe: a broken check fails closed instead of raising the service",
      not rights.gate_safe("x.mp4", "youtube", "kaicenat")["ok"])
rights.gate = _orig_gate

print(f"\n{len(FAILS)} failed" if FAILS else "\nall passed")
sys.exit(1 if FAILS else 0)
