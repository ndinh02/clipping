#!/usr/bin/env python3
"""Rejection learner: reviewer BLOCKER/FIXABLE findings become evidence and rule PROPOSALS (20 Nov audit).

SAFE LEARNING (owner audit 20 Nov): a run of subjective rejections must not make the pipeline progressively more
conservative. So:
  - only BLOCKER / FIXABLE findings (policy.py) count in the rejection stats and REJECTIONS.md ranking;
    PREFERENCE findings ("not funny", taste) are logged but never ranked, never distilled
  - a distilled rule (or a post-mortem rule) is a PROPOSAL with its evidence, NOT injected into any prompt
  - every later review is observed: a proposal gains SUPPORT when a BLOCKER/FIXABLE finding on another clip matches it,
    and COUNTER-evidence when a clip it would have flagged was approved; it is enabled only by the owner
    (`learn.py enable ID`) or, with learning.auto_enable, when support >= min_support across >= min_streamers
    streamers and counter-rate <= max_counter_rate (config/clipping.json)
  - safety rules (slurs, self-harm, nudity) stay enabled
  .venv/bin/python pipeline/learn.py proposals | enable ID | disable ID | migrate

(Original design below; "rule" now means "enabled rule".)
Rejection learner: every reviewer FAIL becomes a rule the next render and the next review obey.

  .venv/bin/python pipeline/learn.py rebuild     # re-learn from the whole review history (output/youtube/review.jsonl)
  .venv/bin/python pipeline/learn.py status      # rule counts
  .venv/bin/python pipeline/learn.py classify "reason text"

The loop (runs inside review.py, no Claude session needed):
  review.py FAIL -> learn.on_reject(rec)
     1. each FAIL reason is classified into a known failure class (regex, free) and logged to
        output/youtube/rejections.jsonl
     2. research/REJECTIONS.md is regenerated: one "- " rule per failure class seen, ranked by how often the
        reviewers rejected for it, with the latest real reason as evidence
     3. reasons that fit no class are distilled into a NEW rule by the cheap LLM (llm.py, z.ai GLM first),
        at most once per 10 min, max 12 such rules (oldest dropped) -> output/youtube/learned_rules.json
     4. the project skill .claude/skills/clip-quality/SKILL.md is regenerated from the same rules, so any Claude
        session (and the hourly shorts-learning-loop) sees the current lessons
  render_seam.learned() reads LEARNED.md + REJECTIONS.md into the title/cut prompt, and review.py's reviewers
  read the same text, so the next clip is made and judged with the new lesson within one loop.
"""
import json, os, re, sys, time
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
STATE = os.path.join(ROOT, "output", "youtube")
REVIEW_LOG = os.path.join(STATE, "review.jsonl")
REJ_LOG = os.path.join(STATE, "rejections.jsonl")
NEW_RULES = os.path.join(STATE, "learned_rules.json")
RULES_MD = os.path.join(ROOT, "research", "REJECTIONS.md")
SKILL = os.path.join(ROOT, ".claude", "skills", "clip-quality", "SKILL.md")
MAX_NEW = 12
DISTILL_EVERY = 600

# (key, pattern on the lowercased reason, rule for the renderer + reviewers, where the fix lives)
CLASSES = [
    ("nsfw", r"^nsfw|strip.?club|lap.?dance|topless|naked|nude|thong|sex scene",
     "NSFW (VISUAL only): never clip gameplay showing strip clubs, pole/lap dances, sex or bed scenes, nudity or "
     "thong/bikini close-ups. Words, innuendo and jokes are allowed (copyrighted songs are their own class).",
     "visual reviewer + overflow title filter"),
    ("copyright_music", r"copyright_music|copyrighted (music|song)|content id|music claim",
     "COPYRIGHTED MUSIC (24 Nov, Content ID blocked 3 Shorts worldwide): a recognizable song (in-game radio, the "
     "streamer's music) under most of the clip gets it blocked when the clip is long. Keep clips <= 58 s and cut away "
     "from stretches where a song with vocals plays; the song may be audible for ~20 s at most.",
     "review.py rules + render_seam cap_segments (tail cut) + policy.py copyright_music"),
    ("profanity_text", r"profanity_text|unmasked swear|swear in (the )?(title|banner|thumbnail)",
     "SWEARS IN TEXT (24 Nov, a Short went 18+): never write fuck/shit/bitch unmasked in the TITLE, BANNER or "
     "thumbnail; mask as f**k (profanity.clean_text does it at render/upload).",
     "profanity.py (banner, thumbnail, upload text)"),
    ("title_mismatch",
     r"(title|banner|caption|headline|pin|text)\b.{0,90}(promis|claim|describ|says|about|match|not (shown|in|visible)"
     r"|never (appear|show|confirm)|isn.t shown|off-screen|fits none|opposite|invent|made.up|fabricat|not confirm"
     r"|(neither|nor) .{0,60}confirm)",
     "TITLE/BANNER/CAPTION/PIN: events (crashes, chases, fights, glitches) are proven by the FRAMES; the transcript "
     "need not mention them (streamers react or talk about something else while it happens). The words only matter "
     "for quotes and when they contradict the claim. Never invent an event the frames don't show; if unsure, "
     "describe the streamer's reaction.", "review.py retitle repair + meta prompt"),
    ("no_payoff",
     r"no (clear |visible |coherent )?payoff|ends? (before|mid|unresolved|on (a|the) (blur|end|menu|autosave))"
     r"|mid-sentence|no setup|without (the )?setup|unresolved|never reaches",
     "CUT: start where the setup begins and end only after the payoff lands on a finished sentence; never end on a "
     "menu, autosave or blur.", "meta CUT prompt / post.json"),
    ("layout",
     r"facecam|no face|face is not|tiny (corner|sliver)|top half (is )?(blur|black|chat)|layout|extreme close-up",
     "LAYOUT: the top half must show the streamer's face in most frames; if no facecam is found, do not post the "
     "clip in the stacked style (blurred fill with no face = reject).",
     "render_seam face gate (facecam.check_cam: 2x corner search, YuNet, skip < 4/8) + review.py layout precheck"),
    ("menu_screen",
     r"pause|map[- ]menu|map screen|menu|loading|logo|title screen|autosave|no signal|photo.?mode",
     "GAMEPLAY: the bottom half must be live gameplay; cut out pause/map/settings menus, logo or title screens, "
     "loading and 'NO SIGNAL' screens, and never pick a moment that is mostly menus.", "meta CUT prompt"),
    ("no_gameplay", r"no gta 6 gameplay|no gameplay|gameplay (is )?(missing|tiny)",
     "Game streams need visible gameplay; talk-only or capture-card-off clips are not posted. Non-game streams "
     "(Just Chatting, IRL) need the real scene on screen, never a black or 'be right back' screen.", "review"),
    ("garbled_text", r"garbled|gibberish|junk|whisper|\*laughs\*|\[music\]",
     "CAPTIONS: drop words with foreign-script or broken characters and whisper sound tags; if the speech is "
     "unclear, do not caption it.", "render_seam.transcribe filter"),
    ("translation", r"translat|chinese|german|left in english|\bde\b text",
     "TRANSLATIONS: DE = full natural German (no English left, no Chinese characters); a shorter simple line "
     "beats a broken long one.", "render_seam.translation_ok"),
    ("dark_night", r"^(?!.*thumbnail).*(\bdark|near-black|nearly black|almost black|\bdim\b|low.light|poorly lit)",
     "DARK IS FINE (owner, 20 Nov): night driving, dim or tinted low-light gameplay/IRL footage is normal and never a reason "
     "to reject; only real black video counts (ffmpeg black_s > 3 s).", "review.py soften_dark (not a gate)"),
    ("thumbnail", r"thumbnail.{0,60}(blur|soft|dark|tint|smear|no face|cut-off|empty)",
     "THUMBNAIL quality is never a reason to reject (owner, 18 Nov 23:25): a blurred top half or a menu in the "
     "cover is fine; improve it in thumbs.py, but PASS the clip.", "thumbs.py (not a gate)"),
    ("incoherent_scenes", r"jumps? (between|from|to)|unrelated|multiple .{0,20}scenes|doesn.t match the gameplay",
     "ONE SCENE: the clip must be one continuous situation; no jumps between unrelated scenes, streamers or games.",
     "meta CUT prompt"),
    ("spoiler", r"spoiler", "No game story spoilers (mission endings, deaths, final twist).", "review"),
]


def classify(reason):
    r = (reason or "").lower()
    if r.startswith("reviewer error"):
        return []
    return [k for k, pat, _, _ in CLASSES if re.search(pat, r)] or ["other"]


def _rows(path):
    try:
        return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
    except OSError:
        return []


def _new_rules():
    try:
        return json.load(open(NEW_RULES, encoding="utf-8"))
    except (OSError, ValueError):
        return {"rules": [], "last": 0, "pending": []}


def fails(rec):
    """[(reviewer, reason, classes, severity)] for every real FAIL in one review record. With policy findings
    (rec["findings"]) the severity is the verified one; old records get policy.legacy_category's severity."""
    out = []
    fs = rec.get("findings")
    if fs:
        for f in fs:
            if f.get("severity") in ("ERROR",) or f.get("reviewer") == "grounding":
                continue
            reason = f"{f.get('issue') or ''} {('(at ' + f['at'] + ')') if f.get('at') else ''}".strip()
            out.append((f.get("reviewer", "?"), reason or f.get("evidence", ""), classify(reason or f.get("evidence", "")),
                        f.get("severity", "PREFERENCE")))
        return out
    for kind, v in (rec.get("verdicts") or {}).items():
        if v.get("pass") or v.get("error") or v.get("skipped") or not v.get("reason"):  # skipped = not run (cost)
            continue
        try:
            import policy
            sev = policy.legacy_category(v["reason"])[1]
        except Exception:
            sev = "FIXABLE"
        out.append((kind, v["reason"], classify(v["reason"]), sev))
    return out


def log_rejections(rec):
    rows = [{"ts": rec.get("ts", time.time()), "file": os.path.relpath(rec["file"], ROOT) if rec.get("file") else "",
             "reviewer": k, "reason": r, "classes": c, "severity": sev} for k, r, c, sev in fails(rec)]
    if rows:
        os.makedirs(STATE, exist_ok=True)
        with open(REJ_LOG, "a", encoding="utf-8") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return rows


def stats():
    """{class: {"n": clips rejected for it, "last": latest reason, "ts": latest time}} over the whole log."""
    seen, out = set(), {}
    for row in _rows(REJ_LOG):
        if row.get("severity") == "PREFERENCE":
            continue  # taste never ranks a rule up (safe learning, 20 Nov)
        for c in row["classes"]:
            key = (row["file"], c, int(row["ts"]))
            s = out.setdefault(c, {"n": 0, "last": "", "ts": 0})
            if key not in seen:  # two reviewers failing one clip for one cause = one rejection
                seen.add(key)
                s["n"] += 1
            if row["ts"] >= s["ts"]:
                s.update(last=row["reason"], ts=row["ts"])
    return out


def distill(force=False):
    """Reasons no class explains -> at most one new rule per call, via the cheap LLM. Rate-limited."""
    st = _new_rules()
    if not st["pending"] or (not force and time.time() - st.get("last", 0) < DISTILL_EVERY):
        return None
    reasons = st["pending"][-8:]
    known = "\n".join(f"- {r}" for _, _, r, _ in CLASSES) + "\n" + "\n".join(f"- {r['rule']}" for r in st["rules"])
    prompt = ("Our livestream Shorts review gate rejected clips for these reasons, which no existing rule covers:\n"
              + "\n".join(f"* {r}" for r in reasons) +
              f"\n\nExisting rules:\n{known}\n\n"
              "Write ONE new rule that would have prevented the most common of these rejections next time, for the "
              "editor who cuts clips and writes titles. Concrete and checkable, max 30 words, plain English. If an "
              "existing rule already covers them, reply exactly NONE.\nReply with only the rule or NONE.")
    st["last"] = time.time()
    try:
        sys.path.insert(0, HERE)
        from llm import ask
        out, backend = ask(prompt, 90, ok=lambda o: bool((o or "").strip()))
    except Exception as e:
        print(f"learn: distill failed ({e})", flush=True)
        json.dump(st, open(NEW_RULES, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        return None
    rule = " ".join((out or "").strip().lstrip("-* ").split())[:240]
    st["pending"] = []
    if rule and rule.upper() != "NONE" and not _dupe(rule, st["rules"] + st.setdefault("proposals", [])):
        propose(st, rule, "distill", [{"reason": r} for r in reasons[-5:]], backend)
        print(f"learn: new rule PROPOSAL via {backend} (not active until enabled): {rule}", flush=True)
    json.dump(st, open(NEW_RULES, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return rule


# ---------- proposals (safe learning, 20 Nov audit) ----------
SAFETY_RULE = re.compile(r"slur|n-word|self.?harm|kill(ing)? (him|her)self|nudity|naked|doxx|personal info", re.I)
_KW_STOP = set("""reject clips clip must never always the and that with this from when before after into only
should what which their there them they any every frame frames final rule stream streams streamer""".split())


def _kw(text):
    return {w for w in re.findall(r"[a-z]{5,}", (text or "").lower()) if w not in _KW_STOP}


def propose(st, rule, origin, evidence, model=""):
    """Add a rule proposal (status proposed) with its evidence. Returns the proposal."""
    ps = st.setdefault("proposals", [])
    pid = f"p{int(time.time())}{len(ps):02d}"
    p = {"id": pid, "rule": rule, "origin": origin, "status": "proposed", "ts": time.time(), "model": model,
         "evidence": evidence[:8], "support": 0, "counter": 0, "streamers": [], "seen": []}
    ps.append(p)
    return p


def _streamer_of(f):
    parts = (f or "").split(os.sep)
    return parts[-2].lower() if len(parts) >= 2 else ""


def observe(rec):
    """Called by review.py for EVERY review: measure open proposals against this clip. A BLOCKER/FIXABLE finding
    sharing >= 2 keywords with a proposal = support; an approved/held-for-approval clip whose findings or transcript
    would have triggered it = counter-evidence. Auto-enables only when learning.auto_enable allows. Never raises."""
    try:
        import clipcfg
        cfg = clipcfg.get("learning")
        st = _new_rules()
        ps = [p for p in st.get("proposals", []) if p.get("status") == "proposed"]
        if not ps:
            return
        f = rec.get("file", "")
        fs = rec.get("findings") or []
        hard = " ".join(f"{x.get('issue', '')} {x.get('evidence', '')}" for x in fs
                        if x.get("severity") in ("BLOCKER", "FIXABLE"))
        soft = " ".join(f"{x.get('issue', '')} {x.get('evidence', '')}" for x in fs if x.get("severity") == "PREFERENCE")
        good = rec.get("disposition") == "approve" or (rec.get("policy") or {}).get("policy_approved")
        changed = False
        for p in ps:
            if f in p["seen"]:
                continue
            kw = _kw(p["rule"])
            if len(kw & _kw(hard)) >= 2:
                p["support"] += 1
                s_ = _streamer_of(f)
                if s_ and s_ not in p["streamers"]:
                    p["streamers"].append(s_)
            elif good and len(kw & _kw(soft)) >= 2:
                p["counter"] += 1
            else:
                continue
            p["seen"] = (p["seen"] + [f])[-200:]
            changed = True
            n = p["support"] + p["counter"]
            if (cfg.get("auto_enable") and p["support"] >= cfg.get("min_support", 5)
                    and len(p["streamers"]) >= cfg.get("min_streamers", 3)
                    and p["counter"] / max(1, n) <= cfg.get("max_counter_rate", 0.25)):
                _enable(st, p, "auto: " + f"support {p['support']}, counter {p['counter']}, {len(p['streamers'])} streamers")
        if changed:
            json.dump(st, open(NEW_RULES, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            write_rules()
    except Exception as e:
        print(f"learn: observe failed ({e})", flush=True)


def _enable(st, p, why):
    p["status"], p["enabled"], p["why"] = "enabled", time.time(), why
    if p.get("origin") == "postmortem":
        try:
            with open(os.path.join(ROOT, "research", "POSTMORTEM.md"), "a", encoding="utf-8") as fh:
                fh.write(f"- {p['rule']}\n")
        except OSError:
            pass
    else:
        st["rules"] = (st["rules"] + [{"rule": p["rule"], "ts": time.time(), "from": [e.get("reason", "") for e in
                                                                                  p.get("evidence", [])][:3],
                                       "model": p.get("model", ""), "proposal": p["id"]}])[-MAX_NEW:]


def set_status(pid, on):
    st = _new_rules()
    p = next((x for x in st.get("proposals", []) if x["id"] == pid), None)
    if not p:
        return f"no proposal {pid}"
    if on:
        _enable(st, p, "owner")
    else:
        p["status"] = "rejected"
        st["rules"] = [r for r in st["rules"] if r.get("proposal") != pid and r["rule"] != p["rule"]]
    json.dump(st, open(NEW_RULES, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    write_rules()
    return f"{pid} -> {p['status']}"


def migrate():
    """One-time (20 Nov audit): the auto-rules that were active without evidence review become proposals; safety
    rules stay enabled. Post-mortem rules (research/POSTMORTEM.md) too. Backups live in backups/2026-11-20-audit/."""
    st = _new_rules()
    if st.get("migrated"):
        return "already migrated"
    keep, moved = [], 0
    for r in st["rules"]:
        if SAFETY_RULE.search(r["rule"]):
            keep.append(r)
        else:
            propose(st, r["rule"], "distill (was active before 20 Nov)", [{"reason": x} for x in r.get("from", [])],
                    r.get("model", ""))
            moved += 1
    st["rules"] = keep
    pm = os.path.join(ROOT, "research", "POSTMORTEM.md")
    try:
        lines = open(pm, encoding="utf-8").read().splitlines()
        head = [l for l in lines if not l.startswith("- ")]
        for l in lines:
            if l.startswith("- "):
                if SAFETY_RULE.search(l):
                    head.append(l)
                else:
                    propose(st, l[2:].strip(), "postmortem", [{"reason": "post-mortem batch before 20 Nov"}])
                    moved += 1
        _atomic(pm, "\n".join(head) + "\n")
    except OSError:
        pass
    st["migrated"] = time.time()
    json.dump(st, open(NEW_RULES, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    write_rules()
    return f"moved {moved} rules to proposals, kept {len(keep)} safety rules active"


def _dupe(rule, rules):
    w = set(re.findall(r"[a-z]{4,}", rule.lower()))
    return any(len(w & set(re.findall(r"[a-z]{4,}", r["rule"].lower()))) >= max(4, 0.6 * len(w)) for r in rules)


# Facts from YouTube Studio, not from reviewer FAILs: always in REJECTIONS.md + the skill (24 Nov 2026).
PLATFORM = [
    "COPYRIGHTED MUSIC: Content ID BLOCKED 3 Shorts worldwide and 1 in some countries (Drake 'Hold On, We're Going "
    "Home' UMG, Depeche Mode 'People Are People' SME, Rupa 'Aaj Shanibar' Merlin, Gorillaz 'DARE' WMG): songs from the "
    "GTA 6 in-game radio or the streamer's music. Studio: 'claimed content exceeds the length limits'. Every global "
    "block was a 1:33-1:42 clip with 37-99 s of the song; a 0:28 clip with 21 s was only blocked in some territories. "
    "Reviewers: a recognizable song under most of the clip = copyright_music, BLOCKER over 60 s, FIXABLE (recut) "
    "otherwise. Not claims: the streamer singing/freestyling himself, game sound effects.",
    "SWEARS IN TEXT: 8qzMq_mIXyc ('I wouldn't fuck with an electrician') went 18+ (YouTube Community Guidelines age "
    "restriction): 'FUCK' was in the title, the burned-in banner AND the thumbnail. Unmasked strong swears in "
    "TITLE/BANNER/THUMBNAIL = FIXABLE profanity_text; masked 'f**k' is fine; spoken swearing stays fine.",
    "LENGTH: keep Shorts <= 58 s. Over 60 s they got ~0 views AND carried every music block.",
]
PLATFORM_CODE = [
    "Code: profanity.py masks swears in the banner (render_seam.build_ass), thumbnail (thumbs.clean_title) and upload "
    "text (publish.build_meta); render_seam.cap_segments now cuts the TAIL too, so the boundary cap (58 s) really holds; "
    "policy.py copyright_music / profanity_text categories (repair recut / captions).",
    "Code: musicdetect.py (PANNs MobileNetV1 AudioSet tagger, pipeline/models/panns/) gives the reviewers music spans; "
    "a > 60 s clip with music under >= half of it is an automatic copyright_music BLOCKER (recut). It also fires on "
    "instrumental game score, so for shorter clips it is evidence only. repost.py rescue/delete handles blocked uploads.",
]


def write_rules():
    """Regenerate research/REJECTIONS.md and the clip-quality skill from the rejection log."""
    s, st = stats(), _new_rules()
    ranked = sorted(((k, p, r, fix) for k, p, r, fix in CLASSES if k in s), key=lambda x: -s[x[0]]["n"])
    now = datetime.now().strftime("%d %b %H:%M")
    total = len({(r["file"], int(r["ts"])) for r in _rows(REJ_LOG)})
    lines = [f"# Rules learned from reviewer rejections (auto, regenerated on every FAIL; {now})",
             "<!-- Written by pipeline/learn.py. Read by render_seam.py (titles/cuts) and all 3 reviewers. "
             "Do not hand-edit: change CLASSES in learn.py or LEARNED.md instead. -->", "",
             f"## Most common rejections first ({total} rejected reviews so far)"]
    for k, _, rule, _ in ranked:
        lines.append(f"- [REJECTED {s[k]['n']}x] {rule}")
    lines += ["", "## YouTube notices (platform facts, always active; YouTube Studio 24 Nov)"] + [f"- {x}" for x in PLATFORM]
    if st["rules"]:
        lines += ["", "## New rules distilled from unusual rejections"]
        lines += [f"- [NEW {datetime.fromtimestamp(r['ts']):%d %b %H:%M}] {r['rule']}" for r in st["rules"]]
    props = [p for p in st.get("proposals", []) if p.get("status") == "proposed"]
    if props:
        lines += ["", "## Rule proposals (NOT active; enable with `learn.py enable ID` once the evidence holds)"]
        lines += [f"  * {p['id']} [{p['origin']}] support {p['support']} / counter {p['counter']} / "
                  f"{len(p['streamers'])} streamers: {p['rule'][:200]}" for p in props[-20:]]
    lines += ["", "## Latest evidence (not read by the prompts)"]
    lines += [f"  {k}: \"{s[k]['last'][:200]}\"" for k, _, _, _ in ranked]
    if "other" in s:
        lines.append(f"  other ({s['other']['n']}x, waiting to be distilled): \"{s['other']['last'][:200]}\"")
    os.makedirs(os.path.dirname(RULES_MD), exist_ok=True)
    _atomic(RULES_MD, "\n".join(lines) + "\n")

    skill = ["---", "name: clip-quality",
             "description: Live rules learned from the 3-agent review gate's rejections of livestream Shorts clips (any game or stream). Use "
             "when cutting clips, writing titles/banners/captions/pins, judging a clip, or tuning render_seam.py / "
             "review.py / facecam.py.", "---", "",
             "# Clip quality: what the reviewers keep rejecting",
             f"Auto-generated by `pipeline/learn.py` after every rejection (last update {now}; {total} rejected "
             "reviews). Ranked by frequency. The same rules are injected into the render prompt and all reviewers via "
             "`research/REJECTIONS.md`.", "", "## Rules"]
    for i, (k, _, rule, fix) in enumerate(ranked, 1):
        skill.append(f"{i}. **{k}** ({s[k]['n']}x): {rule}  \n   Fix lives in: {fix}.  \n"
                     f"   Latest: \"{s[k]['last'][:160]}\"")
    for r in st["rules"]:
        skill.append(f"- (new) {r['rule']}")
    skill += ["", "## YouTube claims + restrictions (Studio notices, 24 Nov; WORKFLOW.md, research/POSTMORTEM-LOG.md)"]
    skill += [f"- {x}" for x in PLATFORM] + [f"- {x}" for x in PLATFORM_CODE]
    skill += ["", "## Context gate: understand the moment BEFORE rendering (owner, 18 Nov 23:40)",
              "55 of the first 56 clips were rejected because we clipped whatever chat spammed and the blind title "
              "writer guessed what happened. Now `pipeline/moment.py` (Claude Haiku + 10 frames, dense around the beat, "
              "+ the whole transcript and chat) must state SETUP, BEAT and WHY a stranger would laugh/react before "
              "render_seam renders anything.",
              "- 20 Nov audit: the gate RANKS, it no longer vetoes on taste. Only nudity, mostly menus or score < "
              "moment.hard_min (4) SKIP (render_seam exit 3, output/youtube/skipped.jsonl); vague WHY / beat not visible "
              "are recorded as `soft` concerns and the clip still renders.",
              "- NOT moments: chat spamming CAP/L/W/directions/emotes, donations, inside jokes, calm driving, menus, a "
              "payoff that happens after the window or off-screen.",
              "- Moments: contrast (says X → the opposite happens), absurd game behaviour, self-caused fails, big "
              "overreactions, a punchline delivered inside the window. Self-explaining beats need no mission lore.",
              "- The brief is ground truth for TITLE/BANNER/CAPTION/PIN and the cut; reviewers see it as the editor's "
              "unverified claim and the sense reviewer must name the joke itself.",
              "- Off switch: MOMENT_GATE=0; bar: config/clipping.json moment.hard_min (env MOMENT_MIN overrides); "
              "model: MOMENT_MODEL (haiku).",
              "", "## Boundaries, grounding, severity policy (20 Nov audit, WORKFLOW.md §2c)",
              "- A spike is an anchor: boundary.py scores short/normal/extended/brief/editor/tight windows on setup, "
              "payoff, reaction, continuity, clean end; never ends mid-sentence, mid-reaction or before a late payoff.",
              "- grounding.py: every title/banner/caption/pin claim must map to a timestamped transcript word or frame "
              "line of the FINAL cut; violations get a simple true fallback line.",
              "- policy.py: BLOCKER (safety, broken render, wrong captions, black/frozen, text contradiction) rejects "
              "after verification/repair; FIXABLE gets one repair then HOLD; PREFERENCE never vetoes. Findings need a "
              "timestamp/field + evidence.",
              "- Learning: only BLOCKER/FIXABLE findings rank rules; new rules are proposals until enabled.",
              "", "## Second chance + post-mortem (owner, 18 Nov 23:50)",
              "- Second chance (review.py): a FAIL gets ONE repair + re-review: retitle, captions, no-cam layout, and "
              "now RECUT (menu / no payoff / incoherent → a model picks the coherent part of the kept cut, "
              "`render_seam.py --rerender-kit KIT --trim A,B`; since 20 Nov also the boundary FALLBACK window from "
              "the kit's source). Verified BLOCKER after it → rejected, deleted after 3 min; FIXABLE left → hold.",
              "- Post-mortem (`pipeline/postmortem.py`): every 10 final rejections (or 6 in a row) Claude Sonnet reads "
              "ALL reviewer verdicts of the batch (both review rounds) + gate skips, names root causes per stage "
              "(RECORD SELECT CUT EDIT CAPTIONS TITLE THUMB FACECAM) and applies bounded changes: max 8 rules in "
              "research/POSTMORTEM.md (injected everywhere), post.json pre/game/talk, tuning.json moment_min 5-8 and "
              "6 h streamer pauses. Code fixes are only noted in research/POSTMORTEM-LOG.md.",
              "- `postmortem.py status | run [--force] [--dry-run]`; knobs POSTMORTEM_EVERY / POSTMORTEM_STREAK.",
              "", "## Code fixes from the first post-mortem (19 Nov 00:00, research/POSTMORTEM-LOG.md)",
              "- FACE GATE (`facecam.check_cam`, run by render_seam before transcription): checks the cam on 8 frames of "
              "the window with a 2x-upscaled YuNet face detector (`pipeline/models/yunet.onnx`, Haar + profile fallback): "
              "given box → box cached per streamer (`output/live/facecam_cache.json`) → corner search (bottom-right/left "
              "first, then top). A mid-frame box is double-checked against the corners (in-game TV faces). No face in "
              ">= 4/8 → SKIP, exit 3 (`no_face` in skipped.jsonl) instead of the blurred no-cam fill that never passed. "
              "The found box is upscaled into the top half of the stack. Off switch: FACE_GATE=0. CLI: "
              "`facecam.py --check VIDEO [STREAMER] [T0 T1]`.",
              "- EDGE TRIM (`render_seam.clean_edges`, after drop_black): drops LEADING/TRAILING gameplay that is "
              "near-black (mean luma < 12, letterbox + facecam masked), blurred (sharpness < 25 % of the clip median) or "
              "a frozen flat menu, never past the moment, then re-snaps the end to the last finished sentence. Less "
              "than 10 s clean around the moment → SKIP, exit 3 (`dark_or_menu`). Off switch: EDGE_TRIM=0.",
              "- TITLER (`pipeline/titler.py`, 19 Nov): TITLE/BANNER/CAPTION/PIN are written LAST, after the cut, from "
              "12 frames of the final cut + the cut's own transcript (+ brief, Twitch/VOD context, the blind draft, chat "
              "as slang only), anchored on one named main_event, then claim-checked by titlecheck.verify on the same "
              "cut-only evidence. review.py retitle() uses the same writer (+ what the reviewer saw + the reject reason). "
              "Report in CLIP.review.json meta.titler / meta.draft. Off switch: TITLER=0. Dry run: `titler.py CLIP.mp4`.",
              "- THUMBNAILS (`thumbs.vet`): candidate frames that are dark, blurred or a frozen menu are dropped; frames "
              "with a visible face and on the payoff (red-flash beat or moment from CLIP.review.json, + 4 s) win. "
              "Thumbnail text = the verified TITLE minus ' - streamer' (BANNER only if no TITLE).",
              "", "## Reviewers must see the END of the clip (owner, 19 Nov 13:27)",
              "- Clips are never cut mid-moment: the payoff is usually in the LAST seconds. A title naming an event "
              "there (e.g. 'then walks off') is not invented just because a reviewer didn't see it.",
              "- Root cause (IShowSpeed 111446 killed): (1) the contact sheet sampled 0..11/12 of the clip, so the last "
              "~3 s were never shown; (2) the free words-first sense pass has NO frames, yet failed on 'frames don't "
              "confirm'; (3) 'TITLE invents …' classified as `other` = unfixable, so visual review + retitle were skipped "
              "and the clip was deleted.",
              "- Fixes in code: `review.contact_sheet` samples 12 points from 0.3 s to 0.3 s before the end of CONTENT "
              "(CLIP.review.json `dur`, the end card excluded); in the words-first pass a 'not visible / not shown / "
              "frames' complaint never kills a clip (`blind()`), and the prompt says no frames were seen yet; "
              "`title_mismatch` now also matches invent / made up / fabricated / neither … confirm, so it goes to retitle.",
              "- Rule: never FAIL a title for an event 'not visible' unless frames up to the last content second were "
              "checked; a title complaint is fixable (retitle), never a reason to delete.",
              "", "## How the loop works",
              "- review.py FAIL → `learn.on_reject()` → classify → rejections.jsonl → REJECTIONS.md + this skill.",
              "- Unknown reasons → LLM distils one new rule (max 1 per 10 min, keeps 12).",
              "- Title-only failures are repaired once: review.py re-runs titler.py on the clip's cut with what the "
              "visual reviewer saw + the reject reason, rebuilds the thumbnail and re-reviews.",
              "- Cheap prechecks in review.py fail clips before any model call: no face + blurred top half (NSFW is visual "
              "only, judged by the visual reviewer; words and jokes are allowed). Copyrighted songs (copyright_music) and "
              "unmasked swears in title/banner/thumbnail (profanity_text) are reviewer findings since 24 Nov.",
              "- When a class keeps growing, fix it in code (column 'Fix lives in'), not only in the prompt.",
              "- `.venv/bin/python pipeline/learn.py rebuild` relearns from the whole review history."]
    os.makedirs(os.path.dirname(SKILL), exist_ok=True)
    _atomic(SKILL, "\n".join(skill) + "\n")


def _atomic(path, text):
    tmp = path + ".tmp"
    open(tmp, "w", encoding="utf-8").write(text)
    os.replace(tmp, path)


def on_reject(rec):
    """Called by review.py for every rejected review. Never raises."""
    try:
        rows = log_rejections(rec)
        other = [r["reason"] for r in rows if r["classes"] == ["other"] and r.get("severity") != "PREFERENCE"]
        if other:
            st = _new_rules()
            st["pending"] = (st["pending"] + other)[-20:]
            json.dump(st, open(NEW_RULES, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            distill()
        write_rules()
        return rows
    except Exception as e:
        print(f"learn: on_reject failed ({e})", flush=True)
        return []


def rules_text(limit=1800):
    try:
        txt = "\n".join(l for l in open(RULES_MD, encoding="utf-8").read().splitlines() if l.startswith("- "))
    except OSError:
        return ""
    return (f"Rules learned from clips our reviewers REJECTED (most frequent first, obey them):\n{txt[:limit]}\n"
            if txt else "")


# ---------- CLI ----------

def rebuild():
    if os.path.exists(REJ_LOG):
        os.replace(REJ_LOG, REJ_LOG + ".bak")
    st = _new_rules()
    st["pending"] = []
    json.dump(st, open(NEW_RULES, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    latest = {}
    for rec in _rows(REVIEW_LOG):
        if not rec.get("passed"):
            latest[(rec["file"], int(rec["ts"]))] = rec
    n = 0
    for rec in latest.values():
        rows = log_rejections(rec)
        n += len(rows)
        st = _new_rules()
        st["pending"] = (st["pending"] + [r["reason"] for r in rows if r["classes"] == ["other"]
                                          and r.get("severity") != "PREFERENCE"])[-20:]
        json.dump(st, open(NEW_RULES, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    distill(force=True)
    write_rules()
    print(f"relearned from {len(latest)} rejected reviews, {n} FAIL reasons -> {os.path.relpath(RULES_MD, ROOT)}")


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "rebuild":
        rebuild()
    elif cmd == "classify":
        print(classify(" ".join(sys.argv[2:])))
    elif cmd == "distill":
        print(distill(force=True))
    elif cmd == "migrate":
        print(migrate())
    elif cmd in ("enable", "disable"):
        print(set_status(sys.argv[2], cmd == "enable"))
    elif cmd == "proposals":
        for p in _new_rules().get("proposals", []):
            print(f"{p['id']}  {p['status']:<9} support {p['support']:>2} counter {p['counter']:>2} "
                  f"streamers {len(p['streamers'])}  [{p['origin']}] {p['rule'][:120]}")
    else:
        for k, v in sorted(stats().items(), key=lambda x: -x[1]["n"]):
            print(f"{v['n']:4d}  {k:18s} {v['last'][:110]}")


if __name__ == "__main__":
    main()
