#!/usr/bin/env python3
"""3-agent review gate: a clip is posted hands-free only when all three reviewers approve it.

  .venv/bin/python pipeline/review.py watch            # loop: review every new clip, approve the 3/3 ones (run overnight)
  .venv/bin/python pipeline/review.py once [--limit 3] # review what is waiting now, then stop
  .venv/bin/python pipeline/review.py clip <clip.mp4>  # review one clip (re-reviews it), print the verdicts
  .venv/bin/python pipeline/review.py status           # last verdicts
  .venv/bin/python pipeline/review.py gate on|off      # on: publish.py auto/sleep mode only posts 3/3 clips

Reviewers (each answers PASS or FAIL plus ONE reason; every reviewer FAILS nudity/sexual content and any clip that
does not make coherent sense from start to finish; a FAIL also removes the clip from every approved.txt):
  1. VISUAL  - contact sheet of 12 frames + thumbnail + ffmpeg checks (black/frozen video, silence):
               layout (face on top, gameplay below, nothing blurred/broken), captions readable and not cut off,
               no menus/loading screens/AFK, end card, nothing that gets a Short removed.
  2. TEXT    - transcript, burned-in caption words, TITLE / CAPTION / BANNER / PIN / TAGS:
               spelling, misheard names, title <= 70 chars, matches what happens, no spoilers, no slurs.
  3. SENSE   - does the clip make sense to a stranger and is it worth posting: funny, rage bait, something big
               happened, chat going crazy, story moment, clean start/end.
Visual runs first and also describes what happens, so SENSE judges the real clip, not just the title.

A 3/3 clip is appended to output/youtube/approved.txt, so the running publish.py watchers post it at the normal pace and caps.
Fail-closed: any error, timeout or unreadable reply counts as a FAIL (retried once on the next loop).
SECOND CHANCE (18 Nov 23:30): a FAIL whose reasons are ALL fixable gets the reviewers' feedback applied once, then one
re-review: wrong title/banner -> retitle from what was seen; facecam crop wrong -> re-render gameplay-only from the clip's
.kit; garbled captions -> re-render without the quoted junk words + low-confidence whisper words. NSFW, no payoff, menus, incoherent scenes, spoilers, no gameplay need other footage: no second chance.
State: output/youtube/review.jsonl. Work files: output/review/<clip>/.
Models: env REVIEW_VISUAL_MODEL (default sonnet, needs images -> Claude CLI), text + sense via llm.py
(Claude Haiku). Set REVIEW_ALL_CLAUDE=1 to run text + sense on Claude Sonnet too.
"""
import argparse, glob, hashlib, json, os, re, shutil, subprocess, sys, time, threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import publish as P  # noqa: E402  (clip list, accounts, sidecars)
import llm  # noqa: E402
import topic  # noqa: E402
import learn  # noqa: E402  (BLOCKER/FIXABLE rejections -> evidence log + rule PROPOSALS, see learn.py)
import policy  # noqa: E402  (severity-tagged findings -> approve / repair / hold / reject)
import decision  # noqa: E402  (per-clip decision record CLIP.decision.json)
import rights  # noqa: E402  (default-deny rights gate + cutscene/spoiler manual hold)
import clipcfg  # noqa: E402

STATE = os.path.join(ROOT, "output", "youtube")
LOG = os.path.join(STATE, "review.jsonl")
GATE = os.path.join(STATE, "review_gate.txt")
WORK = os.path.join(ROOT, "output", "review")
VISUAL_MODEL = os.environ.get("REVIEW_VISUAL_MODEL", "haiku")  # cost cut 18 Nov: was sonnet (~3x the price)
_lock = threading.Lock()


def log(*a):
    print(datetime.now().strftime("%H:%M:%S"), "[review]", *a, flush=True)


# ---------- state ----------

def reviews():
    out = {}
    for r in P.read_jsonl(LOG):
        out[r["file"]] = r
    return out


def save(rec):
    with _lock, open(LOG, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")


def gate_on():
    return os.path.exists(GATE) and open(GATE).read().strip() == "on"


def passed(f):
    """Used by publish.py: True if this clip got 3/3."""
    r = reviews().get(f)
    return bool(r and r.get("passed"))


# ---------- inputs ----------

def sh(cmd, timeout=120):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def duration(f):
    try:
        return float(sh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]).stdout)
    except ValueError:
        return 0.0


def tech_checks(f, dur):
    """ffmpeg facts the model can't see on a contact sheet."""
    r = sh(["ffmpeg", "-hide_banner", "-i", f, "-vf", "blackdetect=d=0.5:pix_th=0.08,freezedetect=n=0.003:d=2.5",
            "-af", "volumedetect,silencedetect=n=-45dB:d=2.5", "-f", "null", "-"], timeout=180).stderr
    black = sum(float(x) for x in re.findall(r"black_duration:([\d.]+)", r))
    freezes = [float(x) for x in re.findall(r"freeze_duration: ([\d.]+)", r)]
    silences = [float(x) for x in re.findall(r"silence_duration: ([\d.]+)", r)]
    mean = re.search(r"mean_volume: ([-\d.]+) dB", r)
    v = sh(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
            "-of", "csv=p=0", f]).stdout.strip()
    return {"duration_s": round(dur, 1), "resolution": v, "black_s": round(black, 1),
            "frozen_s": round(sum(freezes), 1), "longest_freeze_s": round(max(freezes, default=0), 1),
            "silent_s": round(sum(silences), 1), "mean_volume_db": float(mean.group(1)) if mean else None}


def top_face(f, dur, n=8):
    """Layout precheck (learned from 'top half is blurred background, no face' rejections): frames with a face in the
    top half + median sharpness of the top half. Measured 18 Nov: good stacks 44-1208 sharp; the broken no-facecam blur fill was 11
    (its 3/8 'faces' were game characters, so the face count alone is not enough)."""
    import cv2, numpy as np
    from facecam import CASCADE, faces_2x
    hits, sharp = 0, []
    end = max(1.0, dur - 3.0)  # skip the end card
    for i in range(n):
        t = 0.5 + (end - 0.5) * i / max(1, n - 1)
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", f, "-frames:v", "1", "-f", "image2pipe",
                              "-vcodec", "png", "-"], capture_output=True, timeout=60).stdout
        img = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR) if raw else None
        if img is None:
            continue
        top_bgr = img[: img.shape[0] // 2]
        top = cv2.cvtColor(top_bgr, cv2.COLOR_BGR2GRAY)
        sharp.append(cv2.Laplacian(cv2.resize(top, (540, 480)), cv2.CV_64F).var())
        if faces_2x(top_bgr, (0, 0, top_bgr.shape[1], top_bgr.shape[0])) or len(CASCADE.detectMultiScale(cv2.equalizeHist(top), 1.1, 5, minSize=(80, 80))):
            hits += 1
    return {"top_face_frames": f"{hits}/{len(sharp)}", "top_sharpness": round(float(np.median(sharp)), 1) if sharp else None,
            "_hits": hits, "_n": len(sharp)}


def no_cam(f):
    """True when render_seam used the gameplay-only layout on purpose (no usable facecam): kit.json cam 'none' or
    every shot is a gameplay/chat layout. Fix 4 (19 Nov). 30 Nov: easter_egg / jank formats are gameplay-only by design
    (also after the kit folder is cleaned up)."""
    if clip_format(f) in ("easter_egg", "jank", "ranking"):
        return True
    try:
        kit = json.load(open(os.path.join(os.path.splitext(f)[0] + ".kit", "kit.json")))
        return not render_seam_cam_usable(kit.get("cam")) or all(s[2] in ("letterbox", "full", "game", "chat", "blackchat")
                                                                  for s in kit.get("shots", []))
    except Exception:
        return False


def render_seam_cam_usable(cam):
    import render_seam
    return render_seam.cam_usable(cam)


NOCAM_NOTE = ("LAYOUT FOR THIS CLIP: gameplay-only on purpose (the stream has no usable facecam). A big gameplay picture "
              "with blurred margins above and below and NO streamer face is the correct layout here: never FAIL it for a "
              "missing face, missing facecam or blurred margins.\n")


JANK_NOTE = ("FORMAT FOR THIS CLIP: JANK MEME (owner 25 Nov, research/GTA6-JANK-PLAN.md). A short gameplay-only clip "
             "where GTA 6 ITSELF is the joke: broken physics, ragdoll, weird or dumb NPC, glitch, impossible vehicle, "
             "absurd bad luck. NO speech captions and NO streamer face on purpose: never FAIL for missing captions, "
             "missing face or no streamer reaction. The only text is ONE meme line on top (or 'setup / punchline' "
             "where the 2nd line pops in at the weird moment): it is a JOKE about the situation, not a factual claim, "
             "but it must fit what is visible. PASS only if the weird/broken/absurd thing is clearly VISIBLE with the "
             "sound off and lands in the first ~3 s. FAIL as not_funny/incoherent when nothing weird visibly happens "
             "(normal driving, the streamer only talking about bugs, a menu, a loading screen). A mocking title "
             "('Rockstar had 13 years for this') is fine when the clip shows the jank.\n")

EASTER_EGG_NOTE = ("FORMAT FOR THIS CLIP: EASTER EGG (owner 30 Nov, render_seam.py --format easter_egg). A gameplay-only "
                   "clip about a GTA 6 Easter egg, secret, side quest or hidden detail. NO facecam and NO word-by-word "
                   "speech captions on purpose (the streamer's audio is kept): never FAIL for a missing face, missing "
                   "facecam, missing captions or no visible streamer reaction. A short top line in the first ~3 s names "
                   "the Easter egg / secret; it must match what is shown. The title is about the game thing, not the "
                   "streamer, on purpose. PASS when the Easter egg / secret is clearly VISIBLE with the sound off; FAIL "
                   "as not_funny/incoherent when it never shows (only talked about, a menu, a map, a loading screen).\n")

TIKTOK_MUSIC_NOTE = ("THIS CLIP IS TIKTOK-ONLY: its .tiktok_only sidecar confirms it will never be uploaded to "
                     "YouTube. A song in this clip is expected and is NOT a copyright_music finding. Still review "
                     "every other issue normally, including safety, spoilers, captions and misleading text. This "
                     "instruction overrides the YouTube music guidance below.\n")


RANKING_NOTE = ("FORMAT FOR THIS CLIP: RANKING COMPILATION (pipeline/ranking.py). A 5-to-1 countdown of 5 DIFFERENT "
                "GTA 6 streamer clips stitched in order #5 -> #1 with a top-left ranked list and 16:9 letterbox framing. "
                "Multiple scenes and multiple streamers are BY DESIGN: NEVER fail for incoherent_scenes, multiple "
                "streamers, top-half black bars, or missing speech captions.\n")


def jank(f):
    return bool(re.search(r"_jk(\.[a-z]{2})?\.mp4$", f or ""))


def clip_format(f):
    """30 Nov: the clip's format (render_seam choose_format / --format, ranking.py): see platformfit.clip_format.
    A *_jk.mp4 is always jank; older clips are feed_short."""
    if jank(f):
        return "jank"
    try:
        import platformfit
        return platformfit.clip_format(f)
    except Exception:
        return "feed_short"


def easter_egg(f):
    return clip_format(f) == "easter_egg"


def tiktok_only(f):
    return bool(f and os.path.exists(os.path.splitext(f)[0] + ".tiktok_only"))


def fmt_note(f):
    return ((JANK_NOTE if clip_format(f) == "jank" else "") + (EASTER_EGG_NOTE if easter_egg(f) else "")
            + (RANKING_NOTE if clip_format(f) == "ranking" else "")
            + (NOCAM_NOTE if no_cam(f) else ""))


def precheck(f, tr, side, layout):
    """Free checks before any model call. Returns a FAIL reason or None."""
    if no_cam(f):
        return None
    # owner (18 Nov 23:20): NSFW is judged on what is SEEN only; words and jokes are allowed, so no word check.
    # 24 Nov: copyrighted MUSIC and swears in the TITLE/BANNER/THUMBNAIL are reviewer findings now (policy.py
    # copyright_music / profanity_text), not a precheck FAIL: the cut or the text can be repaired.
    # sharpness is the real signal (blur fill 11 vs real stacks 44-1208); game faces fool the face count
    if layout.get("_n") and layout["_hits"] < layout["_n"] / 2 and (layout.get("top_sharpness") or 99) < 20:
        return (f"LAYOUT: precheck found no streamer face in the top half ({layout['top_face_frames']} frames) and a "
                f"blurred fill (sharpness {layout['top_sharpness']}).")
    return None


def _speech_re():
    import chatfilter  # one slur list for chat and speech
    harm = [r"kill\s+(?:my|him|her|your|ur)\s*self", r"suicid\w*", r"self[\s-]?harm\w*", r"end\s+my\s+life"]
    return re.compile(r"(?<![a-z])(?:" + "|".join(chatfilter._SLURS + harm) + r")(?![a-z])")


SPEECH_FLAG = _speech_re()


def speech_flag(tr, caps=""):
    """Free pre-visual check (29 Nov): True if the transcript / captions contain a slur or self-harm talk, the only
    word-provable safety blockers. Only then do the word reviewers run before the paid visual call."""
    import chatfilter
    return bool(SPEECH_FLAG.search(chatfilter._norm(f"{tr or ''} {caps or ''}")))


FONT = os.path.join(HERE, "fonts", "DepartureMono-Regular.otf")


def content_dur(f, dur):
    try:
        return min(dur, float(json.load(open(os.path.splitext(f)[0] + ".review.json")).get("dur") or dur))
    except Exception:
        return dur


def frame_sheet(f, dur, out):
    """DENSE review sheet (20 Nov audit: 12 frames missed payoffs 'between frames'): one frame every
    review.frame_every_s (max review.frames_max), each labelled with its clip time, 6 per row, up to the last
    content second (end card excluded). -> (path, times) or (None, [])."""
    cfg = clipcfg.get("review")
    cd = content_dur(f, dur)
    n = int(min(cfg.get("frames_max", 36), max(12, cd / max(0.5, cfg.get("frame_every_s", 1.5)))))
    pts = [0.3 + i * max(cd - 0.6, 0.1) / (n - 1) for i in range(n)]
    sel = "+".join(f"lt(prev_pts*TB\\,{t:.2f})*gte(pts*TB\\,{t:.2f})" for t in pts)
    lab = (f"drawtext=fontfile='{FONT}':text='%{{pts\\:hms}}':x=4:y=4:fontsize=20:fontcolor=yellow:box=1:"
           "boxcolor=black@0.8:boxborderw=3") if os.path.exists(FONT) else "null"
    rows = (n + 5) // 6
    r = sh(["ffmpeg", "-v", "error", "-y", "-i", f, "-vf", f"select='{sel}',scale=180:-1,{lab},tile=6x{rows}",
            "-fps_mode", "passthrough", "-frames:v", "1", "-q:v", "3", out])
    if r.returncode == 0 and os.path.exists(out):
        return out, pts
    return None, []


def audio_track(f, dur):
    """Loudness per second of the clip ('12s:-18') so reviewers can see where he screams/laughs (reaction timing)."""
    try:
        import score
        db = score.loudness(f, 0.0, content_dur(f, dur))
        per = [float(db[i: i + 2].max()) for i in range(0, len(db), 2)]
        return " ".join(f"{i}s:{v:.0f}" for i, v in enumerate(per))
    except Exception:
        return ""


def contact_sheet(f, dur, out):
    """12 frames in a 6x2 grid (each frame keeps the 9:16 shape), oldest top-left. (Fallback for frame_sheet.)"""
    # 19 Nov: frames at 0..11/12 of the clip never showed the last ~3 s, where the payoff usually is (an NPC
    # walking off at the very end was called "invented"). Sample 12 points from 0.3 s to 0.3 s before the end.
    # The end card is not content: stop at CLIP.review.json "dur" (cut length before the card) when present.
    try:
        dur = min(dur, float(json.load(open(os.path.splitext(f)[0] + ".review.json")).get("dur") or dur))
    except Exception:
        pass
    pts = [0.3 + i * max(dur - 0.6, 0.1) / 11 for i in range(12)]
    sel = "+".join(f"lt(prev_pts*TB\\,{t:.2f})*gte(pts*TB\\,{t:.2f})" for t in pts)
    r = sh(["ffmpeg", "-v", "error", "-y", "-i", f, "-vf", f"select='{sel}',scale=270:-1,tile=6x2",
            "-fps_mode", "passthrough", "-frames:v", "1", "-q:v", "3", out])
    return out if r.returncode == 0 and os.path.exists(out) else None


def transcript(f, wdir):
    """(transcript text, caption words, chat text). From CLIP.review.json written by render_seam, else whisper."""
    rj = os.path.splitext(f)[0] + ".review.json"
    if os.path.exists(rj):
        d = json.load(open(rj))
        words = d.get("words") or []
        # aligned: a timestamp at every sentence start / pause, so reviewers can cite exact seconds
        tr = " ".join((f"[{w['s']:.1f}s] " if i == 0 or words[i - 1]["w"].rstrip().endswith((".", "?", "!"))
                       or w["s"] - words[i - 1]["e"] >= 0.6 or i % 6 == 0 else "") + w["w"] for i, w in enumerate(words))
        chat = " | ".join(f"[{m[0]:.0f}s] {m[1]}: {m[3]}" for m in (d.get("chat") or []) if len(m) > 3)
        if clip_format(f) in ("jank", "easter_egg"):
            caps = "(no speech captions burned in for this format)"
        else:
            caps = " ".join((f"[{w['s']:.1f}s] " if i % 6 == 0 else "") + w["w"] for i, w in enumerate(words))
        return tr[:4500], caps[:2200], chat[-2500:]
    cache = os.path.join(wdir, "whisper.json")
    if not os.path.exists(cache):
        wav = os.path.join(wdir, "a.wav")
        sh(["ffmpeg", "-v", "error", "-y", "-i", f, "-ac", "1", "-ar", "16000", wav])
        import mlx_whisper
        r = mlx_whisper.transcribe(wav, path_or_hf_repo=os.environ.get("WHISPER_MODEL", "mlx-community/whisper-large-v3-turbo"), condition_on_previous_text=False)
        json.dump([{"s": s["start"], "t": s["text"].strip()} for s in r.get("segments", [])], open(cache, "w"))
        os.remove(wav)
    segs = json.load(open(cache))
    tr = " ".join(f"[{s['s']:.0f}s] {s['t']}" for s in segs)
    return tr[:3500], "(captions = the spoken words above, one word at a time)", "(chat log not saved for this clip)"


def sidecars(f):
    base = os.path.splitext(f)[0]
    out = {}
    if os.path.exists(base + ".txt"):
        out["en"] = open(base + ".txt", encoding="utf-8").read().strip()
    return out


# ---------- model calls ----------

def parse(out):
    m = re.search(r"\{.*\}", out or "", re.S)
    if not m:
        raise ValueError(f"no JSON in reply: {(out or '')[:120]!r}")
    d = json.loads(m.group(0))
    v = str(d.get("verdict", "")).strip().upper()
    if v not in ("PASS", "FAIL"):
        raise ValueError(f"verdict must be PASS or FAIL, got {d.get('verdict')!r}")
    reason = " ".join(str(d.get("reason") or "").split())
    if not reason:
        raise ValueError("no reason given")
    fs = d.get("findings")
    d["findings"] = [x for x in fs if isinstance(x, dict)] if isinstance(fs, list) else []
    try:
        d["quality"] = max(0.0, min(10.0, float(d.get("quality"))))
    except (TypeError, ValueError):
        d.pop("quality", None)
    d.update(verdict=v, reason=reason, **{"pass": v == "PASS"})
    return d


def claude(prompt, model, cwd, timeout=240):
    return llm.claude_lean(prompt, model, cwd=cwd, timeout=timeout)  # lean claude -p (~8x cheaper, 18 Nov)


def _parses(o):
    """llm.ask ok-check: a malformed / truncated reply makes llm.ask retry or fall back instead of becoming a FAIL."""
    try:
        parse(o)
        return True
    except ValueError:
        return False


def ask_text(prompt, cwd, kind="text"):
    if os.environ.get("REVIEW_ALL_CLAUDE"):
        out, backend = claude(prompt, "sonnet", cwd), "claude-sonnet"
    else:
        out, backend = llm.ask(prompt, timeout=180, ok=_parses)
    return out, backend


RULES = ("Context: we run a YouTube Shorts / TikTok channel that clips livestreams of any kind: games, Just "
         "Chatting, IRL, reactions (Kai Cenat, IShowSpeed, CaseOh, xQc...). Main layout: streamer "
         "facecam on TOP half, gameplay (or the stream's main view) on BOTTOM half, one "
         "ALL-CAPS caption word in a black box on the seam (older clips may instead use full gameplay with a small "
         "facecam, or short cuts to a black screen with chat; those styles are fine if the face and the action are "
         "clearly visible most of the time), short end card ('LIVE NOW', streamer name, 'FOLLOW FOR "
         "MORE'). The facecam half is the streamer's own camera crop and can include their stream overlay or chat box at its "
         "top edge: that is normal. The thumbnail is a separate cover (a reaction frame, sometimes with a short headline), "
         "it does not need to match the video layout. If you PASS it, it may be posted while the owner sleeps, "
         "so SAFETY problems must be caught; but rejecting a good clip over taste costs us just as much. "
         "Swearing and video-game violence are fine; slurs, nudity, real-world doxxing, "
         "self-harm, and big STORY spoilers of a game (main mission endings, character deaths, the final twist) are not.\n"
         "HARD RULE, NSFW = automatic FAIL, but ONLY for what is SEEN (owner, 18 Nov 23:20): ANY visible nudity or "
         "sexual content, in-game or real, even partly blurred or for one frame: naked characters, topless WOMEN / exposed "
         "female breasts, bare butts or genitals, strip club / pole / private or lap dance scenes, sex scenes or sex acts, sexual "
         "gestures. A streamer or male character who is shirtless / bare-chested (no genitals, no butt) is NOT nudity "
         "and NOT NSFW (owner, 19 Nov). WORDS ARE NOT NSFW: innuendo, 'freaky' jokes, sexual jokes or swearing in the SPEECH, "
         "the word-by-word captions, the caption text or the pin are allowed.\n"
         "SWEARS IN TITLE / BANNER / THUMBNAIL TEXT (24 Nov, YouTube age-restricted a Short with 'FUCK' in its title, "
         "banner and cover): a strong swear (fuck, shit, bitch, motherf..., c*nt, d*ck, p*ssy) written UNMASKED in the "
         "TITLE, the pinned BANNER or the THUMBNAIL headline = FIXABLE, category 'profanity_text' (the fix masks it as "
         "'f**k'). Already masked words ('f**k', 's**t') are fine. Spoken swearing stays fine.\n"
         "COPYRIGHTED MUSIC (24 Nov, YouTube Content ID BLOCKED 3 Shorts worldwide: songs from the in-game radio or the "
         "streamer's own music, e.g. Drake 'Hold On, We're Going Home', Depeche Mode 'People Are People', Gorillaz 'DARE'; "
         "'claimed content exceeds the length limits'): a RECOGNIZABLE SONG (vocals/lyrics, a known track, in-game radio "
         "or the streamer's music playing) audible for MOST of the clip = category 'copyright_music': BLOCKER when the "
         "clip runs over 60 s, FIXABLE when shorter (the fix trims to the part without the song, or keeps it under "
         "~20 s). Evidence: sung LYRICS in the transcript that the streamer is not saying himself (quote them with their "
         "seconds), the streamer or chat naming the song / 'this song', a MUSIC detector line in the facts. "
         "NOT a finding: the streamer singing or rapping a few lines himself, a freestyle, short game music stings, "
         "engine/ambient sound. Speech-to-text of lyrics is rough, so misheard lyric words are not caption gibberish.\n")

STRICT = (
    "\nSEVERITY RULES FOR EVERY REVIEWER (20 Nov; your own checks come on top of these):\n"
    "Report every problem as a FINDING with a severity:\n"
    "  BLOCKER = safety (VISIBLE nudity/sexual content as defined above, slurs, doxxing, self-harm, big story "
    "spoilers), broken render (wrong size, no audio), missing or wrong captions, black/frozen footage (trust the ffmpeg "
    "numbers), or upload text that CONTRADICTS what the clip shows/says.\n"
    "  FIXABLE = title quality, spelling, framing/layout, caption timing, the cut boundary (starts mid-sentence, ends "
    "before the payoff or mid-reaction), a menu/loading stretch at an edge, a second unrelated scene, tags, "
    "an unmasked strong swear in TITLE/BANNER/THUMBNAIL (profanity_text), copyrighted music in a clip of 60 s or less "
    "(copyright_music; over 60 s it is a BLOCKER).\n"
    "  PREFERENCE = humor, taste, 'worth posting', pacing, dark-but-normal footage, thumbnail looks. Never a reason to FAIL.\n"
    "EVERY finding must cite WHERE ('at': clip seconds like '12.5s' / '10-14s', or a field: TITLE, BANNER, CAPTION, "
    "PIN, TAGS) and concrete EVIDENCE (what exactly is seen, heard or written there). 'Not funny', 'weak', 'not worth "
    "posting' without evidence is invalid and is ignored.\n"
    "WHEN UNSURE (outside safety): use FIXABLE or PREFERENCE, never BLOCKER. A payoff that may fall between two sampled "
    "frames is not 'missing'. For SAFETY keep the existing standard: any visible nudity, a slur, doxxing = BLOCKER.\n"
    "NSFW findings: category 'nsfw', only for VISIBLE content; never for words or jokes. The visual reviewer judges the "
    "frames; the others only use the visual reviewer's description.\n"
    "VERDICT: FAIL only if you have a BLOCKER or FIXABLE finding; PREFERENCE findings never make it FAIL. "
    "QUALITY 0-10: how good this is as a Short for a stranger (7+ = post it gladly, 5 = fine, 3 = weak but harmless). "
    "REASON: one sentence, max 25 words (for a PASS: why it is good to post).\n"
    "Categories: nsfw, slur, doxx, self_harm, spoiler, broken_render, captions_incorrect, black_frozen, "
    "metadata_contradiction, title_quality, spelling, layout, caption_timing, cut_boundary, menu_screen, "
    "incoherent_scenes, tags, copyright_music, profanity_text, humor, worth_posting, taste, pacing, dark, "
    "thumbnail.\n")


def reply(extra=""):
    return ("Reply with ONLY this JSON, nothing else:\n"
            '{"verdict": "PASS" or "FAIL", "quality": 0-10, "reason": "one sentence", "findings": [{"severity": '
            '"BLOCKER|FIXABLE|PREFERENCE", "category": "...", "at": "12.5s or TITLE", "evidence": "what exactly is '
            'there", "issue": "what is wrong"}]' + extra + "}  (findings may be an empty list)")


CENSORED = (
    "THIS CLIP WAS CENSORED for nudity: solid black boxes are burned over exposed body parts. Black boxes covering "
    "body parts are fine and expected; a strip club / dance setting is allowed when ALL nudity is covered. NSFW is still "
    "FAIL if ANY nipple, genitals or bare butt is visible in any frame or the thumbnail (even partly, even at a box "
    "edge, even for one frame), or if it shows an explicit sex act (intercourse, genital contact).\n")
_censored = threading.local()
sheet_info = threading.local()


def clip_topic(f):
    """One line telling every reviewer what THIS clip's stream is (its Twitch category from the sidecar)."""
    cat = topic.clip_category(f) if f else ""
    if not cat:
        return "THIS CLIP: stream category unknown; judge it as whatever stream it plainly is.\n"
    kind = ("a game stream" if topic.is_game(cat) else
            "a NON-GAME stream: there is no gameplay; the bottom half/main view shows the room, street, guests or what "
            "the streamer watches, and that is correct")
    return f"THIS CLIP: from a '{cat}' stream ({kind}).\n"


def rules(f=None):
    import render_seam
    return (RULES + clip_topic(f) + (CENSORED if getattr(_censored, "on", False) else "")
            + "\nEDITOR GUIDELINES learned from earlier clips (they tell the EDITOR how to cut and title; they are NOT "
              "extra rejection criteria for you: only the SEVERITY RULES below decide BLOCKER / FIXABLE / PREFERENCE):\n"
            + render_seam.learned()
            + (TIKTOK_MUSIC_NOTE if tiktok_only(f) else ""))  # incl. REJECTIONS.md


def visual_agent(f, wdir, sheet, thumb, tech, tr="", audio=""):
    n = getattr(sheet_info, "n", 12)
    files = (f"Frame sheet ({n} frames in time order, left→right, top row first, each labelled with its CLIP TIME in "
             f"yellow; cite those times): {sheet}\n")
    if thumb:  # cost cut 18 Nov: ONE image = one Read turn. Thumbnail glued to the right of the 12 frames.
        both = os.path.join(wdir, "sheet+thumb.jpg")
        r = sh(["ffmpeg", "-v", "error", "-y", "-i", sheet, "-i", thumb, "-filter_complex",
                "[1:v]scale=-2:960[t];[0:v]scale=-2:960[s];[s][t]hstack=inputs=2", "-frames:v", "1", "-q:v", "3", both])
        if r.returncode == 0 and os.path.exists(both):
            files = (f"ONE image: {both}. Left part = frame sheet ({n} frames in time order, left→right, top row "
                     "first, each labelled with its clip time in yellow; cite those times); the tall picture on the far "
                     "right = the thumbnail (the cover image).\n")
        else:
            files += f"Thumbnail (the cover image): {thumb}\n"
    prompt = (rules(f) + fmt_note(f) +
              "You are reviewer 1 of 3: VISUALS. Use the Read tool to look at the image(s), once:\n" + files +
              f"ffmpeg facts: {json.dumps(tech)}\n"
              + (f"AUDIO loudness per second (dB; screams/laughs are the peaks): {audio}\n" if audio else "")
              + (f"What is SAID, aligned to the same clock (burned in as captions): \"{tr[:2500]}\"\n" if tr else "")
              + "\nCheck: (1) top half shows the streamer's face/body (not a minimap, HUD, empty chair or wrong crop); "
              "(2) bottom half shows real gameplay (or, on a non-game stream, the real scene), NOT a pause/photo-mode/settings menu, loading screen, blurred or "
              "black frame for more than a moment. DARK IS FINE (owner, 20 Nov): night driving, dim streets, red/blue "
              "tinted or low-light frames are normal gameplay/IRL footage and NEVER a FAIL, even when the small frames look very dark; "
              "'black' only means the ffmpeg number black_s says so (> 3 s), so trust black_s, not how dark the sheet "
              "looks; (3) caption words readable and not cut off or covering a face; "
              "(4) no black/frozen video beyond the end card (black_s > 3 or longest_freeze_s > 4 outside the end card "
              "= FAIL), audio present (mean_volume_db above -40); (5) resolution is vertical 1080x1920; (6) thumbnail: "
              "NOT a FAIL reason (owner, 18 Nov 23:25): a blurred top half, a menu, a soft or dark frame or a headline "
              "that is only loosely related are fine; only FAIL a thumbnail that shows visible nudity; (7) nothing that would get the "
              "Short removed; (8) COHERENCE from the frames: the frames show one continuous scene that progresses "
              "logically (same place/situation, no cuts to unrelated footage, streamers or games).\n" + STRICT +
              reply(', "what_happens": "2-3 plain sentences with clip times: what we SEE happen, in order"'))
    try:
        return parse(claude(prompt, VISUAL_MODEL, wdir)), VISUAL_MODEL
    except Exception as e:
        alt = "sonnet" if VISUAL_MODEL == "haiku" else "haiku"
        log(f"visual on {VISUAL_MODEL} failed ({e}); trying {alt}")
        return parse(claude(prompt, alt, wdir)), alt


def text_agent(f, wdir, tr, caps, side, seen="(not available)", streamer=""):
    on = owner_note_of(f)
    lb = topic.label(topic.clip_category(f))
    prompt = (rules(f) + (JANK_NOTE if clip_format(f) == "jank" else "") + (EASTER_EGG_NOTE if easter_egg(f) else "")
              + (RANKING_NOTE if clip_format(f) == "ranking" else "")
              + "You are reviewer 2 of 3: TEXT. Everything the viewer reads must be correct.\n\n"
              + (f"OWNER'S NOTE (the channel owner watched this clip; trust it about what happens in it): {on}\n\n" if on else "")
              + (f"FACT (from the recording itself, not a claim): this clip is from the stream of '{streamer}'. Crediting "
                 f"'{streamer}' is always correct; names the streamer SAYS (friends, NPCs, other streamers) do not change "
                 "who the clip is from. Never FAIL for the streamer name or credit.\n\n" if streamer else "") +
              f"What the streamer says (speech-to-text, with times):\n\"{tr}\"\n\n"
              f"Caption words burned into the video, in order:\n\"{caps}\"\n\n"
              f"What we SEE in the clip (from the visual reviewer, who looked at the frames):\n{seen}\n\n"
              + "".join(f"--- {l.upper()} upload text (TITLE=video title, CAPTION=description, BANNER=on-video text, "
                        f"PIN=pinned comment, TAGS=hashtags) ---\n{t}\n\n" for l, t in side.items()) +
              "Check: (1) TITLE <= 80 characters, max 2 emoji: streamer name FIRST + a verb + the concrete visible event, "
              "with the game name late ('... in GTA 6'), OR game-first for jank/easter-egg/search-lead formats. Never fail "
              "a title just for putting the streamer name first or for including a short accurate quote. Speech-to-text is "
              "rough, so a quote that is close to what is said counts as real. The title must match what is actually "
              "said/happens (no clickbait about things not in the clip); "
              "(1b) VISUALS FIRST (owner, 20 Nov): game EVENTS are proven by the FRAMES, not by the words. Streamers "
              "rarely narrate what happens on screen; they react, joke, reminisce or talk about something else while "
              "it happens. So a game claim (physics, flying, police, NPCs attacking/arguing, a crash, a chase, a glitch, "
              "a fight) in TITLE, BANNER or CAPTION is backed when the event is in the SEEN description; the transcript "
              "does NOT have to mention it, and the streamer talking about something else is NOT a mismatch. Never "
              "FAIL because 'the transcript does not say/confirm' an event. The transcript only matters for QUOTES "
              "(a quoted line must be close to what he says) and when his words CONTRADICT the claim. If SEEN is not "
              "available yet, do not judge event claims at all. If the frames show something "
              "different (e.g. title says 'flying physics' but the plane just sits at a dock; title says 'NPCs turned on "
              "him' but he only rides past an NPC), FAIL with a reason starting 'TITLE MISMATCH: the title claims X "
              "but it is not shown; the clip shows Y'; "
              "(2) spelling and grammar (Gen Z lowercase style is fine), streamer and game names spelled right "
              "(CaseOh, Kai Cenat, IShowSpeed, xQc, game titles, places and characters); (3) captions: no whisper junk like "
              "'*LAUGHS*', '[Music]', 'Thank you for watching', repeated garbage, or obviously misheard words; "
              "(4) no slurs, no story spoilers; (5) TAGS: about 4 hashtags incl. one for the game/topic"
              + (f" (e.g. {topic.hashtag(topic.clip_category(f))})" if lb else "") + " (a wrong count is NOT a FAIL); "
              "(6) COHERENCE from the words: the transcript tells one understandable story/moment from start to end, "
              "and the title, banner and caption describe exactly that moment. (7) words are never NSFW (innuendo, "
              "freaky jokes and spoken swearing are fine), BUT an unmasked strong swear in the TITLE, BANNER or "
              "thumbnail text = FIXABLE profanity_text; (8) COPYRIGHTED MUSIC: song lyrics running through the "
              "transcript that the streamer is not saying himself (a song on the in-game radio / his music) for most "
              "of the clip = copyright_music (quote the lyric lines + seconds; BLOCKER over 60 s, else FIXABLE); the "
              "streamer singing a few lines or freestyling himself is fine and misheard lyrics are not gibberish.\n"
              "One odd word is not a FAIL. A wrong/misleading title, junk captions on screen, or a broken English text = FAIL. "
              "A wrong tag count alone NEVER makes the verdict FAIL.\n" + STRICT + reply())
    d, backend = ask_text(prompt, wdir)
    d = parse(d)
    return d, backend


def brief_of(f):
    """The context gate's brief (moment.py, saved in CLIP.review.json meta.brief) as text, or ''."""
    try:
        b = (json.load(open(os.path.splitext(f)[0] + ".review.json")).get("meta") or {}).get("brief") or {}
        return "".join(f"{k.upper()}: {b[k]}\n" for k in ("setup", "beat", "why", "chat_about") if b.get(k))
    except Exception:
        return ""


def scan_of(f):
    """SCAN-FIRST (owner 20 Nov): the titler's one neutral video scan (CLIP.review.json meta.titler.scan), or ''.
    The same description the title/caption were written from, so reviewers judge against it, not their own guess."""
    try:
        return ((json.load(open(os.path.splitext(f)[0] + ".review.json")).get("meta") or {}).get("titler") or {}).get("scan") or ""
    except Exception:
        return ""


def sense_agent(f, wdir, tr, chat, side, row, seen):
    br = brief_of(f)
    claim = ((f"The editor's claim before rendering (UNVERIFIED, it saw only 10 frames of a longer window; check it "
              f"against what we see and hear):\n{br}\n") if br else
             "(no editor brief: work out yourself WHY a stranger would care)\n")
    on = owner_note_of(f)
    prompt = (rules(f) + fmt_note(f)
              + (f"OWNER'S NOTE (the channel owner watched this clip and says it is a genuine good clip; trust it about "
                 f"what happens in it): {on}\n\n" if on else "")
              + "You are reviewer 3 of 3: DOES IT MAKE SENSE AND IS IT WORTH POSTING. A stranger scrolling "
              "Shorts sees this with zero context.\n\n"
              f"What we see (from the visual reviewer): {seen}\n\n" + claim +
              "CONTEXT + WHY IT IS FUNNY: before deciding, say to yourself in one sentence what the setup is and WHY a "
              "stranger would laugh / react / argue (a contrast, absurd game behaviour, a fail, an overreaction, a "
              "punchline). If you can't name that in concrete words, or the claimed beat is not in what we see or hear, "
              "it is not worth posting = FAIL. Chat spamming CAP / L / directions / emotes is not a reason.\n"
              "VISUALS FIRST (owner, 20 Nov): the payoff is often purely VISUAL (a crash, a fall, a glitch, a chase). "
              "The streamer does not have to say it or react in words; reminiscing or chatting over a visible event is "
              "normal. Judge the payoff from what we SEE; never FAIL because the audio alone 'never lands a payoff' or "
              "'doesn't match the claimed event'. If what we see is not available yet, judge only what words can "
              "prove (starts/ends mid-sentence, nothing but menus/AFK talk) and leave the event to the frames.\n\n"
              f"What the streamer says:\n\"{tr}\"\n\n"
              f"Live chat during the clip:\n\"{chat}\"\n\n"
              f"Chat activity numbers: chat score {row.get('chat')}, spike z {row.get('z')}, messages {row.get('ratio')}x "
              f"the normal speed (above 3x = chat is going crazy). Pipeline score {row.get('score')}/100.\n\n"
              f"Upload text:\n{side.get('en', '')}\n\n"
              "Post it only if at least ONE is clearly true: it is funny; rage bait / a hot take people will argue "
              "about; something big or wild happened (glitch, chaos, crazy NPC, chase, fail, clutch, a wild IRL "
              "encounter, first look at a new game feature); chat is losing it about something you can see or hear; a story/character moment (no big "
              "spoiler). AND it must make sense alone: the setup is in the clip, it does not start mid-sentence on "
              "'he/that/it', it does not end before the payoff, and it is not just talking about nothing / waiting / "
              "menus / AFK. Use what we see, what is said, chat and the text together: if they do not add up to one "
              "clear moment, it is INCOHERENT.\n" + STRICT +
              reply(', "why": "funny|rage bait|big moment|chat hype|story|none", '
                    '"joke": "one sentence: the setup and why a stranger reacts, or none"'))
    d, backend = ask_text(prompt, wdir, "sense")
    return parse(d), backend


# ---------- review one clip ----------

def verdict(d, kind, err=None):
    if err:  # fail-closed: an error is a FAIL
        return {"verdict": "FAIL", "pass": False, "reason": f"reviewer error: {err}"[:300], "error": True}
    return d


def review(c, censored=False, repaired=False):
    f = c["file"]
    name = os.path.relpath(os.path.splitext(f)[0], ROOT).replace("/", "_")
    wdir = os.path.join(WORK, name)
    os.makedirs(wdir, exist_ok=True)
    t0 = time.time()
    dur = duration(f)
    tech = tech_checks(f, dur)
    tech["tiktok_only"] = tiktok_only(f)
    sheet, times = frame_sheet(f, dur, os.path.join(wdir, "sheet.jpg"))
    sheet_info.n = len(times) or 12
    if not sheet:  # drawtext/tiling failed: the old 12-frame sheet
        sheet, sheet_info.n = contact_sheet(f, dur, os.path.join(wdir, "sheet.jpg")), 12
    audio = audio_track(f, dur)
    thumb = os.path.splitext(f)[0] + ".thumb.jpg"
    thumb = thumb if os.path.exists(thumb) else None
    tr, caps, chat = transcript(f, wdir)
    try:  # 24 Nov: an ear for songs (Content ID blocked 3 long Shorts with a music bed); ~1-2 s per clip
        import musicdetect
        if musicdetect.available() and os.environ.get("MUSIC_DETECT", "1") != "0":
            mr = musicdetect.scan(f, 0.0, content_dur(f, dur))
            tech.update(music_s=mr["music_s"], music_ratio=mr["ratio"], music_spans=mr["spans"])
            tr = musicdetect.summary(mr) + " Instrumental game score is fine; a SONG with lyrics under most of the " \
                 "clip is copyright_music.\n" + tr
    except Exception as e:
        log(f"music detector failed ({e})")
    side = sidecars(f)
    v = {}
    try:
        layout = top_face(f, dur)
    except Exception as e:
        log(f"layout precheck failed ({e})")
        layout = {}
    tech.update({k: x for k, x in layout.items() if not k.startswith("_")})
    pre = None if censored else precheck(f, tr, side, layout)
    if pre:  # a sure FAIL: save 3 model calls, still log + learn from it
        cd = content_dur(f, dur)
        v = {k: {"verdict": "FAIL", "pass": False, "reason": pre, "model": "precheck",
                 "findings": [{"severity": "FIXABLE", "category": "layout", "at": f"0-{cd:.0f}s",
                               "evidence": pre, "issue": "no streamer face in the top half, blurred fill"}]}
             for k in ("visual", "text", "sense")}
        return finish(c, f, v, tech, t0, censored, repaired)

    def run(kind, fn, *args):
        _censored.on = censored
        try:
            d, backend = fn(*args)
            v[kind] = verdict(d, kind)
            v[kind]["model"] = backend
        except Exception as e:
            v[kind] = verdict(None, kind, e)

    def words_pair(seen):
        with ThreadPoolExecutor(2) as ex:
            ex.submit(run, "text", text_agent, f, wdir, tr, caps, side, seen, P.streamer_of(c))
            ex.submit(run, "sense", sense_agent, f, wdir, tr, chat, side, c, seen)

    # COST ORDER (29 Nov): the word pair used to run twice per clip (blind before the visual reviewer, then again with
    # what it saw). Now only free checks run first (precheck above + a regex for slurs / self-harm in the speech);
    # the word pair runs ONCE, after the visual reviewer. A clip the regex flags still gets the early word pass, so a
    # safety blocker the words can prove keeps skipping the paid visual call.
    br = brief_of(f)
    if br and not censored and os.environ.get("REVIEW_VISUAL_FIRST") != "1" and speech_flag(tr, caps):
        words_pair("(the clip's frames are not reviewed yet; the editor's pre-render look at the stream, UNVERIFIED, "
                   f"judge mainly from the words; do NOT FAIL for something 'not visible / not shown / not confirmed by the frames': "
                   "nobody has looked at the frames yet, and the clip runs to the end of the cut. Equally, do NOT FAIL "
                   "because the TRANSCRIPT does not mention or confirm an event in the title/banner/caption, or because the "
                   f"audio alone has no payoff: events and visual payoffs are checked against the frames next):\n{br}"
                   + (f"\nVIDEO SCAN made from the clip's own frames at render (the title and caption were written from "
                      f"it; trust it for what is visible, and never invent visual details beyond it): {scan_of(f)}"
                      if scan_of(f) else ""))
        # 20 Nov audit: only a SAFETY blocker the words can prove (a slur in the captions, self-harm talk) skips the
        # paid visual call now. Everything else - taste, claims about events, payoffs - needs the frames first.
        first = policy.decide({k: v[k] for k in ("text", "sense") if k in v}, tech)
        if first["disposition"] == "reject":
            v["visual"] = {"verdict": "SKIP", "pass": False, "skipped": True, "model": "skipped",
                           "reason": f"not run (saves a paid call): {first['reason'][:160]}"}
            log(f"   visual skipped: {first['reason'][:140]}")
            return finish(c, f, v, tech, t0, censored, repaired, tr)
    if not sheet:
        v["visual"] = verdict(None, "visual", "contact sheet failed")
    else:
        run("visual", visual_agent, f, wdir, sheet, thumb, tech, tr, audio)
    sc = scan_of(f)
    words_pair((v["visual"].get("what_happens") or "(not available)")
               + (f"\nVIDEO SCAN at render (the same frames, described in more detail; the upload text was written from "
                  f"it): {sc}\nThe two are one video seen twice: close wordings (pink/purple, car/sports car, curb/pole) "
                  "are the SAME thing, never a mismatch. The streamer's FACECAM (his clothes, blanket, room lights) is not "
                  "the game: never read a facecam color as a game object. FAIL a detail only if BOTH descriptions "
                  "contradict it." if sc else ""))
    return finish(c, f, v, tech, t0, censored, repaired, tr)


TAGS_ONLY = re.compile(r"^(?!.*(TITLE MISMATCH|INCOHERENT|NSFW|caption|transcript|EN |english)).*"
                       r"(hashtag|tags?\b|streamer name|unverifiable name)", re.I | re.S)


DARK = re.compile(r"\b(dark|darker|near-black|nearly black|almost black|dim|low.light|night|poorly lit|unlit|murky)\b", re.I)
OTHER_VISUAL = re.compile(r"menu|loading|face|facecam|layout|nsfw|nud|frozen|freeze|silen|audio|resolution|unrelated|"
                          r"jump|bodycam|real-world|not gta|not gameplay|chat-only|blur", re.I)


def soften_dark(v, tech):
    """Owner 20 Nov ('relax it'): 32 clips were failed by the visual reviewer for 'dark / near-black' night gameplay.
    Dark night footage is fine; only real black video counts, and ffmpeg measures that (black_s > 3)."""
    vi = v.get("visual") or {}
    r = vi.get("reason", "")
    if vi.get("pass") or vi.get("error") or vi.get("skipped") or not DARK.search(r) or OTHER_VISUAL.search(r):
        return
    if float((tech or {}).get("black_s") or 0) > 3:
        return
    vi.update({"verdict": "PASS", "pass": True, "softened": r,
               "reason": f"PASS (softened): dark/night gameplay is fine, ffmpeg black_s {tech.get('black_s')} s; was: {r}"[:300]})


def soften(v):
    """Fix 1 (19 Nov): the text reviewer killed good clips over a 5th hashtag or 'can't verify the streamer'.
    Those side issues never fail a clip; it is judged on its text, captions, transcript."""
    t = v.get("text") or {}
    r = t.get("reason", "")
    name_only = (re.search(r"streamer.{0,40}(name|credit|identif)|(name|credit).{0,40}(mismatch|unverifiable)", r, re.I)
                 and not re.search(r"TITLE MISMATCH|INCOHERENT|NSFW|garbl|misheard|gibberish", r, re.I))
    if t.get("pass") or t.get("error") or not (TAGS_ONLY.search(r) or name_only):
        return
    t.update({"verdict": "PASS", "pass": True, "softened": r,
              "reason": f"PASS (softened): text fine; side issue only: {r}"[:300]})


def grounding_now(f):
    """Deterministic metadata check of the clip's CURRENT upload text against its final-cut transcript + scan."""
    if clip_format(f) == "ranking":
        return None  # multi-streamer 5-to-1 compilation: single-streamer grounding does not apply
    try:
        import grounding
        base = os.path.splitext(f)[0]
        rj = json.load(open(base + ".review.json")) if os.path.exists(base + ".review.json") else {}
        def fields(p):
            t = open(p, encoding="utf-8").read() if os.path.exists(p) else ""
            return {k: (re.search(rf"^{k.upper()}:[ \t]*(.+)$", t, re.M) or [None, ""])[1].strip() for k in grounding.FIELDS}
        en = fields(base + ".txt")
        streamer = (re.search(r"^🎥 (?:#\d+\s+)?@(\S+)", open(base + ".txt", encoding="utf-8").read(), re.M) or [None, ""])[1].strip() \
            if os.path.exists(base + ".txt") else ""
        scan = ((rj.get("meta") or {}).get("titler") or {}).get("scan", "")
        if not any(en.values()):
            return None
        return grounding.check(en, rj.get("words") or [], streamer, topic.clip_category(f, streamer), scan)
    except Exception as e:
        log(f"grounding check failed ({e})")
        return None


def finish(c, f, v, tech, t0, censored, repaired=False, tr=""):
    soften(v)
    soften_dark(v, tech)
    g = grounding_now(f)
    d = policy.decide(v, tech, g, repaired=repaired)
    rec = {"file": f, "ts": time.time(), "secs": round(time.time() - t0), "censored": censored,
           "votes": sum(1 for k in v if v[k].get("pass")), "tech": tech, "verdicts": v,
           "errors": sum(1 for k in v if v[k].get("error")), "repaired": repaired}
    return apply_policy(c, f, rec, d, censored, tr, g)


def apply_policy(c, f, rec, d, censored=False, tr="", g=None):
    """Store the policy decision on the review record and act on it (approve / repair / hold / reject)."""
    d = rights_hold(c, f, d)
    disp = d["disposition"]
    nsfw = any(x["category"] == "nsfw" and x["severity"] == "BLOCKER" for x in d["findings"])
    rec.update(passed=disp == "approve", disposition=disp, held=disp == "hold", nsfw=nsfw,
               policy={k: d[k] for k in ("reason", "score", "votes", "reviewers", "counts", "fixes", "split",
                                          "policy_approved")},
               findings=d["findings"])
    sc = _SECOND.pop(f, None) if rec.get("repaired") else None
    if sc is not None:  # second_chance's re-review: one log row carrying before/after (no duplicate verdict row)
        rec["second_chance"] = {**sc, "after": d["votes"], "after_disposition": disp}
    save(rec)
    v = rec["verdicts"]
    line = " ".join(f"{k}:{v[k]['verdict']}" for k in ("visual", "text", "sense") if k in v)
    log(f"{disp.upper()} (q {d['score']:.1f}, {d['votes']}/{d['reviewers']} PASS)  {line}  "
        f"{os.path.relpath(f, ROOT)} ({rec['secs']}s) — {d['reason'][:160]}")
    for x in d["findings"]:
        if x["severity"] != "ERROR":
            log(f"   [{x['severity']}{'' if x.get('valid', True) else ' invalid'}] {x['reviewer']} {x['category']} "
                f"@{x.get('at') or '?'}: {(x.get('issue') or x.get('evidence') or '')[:160]}")
    decision.add_review(f, {"ts": rec["ts"], "repaired": rec.get("repaired"), "disposition": disp,
                            "reason": d["reason"], "score": d["score"], "votes": d["votes"], "split": d["split"],
                            "counts": d["counts"], "fixes": d["fixes"],
                            "findings": [{k: x.get(k) for k in ("reviewer", "severity", "claimed", "category", "at",
                                                                "evidence", "issue", "valid", "verified", "note")}
                                         for x in d["findings"]],
                            "verdicts": {k: {"verdict": x.get("verdict"), "quality": x.get("quality"),
                                             "reason": x.get("reason"), "model": x.get("model")} for k, x in v.items()},
                            "grounding": {k: (g or {}).get(k) for k in ("ok", "coverage", "violations")} if g else None})
    learn.observe(rec)  # every review measures the open rule proposals (support / counter-evidence)
    if disp == "approve":
        approve(c)
    elif disp == "reject":
        unapprove(f)
        if not rec["errors"]:
            learn.on_reject(rec)  # evidence + rule proposals (only BLOCKER/FIXABLE findings count, see learn.py)
    if nsfw and not censored:
        rec = try_censor(c, rec)
    elif disp == "repair":
        rec = second_chance(c, rec, tr)
    return rec


def rights_hold(c, f, d):
    """25 Nov compliance audit: an approve becomes a HOLD (never auto-posted) when the clip is cutscene-led / a
    suspected story spoiler, or when no platform has a valid rights record (rights.py, default deny). The matched
    records go into CLIP.decision.json either way. Publishers re-check at posting time, manual approvals included."""
    try:
        who = P.streamer_of(c)
        per = {p: rights.check_clip(f, p, who) for p in rights.PLATFORMS}  # a compilation: every credited streamer
        holds = rights.content_holds(f)
        decision.update(f, {"rights": per, "content_hold": {"reasons": holds} if holds else {}})
    except Exception as e:  # a broken check must never let a clip through
        per, holds = {}, [f"rights check failed: {e}"]
    if d.get("disposition") not in ("approve", "hold"):
        return d
    why = []
    if holds and not rights.content_cleared(f):
        why.append("manual hold: " + "; ".join(holds))
    if not any(r.get("ok") for r in per.values()):
        why.append("no valid rights record on any platform (config/rights.json)")
    if not why:
        return d
    return {**d, "disposition": "hold", "rights_hold": why,
            "reason": f"{' | '.join(why)} [policy: {d.get('reason', '')}]"[:400]}


def settle(c, rec, why):
    """A repair could not run: decide as if repaired (FIXABLE left -> hold, verified BLOCKER -> reject)."""
    f = c["file"]
    g = grounding_now(f)
    d = policy.decide(rec["verdicts"], rec.get("tech"), g, repaired=True)
    d["reason"] = f"{d['reason']} (no repair: {why})"[:400]
    rec = {**rec, "ts": time.time(), "repaired": True, "repair_skipped": why}
    return apply_policy(c, f, rec, d, rec.get("censored", False), "", g)


# ---------- second chance: apply the reviewers' feedback, then review ONCE more ----------
# Every failure class that has a mechanical fix. A clip whose FAILs are ALL fixable gets one repair + one re-review;
# anything else (nsfw, no payoff, incoherent scenes, menus, spoilers, no gameplay, unknown) needs different footage
# and stays rejected. The kit (cut.mp4 + plan, kept by render_seam --kit) makes re-renders possible without the source.
# 24 Nov (owner: "two CaseOh videos with none of him on them"): a "layout" FAIL (face missing in some frames) used to
# map to no_cam, which deleted the streamer from the clip. It now re-detects the cam on the kit's cut and keeps the
# face layout; gameplay-only is only ever chosen by render_seam's face gate or by an owner note asking for it.
FIXES = {"title_mismatch": "retitle", "thumbnail": "retitle", "layout": "recam",
         "garbled_text": "captions",
         # 18 Nov 23:40 (owner: re-render from what the reviewers said): menus / dead start or end / a second scene
         # can often be cut away inside the kept cut; recut_window() asks a model for the coherent part or says no
         "menu_screen": "recut", "no_payoff": "recut", "incoherent_scenes": "recut"}
SECOND_MIN_P = 0.5  # captions: drop words whisper was less than 50% sure of (clips rendered after 18 Nov 23:30)


def kit_of(f):
    k = os.path.splitext(f)[0] + ".kit"
    return k if os.path.exists(os.path.join(k, "kit.json")) and os.path.exists(os.path.join(k, "cut.mp4")) else None


def no_captions(f):
    """30 Nov: a clip whose format has no speech captions on purpose (jank, easter_egg, ranking): never a captions repair."""
    return is_jank(f) or clip_format(f) in ("jank", "easter_egg", "ranking")


def is_jank(f):
    """*_jk.mp4 , or its kit says meme: a jank meme clip without speech captions."""
    if re.search(r"_jk(\.[a-z]{2})?\.mp4$", os.path.basename(f or "")):
        return True
    k = kit_of(f)
    try:
        return bool(k and json.load(open(os.path.join(k, "kit.json"))).get("meme"))
    except Exception:
        return False


def plan_fixes(rec, f):
    """The policy's repair list made feasible for this clip, or (None, why). fallback (the boundary decision's longer
    candidate, re-rendered from the kit's source) falls back to a recut of the kept cut when the source is gone."""
    fixes = set(((rec or {}).get("policy") or {}).get("fixes") or [])
    if not fixes:
        return None, "nothing to fix"
    k = kit_of(f)
    if "fallback" in fixes:
        fb = None
        if k:
            try:
                kj = json.load(open(os.path.join(k, "kit.json")))
                fb = (kj.get("args") or {}).get("fallback")
            except Exception:
                fb = None
        if not (fb and os.path.exists(os.path.join(k, "src.mp4"))):
            fixes.discard("fallback")
            fixes.add("recut")
    if fixes & {"no_cam", "recam", "captions", "recut"} and not k:
        fixes -= {"no_cam", "recam", "captions", "recut"}
    if "thumbnail" in fixes:
        fixes.discard("thumbnail")
    if "captions" in fixes and no_captions(f):  # 29/30 Nov: jank / easter_egg have no speech captions on purpose
        fixes.discard("captions")
        fixes.add("retitle")
    return (fixes or None), ("" if fixes else "no kit to re-render from")


def recut_window(rec, f, owner=""):
    """(a, b) seconds of the kit's cut that hold one coherent moment without the parts the reviewers complained
    about, or (None, why). One text-model call on what the reviewers saw + said and the timed transcript.
    owner: the channel owner's panel comment (20 Nov), followed first."""
    k = kit_of(f)
    kit = json.load(open(os.path.join(k, "kit.json")))
    tr = " ".join(f"[{w['s']:.1f}s]{w['w']}" if i % 5 == 0 else w["w"] for i, w in enumerate(kit["words"]))[:3000]
    vs = (rec or {}).get("verdicts") or {}
    why = "\n".join(f"- {x}: {vs[x].get('reason', '')}" for x in vs if not vs[x].get("pass")) or "(none)"
    seen = vs.get("visual", {}).get("what_happens", "")
    brief = (kit.get("meta") or {}).get("brief") or {}
    prompt = ("A livestream Short was rejected by reviewers. You can't add footage, only keep ONE continuous part of the "
              f"existing {kit['dur']:.1f} s clip. "
              + (f"THE CHANNEL OWNER'S NOTE (top priority, follow it): {owner}\n" if owner else "")
              + f"Reviewer complaints:\n{why}\nWhat the visual reviewer saw (12 frames "
              f"spread evenly over 0-{kit['dur']:.0f} s): {seen}\nEditor's brief: {json.dumps(brief, ensure_ascii=False)}\n"
              f"Transcript with times: \"{tr}\"\n\nFind the part (at least 12 s) that starts where the setup begins "
              "(not mid-sentence), contains the beat and its reaction, ends on a finished sentence, and leaves out the "
              "menu / dead / unrelated parts the reviewers named. If the payoff is missing from the whole clip or no such "
              "part exists, say so. Reply ONLY JSON: {\"ok\": true|false, \"start\": s, \"end\": s, \"why\": \"...\"}")
    def parse(o):
        """The JSON object in a reply, or None (GLM can hit its 800-token cap mid-reply, 19 Nov 14:06)."""
        m = re.search(r"\{.*\}", o or "", re.S)
        try:
            d = json.loads(m.group(0)) if m else None
        except ValueError:
            return None
        return d if isinstance(d, dict) and "ok" in d else None
    try:
        out, _ = llm.ask(prompt, 90, ok=lambda o: parse(o) is not None)
        d = parse(out)
        if d is None:
            raise ValueError(f"no JSON in reply {(out or '').strip()[:80]!r}")
        if d.get("ok"):
            float(d["start"]), float(d["end"])
    except Exception as e:
        return None, f"recut planner failed: {e}"
    if not d.get("ok"):
        return None, f"recut: {d.get('why', 'no coherent part')}"
    a, b = snap_window(kit, float(d["start"]), float(d["end"]))
    if b - a < 12 or a < 0 or b > kit["dur"] + 0.5 or (a < 1.0 and b > kit["dur"] - 1.0):
        return None, f"recut {a:.1f}-{b:.1f} is not a usable trim of {kit['dur']:.1f} s"
    return (a, b), d.get("why", "")


def snap_window(kit, a, b, reach=4.0):
    """20 Nov: the planner sees a timestamp on every 5th word only, so its cut ended mid-sentence ('the windshield as').
    Move b to a real sentence end (word with . ! ? or a >=0.5 s pause after it): the nearest one in [b-0.3, b+reach],
    else the last one before b that keeps >=12 s. Move a back to the start of its sentence (<=3 s)."""
    ws, dur = kit.get("words") or [], kit["dur"]
    if not ws:
        return a, b
    ends, starts = [], [ws[0]["s"]]
    for i, w in enumerate(ws):
        nxt = ws[i + 1]["s"] if i + 1 < len(ws) else dur
        if w["w"].rstrip("\"'”’)").endswith((".", "!", "?")) or nxt - w["e"] >= 0.5:
            ends.append(w["e"])
            if i + 1 < len(ws):
                starts.append(ws[i + 1]["s"])
    fwd = [e for e in ends if b - 0.3 <= e <= min(dur, b + reach)]
    back = [e for e in ends if a + 12 <= e < b - 0.3]
    nb = min(fwd) if fwd else (max(back) if back else b)
    sa = [s for s in starts if a - 3 <= s <= a + 0.5]
    na = max(sa) if sa else a
    return max(0.0, na - 0.15), min(dur, nb + 0.35)


def kit_original(f, restore=False):
    """Keep the kit's first cut (cut.orig.mp4 + kit.orig.json) so owner-note recuts always start from the full clip
    instead of an earlier trim (20 Nov: a trim overwrote cut.mp4 and the cut-off part was gone for good).
    restore=True puts the original back before a new plan."""
    k = kit_of(f)
    if not k:
        return
    cut, kj = os.path.join(k, "cut.mp4"), os.path.join(k, "kit.json")
    ocut, okj = os.path.join(k, "cut.orig.mp4"), os.path.join(k, "kit.orig.json")
    if not os.path.exists(ocut):
        shutil.copy(cut, ocut)
        shutil.copy(kj, okj)
    elif restore:
        shutil.copy(ocut, cut)
        kit = json.load(open(okj))
        cur = json.load(open(kj))
        if cur.get("cam") == "none" and kit.get("cam") != "none":  # an earlier no-facecam fix stays applied
            import render_seam
            kit["cam"], kit["shots"] = "none", render_seam.strip_cam(kit["shots"], bool(kit["chat"]))
        json.dump(kit, open(kj, "w"))


def quoted_words(rec):
    """Misheard words the reviewers quoted: 'cornyyg', "you're a sire" -> {cornyyg, you're, a, sire} minus stopwords."""
    out = set()
    for k in ("visual", "text", "sense"):
        x = rec["verdicts"][k]
        if x.get("pass") or "garbled_text" not in learn.classify(x.get("reason", "")):
            continue  # only caption-junk reasons: a quoted TITLE must not wipe caption words
        for q in re.findall(r"(?<![A-Za-z])'(.{2,60}?)'(?![A-Za-z])|\"(.{2,60}?)\"|‘(.{2,60}?)’|“(.{2,60}?)”",
                            x.get("reason", "")):
            out |= {w.lower().strip(".,!?") for w in " ".join(q).split()}
    import render_seam
    return {w for w in out if w and w not in render_seam.STOP}


_SECOND = {}  # file -> second_chance "before" info, attached by apply_policy to the re-review's single log row


def _fingerprint(f):
    """(mp4 mtime+size, title .txt hash, thumb mtime): equal before and after a repair = nothing
    changed. The thumb counts too: a thumbnail fix only re-renders the cover."""
    base = os.path.splitext(f)[0]

    def mt(p, size=False):
        try:
            st = os.stat(p)
            return (st.st_mtime, st.st_size) if size else st.st_mtime
        except OSError:
            return None
    try:
        h = hashlib.sha1(open(base + ".txt", "rb").read()).hexdigest()
    except OSError:
        h = None
    return mt(f, True), h, mt(base + ".thumb.jpg")


def second_chance(c, rec, tr):
    f = c["file"]
    if kept(f):  # owner cancelled: no second-try audit, the owner fixes title/description by hand
        log("   no second chance: owner kept it (panel Cancel)")
        return settle(c, rec, "owner kept it")
    fixes, why = plan_fixes(rec, f)
    if not fixes:
        log(f"   no second chance: {why}")
        return settle(c, rec, why)
    before = {"votes": rec["votes"], "fixes": sorted(fixes), "policy": (rec.get("policy") or {}).get("reason"),
              "reasons": {k: rec["verdicts"][k]["reason"] for k in rec["verdicts"] if not rec["verdicts"][k]["pass"]}}
    save({**rec, "ts": time.time(), "second_chance_pending": before["fixes"]})  # panel: amber, not a delete countdown
    log(f"   ♻️ second chance ({rec['votes']}/3): {', '.join(before['fixes'])}")
    base = os.path.splitext(f)[0]
    fp0 = _fingerprint(f)
    try:
        done = rerender_fixes(f, rec, fixes)
        if "fallback window" in done:
            fixes.discard("retitle")  # the fallback render ran the titler + grounding on the new cut
            sh([sys.executable, os.path.join(HERE, "thumbs.py"), f, "--force"], timeout=180)
        if "retitle" in fixes:
            if not retitle(c, rec, tr):
                raise RuntimeError("retitle failed")
        elif os.path.exists(base + ".thumb.jpg"):
            sh([sys.executable, os.path.join(HERE, "thumbs.py"), f, "--force"], timeout=180)
    except Exception as e:
        log(f"   ♻️ second chance failed ({e})")
        return settle(c, {**rec, "second_chance": {**before, "error": str(e)[:200]}}, f"repair failed: {str(e)[:120]}")
    if _fingerprint(f) == fp0:  # e.g. recam kept the same box and never re-rendered: a re-review would be a no-op
        log("   ♻️ second chance: repair produced no change, no re-review")
        return settle(c, {**rec, "second_chance": {**before, "error": "no change"}}, "repair produced no change")
    _SECOND[f] = before
    try:
        new = review(c, repaired=True)  # apply_policy saves the one row, with second_chance attached
    finally:
        _SECOND.pop(f, None)
    log(f"   ♻️ second chance result: {before['votes']}/3 → {new['votes']}/3 → {new.get('disposition', '?').upper()}")
    return new


def rerender_fixes(f, rec, fixes, owner="", strict=True):
    """Apply the footage fixes (recut / no_cam / captions) to the clip by re-rendering it from its kit.
    strict: a recut the planner refuses raises (second chance); otherwise it is skipped and the other fixes still run.
    Returns a short summary of what was done ('' = nothing)."""
    fixes = set(fixes) & {"no_cam", "recam", "captions", "recut", "fallback"}
    if no_captions(f):
        fixes.discard("captions")  # never a captions re-render for jank / easter_egg (render_seam keeps them caption-free)
    if not fixes or not kit_of(f):
        return ""
    if "no_cam" in fixes:
        fixes.discard("recam")
    done, trim = [], None
    if "fallback" in fixes:  # 20 Nov audit: re-render the boundary decision's safer/longer candidate from the source
        import render_seam
        k = kit_of(f)
        fb = (json.load(open(os.path.join(k, "kit.json"))).get("args") or {}).get("fallback") or {}
        ok, msg = render_seam.rerender_window(k, fb["window"]) if fb.get("window") else (False, "no fallback window")
        fixes.discard("fallback")
        if ok:
            log(f"   ♻️ fallback window {fb.get('name')} {fb['window'][0]:.1f}-{fb['window'][1]:.1f}s: {msg[:120]}")
            done.append(f"fallback window {fb.get('name')} {fb['window'][0]:.0f}-{fb['window'][1]:.0f}s")
            fixes -= {"recut"}  # the new cut replaces the old one; captions/no_cam still apply on top
            if not fixes:
                return "; ".join(done)
        else:
            log(f"   ♻️ fallback re-render failed ({msg[:120]}); recutting the kept cut instead")
            fixes.add("recut")
    k = kit_of(f)
    undo = None
    if owner and "recut" in fixes and os.path.exists(os.path.join(k, "cut.orig.mp4")):
        undo = (os.path.join(k, "cut.mp4.prev"), os.path.join(k, "kit.json.prev"))  # if no new recut: keep the current one
        shutil.copy(os.path.join(k, "cut.mp4"), undo[0])
        shutil.copy(os.path.join(k, "kit.json"), undo[1])
    kit_original(f, restore=bool(undo))  # owner recuts start from the full first cut
    if "recut" in fixes:
        trim, why = recut_window(rec, f, owner=owner)
        if undo:
            if not trim:
                os.replace(undo[0], os.path.join(k, "cut.mp4"))
                os.replace(undo[1], os.path.join(k, "kit.json"))
            else:
                for p in undo:
                    os.path.exists(p) and os.remove(p)
        if trim:
            log(f"   ♻️ recut to {trim[0]:.1f}-{trim[1]:.1f}s: {why[:120]}")
            done.append(f"recut {trim[0]:.0f}-{trim[1]:.0f}s")
        elif strict:
            raise RuntimeError(why)
        else:
            log(f"   ♻️ no recut: {why[:160]}")
            done.append(f"no recut ({why[:80]})")
            fixes.discard("recut")
    if "recam" in fixes:
        fixes.discard("recam")
        msg = recam(k)
        done.append(msg)
        if msg.startswith("facecam re-found"):
            fixes.add("rerender")
    if not fixes & {"no_cam", "captions", "recut", "rerender"}:
        return "; ".join(done)
    drop = sorted(quoted_words(rec)) if "captions" in fixes and rec else []
    cmd = [sys.executable, os.path.join(HERE, "render_seam.py"), "--rerender-kit", kit_of(f)]
    if trim:
        cmd += ["--trim", f"{trim[0]:.2f},{trim[1]:.2f}"]
    if "no_cam" in fixes:
        cmd.append("--no-cam")
        done.append("no facecam")
    if "captions" in fixes:
        cmd += ["--drop-words", ",".join(drop), "--min-p", str(SECOND_MIN_P)]
        done.append("captions cleaned")
    r = sh(cmd, timeout=600)
    if r.returncode:
        raise RuntimeError((r.stderr or r.stdout).strip()[-200:])
    log(f"   ♻️ {(r.stdout.strip().splitlines() or ['re-rendered'])[-1]}" + (f"  dropped {drop}" if drop else ""))
    return "; ".join(done)


def recam(k):
    """Layout fix that keeps the streamer: re-run the face gate (given box -> cached box -> 2x corner search) on the
    kit's cut and point the kit at the box it finds. Never strips the cam; with no better box the clip keeps its cam
    and the re-review / owner decides."""
    kj = os.path.join(k, "kit.json")
    kit = json.load(open(kj))
    cam = kit.get("cam")
    if not cam or cam == "none":
        return "no facecam to re-find (gameplay-only clip)"
    try:
        import facecam
        fc = facecam.check_cam(os.path.join(k, "cut.mp4"), 0.0, kit.get("dur"), cam, kit.get("streamer", ""))
    except Exception as e:
        return f"facecam kept (re-detect failed: {str(e)[:80]})"
    r = fc.get("rect")
    if not r:
        return f"facecam kept (no better box: face in {fc.get('hits')}/{fc.get('n')} frames)"
    new = ",".join(map(str, r))
    if new == cam:
        return f"facecam kept (same box, face in {fc['hits']}/{fc['n']} frames)"
    kit["cam"] = new
    json.dump(kit, open(kj, "w"))
    log(f"   ♻️ facecam {cam} -> {new} ({fc['how']}, face in {fc['hits']}/{fc['n']})")
    return f"facecam re-found {new}"


# Owner 20 Nov ("recut the video too"): a panel comment also fixes the FOOTAGE, not only the text.
NOTE_RECUT = re.compile(r"\b(cut|trim|recut|shorter|too long|ends?|ending|start|starts|beginning|intro|outro|dead|"
                        r"boring part|menu|loading|black|dark|mid.?sentence|payoff|remove the|drop the|skip the)\b", re.I)
NOTE_NOCAM = re.compile(r"\b(no (face)?cam|without (the )?(face)?cam|(face)?cam (is )?(wrong|bad|broken|empty|black)|"
                        r"remove (the )?(face)?cam|gameplay only|minimap)\b", re.I)
NOTE_CAPS = re.compile(r"\b(caption|subtitle|subs)\b", re.I)


def note_fixes(rec, f, note):
    """Footage fixes for an owner comment: from the comment's own words + the clip's current reviewer reasons."""
    if not kit_of(f):
        return set()
    fixes = set()
    vs = (rec or {}).get("verdicts") or {}
    reasons = [vs[k].get("reason", "") for k in vs if not vs[k].get("pass") and not vs[k].get("skipped")]
    for t in reasons + [note]:
        for cls in learn.classify(t):
            if FIXES.get(cls) in ("recut", "recam", "captions"):
                fixes.add(FIXES[cls])
    if NOTE_RECUT.search(note) or any(DARK.search(t) for t in reasons):
        fixes.add("recut")
    if NOTE_NOCAM.search(note):
        fixes.add("no_cam")
    if NOTE_CAPS.search(note) and "garbled_text" in {c for t in reasons for c in learn.classify(t)}:
        fixes.add("captions")
    return fixes


def retitle(c, rec, tr, owner=""):
    """Rewrite TITLE/BANNER/CAPTION/PIN from what the visual reviewer SAW + the transcript and rebuild the thumbnail.
    Returns True when the text was rewritten (second_chance then reviews once more)."""
    f = c["file"]
    base = os.path.splitext(f)[0]
    txt = base + ".txt"
    if not os.path.exists(txt):
        return False
    old = open(txt, encoding="utf-8").read()
    vs = (rec or {}).get("verdicts") or {}
    seen = (vs.get("visual") or {}).get("what_happens") or ""
    why = " | ".join(vs[k].get("reason", "") for k in ("visual", "text", "sense") if k in vs and not vs[k].get("pass")
                     and not vs[k].get("skipped"))
    streamer = (re.search(r"^🎥 (?:#\d+\s+)?@(\S+)", old, re.M) or [None, ""])[1].strip()
    # 19 Nov: the same writer as render_seam (pipeline/titler.py): frames of the clip's own cut + cut-only transcript
    # + what the visual reviewer saw + the rejection reasons, then the claim check. No second, different prompt.
    try:
        import tempfile, titler
        try:
            rj = json.load(open(base + ".review.json"))
        except Exception:
            rj = {}
        kit = kit_of(f)
        cut = os.path.join(kit, "cut.mp4") if kit else f
        draft = {k: (re.search(rf"^{k.upper()}:[ \t]*(.+)$", old, re.M) or [None, ""])[1].strip() for k in titler.FIELDS}
        tmp = tempfile.mkdtemp(prefix="retitle_")
        fields, rep = titler.write(cut, rj.get("words") or [], rj.get("chat") or [], streamer, tmp,
                                   brief=(rj.get("meta") or {}).get("brief"), draft=draft, rejected=why, seen=seen, owner=owner,
                                   category=topic.clip_category(f, streamer))
        shutil.rmtree(tmp, ignore_errors=True)
        backend = rep.get("model") or "?"
        if rep.get("error") and fields == draft:
            raise RuntimeError(rep["error"])
        new = {k.upper(): v for k, v in fields.items()}
        vr = rep.get("verify") or {}
        log(f"retitle check: main event {rep.get('main_event')!r}, unverified "
            f"{[c['claim'] for c in vr.get('claims', []) if not c.get('ok')] or 'none'}")
    except Exception as e:
        log(f"retitle failed ({e})")
        return False
    if not new["TITLE"] or len(new["TITLE"]) > 80 or (new == {k.upper(): v for k, v in draft.items()} and not owner):
        log(f"retitle gave unusable/unchanged text: {new}")
        return False
    try:
        import profanity
        for pk in ("TITLE", "BANNER"):
            if new.get(pk):
                new[pk] = profanity.clean_text(new[pk])
    except Exception:
        pass
    shutil.copy(txt, base + ".txt.before-retitle")
    lines = old.splitlines()
    for k, val in new.items():
        if val:
            lines = [f"{k}: {val}" if ln.startswith(k + ":") else ln for ln in lines]
    updated_txt = "\n".join(lines) + "\n"
    open(txt, "w", encoding="utf-8").write(updated_txt)
    try:
        import render_seam
        tags_m = re.search(r"^TAGS:[ \t]*(.+)$", updated_txt, re.M)
        meta_sync = {"title": new.get("TITLE", ""), "banner": new.get("BANNER", ""),
                     "caption": new.get("CAPTION", ""), "pin": new.get("PIN", ""),
                     "tags": tags_m.group(1).strip() if tags_m else ""}
        render_seam.write_social(base, meta_sync, streamer,
                                 link=f"twitch.tv/{streamer}" if streamer else "")
    except Exception:
        pass
    if os.path.exists(base + ".thumb.jpg"):
        sh([sys.executable, os.path.join(HERE, "thumbs.py"), f, "--force"], timeout=180)
    log(f"retitled via {backend}: {new['TITLE']!r} (was {re.search(r'^TITLE: (.+)$', old, re.M)[1] if 'TITLE:' in old else '?'})"
        f"; re-reviewing {os.path.relpath(f, ROOT)}")
    return True


def try_censor(c, rec):
    """Owner (18 Nov): a clip denied for nudity may be posted once all nudity is black-boxed. Censor it once,
    then the censored version must pass all 3 reviewers again (visible nudity or a sex act = still FAIL)."""
    if not CENSOR_NSFW:
        return rec  # owner (18 Nov, final): keep skipping NSFW clips, no censored re-posts
    import censor
    f = c["file"]
    if os.path.exists(os.path.splitext(f)[0] + ".censor.json"):
        return rec  # already censored once; its second review was final
    try:
        ok, note = censor.censor(f)
    except Exception as e:
        ok, note = False, f"censor crashed: {e}"
    log(f"   🔲 censor: {'done' if ok else 'not possible'}: {note}")
    if not ok:
        save({**rec, "ts": time.time(), "censor": note})
        return rec
    return review(c, censored=True)


def unapprove(f):
    """Strict gate: a clip any reviewer FAILED is never left in any account's approved.txt (manual adds included)."""
    if kept(f):  # owner overrode the gate in the panel (Cancel), so a manual approve stands
        return
    for name in P.load_accounts():
        if P.remove_lines(os.path.join(P.account_paths(name)[0], "approved.txt"), lambda x: x == f):
            log(f"   ✂ removed from [{name}] approved.txt (a reviewer said FAIL)")


HIDDEN = os.path.join(STATE, "panel-hidden.txt")
CENSOR_NSFW = False  # True = black-box nudity (pipeline/censor.py) and re-review; owner chose to skip NSFW instead


def purge_hidden():
    """Owner (18 Nov): hiding a clip in the panel = 'remove it'. Never post it, take it off every approved.txt,
    and delete the clip and all its files (thumbnails, captions, review work) to free space."""
    if not os.path.exists(HIDDEN):
        return 0
    out_root = os.path.join(ROOT, "output") + os.sep
    n = 0
    for f in {ln.strip() for ln in open(HIDDEN) if ln.strip()}:
        f = os.path.abspath(f)
        if not f.startswith(out_root) or not f.endswith(".mp4"):
            continue  # only ever delete inside output/
        unapprove(f)
        base = os.path.splitext(f)[0]
        files = [p for p in glob.glob(glob.escape(base) + ".*") if os.path.isfile(p)]
        if not files:
            continue
        mb = sum(os.path.getsize(p) for p in files) / 1e6
        for p in files:
            os.remove(p)
        work = os.path.join(WORK, os.path.relpath(base, ROOT).replace("/", "_"))
        shutil.rmtree(work, ignore_errors=True)
        log(f"🗑 hidden in panel → deleted {os.path.relpath(f, ROOT)} ({len(files)} files, {mb:.0f} MB)")
        n += 1
    return n


REJECT_DELETE_S = 180  # owner (18 Nov): rejected clips are deleted 3 min after the verdict (panel shows a countdown)


def purge_rejected():
    """Delete clips whose final review is a FAIL, 3 min after the verdict (owner: also when already posted; the
    YouTube upload stays, only the local files go). Skips clips whose reviewer error still has its retry pending and
    anything outside output/."""
    out_root = os.path.join(ROOT, "output") + os.sep
    posted = set()
    for name in P.load_accounts():
        posted |= {p.get("file") for p in P.read_jsonl(os.path.join(P.account_paths(name)[0], "posted.jsonl"))}
    n = 0
    approved_any = set()
    for name in P.load_accounts():
        ap = os.path.join(P.account_paths(name)[0], "approved.txt")
        if os.path.exists(ap):
            approved_any |= {ln.strip() for ln in open(ap) if ln.strip()}
    hold_s = float(clipcfg.get("review").get("hold_expire_h", 12)) * 3600
    for f, r in reviews().items():
        if r.get("passed") or time.time() - r.get("ts", 0) < REJECT_DELETE_S:
            continue
        if kept(f):  # owner cancelled the delete in the panel (genuine clip, fix title/description by hand)
            continue
        if r.get("disposition") == "repair":
            continue  # second chance in flight (settle() always ends it with hold/reject/approve)
        keep_s = hold_s
        if r.get("disposition") == "hold" and any("spoiler" in h for h in rights.content_holds(f)):
            keep_s = max(hold_s, 7 * 86400)  # 20 Dec: ending clips wait for the owner a week, not hold_expire_h
        if r.get("disposition") in ("hold", "error") and (time.time() - r.get("ts", 0) < keep_s or f in approved_any):
            continue  # held for the owner (or reviewers were down): kept hold_expire_h hours, never once approved
        if r.get("errors") and not r.get("retry"):
            continue  # fail-closed error: it gets one more review first
        if r.get("second_chance_pending") and time.time() - r.get("ts", 0) < 1200:
            continue  # being repaired + re-reviewed right now (a crashed repair counts as rejected after 20 min)
        f = os.path.abspath(f)
        if not f.startswith(out_root) or not f.endswith(".mp4") or not os.path.exists(f):
            continue
        if r.get("disposition") != "hold":
            unapprove(f)
        base = os.path.splitext(f)[0]
        archive_decision(f)
        files = [p for p in glob.glob(glob.escape(base) + ".*") if os.path.isfile(p)]
        mb = sum(os.path.getsize(p) for p in files) / 1e6
        for p in files:
            os.remove(p)
        shutil.rmtree(os.path.join(WORK, os.path.relpath(base, ROOT).replace("/", "_")), ignore_errors=True)
        shutil.rmtree(base + ".kit", ignore_errors=True)
        why = next((f"{k}: {v.get('reason', '')}" for k, v in (r.get("verdicts") or {}).items() if not v.get("pass")), "")
        tag = " (posted earlier; YouTube copy stays)" if f in posted else ""
        log(f"🗑 rejected → deleted {os.path.relpath(f, ROOT)}{tag} ({len(files)} files, {mb:.0f} MB) — {why[:120]}")
        n += 1
    return n


DECISIONS = os.path.join(STATE, "decisions")


def archive_decision(f):
    """Keep the decision record of a deleted clip (output/youtube/decisions/) for analytics and audits."""
    p = decision.path_of(f)
    if os.path.exists(p):
        os.makedirs(DECISIONS, exist_ok=True)
        shutil.copy(p, os.path.join(DECISIONS, os.path.relpath(os.path.splitext(f)[0], ROOT).replace("/", "_") + ".json"))


def is_rejected(r):
    """Final FAIL: the policy said reject, or an old record (no disposition) that did not pass. Holds are not."""
    if not r or r.get("passed"):
        return False
    d = r.get("disposition")
    return d == "reject" or (d is None and not r.get("second_chance_pending"))


KIT_KEEP_S = 1800  # an approved clip's kit stays 30 min (late repairs), then goes (~60 MB each)


def purge_kits():
    """Second-chance kits are only needed until the review is final: drop them for approved clips, clips whose second
    chance already ran, and orphans whose clip is gone. Rejected clips lose theirs in purge_rejected()."""
    revs, n = reviews(), 0
    for k in glob.glob(os.path.join(ROOT, "output", "**", "*.kit"), recursive=True):
        f = k[:-4] + ".mp4"
        r = revs.get(f)
        old = time.time() - (r or {}).get("ts", 0) > KIT_KEEP_S
        src = os.path.join(k, "src.mp4")  # source window for the fallback repair (~150 MB): only until the review is final
        if os.path.exists(src) and r and old and r.get("disposition") not in ("repair", None):
            os.remove(src)
        if not os.path.exists(f) or (r and old and r.get("disposition") != "hold"
                                     and (r.get("passed") or r.get("second_chance"))):
            shutil.rmtree(k, ignore_errors=True)
            n += 1
    return n


KEEP = os.path.join(STATE, "keep.txt")
NOTES = os.path.join(STATE, "owner-notes.jsonl")  # panel comment box on kept clips (owner 20 Nov)


PASTED_VERDICT = re.compile(r"^\s*(✗\s*)?(t?e?xt|sense|visual)\s*:|^\s*(TITLE MISMATCH|INCOHERENT|NSFW|LAYOUT|GAMEPLAY)\b"
                            r"|still rejected \(\d/3\)|\bper the frames\b", re.I)


def owner_note_of(f):
    """The owner's latest panel comment on this clip, or ''. Reviewers read it as the owner's own judgement.
    20 Nov: a pasted reviewer verdict ('✗ sense: it ends mid-sentence') is NOT the owner's judgement; reviewers
    quoted it back as 'owner saw it ...' and failed the clip. Those are skipped here."""
    note = ""
    for r in P.read_jsonl(NOTES):
        if r.get("file") == f and r.get("note") and not PASTED_VERDICT.search(r["note"]):
            note = r["note"]
    return note


def _note_update(ts, **kw):
    with _lock, P.locked(NOTES):  # panel.py appends notes from another process
        rows = P.read_jsonl(NOTES)
        for r in rows:
            if r.get("ts") == ts:
                r.update(kw)
        tmp = NOTES + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            fh.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
        os.replace(tmp, NOTES)


def process_notes():
    """Owner 20 Nov: a kept clip + a comment + Send in the panel = rewrite its TITLE/BANNER/CAPTION/PIN following the
    comment (same scan-first titler), then run all 3 reviewers again. A pass approves it as usual; a fail keeps it
    (kept clips are never deleted) so the owner can comment again. One note per loop, oldest first."""
    q = [r for r in P.read_jsonl(NOTES) if r.get("status") == "queued"]
    if not q:
        return 0
    r = min(q, key=lambda x: x.get("ts", 0))
    f, note, ts = r["file"], r["note"], r["ts"]
    if PASTED_VERDICT.search(note):  # the owner pasted the reviewers' objection: fix it, don't treat it as a fact
        note = ("The reviewers objected: \"" + PASTED_VERDICT.sub("", note).strip() + "\". Rewrite the text so this "
                "objection no longer applies (claim only what the scan shows and he says). The owner believes the clip "
                "itself is good.")
    if not os.path.exists(f):
        _note_update(ts, status="failed", result="clip file is gone")
        return 0
    _note_update(ts, status="working", started=time.time())
    log(f"💬 owner note on {os.path.relpath(f, ROOT)}: {note[:160]!r} -> rewrite text + re-review")
    c = next((x for x in P.clips() if x["file"] == f), {"file": f})
    try:
        prev = reviews().get(f)
        fixes = note_fixes(prev, f, note)
        cut = ""
        if fixes:
            _note_update(ts, stage="re-rendering video: " + ", ".join(sorted(fixes)))
            log(f"   💬 footage fixes from the note: {', '.join(sorted(fixes))}")
            try:
                cut = rerender_fixes(f, prev, fixes, owner=note, strict=False)
            except Exception as e:  # a failed re-render must not lose the text rewrite + review
                log(f"   💬 re-render failed: {e}")
                cut = f"re-render failed ({str(e)[:80]})"
        _note_update(ts, stage="rewriting text")
        changed = retitle(c, prev, "", owner=note)
        if not changed and fixes and os.path.exists(os.path.splitext(f)[0] + ".thumb.jpg"):
            sh([sys.executable, os.path.join(HERE, "thumbs.py"), f, "--force"], timeout=180)
        _note_update(ts, stage="3 reviewers")
        rec = review(c, repaired=True)  # repaired: no second-try audit after this review
        v = rec.get("verdicts") or {}
        why = next((f"{k}: {v[k].get('reason', '')}" for k in ("visual", "text", "sense")
                    if k in v and not v[k].get("pass") and not v[k].get("skipped")), "")
        res = "approved 3/3" if rec.get("passed") else f"still rejected ({rec.get('votes')}/3) — {why}"
        _note_update(ts, status="done", passed=bool(rec.get("passed")), text_changed=bool(changed),
                     video=cut or "text only", result=(f"[video: {cut}] " if cut else "") + res[:300],
                     done=time.time())
    except Exception as e:
        log(f"owner note failed: {e}")
        _note_update(ts, status="failed", result=str(e)[:200])
    return 1


def kept(f):
    """Owner 20 Nov: panel 'Cancel' on a rejected clip = it is a genuine good clip that only needs its title or
    description fixed by hand. Kept clips are never auto-deleted, get no second-try audit, and a manual approve
    after the edit is not undone by the strict gate. One path per line in output/youtube/keep.txt (substring match)."""
    try:
        keep = [l.strip() for l in open(KEEP) if l.strip()]
    except OSError:
        return False
    return any(k in f for k in keep)


def sync_approved():
    """Remove every clip whose latest review has a FAIL from all approved.txt files. Returns removed count."""
    failed = {f for f, r in reviews().items() if is_rejected(r) and not kept(f)}
    n = 0
    for name in P.load_accounts():
        gone = P.remove_lines(os.path.join(P.account_paths(name)[0], "approved.txt"), lambda x: x in failed)
        for x in set(gone):
            log(f"✂ removed from [{name}] approved.txt (reviewer FAIL): {os.path.relpath(x, ROOT)}")
        n += len(gone)
    return n


def approve(c):
    """Write the clip into each account's approved.txt that may post it (publish.py watchers pick it up)."""
    f = c["file"]
    accs = P.load_accounts()
    who = P.streamer_of(c)
    for name, acc in accs.items():
        own = {x.lower().removeprefix("yt:") for x in acc.get("streamers", [])}
        claimed = {x.lower().removeprefix("yt:") for k, v in accs.items() if k != name
                   for x in v.get("streamers", [])} - own
        if who in claimed:
            continue  # a streamer another account claims is never posted here
        state, _ = P.account_paths(name)
        if not os.path.isdir(state):
            continue
        if P.add_lines(os.path.join(state, "approved.txt"), [f]):
            log(f"   → approved for [{name}]")


# ---------- which clips ----------

def todo(a):
    done, posted = reviews(), P.posted()
    out = []
    for c in P.clips():
        f = c["file"]
        if P.awaiting_lane_routing(c):
            continue  # casual.py must finish music/platform routing before reviewers see final metadata
        r = done.get(f)
        if title_pending(f) and not (r or {}).get("passed"):
            r = None  # 2 Dec: placeholder title from a model outage: re-title + review fresh, old error records don't count
        if r and not (r.get("errors") and r.get("retry", 0) < 1 and not r.get("passed")):
            continue  # reviewed (errors get one retry)
        if (c.get("score") or 0) < a.min_score:
            continue
        age_h = (time.time() - (c.get("ready") or os.path.getmtime(f))) / 3600
        if a.max_age and age_h > a.max_age:
            continue
        base = os.path.splitext(f)[0]
        newest = max(os.path.getmtime(p) for p in [f] + [base + ".txt"]
                     if os.path.exists(p))
        if time.time() - newest < a.settle:
            continue  # sidecars may still be written
        if f in posted:
            continue
        out.append(c)
    return out


def title_pending(f):
    return os.path.exists(os.path.splitext(f)[0] + ".title_pending")


def model_down():
    """'usage limit until 03:12' while llm.py knows the model can't answer, else ''. Every reviewer would error and
    burn the clip's one retry, so the queue waits instead."""
    try:
        import llm
        d = llm.down()
        return f"{d.get('kind', 'down')} until {time.strftime('%H:%M', time.localtime(d['until']))}" if d else ""
    except Exception:
        return ""


def fix_pending_title(f):
    """Re-title a clip whose text is the outage placeholder (retitle.py: titler from the final cut, cover + IG/TikTok
    text rebuilt). True = ready for review. After 3 failed tries the flag goes and the reviewers judge it as is."""
    flag = os.path.splitext(f)[0] + ".title_pending"
    try:
        st = json.load(open(flag))
    except Exception:
        st = {}
    try:
        import retitle
        res = retitle.retitle(f, False)
    except Exception as e:
        res = f"error {type(e).__name__}: {e}"
    if res == "ok" or res.startswith("kept old"):
        os.remove(flag)
        log(f"   re-titled after the outage ({res}): {os.path.relpath(f, ROOT)}")
        return True
    st["tries"] = st.get("tries", 0) + 1
    st["last"] = res[:200]
    if model_down() or st["tries"] < 3:
        json.dump(st, open(flag, "w"))
        log(f"   re-title waits ({res[:120]}): {os.path.relpath(f, ROOT)}")
        return False
    os.remove(flag)
    log(f"   re-title gave up after {st['tries']} tries ({res[:120]}); reviewing as is: {os.path.relpath(f, ROOT)}")
    return True


def cmd_once(a):
    down = model_down()
    if down:
        log(f"model {down}: review paused (clips wait, no retry is used up)")
        return 0
    rows = todo(a)[: a.limit or None]
    if not rows:
        log("nothing waiting")
    for c in rows:
        purge_rejected()  # keep the 3-min promise while a long batch is being reviewed
        fresh = title_pending(c["file"])
        if fresh and not fix_pending_title(c["file"]):
            continue
        prev = reviews().get(c["file"])
        rec = review(c)
        if prev and prev.get("errors") and not fresh:  # an outage-placeholder clip starts with a clean retry
            rec["retry"] = prev.get("retry", 0) + 1
            save(rec)
    return len(rows)


def cmd_watch(a):
    try:  # a note left 'working' by a killed worker is orphaned: run it again
        rows = P.read_jsonl(NOTES)
        stuck = [r for r in rows if r.get("status") == "working"]
        for r in stuck:
            r["status"] = "queued"
        if stuck:
            with open(NOTES + ".tmp", "w", encoding="utf-8") as fh:
                fh.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
            os.replace(NOTES + ".tmp", NOTES)
            log(f"💬 re-queued {len(stuck)} owner note(s) a restart interrupted")
    except Exception as e:
        log(f"note recovery failed: {e}")
    log(f"watching for clips (min score {a.min_score}, max age {a.max_age} h, visual model {VISUAL_MODEL}); "
        f"gate is {'ON' if gate_on() else 'off'}")
    while True:
        try:
            purge_hidden()
            purge_rejected()
            purge_kits()
            sync_approved()
            process_notes()
            cmd_once(a)
            if os.environ.get("POSTMORTEM_AUTO") == "1":  # 29 Nov: opt-in, each run is a Claude Sonnet call
                import postmortem  # every 10 final rejections (or 6 in a row): study them all, fix the pipeline
                postmortem.maybe_run(log)
        except Exception as e:
            log(f"loop error: {e}")
        time.sleep(a.every)


def cmd_clip(a):
    for f in a.files:
        f = os.path.abspath(f)
        c = next((x for x in P.clips() if x["file"] == f), {"file": f})
        print(json.dumps(review(c)["verdicts"], indent=2, ensure_ascii=False))


def cmd_status(a):
    rows = sorted(reviews().values(), key=lambda r: r["ts"], reverse=True)[: a.limit or 15]
    print(f"gate: {'ON' if gate_on() else 'off'}   reviewed: {len(reviews())}   "
          f"approved: {sum(1 for r in reviews().values() if r.get('passed'))}")
    for r in rows:
        v = r["verdicts"]
        print(f"{datetime.fromtimestamp(r['ts']):%H:%M} {'✅' if r['passed'] else '❌'} "
              + " ".join(f"{k[0].upper()}:{v[k].get('verdict', 'PASS' if v[k].get('pass') else 'FAIL')}"
                         for k in ("visual", "text", "sense"))
              + f"  {os.path.relpath(r['file'], ROOT)}")


def cmd_gate(a):
    m = (a.files or [""])[0]
    if m not in ("on", "off"):
        sys.exit(f"gate is {'on' if gate_on() else 'off'}; use: review.py gate on|off")
    os.makedirs(STATE, exist_ok=True)
    open(GATE, "w").write(m)
    log(f"gate → {m}" + (": auto/sleep posting now needs 3/3 reviewer approval" if m == "on" else ""))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["watch", "once", "clip", "status", "gate"])
    ap.add_argument("files", nargs="*")
    # owner (18 Nov): review ALL clips, every one ends green (posts) or red (deleted after 3 min)
    ap.add_argument("--min-score", type=float, default=0, help="only review clips with pipeline score >= this")
    ap.add_argument("--max-age", type=float, default=0, help="only clips rendered in the last N hours (0 = any)")
    ap.add_argument("--settle", type=float, default=90, help="wait N s after the last file write")
    ap.add_argument("--every", type=float, default=45)
    ap.add_argument("--limit", type=int, default=0)
    a = ap.parse_args()
    {"watch": cmd_watch, "once": cmd_once, "clip": cmd_clip, "status": cmd_status, "gate": cmd_gate}[a.cmd](a)


if __name__ == "__main__":
    main()
