#!/usr/bin/env python3
"""Rejection learner: every reviewer FAIL becomes a rule the next render and the next review obey.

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
     "thong/bikini close-ups. Words, innuendo, jokes and music are allowed.",
     "visual reviewer + overflow title filter"),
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
     "Every clip needs visible GTA 6 gameplay; talk-only or capture-card-off clips are not posted.", "review"),
    ("garbled_text", r"garbled|gibberish|junk|whisper|\*laughs\*|\[music\]",
     "CAPTIONS: drop words with foreign-script or broken characters and whisper sound tags; if the speech is "
     "unclear, do not caption it.", "render_seam.transcribe filter"),
    ("translation", r"translat|chinese|german|left in english|\bde\b text",
     "TRANSLATIONS: DE = full natural German (no English left, no Chinese characters); a shorter simple line "
     "beats a broken long one.", "render_seam.translation_ok"),
    ("thumbnail", r"thumbnail.{0,60}(blur|soft|dark|tint|smear|no face|cut-off|empty)",
     "THUMBNAIL quality is never a reason to reject (owner, 18 Nov 23:25): a blurred top half or a menu in the "
     "cover is fine; improve it in thumbs.py, but PASS the clip.", "thumbs.py (not a gate)"),
    ("incoherent_scenes", r"jumps? (between|from|to)|unrelated|multiple .{0,20}scenes|doesn.t match the gameplay",
     "ONE SCENE: the clip must be one continuous situation; no jumps between unrelated scenes, streamers or games.",
     "meta CUT prompt"),
    ("spoiler", r"spoiler", "No GTA 6 story spoilers (mission endings, deaths, final twist).", "review"),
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
    """[(reviewer, reason, classes)] for every real FAIL in one review record."""
    out = []
    for kind, v in (rec.get("verdicts") or {}).items():
        if v.get("pass") or v.get("error") or v.get("skipped") or not v.get("reason"):  # skipped = not run (cost)
            continue
        out.append((kind, v["reason"], classify(v["reason"])))
    return out


def log_rejections(rec):
    rows = [{"ts": rec.get("ts", time.time()), "file": os.path.relpath(rec["file"], ROOT) if rec.get("file") else "",
             "reviewer": k, "reason": r, "classes": c} for k, r, c in fails(rec)]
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
    prompt = ("Our GTA 6 Shorts review gate rejected clips for these reasons, which no existing rule covers:\n"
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
    if rule and rule.upper() != "NONE" and not _dupe(rule, st["rules"]):
        st["rules"].append({"rule": rule, "ts": time.time(), "from": reasons[-3:], "model": backend})
        st["rules"] = st["rules"][-MAX_NEW:]
        print(f"learn: new rule via {backend}: {rule}", flush=True)
    json.dump(st, open(NEW_RULES, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return rule


def _dupe(rule, rules):
    w = set(re.findall(r"[a-z]{4,}", rule.lower()))
    return any(len(w & set(re.findall(r"[a-z]{4,}", r["rule"].lower()))) >= max(4, 0.6 * len(w)) for r in rules)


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
    if st["rules"]:
        lines += ["", "## New rules distilled from unusual rejections"]
        lines += [f"- [NEW {datetime.fromtimestamp(r['ts']):%d %b %H:%M}] {r['rule']}" for r in st["rules"]]
    lines += ["", "## Latest evidence (not read by the prompts)"]
    lines += [f"  {k}: \"{s[k]['last'][:200]}\"" for k, _, _, _ in ranked]
    if "other" in s:
        lines.append(f"  other ({s['other']['n']}x, waiting to be distilled): \"{s['other']['last'][:200]}\"")
    os.makedirs(os.path.dirname(RULES_MD), exist_ok=True)
    _atomic(RULES_MD, "\n".join(lines) + "\n")

    skill = ["---", "name: clip-quality",
             "description: Live rules learned from the 3-agent review gate's rejections of GTA 6 Shorts clips. Use "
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
    skill += ["", "## Context gate: understand the moment BEFORE rendering (owner, 18 Nov 23:40)",
              "55 of the first 56 clips were rejected because we clipped whatever chat spammed and the blind title "
              "writer guessed what happened. Now `pipeline/moment.py` (Claude Haiku + 10 frames, dense around the beat, "
              "+ the whole transcript and chat) must state SETUP, BEAT and WHY a stranger would laugh/react before "
              "render_seam renders anything.",
              "- No concrete WHY, beat not visible or said, mostly menus, nudity, or score < 6 → SKIP (render_seam exit 3, "
              "output/youtube/skipped.jsonl). Near misses (score 4-5) get a second look with frames around the beat.",
              "- NOT moments: chat spamming CAP/L/W/directions/emotes, donations, inside jokes, calm driving, menus, a "
              "payoff that happens after the window or off-screen.",
              "- Moments: contrast (says X → the opposite happens), absurd game behaviour, self-caused fails, big "
              "overreactions, a punchline delivered inside the window. Self-explaining beats need no mission lore.",
              "- The brief is ground truth for TITLE/BANNER/CAPTION/PIN and the cut; reviewers see it as the editor's "
              "unverified claim and the sense reviewer must name the joke itself.",
              "- Off switch: MOMENT_GATE=0; bar: MOMENT_MIN (default 6); model: MOMENT_MODEL (haiku).",
              "", "## Second chance + post-mortem (owner, 18 Nov 23:50)",
              "- Second chance (review.py): a FAIL gets ONE repair + re-review: retitle, captions, no-cam layout, and "
              "now RECUT (menu / no payoff / incoherent → a model picks the coherent part of the kept cut, "
              "`render_seam.py --rerender-kit KIT --trim A,B`). Still FAIL → rejected, deleted after 3 min.",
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
              "only, judged by the visual reviewer; words, jokes and music are allowed).",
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
        other = [r["reason"] for r in rows if r["classes"] == ["other"]]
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


# ---------- cheap prechecks (no model call) ----------

NSFW_WORDS = re.compile(
    r"\b(strip ?club|stripper|strippers|lap ?dance|pole ?danc\w*|topless|naked|nude|nudes|nudity|porn\w*|titties|"
    r"boobs|tits|sex|sexy time|hooker|prostitut\w*|stripclub|nackt|nutte)\b", re.I)


def nsfw_text(*texts):
    """First NSFW word in transcript/upload text, else None (owner rule: skip all NSFW)."""
    for t in texts:
        m = NSFW_WORDS.search(t or "")
        if m:
            return m.group(0)
    return None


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
        st["pending"] = (st["pending"] + [r["reason"] for r in rows if r["classes"] == ["other"]])[-20:]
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
    else:
        for k, v in sorted(stats().items(), key=lambda x: -x[1]["n"]):
            print(f"{v['n']:4d}  {k:18s} {v['last'][:110]}")


if __name__ == "__main__":
    main()
