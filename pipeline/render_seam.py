#!/usr/bin/env python3
"""Seam-style vertical clip renderer, v3 (STYLE.md): story structure + chat as content.

  .venv/bin/python pipeline/render_seam.py SRC --cam x,y,w,h --start S --len L
       [--chat chat.json --spike T] [--type auto|talk|game] [--streamer NAME] --out OUT.mp4

Story: BUILD-UP (clean single-subject shots: game / streamer / calm chat)
       -> MOMENT (what happened) -> REACTION (streamer + chat flooding, together on screen).
A curiosity banner stays pinned on top for the whole clip.
chat.json: [[t_seconds_from_window_start, user, "#RRGGBB", text], ...]

  ... --out OUT.mp4 --kit OUT.kit             # render and keep a kit (cut + plan) for review repairs
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile, time, zlib
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "fonts")
W, H = 1080, 1920
SEAM = 960
MODEL = os.environ.get("WHISPER_MODEL", "mlx-community/whisper-large-v3-turbo")  # fix 3 (19 Nov): small garbled 26 clips + 36 gate skips
STOP = set("the a an and or but so to of in on at it is i you he she we they this that was be are for with my me your just like oh yeah okay".split())
PINK = "&HA34FFF&"  # pink #FF4FA3 in ASS BGR (chat names only; captions are white/grey since 18 Nov)
GREY = "&H9A9A9A&"  # caption words not spoken yet
HYPE = set("bro bruh what why how crazy insane broke broken bug bugged glitch lag lagging tpose dead dying never always nobody everyone literally actually seriously wait stop help police cops money game rockstar".split())
NAME_COLORS = ["#FFD24A", "#3FD0C9", "#F0A63A", "#8AB4FF", "#7CDB6E", "#FF7A59", "#C792EA"]

# layout -> chat panel (bottom y, font size, lines) ; label y ; serif-word y
CHAT_PANEL = {"chat": (1700, 66, 11), "blackchat": (1400, 76, 11), "camchat": (1600, 64, 7), "react": (1885, 52, 5)}
LABEL_Y = {"letterbox": 1315, "stack": SEAM, "split": SEAM, "cam": 1250, "game": 1390, "full": 1360, "punch": 1360, "chat": 1440, "blackchat": 1400, "camchat": 1000, "react": 1290}
EMPH_Y = {"split": 1720, "punch": 1340, "cam": 1400, "camchat": 820}

LANGS = {  # on-screen strings (1 Dec: DE translations removed, EN only)
    "en": {"name": "English", "live": "● LIVE NOW", "follow": "FOLLOW FOR MORE", "mono": "Departure Mono", "serif": "Instrument Serif", "cond": "DIN Condensed"},
}


def sh(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode:
        sys.exit(f"command failed: {' '.join(cmd)[:300]}\n{r.stderr[-2000:]}")
    return r.stdout


def audio_rms(src, start, length, sr=16000):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(length), "-i", src,
                          "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"], capture_output=True).stdout
    a = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
    n = len(a) // (sr // 10)
    return np.sqrt((a[: n * (sr // 10)].reshape(n, -1) ** 2).mean(1) + 1e-9)  # 10 Hz envelope


# letters outside Latin (+ Latin Extended) or a broken-byte replacement char = whisper junk
GARBLED = re.compile(r"[�Ͱ-᷿⺀-﫿가-힯]")


def transcribe(src, start, length, tmp):
    import mlx_whisper
    wav = os.path.join(tmp, "a.wav")
    sh(["ffmpeg", "-v", "error", "-y", "-ss", str(start), "-t", str(length), "-i", src, "-ac", "1", "-ar", "16000", wav])
    r = mlx_whisper.transcribe(wav, path_or_hf_repo=MODEL, word_timestamps=True, condition_on_previous_text=False)
    out = []
    for seg in r["segments"]:
        if re.search(r"thank(s| you) for watching|subscribe to (my|the) channel|subtitles by", seg.get("text", ""), re.I):
            continue  # classic whisper hallucinations on silence
        if seg.get("no_speech_prob", 0) > 0.6 and seg.get("avg_logprob", 0) < -0.8:
            continue  # music / noise, not speech
        for x in seg.get("words", []):
            w = x["word"].strip()
            if not re.search(r"[A-Za-z0-9]", w):
                continue  # whisper hallucinations over music ("øøøø", "♪")
            if re.search(r"[*\[\]()♪]", w):
                continue  # sound tags burned in as captions: "*LAUGHS*", "[Music]", "(laughing)" (18 Nov review)
            if x.get("probability", 1.0) < 0.30:
                continue  # filter hallucinated low-confidence words over music/noise
            if GARBLED.search(w):
                continue  # 18 Nov review: "uri�", "intendหGreat" burned in on a DE clip: foreign-script junk
            if len(out) >= 3 and all(o["w"].lower() == w.lower() for o in out[-3:]):
                continue  # same word looping
            out.append({"w": w, "s": float(x["start"]), "e": float(x["end"]), "p": round(float(x.get("probability", 1)), 3)})
    return out


def keep_segments(words, lo, hi, pad=0.08, gap=0.30):
    """Speech spans inside [lo, hi] with pauses removed (reference: no pause >= 0.25 s)."""
    segs = []
    for w in words:
        s, e = max(lo, w["s"] - pad), min(hi, w["e"] + pad)
        if e <= s:
            continue
        if segs and s - segs[-1][1] < gap:
            segs[-1][1] = max(segs[-1][1], e)
        else:
            segs.append([s, e])
    return segs or [[lo, hi]]


def drop_black(src, start, length, segs, keep=None):
    """Cut loading screens / black stretches (> 0.4 s) out of the keep segments. `keep` = (a, b): never cut there
    (moment .. reaction floor: a death fade-to-black is part of the payoff)."""
    log = subprocess.run(["ffmpeg", "-v", "info", "-ss", str(start), "-t", str(length), "-i", src, "-an",
                          "-vf", "scale=320:-2,blackdetect=d=0.4:pix_th=0.12", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    blacks = [(float(m.group(1)) + 0.15, float(m.group(2)) - 0.15)
              for m in re.finditer(r"black_start:([\d.]+) black_end:([\d.]+)", log)]
    for bs, be in blacks:
        if keep and bs < keep[1] and be > keep[0]:
            continue
        out = []
        for s0, e0 in segs:
            if be <= s0 or bs >= e0:
                out.append([s0, e0]); continue
            if bs > s0 + 0.2: out.append([s0, bs])
            if be < e0 - 0.2: out.append([be, e0])
        segs = out or segs
    return segs


def clean_edges(src, start, segs, words, moment, cam=None, sw=1920, sh_=1080, fps=4, min_keep=10.0, floor=None):
    """Post-mortem 18 Nov 23:31: clips opened or ended on near-black night/stealth stretches, pause/map/radio-wheel
    screens and blurred transitions. Drops LEADING / TRAILING stretches where the gameplay (facecam box and always-black
    letterbox bars masked out) is near-black (mean luma < 12), blurred (sharpness < 25 % of the clip median) or a
    frozen menu (no motion + flat colour), never past the moment, then re-snaps the end to the last finished sentence.
    -> (segs, note) or (None, reason) when less than min_keep seconds of clean footage holds the moment."""
    import cv2
    a0, b0 = segs[0][0], segs[-1][1]
    fw, fh = 320, 180
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{start + a0:.3f}", "-t", f"{b0 - a0:.3f}", "-i", src, "-an",
                          "-vf", f"fps={fps},scale={fw}:{fh}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True).stdout
    n = len(raw) // (fw * fh * 3)
    if n < 8:
        return segs, "too few frames to check"
    fr = np.frombuffer(raw[: n * fw * fh * 3], np.uint8).reshape(n, fh, fw, 3).astype(np.float32)
    y = fr @ np.array([0.299, 0.587, 0.114], np.float32)
    mask = np.median(y, 0) > 8  # always-black letterbox bars are not "dark gameplay"
    try:
        cx, cy, cw, ch = (int(v) for v in str(cam).split(","))
        mask[int(cy * fh / sh_): int((cy + ch) * fh / sh_), int(cx * fw / sw): int((cx + cw) * fw / sw)] = False
    except ValueError:
        pass
    if mask.mean() < 0.2:
        return segs, "no gameplay area to check"
    luma = y[:, mask].mean(1)
    lap = np.array([cv2.Laplacian(f, cv2.CV_32F)[mask].var() for f in y])
    sat = (fr.max(3) - fr.min(3))[:, mask].mean(1)
    motion = np.r_[99.0, np.abs(np.diff(y, axis=0))[:, mask].mean(1)]
    dark = luma < 12
    blur = lap < 0.25 * np.median(lap)
    menu = (motion < 0.6) & (sat < 30) & ~dark
    bad = dark | blur | menu
    t = a0 + np.arange(n) / fps
    good4 = np.array([not bad[i: i + 4].any() and i + 4 <= n for i in range(n)])  # 1 s of clean footage in a row
    i0 = int(np.argmax(good4)) if good4.any() else n
    j0 = max((i + 3 for i in range(n) if good4[i]), default=-1)
    na = min(t[i0] if i0 < n else b0, moment - 1.0)
    nb = max(t[j0] + 1.0 / fps if j0 >= 0 else a0, moment + 1.0)
    cut_tail = nb < b0 - 0.3
    if cut_tail:  # re-snap: end on the last finished sentence inside the clean part (never before the moment)
        done = [w["e"] for w in words if moment + 1.0 <= w["e"] <= nb and re.search(r"[.?!]$", w["w"])]
        spoken = [w["e"] for w in words if moment + 1.0 <= w["e"] <= nb]
        if done:
            nb = min(nb, done[-1] + 0.3)
        elif spoken:
            nb = min(nb, spoken[-1] + 0.3)
    if floor is not None:  # reaction floor: crash/death frames are blurred or dark, but they ARE the payoff
        nb = max(nb, min(b0, floor))
        cut_tail = nb < b0 - 0.3
    out =[[float(max(s, na)), float(min(e, nb))] for s, e in segs if e > na and s < nb]
    out = [s for s in out if s[1] - s[0] > 0.05]
    kept = sum(e - s for s, e in out)
    why = lambda m: f"{int(dark[m].sum())} dark/{int(blur[m].sum())} blurred/{int(menu[m].sum())} menu frames"
    if kept < min_keep:
        return None, f"only {kept:.1f}s of clean footage around the moment ({why(slice(None))})"
    lead, tail = na - a0, b0 - nb
    if lead < 0.2 and tail < 0.2:
        return segs, "clean"
    return out, (f"cut {lead:.1f}s lead + {tail:.1f}s tail ({why(t < na)} / {why(t > nb)})"
                 + (f", end snapped to {nb:.1f}s" if cut_tail else ""))


def remap(t, segs):
    acc = 0.0
    for s, e in segs:
        if t < s:
            return acc
        if t <= e:
            return acc + t - s
        acc += e - s
    return acc


def ass_time(t):
    t = max(0, t)
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:05.2f}"


def esc(s):
    s = re.sub(r"[\U00010000-\U0010FFFF☀-➿️‍]", "", s).strip()
    return s.replace("{", "(").replace("}", ")").replace("\\", "")


def ass_color(hexcol, user=""):
    if not re.fullmatch(r"#[0-9A-Fa-f]{6}", hexcol or ""):
        hexcol = NAME_COLORS[zlib.crc32(user.encode()) % len(NAME_COLORS)]
    rgb = [int(hexcol[i:i + 2], 16) for i in (1, 3, 5)]
    lum = 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]
    if lum < 140:  # dark Twitch name colours vanish on the dark panel: lift them
        rgb = [int(c + (255 - c) * (1 - lum / 140) * 0.75) for c in rgb]
    return "&H%02X%02X%02X&" % (rgb[2], rgb[1], rgb[0])


# ---------------------------------------------------------------- moment + meta

def find_moment(env, spike, length):
    """Loudest half-second shortly before the chat spike (chat reacts ~2-15 s late)."""
    sm = np.convolve(env, np.ones(5) / 5, mode="same") if len(env) > 5 else env
    if spike is None:
        return float(np.argmax(sm)) / 10 if len(sm) else length / 2
    a, b = int(max(0, spike - 16) * 10), int(max(1, min(length, spike - 1)) * 10)
    if b - a < 5:
        return min(spike, length * 0.7)
    return (a + int(np.argmax(sm[a:b]))) / 10


# REACTION FLOOR (20 Nov, user: "payoff reaction also got cut off too soon"). find_moment() lands on his loudest
# half-second, which is usually the START of the reaction, and every cut step only kept 1-4 s after it. The floor is
# where his audio energy is back at its pre-moment baseline + REACT_PAD, never earlier than moment + REACT_MIN.
# No cut step (model END, silence trim, edge trim, fixed fallback windows) may end the clip before it; length over
# a Short is taken from the OLDEST setup by cap_segments(), so extra context still comes from an earlier start.
REACT_MIN, REACT_PAD, REACT_MAX = 6.0, 1.5, 20.0


def reaction_end(env, moment, length, calm_s=1.0, over_db=3.0, max_after=REACT_MAX):
    """Window second where the reaction after `moment` has died down: the 1 s-smoothed audio level stays within
    `over_db` of the pre-moment baseline (median of moment-25 .. moment-3) for `calm_s`. Searched up to moment +
    max_after; never calms -> that cap (a long laughing fit keeps the whole search span)."""
    env = np.asarray(env, np.float32)
    n = len(env)
    m = int(moment * 10)
    if n < 20 or m >= n - 1:
        return min(length, moment)
    db = 20 * np.log10(np.convolve(env, np.ones(10) / 10, mode="same") + 1e-6)
    pre = db[max(0, m - 250): max(1, m - 30)]
    base = float(np.median(pre)) if len(pre) >= 10 else float(np.percentile(db, 30))
    calm = db <= base + over_db
    need, i0, i1 = int(calm_s * 10), m + 10, min(n, int((moment + max_after) * 10))
    run = 0
    for i in range(i0, i1):
        run = run + 1 if calm[i] else 0
        if run >= need:
            return min(length, (i - need + 1) / 10)
    return min(length, i1 / 10)


def reaction_floor(env, moment, length):
    """-> (floor, reaction_end): the earliest second any cut may end on (window clock)."""
    re_ = reaction_end(env, moment, length)
    return min(length, max(moment + REACT_MIN, re_ + REACT_PAD)), re_


def learned(limit=2500):
    """research/LEARNED.md: lessons the hourly learning agent distilled from Shorts that are working right now."""
    p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "research", "LEARNED.md")
    try:
        txt = "\n".join(ln for ln in open(p, encoding="utf-8").read().splitlines() if ln.startswith("- "))[:limit]
    except OSError:
        return ""
    out = f"Lessons from Shorts that are working right now (follow them):\n{txt}\n" if txt else ""
    try:  # + root-cause rules from the batch post-mortems (pipeline/postmortem.py -> research/POSTMORTEM.md)
        pm = [ln for ln in open(os.path.join(os.path.dirname(p), "POSTMORTEM.md"), encoding="utf-8").read().splitlines()
              if ln.startswith("- ")]
        if pm:
            out += ("Root-cause rules from the post-mortems of rejected batches (each tagged with the stage it is "
                    "about; follow the ones for your job):\n" + "\n".join(pm) + "\n")
    except OSError:
        pass
    try:  # + rules learned from every reviewer rejection (pipeline/learn.py -> research/REJECTIONS.md)
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from learn import rules_text
        out += rules_text()
    except Exception:
        pass
    return out



def _display(streamer):
    """'sweet_anita' -> 'Sweet Anita' (titler.DISPLAY), so the draft title never starts from the raw login."""
    try:
        import titler
        return titler.DISPLAY.get((streamer or "").lower(), streamer)
    except Exception:
        return streamer


def _voice_rules():
    """30 Nov: the shared 25-44 gamer voice (titlestyle.VOICE), '' if unavailable."""
    try:
        import titlestyle
        return titlestyle.VOICE
    except Exception:
        return ""


def _pin_rule():
    try:
        import titlestyle
        return titlestyle.PIN_RULE
    except Exception:
        return "binary debate question about this clip ('Who's actually at fault here?')"


def _pronoun_note(streamer):
    """29 Nov: she/they streamers (config streamer_pronouns) -> one prompt line; '' otherwise."""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import clipcfg
        return clipcfg.pronoun_note(streamer)
    except Exception:
        return ""

def claude_meta(words, chat, spike, moment, hint, streamer, out_txt, link="", ad=False, brief=None, category=""):
    """One small-model call (z.ai GLM via `claudia`, Claude Haiku as backup; see llm.py): type, banner, caption.
    brief: the context gate's understanding of the moment (moment.py), which saw the frames; it is ground truth."""
    tr = " ".join(f"[{w['s']:.1f}s]{w['w']}" if i % 4 == 0 else w["w"] for i, w in enumerate(words))[:2600]
    ch = " | ".join(f"[{m[0]:.0f}s] {m[1]}: {m[3]}" for m in chat if m[0] > (spike or 0) - 25)[:1600]
    bt = ""
    try:
        from moment import brief_text
        bt = brief_text(brief)
    except Exception:
        pass
    if bt:
        cs, ce = (brief or {}).get("start"), (brief or {}).get("end")
        bt = ("MOMENT BRIEF from the senior editor, who LOOKED AT THE FRAMES (ground truth, build everything on it):\n"
              + bt + (f"Suggested cut: {cs}-{ce}s.\n" if cs is not None and ce is not None else "") +
              "TITLE, BANNER, CAPTION and PIN must be about THIS beat and THIS reason it works (the contrast / "
              "absurdity / fail named in WHY IT WORKS), using only SETUP and BEAT facts. Never mention anything that is "
              "not in the brief or plainly said. The CUT must hold the whole SETUP and end after the BEAT's reaction.\n\n")
    import topic
    lb, gtag, btag = topic.label(category), topic.hashtag(category), topic.broad_tag(category)
    stag = f"#{re.sub(r'[^A-Za-z0-9_]', '', streamer) or 'streamer'}"
    prompt = (
        "You edit viral livestream clips (TikTok/Reels/Shorts) for an audience of 25-44-year-old gamers.\n"
        + _voice_rules() +
        f"Stream: {topic.what(category)}" + (f" (Twitch category: {category})" if category else "") + ".\n"
        f"Streamer: {_display(streamer)}. Something happened around {moment:.0f}s; chat exploded at {spike or moment:.0f}s.\n"
        + _pronoun_note(streamer) + bt +
        f"Streamer transcript with times: \"{tr}\"\nLive chat with times: \"{ch}\"\n\n"
        "1) TYPE: 'game' if the moment is caused by what is on screen: the game (bug, lag, glitch, jump scare, chaos, "
        "fail, clutch, crazy NPC or story dialogue) or, on IRL / Just Chatting streams, something that happens (a "
        "stranger, a fall, a reveal, a guest, a reaction to a video). 'talk' if it's the streamer saying something "
        "funny/intriguing/controversial that isn't about what just happened on screen.\n"
        "TRUTH RULE (most common reviewer rejection): you only get the transcript and chat, you CANNOT see the video. "
        "BANNER, CAPTION, TITLE and PIN may only describe what the streamer actually SAYS between START and END (or what "
        "chat clearly confirms happens on screen). Never invent an event (fight, chase, crash, misclick, flight, stunt, "
        "what an NPC or a person did) and never promise an off-screen payoff ('until this happened', 'then this happened', "
        "'what stopped him'). If unsure what happened on screen, write about the streamer's reaction. Jokes, innuendo and "
        "slang are fine (only visible nudity is banned, and that is checked on the video).\n"
        "2) BANNER: the text pinned on top for the whole clip. 3-6 words max. Build CURIOSITY and TENSION about what's "
        "about to happen or what he's trying to do (only things the transcript shows happen), and NEVER reveal the "
        "outcome or final punchline (e.g. 'he had no idea what was ahead', 'chat warned him. he didn't listen'). "
        "Lowercase, no hashtags, max 1 emoji at the end. No story spoilers. "
        "Chat is the writers' room: if chat coined a funny phrase or nickname for this moment (e.g. 'GG cam', "
        "'new meme template just dropped', a pun on the streamer's name), reuse it.\n"
        "3) CAPTION: one lowercase line + one question to farm comments, 1-2 emoji.\n"
        f"4) TAGS: exactly 4 hashtags, in this order: {stag} (the streamer), then ONE niche tag for what happens in "
        "this exact moment" + (f" (e.g. {gtag}glitch {gtag}funny {gtag}fail)" if gtag else " (e.g. #irlfail #funnystream)")
        + (f", then {gtag}" if gtag else ", then one more topic tag") + f", then {btag}. Never #fyp or #viral.\n"
        "5) TITLE: Shorts title, max 70 characters. " + topic.title_shape(category, streamer or "name") +
        " Max 1 emoji, no story spoilers.\n"
        "6) PIN: our own pinned comment for YouTube. YouTube viewers weren't in the stream, so they're outsiders: give "
        "them a side to take: a " + _pin_rule() + ". Max 12 words, max 1 emoji.\n"
        "7) CUT: where the clip starts and ends, in seconds on the transcript's clock. It must contain the moment "
        f"({moment:.0f}s) and the reaction after it, up to {CUT_MAX:.0f} s for TYPE game and {CUT_MAX_TALK:.0f} s for "
        "TYPE talk. CONTEXT FIRST: start where a stranger understands the situation (where he is, what he is trying to "
        "do, what was just said that leads to the moment). 30 Nov (Shorts Feed data): for a game beat that is usually only "
        "4-15 s before it; the finished Short aims at ~26 s. Silences and pauses are cut out automatically afterwards. For talk: chat often explodes MID-story, so keep "
        "going until the streamer has finished the point (the reason, the punchline, the conclusion), not where chat "
        "spiked.\n"
        "   - STANDS ALONE: start where the setup begins, the first line a stranger needs. Never start on a pronoun "
        "('that', 'he', 'it'), a 'so anyway', mid-sentence, or an answer to a question asked earlier: move the start back.\n"
        "   - No dead air or small talk at the start: the first 2 seconds must already be part of the story.\n"
        "   - Avoid stretches where he is in the pause menu / map / loading screen or the capture is off, and never end on "
        "a menu, autosave or the end of the stream.\n"
        "   - END right after the reaction lands, on a finished sentence. Fix missing context by starting EARLIER, "
        "never by cutting the payoff or reaction short.\n"
        "8) FIXES: words the speech-to-text clearly misheard in the transcript, only NAMES and TERMS (streamer names, "
        f"{'places/characters of ' + lb if lb else 'game'} names, slang, other games), as wrong>right pairs, comma "
        "separated, the wrong side one word exactly as it appears, e.g. 'fortnight>Fortnite'. Never change "
        "normal words. 'none' if nothing.\n"
        "9) FX: the red full-screen flash effect, used ONLY for: 'shock' = a sudden big beat (jump scare, crash, "
        "explosion, getting shot/killed, a scream or gasp, an unbelievable reveal); 'bruh' = a fail or dumb beat (someone "
        "does something stupid, an epic fail, a 'bro what' / disappointed moment). Everything else = 'none' (funny talk, "
        "stories, chill driving, hype without one clear shock beat). When unsure: none.\n"
        "10) FXAT: if FX is shock or bruh, the second on the transcript's clock where the beat lands; else 'none'.\n"
        "Never use stream inside jokes without context; the banner must make sense to someone who never watched him.\n"
        + learned() +
        "Reply exactly 11 lines:\nTYPE: game|talk\nBANNER: ...\nCAPTION: ...\nTAGS: ...\nTITLE: ...\nPIN: ...\n"
        "START: <seconds>\nEND: <seconds>\nFIXES: ...\nFX: shock|bruh|none\nFXAT: <seconds>|none")
    meta = {"type": hint if hint in ("talk", "game") else "game", "banner": "", "caption": "", "tags": "", "title": "", "pin": "",
            "start": "", "end": "", "fixes": "", "fx": "none", "fxat": "", "game": category or ""}
    if bt:
        meta["brief"] = {k: brief.get(k) for k in ("setup", "beat", "why", "chat_about", "score", "start", "end", "model",
                                                   "beat_at", "payoff_pts", "stakes", "legible", "surprise", "kind", "cutscene", "streamer_caused")}
    try:
        from llm import ask
        out, backend = ask(prompt, 120, ok=lambda o: "BANNER:" in o)
        print(f"meta via {backend}", flush=True)
        for k in ("type", "banner", "caption", "tags", "title", "pin", "start", "end", "fixes", "fx", "fxat"):
            m = re.search(rf"^{k.upper()}:\s*(.+)$", out, re.M)
            if m:
                meta[k] = m.group(1).strip().strip('"')
        meta["type"] = "talk" if "talk" in meta["type"].lower() else "game"
    except Exception as e:
        print(f"claude meta failed ({e}); using hint {hint}", flush=True)
        meta["llm_failed"] = str(e)[:200]
    # both LLMs down (rate limit, outage): never upload an empty or generic title
    who = streamer or "streamer"
    tl = topic.title_label(category)
    meta["title"] = meta["title"] or (f"{tl} got {who} like 😭 - {who}" if tl else f"{who} was NOT ready 😭 - {who}")
    meta["tags"] = meta["tags"] or " ".join(t for t in (stag, gtag + "funny" if gtag else "#funnystream", gtag, btag) if t)
    meta["caption"] = meta["caption"] or (f"{who} in {tl.lower()} 💀 what would you do?" if tl else f"{who} 💀 what would you do?")
    if ad:  # paid campaign clip = advertising: label it (UWG §5a, platform branded-content rules)
        meta["caption"] = f"{AD_LABEL} {meta['caption']}".strip()
    write_sidecar(out_txt, meta, streamer, link, ad)
    return meta


_COMMON = set("""the and you that was for are with his they this have from one had word but not what all were when
your can said there use each which she how their will other about out many then them these some her would make like
him into time has look two more write see number way could people than first water been call who its now find long
down day did get come made may part bro dude man guy guys yes yeah yea nah no not just get got go going gonna wanna
what why where here there chat game play run car cops police shoot gun money bro lol okay right left back stop wait
look holy what's that's it's i'm don't can't won't let's dog bad good nice cool crazy insane real really very""".split())


def parse_fixes(s, words):
    """'fortnight>Fortnite, lucha>Lucia' -> {wrong_lower: right}, only for one-word 'wrong' sides that occur in the
    transcript and short 'right' sides, so a confused model can't rewrite the captions."""
    present = {re.sub(r"[^\w']", "", w["w"]).lower() for w in words}
    table = {}
    for pair in re.split(r"[,;]", s or ""):
        if ">" not in pair:
            continue
        wrong, right = (x.strip().strip("'\"") for x in pair.split(">", 1))
        wl = re.sub(r"[^\w']", "", wrong).lower()
        if wl and " " not in wrong and wl in present and right and len(right.split()) <= 2 and len(right) <= 24 \
                and right.lower() != wl and len(wl) >= 3 and wl not in _COMMON \
                and not re.sub(r"\W", "", right.lower()).startswith(wl):
            # last check: 'dark>DarkViperEU' is a real word blown up into a name, not a mis-hearing
            table[wl] = right
    return table


def apply_fixes(words, table):
    """Swap misheard names in the caption words, keeping punctuation ('fortnight,' -> 'Fortnite,')."""
    if not table:
        return words
    out = []
    for w in words:
        core = re.sub(r"^[^\w']+|[^\w']+$", "", w["w"])
        rep = table.get(core.lower())
        out.append(dict(w, w=w["w"].replace(core, rep, 1)) if rep and core else w)
    return out


# ---------------------------------------------------------------- AI cut points

# Raw story windows BEFORE silence cutting (18 Nov, user: "videos need more context... then cut silence").
CUT_MIN, CUT_MAX = 12.0, 60.0  # game
CUT_MAX_TALK = 75.0            # talk: setup + explanation + payoff; pauses are cut afterwards
FINAL_MAX = 58.0               # finished clip (before the end card) stays a Short


def quiet_spans(src, start, lo, hi, db=-40, min_s=1.0):
    """Real silences (audio below `db` for > min_s) inside [lo, hi], on the transcript clock."""
    r = subprocess.run(["ffmpeg", "-v", "info", "-ss", f"{start + lo:.2f}", "-t", f"{hi - lo:.2f}", "-i", src, "-vn",
                        "-af", f"silencedetect=n={db}dB:d={min_s}", "-f", "null", "-"], capture_output=True, text=True)
    st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r.stderr)]
    en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    en += [hi - lo] * (len(st) - len(en))
    return [(lo + a, lo + b) for a, b in zip(st, en)]


def trim_silence(words, lo, hi, kind, moment, src=None, start=0.0, keep=0.25, floor=None, limit=None, min_setup=8.0):
    """Cut dead air so a long, context-rich window still plays tight, without losing what makes it make sense.
    Talk: gaps > 2 s without a word (shortened to ~0.8 s; shorter pauses are the natural rhythm, kept).
    Game: stretches where the AUDIO is quiet (< -40 dB for > 1 s), so engines, shots and screams stay.
    The moment (-3 s .. +4 s) is never cut. Too little left: keep it uncut."""
    if kind == "game" and src:
        quiet = [(a + keep, b - keep) for a, b in quiet_spans(src, start, lo, hi) if b - a > 2 * keep + 0.3]
        segs, cur = [], lo
        for a, b in quiet:
            if a > cur:
                segs.append([cur, a])
            cur = max(cur, b)
        if cur < hi:
            segs.append([cur, hi])
    else:
        segs = keep_segments([w for w in words if lo <= w["s"] < hi], lo, hi, pad=0.4, gap=2.0)
    p0, p1 = max(lo, moment - 3), min(hi, max(moment + 4, floor or 0))  # moment .. reaction floor never cut
    merged = []
    for s_, e_ in sorted(segs + [[p0, p1]]):
        if merged and s_ <= merged[-1][1] + 0.05:
            merged[-1][1] = max(merged[-1][1], e_)
        else:
            merged.append([s_, e_])
    if sum(e - b for b, e in merged) < 12:
        merged = [[lo, hi]]
    return cap_segments(merged, moment, limit or FINAL_MAX, min_setup, words)


def _snap_cap_start(t, words, floor_t, max_t):
    """Snap a capped start time onto a clean sentence/word boundary without crossing max_t."""
    if not words:
        return t
    import boundary
    st = [s for s in boundary.sentence_starts(words) if floor_t <= s <= min(max_t, t + 2.0) and s >= t - 3.0]
    if st:
        return max(floor_t, max(st) - 0.15)
    near = [w["s"] for w in words if floor_t <= w["s"] <= min(max_t, t + 1.5) and w["s"] >= t - 2.0]
    if near:
        return max(floor_t, min(near, key=lambda s: abs(s - t)) - 0.10)
    return t


def cap_segments(segs, moment, limit=FINAL_MAX, min_setup=8.0, words=None):
    """Cap total duration to `limit` while preserving setup AND trimming dead tail first:
    1) Drop only excess setup older than max_setup (up to 45% of limit, max 14s), snapped to sentence/word start.
    2) Trim excess tail past `limit` (snapped to a sentence end / pause, never before moment + 4 s).
    3) Only if still over `limit` (tail hit moment + 4 s), trim setup down toward min_setup, snapped cleanly."""
    segs = [list(x) for x in segs]

    def _trim_front_to(floor_t):
        nonlocal segs
        over = sum(e - b for b, e in segs) - limit
        if over <= 0 or not segs:
            return
        orig_lo = segs[0][0]
        trimmed = False
        while over > 0 and segs:
            b, e = segs[0]
            if b >= floor_t:
                break
            cut = min(over, e - b, floor_t - b)
            if cut >= e - b - 1e-6:
                segs.pop(0)
            else:
                segs[0][0] = b + cut
            over -= cut
            trimmed = True
        if trimmed and segs and words:
            snapped = _snap_cap_start(segs[0][0], words, orig_lo, floor_t)
            if snapped < segs[0][1] - 0.2:
                segs[0][0] = snapped

    # 1. Keep healthy setup budget before trimming tail; never amputate setup down to 4 s while 25 s of tail stays
    max_setup = max(min_setup, min(14.0, limit * 0.45))
    _trim_front_to(moment - max_setup)

    # 2. Trim excess dead tail next
    over = sum(e - b for b, e in segs) - limit
    if over > 0 and segs:
        acc, end_t = 0.0, segs[-1][1]
        for b, e in segs:
            if acc + (e - b) >= limit:
                end_t = b + (limit - acc)
                break
            acc += e - b
        end_t = max(end_t, min(segs[-1][1], moment + 4.0))
        if words:
            ends = [w["e"] for i, w in enumerate(words) if end_t - 6 <= w["e"] <= end_t and w["e"] >= moment + 4.0 and
                    (w["w"].rstrip().endswith((".", "?", "!")) or i + 1 >= len(words) or words[i + 1]["s"] - w["e"] >= 0.5)]
            if ends:
                end_t = max(ends) + 0.3
            else:
                wends = [w["e"] for w in words if end_t - 2.0 <= w["e"] <= end_t and w["e"] >= moment + 4.0]
                if wends:
                    end_t = max(wends) + 0.15
        segs = [[b, min(e, end_t)] for b, e in segs if b < end_t - 0.05]

    # 3. Still over limit (tail hit moment + 4 s floor): trim setup down toward min_setup
    _trim_front_to(moment - min_setup)
    return segs


def snap_to_words(start, end, words, length, search=1.5, max_lead=0.35, max_tail=0.45):
    """Move LLM-proposed cut points onto real word boundaries plus a little of the surrounding silence,
    so cuts land in pauses, not mid-word. Times without a word nearby (gameplay, screams) stay as given.
    Adapted from openshorts clip_selection.snap_clip_to_words (MIT, github.com/mutonby/openshorts)."""
    starts = [w["s"] for w in words]
    ends = [w["e"] for w in words]
    near = [s for s in starts if abs(s - start) <= search]
    if near:
        ws = min(near, key=lambda s: abs(s - start))
        prev = [e for e in ends if e <= ws]
        start = ws - (min(max_lead, (ws - max(prev)) / 2) if prev else max_lead)
    near = [e for e in ends if abs(e - end) <= search]
    if near:
        we = min(near, key=lambda e: abs(e - end))
        nxt = [s for s in starts if s >= we]
        end = we + (min(max_tail, (min(nxt) - we) / 2) if nxt else max_tail)
    return max(0.0, start), min(length, end)


def ai_cut(meta, words, moment, length, kind, floor=None):
    """(lo, hi) from the LLM's START/END, snapped and sanity-checked, or None to use the fixed window.
    An END before the reaction floor is moved out to it (then onto a finished sentence), not rejected."""
    try:
        s = float(re.sub(r"[^\d.]", "", meta.get("start", "")))
        e = float(re.sub(r"[^\d.]", "", meta.get("end", "")))
    except ValueError:
        return None, "no START/END"
    lo, hi = snap_to_words(s, e, words, length)
    if lo > moment - 1.0 or hi < moment:
        return None, f"{s:.1f}-{e:.1f} misses the moment {moment:.1f}"
    top = CUT_MAX_TALK if kind != "game" else CUT_MAX
    if not CUT_MIN <= hi - lo <= top + 2 and not (floor and hi < floor and CUT_MIN <= floor - lo <= top + 2):
        return None, f"{s:.1f}-{e:.1f} is {e - s:.0f} s"
    # must hold the moment AND the whole reaction (the old guard only asked for moment + 2 s)
    hold = max(moment + (2.0 if kind == "game" else 1.0), floor or 0)
    ext = hold - hi if hi < hold else 0.0
    hi = min(length, max(hi, hold))
    hi2 = finish_sentence(hi, words, min(length, max(lo + top + 4, hi + 4)))
    note = (f" (+{ext:.1f}s to the reaction floor)" if ext > 0.05 else "") + \
           (f" (+{hi2 - hi:.1f}s to finish the sentence)" if hi2 > hi + 0.05 else "")
    return (lo, hi2), f"{s:.1f}-{e:.1f} -> {lo:.2f}-{hi2:.2f}{note}"


def finish_sentence(hi, words, limit, gap=0.6):
    """If the cut ends while the streamer is mid-sentence (next word follows right away, last word has no full stop),
    run on to the next sentence end or real pause, up to `limit`."""
    before = [w for w in words if w["e"] <= hi + 0.05]
    after = [w for w in words if w["s"] >= hi - 0.05 and w not in before]
    if not before or not after or re.search(r"[.?!]$", before[-1]["w"]) or after[0]["s"] - before[-1]["e"] >= gap:
        return hi
    prev = before[-1]
    for w in after:
        if w["e"] > limit or w["s"] - prev["e"] >= gap:
            break
        prev = w
        if re.search(r"[.?!]$", w["w"]):
            break
    return min(limit, max(hi, prev["e"] + 0.3))


# ---------------------------------------------------------------- story shot plan

def plan_story(kind, dur, pm, words, has_chat):
    """Build-up of clean shots -> the moment -> reaction with chat on screen."""
    ends = sorted(w["e"] for w in words)

    def snap(t, tol=0.35):
        c = [e for e in ends if abs(e - t) <= tol]
        return min(c, key=lambda e: abs(e - t)) if c else t

    def fill(a, b, cycle, step):
        out, t, i = [], a, 0
        n = max(1, round((b - a) / step))
        step = (b - a) / n
        for i in range(n):
            e = b if i == n - 1 else snap(t + step)
            out.append([t, e, cycle[i % len(cycle)]])
            t = e
        return out

    if kind == "game":
        ms, me = max(0.0, pm - 1.2), min(dur, pm + 2.0)
        build = ["game", "cam", "game", "blackchat", "game", "cam"] if has_chat else ["game", "cam", "game", "split"]
        shots = fill(0, ms, build, 2.8) if ms > 1.0 else []
        if shots:
            shots[-1][2] = "game"  # lead straight into the moment
        shots.append([ms if shots else 0.0, me, "game"])
        rest = dur - me
        if rest > 0.3:
            if has_chat:
                r1 = min(dur, me + min(3.5, rest))
                shots.append([me, r1, "react"])
                if dur - r1 > 0.3:
                    shots.append([r1, dur, "camchat"])
            else:
                r1 = min(dur, me + min(2.0, rest))
                shots.append([me, r1, "punch"])
                if dur - r1 > 0.3:
                    shots.append([r1, dur, "cam"])
    else:
        ms, me = max(0.0, pm - 0.6), min(dur, pm + 1.8)
        build = ["cam", "blackchat", "split", "cam", "camchat", "split"] if has_chat else ["cam", "split", "cam", "game"]
        shots = fill(0, ms, build, 2.2) if ms > 1.0 else []
        if shots and shots[-1][2] == "blackchat":
            shots[-1][2] = "cam"  # lead into the punchline on the face
        shots.append([ms if shots else 0.0, me, "punch"])
        if dur - me > 0.3:
            shots.append([me, dur, "camchat" if has_chat else "cam"])
    # merge neighbours with the same layout, swallow slivers
    merged = []
    for s in shots:
        if merged and (merged[-1][2] == s[2] or s[1] - s[0] < 0.4):
            merged[-1][1] = s[1]
        else:
            merged.append(list(s))
    return merged


def add_chat_jumps(shots, chat, dur, pm, every=6.0, length=1.1, strength=1.5, max_n=None, start=1.0):
    """Black-screen chat-only cutaways at chat bursts across the whole clip (STYLE v5).
    They don't follow the gameplay; they show what chat is screaming. The moment itself stays untouched."""
    if not chat or every <= 0:
        return shots
    ts = [m[0] for m in chat]
    def density(t):
        return sum(1 for x in ts if t - 2.0 < x <= t)
    grid = [t / 4 for t in range(int(start * 4), int((dur - length) * 4))]
    dens = [density(t) for t in grid]
    floor = max(3, strength * sum(dens) / max(1, len(dens)))  # a real burst, not normal chat noise
    have = [(s, e) for s, e, k in shots if k in ("chat", "blackchat")]
    picks = []
    for d, t in sorted(zip(dens, grid), reverse=True):
        if len(picks) >= (max_n or max(1, int(dur / every))) or d < floor:
            break
        if pm - 1.6 < t + length and t < pm + 3.5:  # never cover the moment or the first reaction beat
            continue
        if any(t - 1.5 < e and s < t + length + 1.5 for s, e in have):  # no stacking on chat beats
            continue
        if all(abs(t - p) > every * 0.6 for p in picks):
            picks.append(t)
    out = [list(x) for x in shots]
    for t in sorted(picks):
        t0, t1, nxt = t, min(dur, t + length), []
        for s, e, k in out:
            if e <= t0 or s >= t1 or k in ("chat", "blackchat"):
                nxt.append([s, e, k]); continue
            if s < t0: nxt.append([s, t0, k])
            nxt.append([max(s, t0), min(e, t1), "blackchat"])
            if e > t1: nxt.append([t1, e, k])
        out = nxt
    merged = []
    for s in out:
        if merged and (merged[-1][2] == s[2] or s[1] - s[0] < 0.5):
            merged[-1][1] = s[1]
        else:
            merged.append(s)
    return merged


def cam_usable(cam):
    """A facecam worth cutting to: big enough to upscale without mush and roughly face-shaped.
    A 198x88 sliver (a mis-detected HUD strip) blown up to 1080x1180 is the 'random zoom' the user saw."""
    if not cam or cam == "none":
        return False
    try:
        _, _, w, h = map(int, cam.split(","))
    except ValueError:
        return False
    return w >= 160 and h >= 140 and 0.9 <= w / h <= 2.2


def reaction_peaks(env, dur, lo, hi, gap=3.5, ratio=1.6):
    """Loud moments (yells, laughs) between lo and hi, strongest first: these are the only reasons to cut to the face."""
    if env is None or len(env) < 10:
        return []
    k = np.ones(5) / 5
    sm = np.convolve(env, k, mode="same")
    med = float(np.median(sm)) or 1e-6
    out = []
    for i in np.argsort(sm)[::-1]:
        t = i / 10
        r = sm[i] / med
        if r < ratio or len(out) >= max(1, int(dur / 6)):
            break
        if not (lo + 0.4 <= t <= hi - 1.2):
            continue
        if all(abs(t - p) >= gap for p, _ in out):
            out.append((t, float(r)))
    return out


def plan_kai(kind, dur, pm, has_chat=False, env=None, has_cam=True):
    """Kai Cenat / Speed Shorts (STYLE v6), motivated cuts (18 Nov fix): stay on the action and cut to the
    streamer only when they actually react (a loud peak in the audio), never on a timer. One face punch-in at most,
    on the strongest reaction. The moment is held; the tail is the streamer reacting (with chat if any)."""
    ms, me = max(0.0, pm - 0.6), min(dur, pm + 2.0)
    if ms < 0.5:
        ms = 0.0
    base = "game" if kind == "game" else "cam"
    shots = [[0.0, ms, base]] if ms > 0 else []
    if has_cam and ms > 0:
        peaks = reaction_peaks(env, dur, 0.0, ms)
        for j, (t, r) in enumerate(sorted(peaks, key=lambda p: -p[1])):
            a, b = max(0.0, t - 0.3), min(ms, t + 1.7)
            k = "punch" if (j == 0 and r >= 2.5) else ("cam" if base == "game" else "punch")
            if k == base:
                continue
            nxt = []
            for s_, e_, kk in shots:
                if e_ <= a or s_ >= b:
                    nxt.append([s_, e_, kk]); continue
                if s_ < a: nxt.append([s_, a, kk])
                nxt.append([max(s_, a), min(e_, b), k])
                if e_ > b: nxt.append([b, e_, kk])
            shots = nxt
    shots.append([ms, me, "game" if kind == "game" else "punch"])
    if dur - me > 0.3:
        shots.append([me, dur, "camchat" if has_chat else "cam"])  # reaction: streamer on top, chat flooding below
    merged = []
    for s_ in sorted(shots):
        if merged and (merged[-1][2] == s_[2] or s_[1] - s_[0] < 0.4):
            merged[-1][1] = s_[1]
        else:
            merged.append(list(s_))
    return merged


def render_layout():
    """Config render.layout ('letterbox' = crisp uncropped 16:9 with black bars, or 'stack' = old 50/50 split)."""
    try:
        import clipcfg
        return str((clipcfg.get("render") or {}).get("layout") or "letterbox").strip().lower()
    except Exception:
        return "letterbox"


def plan_live(dur):
    """Default clip layout: 'letterbox' (crisp uncropped 16:9 with black bars above/below, zero zoom/crop)
    or 'stack' (v7 50/50 split) depending on config render.layout."""
    k = "letterbox" if render_layout() == "letterbox" else "stack"
    return [[0.0, dur, k]]


def motion_env(src):
    """10 Hz on-screen motion: mean abs frame difference at 64x36 gray (a crash, explosion or hard hit spikes it)."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-vf", "fps=10,scale=64:36", "-f", "rawvideo",
                          "-pix_fmt", "gray", "-"], capture_output=True).stdout
    f = np.frombuffer(raw, np.uint8)[: len(raw) // 2304 * 2304].reshape(-1, 36, 64).astype(np.float32)
    return np.r_[0.0, np.abs(np.diff(f, axis=0)).mean((1, 2))] if len(f) > 1 else np.zeros(1)


def fx_spike(env, mot, t, dur, win=2.0, top=0.95):
    """The real beat near t: the 0.1 s step within +-win s whose sudden loudness (vs the 3 s before it) or on-screen
    motion (vs the clip median) is in the clip's own top 5 %. -> (t, why) or None when nothing there stands out."""
    n = min(len(env), len(mot))
    if n < 30:
        return None
    env, mot = np.asarray(env[:n], float), np.asarray(mot[:n], float)
    rise = np.array([env[i] / (np.median(env[max(0, i - 30): max(1, i - 3)]) + 1e-6) for i in range(n)])
    mrel = mot / (np.median(mot) + 1e-6)
    lo, hi = 10, max(11, min(n, int((dur - 0.5) * 10)))  # never in the first second / the last half second
    ra, rm = np.sort(rise[lo:hi]), np.sort(mrel[lo:hi])
    best = None
    for i in range(max(lo, int((t - win) * 10)), min(hi, int((t + win) * 10) + 1)):
        ka = np.searchsorted(ra, rise[i]) / len(ra) if rise[i] >= 2.0 else 0.0
        km = np.searchsorted(rm, mrel[i]) / len(rm) if mrel[i] >= 3.0 else 0.0
        k = max(ka, km)
        if best is None or k > best[0]:
            best = (k, i / 10, f"loudness x{rise[i]:.1f}" if ka >= km else f"motion x{mrel[i]:.1f}")
    if best is None or best[0] < top:
        return None
    return best[1], f"{best[2]}, top {100 * (1 - best[0]):.0f}% of the clip"


def fx_flash(meta, words, moment, segs, dur, env=None, mot=None):
    """Red flash ONLY on a shock / bruh beat (user, 18 Nov: not on every loud word). The meta call names the beat
    (FXAT) from the transcript; 24 Nov (owner: "too random, shows up when nothing is going on") the flash now also
    needs proof on screen or in the audio: a loudness or motion spike in the clip's top 5 % within +-2 s of that beat,
    and lands on that spike. No spike -> no flash. words are on the clip clock."""
    fx = (meta.get("fx") or "none").strip().lower()
    if not fx.startswith(("shock", "bruh")):
        print(f"fx: none ({fx or 'not given'}) → no red flash", flush=True)
        return []
    try:
        src_t = float(re.sub(r"[^\d.]", "", meta.get("fxat", "")))
    except ValueError:
        print(f"fx: {fx.split()[0]} but no beat time → no red flash", flush=True)
        return []
    if not segs or not segs[0][0] <= src_t <= segs[-1][1]:
        print(f"fx: {fx.split()[0]} beat {src_t:.1f}s is outside the cut → no red flash", flush=True)
        return []
    t = remap(src_t, segs)
    if env is None or mot is None:
        print(f"fx: {fx.split()[0]} at {t:.1f}s but no audio/motion to check → no red flash", flush=True)
        return []
    hit = fx_spike(env, mot, t, dur)
    if not hit:
        print(f"fx: {fx.split()[0]} beat at {t:.1f}s has no real spike (nothing happens) → no red flash", flush=True)
        return []
    print(f"fx: {fx.split()[0]} → red flash at {hit[0]:.1f}s ({hit[1]}; named beat {t:.1f}s)", flush=True)
    return [hit[0]]


def strip_cam(shots, has_chat):
    """No usable facecam: never zoom into a guess. Face layouts fall back to crisp letterbox (or full/chat)."""
    base = "letterbox" if render_layout() == "letterbox" else "full"
    sub = {"cam": base, "punch": base, "split": base, "stack": base, "game": base,
           "camchat": "chat" if has_chat else base, "react": "chat" if has_chat else base}
    out = []
    for s_, e_, k in shots:
        k = sub.get(k, k)
        if out and out[-1][2] == k:
            out[-1][1] = e_
        else:
            out.append([s_, e_, k])
    return out


def layout_at(shots, t):
    for s, e, k in shots:
        if s <= t < e:
            return k
    return shots[-1][2]


def word_energy(words, env):
    med = float(np.median(env)) if len(env) else 1.0
    for w in words:
        seg = env[int(w["s"] * 10): max(int(w["s"] * 10) + 1, int(w["e"] * 10))]
        w["energy"] = float(seg.max()) / med if len(seg) else 1.0


def pick_emphasis(words, shots, dur):
    """Loudest meaningful words, >= 3.5 s apart, only where the face is big."""
    cand = []
    for w in words:
        c = re.sub(r"[^\w']", "", w["w"]).lower()
        k = layout_at(shots, w["s"])
        if len(c) < 4 or c in STOP or k not in EMPH_Y or k != layout_at(shots, w["e"] + 0.45):
            continue
        cand.append((w["energy"] * (1.6 if c in HYPE else 1.0) * (1.1 if len(c) >= 6 else 1.0), w, c))
    cand.sort(key=lambda x: -x[0])
    chosen = []
    for _, w, c in cand:
        if len(chosen) >= max(2, int(dur / 5)):
            break
        if all(abs(w["s"] - o["s"]) > 3.5 for o, _ in chosen):
            chosen.append((w, c))
    return sorted(chosen, key=lambda x: x[0]["s"])


def caption_groups(words, max_words=4, max_chars=20):
    groups, cur = [], []
    for w in words:
        n = len(" ".join(x["w"] for x in cur + [w]))
        if cur and (len(cur) == max_words or n > max_chars or w["s"] - cur[-1]["e"] > 0.4):
            groups.append(cur); cur = []
        cur.append(w)
        if re.search(r"[.,!?]$", w["w"]):
            groups.append(cur); cur = []
    if cur:
        groups.append(cur)
    return groups


# ---------------------------------------------------------------- captions

def _formats():
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import clipcfg
        return clipcfg.get("formats")
    except Exception:
        return {}


def _skip_talk(a, tmp, brief, why):
    """29 Nov (PERFORMANCE.md: type=talk 0% hit): config formats.skip_talk_clips skips a talk moment before the render.
    Only fresh renders (--type auto, gate on); re-renders and an explicit --type talk still render. Exit 3 = skip."""
    import moment as mg
    b = {"skip": "talk", "reason": f"formats.skip_talk_clips ({why})", "score": (brief or {}).get("score")}
    mg.log_skip(a.out, a.streamer, b)
    print(f"SKIP: talk | {b['reason']}", flush=True)
    print("skipped: talk clip (formats.skip_talk_clips)", file=sys.stderr, flush=True)
    shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(mg.SKIP_EXIT)


JANK_RE = re.compile(r"_jk(\.[a-z]{2})?\.mp4$")
STAMP_S = 3.0  # seconds the format stamp (searched mission / Easter egg name) stays on top


FEED = "feed_short"


def format_preset(name):
    """30 Nov: the format preset (config formats.<name>), missing keys from formats.feed_short. 'default' (older
    records) and unknown names -> feed_short."""
    f = _formats() or {}
    name = FEED if name in (None, "", "default") else name
    base = dict(f.get(FEED) or f.get("default") or {})
    p = f.get(name)
    p = p if isinstance(p, dict) else {}
    out = {**base, **p}
    out["name"] = name if p else FEED
    out.setdefault("captions", True), out.setdefault("tease", True), out.setdefault("flashes", True)
    out.setdefault("boundary", {})
    return out


def search_hit(category, mission=None, brief=None, context="", words=()):
    """The searched name this moment is about (searchname.find over the game's mission card, the context gate's
    frame brief + the clip context as the scan, the transcript as speech), or {}."""
    try:
        import searchname
        if not searchname._section(category):
            return {}
        b = brief or {}
        scan = " ".join(str(b.get(k) or "") for k in ("setup", "beat", "why", "what")) + " " + (context or "")
        said = " ".join(str(w.get("w", "")) for w in words or [])
        return searchname.find("", scan, said, category, card=mission) or {}
    except Exception as e:
        print(f"search name lookup failed ({str(e)[:120]})", flush=True)
        return {}


def _hit_kind(hit):
    return (hit or {}).get("kind") or ("mission" if (hit or {}).get("source") == "card" else "")


def choose_format(brief, search_hit, has_cam, is_meme, explicit_fmt=None, category=""):
    """30 Nov: deterministic format waterfall (no model guesses), first match wins:
      1. explicit --format
      2. jank: a meme render (--meme / *_jk.mp4), or the context gate saw the game itself be weird
         (kind weird_world) with legible >= 8
      3. easter_egg: the moment names a gta6.sidequests entry, or there is no usable facecam
      4. search_mission: inside a mission with a search_boost, or a trailer callback the streamer recognizes
      5. feed_short: everything else (a streamer moment with a usable facecam)
    (The daily 5-to-1 compilation is 'ranking', made by ranking.py, never here.)"""
    if explicit_fmt:
        return format_preset(explicit_fmt)["name"]
    b = brief or {}
    try:
        lg = float(b.get("legible") or 0)
    except (TypeError, ValueError):
        lg = 0.0
    if is_meme or (b.get("kind") == "weird_world" and lg >= 8):
        return "jank"
    kind = _hit_kind(search_hit)
    if kind == "sidequest" or not has_cam:
        return "easter_egg"
    boosted = False
    if kind == "mission":
        try:
            import searchname
            boosted = searchname.boost((search_hit or {}).get("term", ""), category) > 0
        except Exception:
            boosted = False
    if boosted or b.get("trailer_callback") is True:
        return "search_mission"
    return FEED


def stamp_text(hit, fallback=""):
    """'GTA 6 · Breakfast Run' for the 3 s top stamp; the fallback (the banner) when nothing was named."""
    if hit and hit.get("term") and hit.get("kind") != "ending":
        try:
            import searchname
            return f"{hit.get('game') or 'GTA 6'} · {searchname.phrase({**hit, 'kind': hit.get('kind') or 'mission'})}"
        except Exception:
            return f"{hit.get('game') or 'GTA 6'} · {hit['term']}"
    return (fallback or "").strip()


def stamp_window(tease):
    """Seconds of the stamp burned into the clip body: with a cold-open tease in front the stamp already shows over
    the tease (apply_tease), so the body keeps only the rest of STAMP_S (at least 1 s)."""
    return max(1.0, STAMP_S - float(tease["len"])) if tease else STAMP_S


def stamp_events(text, t0, t1, pop=True, fade_out=True):
    """The clean top context stamp (Banner style, white box) from t0 to t1."""
    if not text or t1 - t0 < 0.1:
        return []
    from profanity import clean_text
    fx = ("\\fscx80\\fscy80\\t(0,180,\\fscx100\\fscy100)" if pop else "") + ("\\fad(0,220)" if fade_out else "")
    return [f"Dialogue: 5,{ass_time(t0)},{ass_time(t1)},Banner,,0,0,0,,{{{fx}}}{esc(clean_text(text))}"]


def is_jank(kit=None, path=""):
    """29 Nov: a JANK meme clip (kit meme flag OR a *_jk.mp4 / *_jk.<lang>.mp4 name). These never get speech captions,
    whatever path renders them (first render, second-chance captions / recut / fallback re-render)."""
    return bool((kit or {}).get("meme")) or bool(JANK_RE.search(os.path.basename(path or (kit or {}).get("out") or "")))


def apply_format_args(a, fp):
    """The preset's argument-level switches: game_only -> no facecam; jank -> the meme renderer; flashes off -> no
    black-screen chat jumps either (unless --chat-jumps was given)."""
    if fp.get("game_only"):
        a.game_only, a.cam = True, "none"
    if fp.get("banner_mode") == "meme" or fp.get("title_mode") == "jank":
        a.meme = a.game_only = True
        a.cam = "none"
    if not fp.get("flashes", True) and a.chat_jumps is None:
        a.chat_jumps = 0.0


def format_stamp(fp, route_hit=None, title_hit=None, banner=""):
    """The 3 s top stamp text for this format, or ''. Prefers the name of the kind the format is about (sidequest for
    easter_egg, mission for search_mission) from the routing or the titler's grounded search name; context_3s falls
    back to the banner line when nothing was named. Story endings are never stamped."""
    if not (fp.get("stamp") or fp.get("banner_mode") == "context_3s"):
        return ""
    want = {"easter_egg": "sidequest", "search_mission": "mission"}.get(fp.get("name"))
    hits = [h for h in (route_hit, title_hit) if h and h.get("term") and h.get("kind") != "ending"]
    h = next((h for h in hits if _hit_kind(h) == want), None)
    if h:
        return stamp_text(h)
    if fp.get("banner_mode") == "context_3s":
        return stamp_text({}, banner)
    return stamp_text(hits[0]) if hits and not want else ""


def kit_format(kit, path=""):
    """The format a kit was rendered with (kit 'format'; jank for a *_jk / meme kit; older kits: default)."""
    if is_jank(kit, path):
        return "jank"
    return format_preset((kit or {}).get("format"))["name"]


def kit_ass_opts(kit, path=""):
    """build_ass() options that keep a kit's format through every re-render (repairs): no speech
    captions for easter_egg / jank, the saved 3 s stamp (shortened by the tease in front)."""
    fp = format_preset(kit_format(kit, path))
    st = (kit or {}).get("stamp") or ""
    return {"captions": bool(fp.get("captions", True)) and not is_jank(kit, path), "stamp": st,
            "credit": credit_line(fp, (kit or {}).get("streamer")),
            "stamp_len": stamp_window((kit or {}).get("tease")), "stamp_pop": not (kit or {}).get("tease")}


def credit_line(fp, streamer):
    """1 Dec (owner, small-streamer lane): formats with credit_on_screen tag the streamer on screen for the whole
    clip ('twitch.tv/<login>'), since a game-only clip never shows the face. '' when off or no streamer."""
    who = str(streamer or "").strip().lstrip("@")
    if not fp.get("credit_on_screen") or not who or who == "streamer":
        return ""
    return f"youtube.com/@{who[3:]}" if who.startswith("yt:") else f"twitch.tv/{who}"


def meme_lines(banner):
    """'setup / punchline' -> ['setup', 'punchline'] (2-line meme template); a plain line -> [line]."""
    return [p.strip() for p in re.split(r"\s+/\s+|\s*\\N\s*", banner or "") if p.strip()][:2]


def build_ass(words, chat, shots, dur, banner, streamer, end_len, link="", emph=None, kai=False, acts=(),
              live=False, flashes=(), meme=False, meme_at=None, captions=True, stamp="", stamp_len=STAMP_S,
              stamp_pop=True, credit=""):
    """credit: small top-left 'twitch.tv/<login>' line for the whole clip (format credit_on_screen, 1 Dec).
    emph: [(word_dict, text)] serif emphasis words, default picked from the words.
    captions=False (format easter_egg): no speech captions / emphasis / stage directions; game + streamer audio stay.
    stamp: the format's top context line (searched mission / Easter egg name) for the first stamp_len s."""
    L = LANGS["en"]
    is_lb = any(k == "letterbox" for _, _, k in (shots or []))
    # TikTok/Reels/Shorts UI safe zones (1080x1920): top HUD covers y=0..250, right icons x>920 (y=920..1480),
    # bottom UI y=1480..1920. On letterbox (16:9 video raised to y=580..1188 + 4px progress bar at y=1188..1192),
    # hook/banner sits in the top black bar (y~380-545) and captions in the bottom black bar (y=1315).
    banner_align = 2 if is_lb else 8
    banner_mv = 1375 if is_lb else 280   # \an2 MarginV=1375 => bottom edge at y=1920-1375=545 (35px above video)
    word_fs = 82 if is_lb else 108
    hdr = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Label,Helvetica Neue,78,&H00FFFFFF,&H00FFFFFF,&H00000000,&H78000000,-1,0,0,0,100,100,0,0,1,6,3,5,110,110,0,1
Style: Emph,{L['serif']},200,&H00FFFFFF,&H00FFFFFF,&H64FFFFFF,&H00000000,0,0,0,0,86,100,0,0,1,0,0,5,0,0,0,1
Style: Banner,Helvetica Neue,54,&H00101010,&H00101010,&H00FFFFFF,&H00000000,1,0,0,0,100,100,0,0,3,20,0,{banner_align},110,110,{banner_mv},1
Style: Chat,Helvetica Neue,46,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,2.5,1,1,70,130,0,1
Style: Name,{L['serif']},190,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,90,100,0,0,1,0,0,5,0,0,0,1
Style: Word,{L.get('cond', 'Helvetica Neue')},{word_fs},&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,1,0,3,7,0,5,110,110,0,1
Style: Pill,{L['mono']},54,&H00FFFFFF,&H00FFFFFF,&H003C3CE6,&H00000000,0,0,0,0,100,100,1,0,3,14,0,5,0,0,0,1
Style: Meme,Helvetica Neue,56,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,4,0,8,110,110,0,1
Style: Credit,Helvetica Neue,36,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,3,1,7,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = stamp_events(stamp, 0.0, min(dur, stamp_len), pop=stamp_pop) if stamp else []
    if is_lb and dur > 0.2:
        # Subtle 4px progress bar along the bottom edge of the 16:9 frame (y=1188..1192) to boost watch-to-completion
        dur_ms = max(200, int(round(dur * 1000)))
        ev.append(f"Dialogue: 5,{ass_time(0.0)},{ass_time(dur)},Label,,0,0,0,,"
                  f"{{\\an7\\pos(0,1188)\\bord0\\shad0\\1c&HFFFFFF&\\1a&HC8&\\p1}}m 0 0 l {W} 0 {W} 4 0 4{{\\p0}}")
        ev.append(f"Dialogue: 6,{ass_time(0.0)},{ass_time(dur)},Label,,0,0,0,,"
                  f"{{\\an7\\pos(0,1188)\\bord0\\shad0\\1c&HFFFFFF&\\1a&H30&\\fscx0\\t(0,{dur_ms},\\fscx100)\\p1}}"
                  f"m 0 0 l {W} 0 {W} 4 0 4{{\\p0}}")
    if credit:  # clear of TikTok/Reels/Shorts top HUD (y=0..250) and bottom/right UI
        credit_y = 270
        ev.append(f"Dialogue: 6,{ass_time(0.0)},{ass_time(dur)},Credit,,0,0,0,,{{\\an7\\pos(48,{credit_y})\\alpha&H30&}}{esc(credit)}")
    if not captions:
        words, emph, acts = [], [], ()
    if meme:  # JANK meme style (25 Nov): gameplay only, ONE meme line on top, no speech captions / flashes / emphasis.
        # 'setup / punchline' = 2-line template: the punchline pops in at the weird moment (meme_at)
        from profanity import clean_text
        ls = meme_lines(clean_text(banner)) if banner else []
        fs = 58 if max((len(x) for x in ls), default=0) <= 28 and len(ls) == 1 else 48
        at = min(max(0.0, (meme_at if meme_at is not None else dur * 0.4) - 0.3), dur - 0.5)
        meme_y0 = 385 if is_lb else 330
        for i, t_ in enumerate(ls):
            t0 = 0.0 if i == 0 or len(ls) == 1 else at
            ev.append(f"Dialogue: 4,{ass_time(t0)},{ass_time(dur)},Meme,,0,0,0,,"
                      f"{{\\an8\\pos(540,{meme_y0 + i * (fs + 30)})\\fs{fs}\\fscx85\\fscy85\\t(0,150,\\fscx100\\fscy100)}}{esc(t_)}")
        return hdr + "\n".join(ev) + "\n"
    # A. speech captions (Ludwig style, 18 Nov; pink-on-black was hard to read): white bold sans, black outline +
    #    shadow, no box. Words already spoken are white, words still to come grey; max 2 lines; the loudest word CAPS.
    if live:  # v7: ONE word at a time, ALL CAPS, condensed bold, white on a tight black box, on the seam; pops in
        flat = list(words)
        for i, w in enumerate(flat):
            t = esc(re.sub(r"[^\w'’%$#&-]", "", w["w"]).upper())
            if not t:
                continue
            nxt = flat[i + 1]["s"] if i + 1 < len(flat) else dur
            we = min(nxt, w["e"] + 0.6) if nxt - w["e"] > 0.6 else nxt  # hold through short gaps like the ref
            for ss, se, k in shots:
                a0, a1 = max(w["s"], ss), min(we, se)
                if a1 - a0 > 0.03:
                    ev.append(f"Dialogue: 1,{ass_time(a0)},{ass_time(a1)},Word,,0,0,0,,"
                              f"{{\\pos(540,{LABEL_Y[k]})\\fscx112\\fscy112\\t(0,90,\\fscx100\\fscy100)}}{t}")
        for t0 in flashes:  # red full-frame flash, fades out in ~0.45 s
            ev.append(f"Dialogue: 0,{ass_time(t0)},{ass_time(min(dur, t0 + 0.5))},Label,,0,0,0,,"
                      f"{{\\an7\\pos(0,0)\\bord0\\shad0\\1c&H1E1EE6&\\1a&H58&\\fad(0,420)\\p1}}m 0 0 l {W} 0 {W} {H} 0 {H}{{\\p0}}")
    groups = [] if live else caption_groups(words, max_words=5, max_chars=26)
    en = sorted(w.get("energy", 1.0) for g in groups for w in g)
    loud = en[int(len(en) * 0.85)] if en else 9e9
    for gi, g in enumerate(groups):
        g_end = min(groups[gi + 1][0]["s"] if gi + 1 < len(groups) else g[-1]["e"] + 0.3, g[-1]["e"] + 0.6)
        toks = [esc(re.sub(r"\.+$", "", x["w"])) for x in g]
        big = max(range(len(g)), key=lambda j: g[j].get("energy", 1.0))
        if g[big].get("energy", 1.0) >= loud:
            toks[big] = toks[big].upper()
        brk, n = -1, 0  # break into a second line after ~13 characters
        for j, t in enumerate(toks[:-1]):
            n += len(t) + 1
            if n >= 13:
                brk = j
                break
        for wi, w in enumerate(g):
            ws = w["s"] if wi else g[0]["s"]
            we = g[wi + 1]["s"] if wi + 1 < len(g) else g_end
            txt = "".join(f"{{\\c{'&HFFFFFF&' if j <= wi else GREY}}}{t}" + ("\\N" if j == brk else " ")
                          for j, t in enumerate(toks)).rstrip()
            for ss, se, k in shots:
                a0, a1 = max(ws, ss), min(we, se)
                if a1 - a0 > 0.03:
                    ev.append(f"Dialogue: 1,{ass_time(a0)},{ass_time(a1)},Label,,0,0,0,,{{\\pos(540,{LABEL_Y[k]})}}{txt}")
    # B. serif emphasis on the loudest words
    for w, c in ([] if kai or live else pick_emphasis(words, shots, dur) if emph is None else emph):
        y = EMPH_Y[layout_at(shots, w["s"])]
        ev.append(f"Dialogue: 2,{ass_time(w['s'])},{ass_time(w['e'] + 0.45)},Emph,,0,0,0,,"
                  f"{{\\pos(540,{y})\\blur2\\bord4\\fad(60,80)\\t(0,120,\\fscx94\\fscy108)}}{esc(c)}")
    # A2. *ACTION* stage directions in silences
    for t0, t1, txt in acts:
        ev.append(f"Dialogue: 1,{ass_time(t0)},{ass_time(t1)},{'Word' if live else 'Label'},,0,0,0,,{{\\pos(540,{LABEL_Y[layout_at(shots, t0)]})}}{esc(txt)}")
    # C. live chat panel: real messages at the time they were typed
    for ss, se, k in shots:
        if k not in CHAT_PANEL or not chat:
            continue
        ybot, fs, n = CHAT_PANEL[k]
        marks = sorted({ss, se, *[m[0] for m in chat if ss < m[0] < se]})
        for a0, a1 in zip(marks, marks[1:]):
            vis = [m for m in chat if m[0] <= a0 + 1e-6][-n:]
            if not vis or a1 - a0 < 0.02:
                continue
            lines = []
            for m in vis:
                txt = esc(m[3])[:80]
                if txt:
                    lines.append(f"{{\\b1\\c{ass_color(m[2], m[1])}}}{esc(m[1])}{{\\b0\\c&HFFFFFF&}}: {txt}")
            if lines:
                ev.append(f"Dialogue: 3,{ass_time(a0)},{ass_time(a1)},Chat,,70,70,0,,{{\\an1\\pos(70,{ybot})\\fs{fs}}}" + "\\N".join(lines))
    # D. pinned curiosity banner (whole clip, pops in; starts after stamp_len when a 3 s stamp is shown so they never overlap)
    if banner:
        from profanity import clean_text  # 24 Nov: 'FUCK' in a burned-in banner -> age restriction (8qzMq_mIXyc)
        banner = clean_text(banner)
        b_start = min(dur, stamp_len) if stamp else 0.0
        if dur - b_start > 0.3:
            ev.append(f"Dialogue: 4,{ass_time(b_start)},{ass_time(dur)},Banner,,0,0,0,,{{\\fscx80\\fscy80\\t(0,180,\\fscx100\\fscy100)}}{esc(banner)}")
    # E. end card over the frozen, blurred last frame. 24 Nov (owner): off by default (end_len 0): 'LIVE NOW' is false
    # for VOD footage and 2 s of dead frame at the end hurts the loop. Only paid campaign clips (--ad) keep it.
    if streamer and end_len > 0:
        e0, e1 = ass_time(dur), ass_time(dur + end_len)
        ev.append(f"Dialogue: 4,{e0},{e1},Pill,,0,0,0,,{{\\pos(540,700)\\fad(120,0)}}{L['live']}")
        ev.append(f"Dialogue: 4,{e0},{e1},Name,,0,0,0,,{{\\pos(540,900)\\fad(120,0)\\blur1}}{esc(streamer)}")
        ev.append(f"Dialogue: 4,{e0},{e1},Label,,0,0,0,,{{\\pos(540,1090)\\fs48\\fad(200,0)}}{esc(link or 'twitch.tv/' + streamer).upper()}")
        ev.append(f"Dialogue: 4,{e0},{e1},Label,,0,0,0,,{{\\pos(540,1300)\\fs56\\fad(350,0)}}{L['follow']}")
    return hdr + "\n".join(ev) + "\n"


AD_LABEL = "#ad #Werbung"
def find_mission(a):
    """25 Nov: the GTA 6 story mission this clip is in, from the mission card the game showed minutes earlier
    (missionwatch.py: VOD = read the VOD back from the moment, live = the 'missions' service log). Saved next to
    the clip (<out>.mission.json) so review/retitle passes reuse it. {} when unknown or not a mission game."""
    try:
        import searchname, missionwatch
        if not searchname._section(a.category):
            return {}
        trig = json.loads(a.trigger) if a.trigger else {}
        if trig.get("vod") and trig.get("t_vod") is not None:
            hit = missionwatch.vod_lookup(trig["vod"], float(trig["t_vod"]), a.category)
        else:
            who, at = missionwatch.clip_time(os.path.abspath(a.out))
            hit = missionwatch.lookup(who or a.streamer, at, a.category) if at else {}
        json.dump(hit, open(os.path.splitext(a.out)[0] + ".mission.json", "w"))
        if hit:
            print(f"mission card: {hit['term']}", flush=True)
        return hit
    except Exception as e:
        print(f"mission lookup failed ({str(e)[:120]})", flush=True)
        return {}


VOD_NOTE = (" NOTE: this is VOD footage from an earlier stream, posted later. Never write live, LIVE, right now, "
            "today, just now or 🔴 in the title, banner or caption.")
_LIVE_WORDS = re.compile(r"\s*(🔴|\b(?:live now|live|right now|rn|today|just now|tonight)\b)", re.I)


GAME_NOTE = (" GAME-ONLY FORMAT: the video shows only the gameplay, no facecam. Title and banner are about the IN-GAME "
             "event (what happens on screen in GTA 6), never name the streamer or say 'he'/'his reaction'. Example shape: "
             "'GTA 6 NPC physics are actually insane 😭'. The streamer credit goes in the caption only.")


MEME_NOTE = (" JANK MEME FORMAT: a short gameplay-only clip where GTA 6 ITSELF is the joke (broken physics, ragdoll, "
             "weird/dumb NPC, glitch, impossible vehicle, absurd bad luck). Never name the streamer or talk about his "
             "reaction. The BANNER is the meme line burned on top of the video: lowercase meme voice, 2-7 words, max 1 "
             "emoji, it names the situation like a joke, not a description ('we warned them gng', 'talk about bad luck "
             "😭', 'morning pump in vice city'); or a 2-part template 'setup / punchline' where the punchline shows when "
             "the weird thing happens ('main story can wait i got things to do / the things:'). The TITLE mocks the game "
             "or Rockstar affectionately but only names what the frames show, e.g. 'GTA 6 NPCs After 13 Years Of "
             "Development 😭', 'Rockstar Had 13 Years For This Truck', 'GTA 6 Physics Are Something Else', 'Nobody "
             "Warned The Beach About This Truck In GTA 6'. Put a search word in it (glitch, NPC, physics, ragdoll, "
             "funny).")


def no_name(t, streamer):
    """Remove the '- Streamer' credit suffix from a game-only title/banner."""
    nm = re.escape(streamer.lower().removeprefix("yt:").rstrip("_"))
    out = re.sub(rf"\s*[-–|]\s*@?{nm}\w*", "", t, flags=re.I)  # the '- Name' suffix and a 'Name:' lead-in; cutting a name out
    out = re.sub(rf"^@?{nm}\w*\s*:\s*", "GTA 6: ", out, flags=re.I)
    return re.sub(r"\s{2,}", " ", out).strip(" -–|") or t         # mid-sentence breaks grammar; the titler note does that


def not_live(t):
    """Drop 'live / right now / today' claims from a VOD clip's text (the titler is told too; this is the backstop)."""
    out = re.sub(r"\s{2,}", " ", _LIVE_WORDS.sub("", t)).strip()
    out = re.sub(r"\s+([,.!?:;])", r"\1", out)
    return out or t


def mark_title_pending(clip, reason):
    """CLIP.title_pending: the title/banner/caption are a placeholder because no model could write them."""
    try:
        with open(os.path.splitext(clip)[0] + ".title_pending", "w") as fh:
            json.dump({"reason": str(reason)[:200], "ts": time.time(), "tries": 0}, fh)
        print(f"title pending: {os.path.basename(clip)} gets re-titled when the model is back", flush=True)
    except Exception as e:
        print(f"could not flag title pending ({e})", flush=True)


def write_sidecar(out_txt, meta, streamer, link="", ad=False):
    with open(out_txt, "w") as f:
        f.write(f"TITLE: {meta['title']}\nPIN: {meta['pin']}\nTYPE: {meta['type']}\nBANNER: {meta['banner']}\nCAPTION: {meta['caption']}\nTAGS: {meta['tags']}\n")
        if meta.get("game"):
            f.write(f"GAME: {meta['game']}\n")
        if link:
            f.write(f"LINK: https://{link.removeprefix('https://').removeprefix('http://')}\n")
        if ad:
            f.write(f"AD: {AD_LABEL} (turn on the platform's paid-partnership / branded-content toggle)\n")
        f.write(f"🎥 @{streamer}\n")
    try:
        write_social(out_txt, meta, streamer, link, ad)
    except Exception as e:  # caption packs are a convenience; never fail the render over them
        print(f"social captions failed: {e}", flush=True)


def write_social(out_txt, meta, streamer, link="", ad=False):
    """Ready-to-paste captions for manual posting (idea from Clippy): CLIP.tiktok.txt and CLIP.ig.txt.
    Built from the same title/caption/tags, so no extra LLM call. TikTok: searchable title + tags (<= 150 chars,
    long captions get cut in the feed). Instagram: title, caption line, credit, tags."""
    base = os.path.splitext(out_txt)[0]
    tags = meta.get("tags", "").strip()
    ad_pre = f"{AD_LABEL} " if ad else ""
    # 1 Dec (owner): always TAG the streamer: '🎥 @login (twitch.tv/login)'
    cred = f"🎥 @{str(streamer).lstrip('@')}" + (f" ({link.removeprefix('https://').removeprefix('http://')})" if link else "") if streamer else ""
    title = meta.get("title", "").strip()
    tt = f"{ad_pre}{title} {tags}".strip()
    if len(tt) > 150:
        tt = f"{ad_pre}{title}"[:150 - len(tags) - 1].rstrip() + " " + tags
    cap = meta.get("caption", "").replace(AD_LABEL, "").strip()
    ig = "\n".join(x for x in (f"{ad_pre}{title}".strip(), cap, "", cred, tags) if x is not None).strip()
    note = "\n\n(TikTok: turn on Content disclosure → Branded content)" if ad else ""
    with open(base + ".tiktok.txt", "w") as f:
        f.write(tt + "\n" + (cred + "\n" if cred else "") + note.lstrip("\n") + ("\n" if note else ""))
    with open(base + ".ig.txt", "w") as f:
        f.write(ig + ("\n\n(Instagram: turn on the Paid partnership label)" if ad else "") + "\n")


def save_kit(kdir, cut, kit, src=None):
    """cut.mp4 + kit.json; with src also the source window (src.mp4, hard link when possible) so review.py can
    re-render the boundary decision's longer FALLBACK window instead of only trimming the cut."""
    os.makedirs(kdir, exist_ok=True)
    shutil.copy(cut, os.path.join(kdir, "cut.mp4"))
    if src and os.path.exists(src):
        dst = os.path.join(kdir, "src.mp4")
        try:
            if os.path.exists(dst):
                os.remove(dst)
            os.link(src, dst)
        except OSError:
            try:
                shutil.copy(src, dst)
            except OSError as e:
                print(f"kit: source not kept ({e})", flush=True)
    json.dump(kit, open(os.path.join(kdir, "kit.json"), "w"))


def rerender_window(kdir, window, out=None):
    """Fallback repair (review.py): re-render the clip from the kit's source window with a forced cut window
    (the boundary decision's safer/longer candidate). Runs the normal pipeline (captions, titler, grounding) with the
    context gate off. Returns (ok, message)."""
    kit = json.load(open(os.path.join(kdir, "kit.json")))
    a, src = kit.get("args") or {}, os.path.join(kdir, "src.mp4")
    if not a or not os.path.exists(src):
        return False, "kit has no source window"
    out = out or kit["out"]
    chat = os.path.join(kdir, "chat_src.json")
    json.dump(a.get("chat") or [], open(chat, "w"))
    cmd = [sys.executable, os.path.abspath(__file__), src, "--cam", a.get("cam") or "none", "--start", f"{a['start']:.2f}",
           "--len", f"{a['len']:.2f}", "--type", a.get("type") or "auto", "--hint", a.get("hint") or "game",
           "--chat", chat, "--streamer", a.get("streamer") or "", "--category", a.get("category") or "",
           "--link", a.get("link") or "", "--style", a.get("style") or "kailive", "--out", out, "--no-gate",
           "--window", f"{window[0]:.2f},{window[1]:.2f}", "--kit", kdir + ".new"]
    if a.get("spike") is not None:
        cmd += ["--spike", str(a["spike"])]
    if a.get("ad"):
        cmd.append("--ad")
    if is_jank(kit, out):  # 29 Nov: without this a fallback repair re-rendered a jank clip WITH speech captions
        cmd.append("--meme")
    cmd += ["--format", kit_format(kit, out)]  # 30 Nov: the repair keeps the clip's format (layout, captions, stamp)
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    if r.returncode:
        shutil.rmtree(kdir + ".new", ignore_errors=True)
        return False, (r.stderr or r.stdout).strip()[-200:]
    # the new kit replaces the old one (keeps the source for later repairs)
    if os.path.exists(os.path.join(kdir + ".new", "kit.json")):
        if not os.path.exists(os.path.join(kdir + ".new", "src.mp4")):
            os.replace(src, os.path.join(kdir + ".new", "src.mp4"))
        shutil.rmtree(kdir, ignore_errors=True)
        os.replace(kdir + ".new", kdir)
    return True, next((ln for ln in r.stdout.splitlines()[::-1] if ln.startswith("done:")), "re-rendered")


def trim_kit(kit, kdir, a, b):
    """Recut (second chance for menu / no-payoff / incoherent rejections): keep only [a, b] of the kit's cut.mp4 and
    shift words, chat, shots and flashes onto the new clock. Overwrites cut.mp4."""
    cut = os.path.join(kdir, "cut.mp4")
    a, b = max(0.0, a), min(kit["dur"], b)
    if b - a < 12:
        raise ValueError(f"recut {a:.1f}-{b:.1f} is shorter than 12 s")
    tmp = cut + ".trim.mp4"
    sh(["ffmpeg", "-v", "error", "-y", "-ss", f"{a:.3f}", "-i", cut, "-t", f"{b - a:.3f}", "-c:v", "h264_videotoolbox",
        "-b:v", "12M", "-c:a", "aac", "-b:a", "192k", tmp])
    os.replace(tmp, cut)
    d = b - a
    kit["words"] = [dict(w, s=w["s"] - a, e=min(w["e"], b) - a) for w in kit["words"] if a <= w["s"] < b]
    kit["chat"] = [[max(0.0, m[0] - a)] + list(m[1:]) for m in kit["chat"] if a - 8 <= m[0] <= b]
    shots = [[max(0.0, s0 - a), min(d, e0 - a), k] for s0, e0, k in kit["shots"] if e0 > a and s0 < b]
    if shots:
        shots[0][0], shots[-1][1] = 0.0, d
    kit["shots"] = shots or [[0.0, d, "stack"]]
    kit["flashes"] = [t - a for t in kit.get("flashes", []) if a + 1 <= t <= b - 0.5]
    kit["dur"] = d
    kit["tease"] = shift_tease(kit.get("tease"), a, b)
    kit.setdefault("recuts", []).append([round(a, 2), round(b, 2)])
    return kit


def rerender(kdir, no_cam=False, drop=(), min_p=0.0, trim=None):
    """Second chance (review.py): re-render the ENGLISH clip from its kit with a reviewer's fix applied, no new
    transcription or LLM call. no_cam: the facecam crop was wrong -> gameplay-only shots. drop: misheard words the
    reviewer quoted (lowercase, punctuation-free) + every word whisper was less than min_p sure of leave the captions.
    Overwrites kit["out"] and its .review.json; the kit is updated so a later repair uses the fixed plan."""
    kit = json.load(open(os.path.join(kdir, "kit.json")))
    if trim:
        kit = trim_kit(kit, kdir, *trim)
    cut, out = os.path.join(kdir, "cut.mp4"), kit["out"]
    norm = lambda s: re.sub(r"[^a-z0-9']", "", s.lower())
    drop = {norm(d) for d in drop if norm(d)}
    before = len(kit["words"])
    kit["words"] = [w for w in kit["words"] if norm(w["w"]) not in drop and w.get("p", 1) >= min_p]
    if no_cam:
        kit["cam"] = "none"
        kit["shots"] = strip_cam(kit["shots"], bool(kit["chat"]))
    live, kai = kit.get("style") == "kailive", kit.get("style") == "kaispeed"
    acts = []  # no chat-guessed *LAUGHS* in re-renders either (owner, 18 Nov 23:20)
    meme = is_jank(kit, out)
    if meme:  # a jank clip stays a jank clip through every repair: meme line only, no speech captions
        kit["meme"] = True
    is_lb_kit = any(k == "letterbox" for _, _, k in (kit.get("shots") or []))
    banner = "" if live and not meme and not is_lb_kit else kit["meta"].get("banner", "")
    txt = os.path.splitext(out)[0] + ".txt"
    if (not live or meme or is_lb_kit) and os.path.exists(txt):  # a retitle may have written a new BANNER
        m_ban = re.search(r"^BANNER:[ \t]*(.+)$", open(txt, encoding="utf-8").read(), re.M)
        if m_ban:
            banner = m_ban.group(1).strip()
    tmp = tempfile.mkdtemp(prefix="rr_", dir=os.path.dirname(os.path.abspath(out)))
    ass = os.path.join(tmp, "caps.ass")
    open(ass, "w").write(build_ass(kit["words"], kit["chat"], kit["shots"], kit["dur"], banner, kit["streamer"],
                                   kit["end_len"], kit["link"], kai=kai, acts=acts, live=live,
                                   flashes=kit.get("flashes", ()), meme=meme, meme_at=kit.get("meme_at"),
                                   **kit_ass_opts(kit, out)))
    new = os.path.join(tmp, "out.mp4")
    final_render(cut, kit, ass, new)
    shutil.move(new, out)
    shutil.rmtree(tmp, ignore_errors=True)
    json.dump(kit, open(os.path.join(kdir, "kit.json"), "w"))
    rw, rc, _, rd = teased_review(kit["words"], kit["chat"], None, kit["dur"], kit.get("tease"))
    json.dump({"words": rw, "chat": rc, "meta": kit["meta"], "dur": rd, "tease": kit.get("tease"),
               "shots": review_shots(kit.get("shots"), kit.get("tease")), "format": kit_format(kit, out)},
              open(os.path.splitext(out)[0] + ".review.json", "w"), default=str)
    print(f"rerendered: {out}  no_cam={no_cam}  trim={trim}  captions {before}->{len(kit['words'])} words", flush=True)
    return out


# 19 Nov 16:55: streamers whose own camera has no room above the head. Their cam panel is already used at full
# height, so the 50/50 stack zoom cut Kai's hair off in every clip. For these the sharp cam sits at the bottom of
# its slot and the top HEADROOM share is the same cam blurred.
HEADROOM = {"kaicenat": 0.18}


# ---------------------------------------------------------------- cold-open tease (borrowed from Clippy, 23 Nov)
# The first ~1.5 s of the Short replay the build-up that ends RIGHT BEFORE the impact; then the clip plays from its
# start. The viewer sees something is about to happen and stays to see how it ends (Clippy owner, 21 Nov: "use the
# second before he dies as the hook, don't show the death"). The impact second comes from the context gate's
# beat_at (or the loudest moment), refined to the sharpest loudness rise in the cut's own audio. Free: no model call.

def _tease_cfg():
    try:
        import clipcfg
        return clipcfg.get("tease")
    except Exception:
        return {"enabled": False}


def find_impact(env, anchor, dur, before=2.5, after=1.5, min_rise_db=6.0):
    """(second, how): the sharpest loudness rise (10 Hz envelope, rise over 0.3 s) in [anchor-before, anchor+after].
    A crash, hit or scream lands as a jump in loudness; without a clear jump the anchor itself is used."""
    if env is None or len(env) < 8:
        return anchor, "anchor"
    db = 20 * np.log10(np.maximum(np.asarray(env, dtype=np.float64), 1e-6))
    lo, hi = max(3, int((anchor - before) * 10)), min(len(db) - 1, int((anchor + after) * 10))
    best, at = -1e9, None
    for i in range(lo, hi + 1):
        rise = db[i] - db[i - 3:i].min()
        if rise > best:
            best, at = rise, i
    if at is None or best < min_rise_db:
        return anchor, "anchor"
    return round(at / 10, 2), f"audio rise {best:.0f} dB"


def plan_tease(env, dur, pm, beat=None, kind=None, brief=None, cfg=None):
    """{"at", "len", "impact", "how"} on the cut clock, or (None, why) when a tease would not help."""
    cfg = cfg if cfg is not None else _tease_cfg()
    if not cfg.get("enabled", True):
        return None, "off"
    b = brief or {}
    gk = b.get("kind")
    if kind in cfg.get("skip_types", ["talk"]) or gk in cfg.get("skip_kinds", ["talk", "idle", "story", "roast_take"]):
        return None, f"no tease for {gk or kind}"
    if b.get("cutscene") is True and b.get("streamer_caused") is not True:
        return None, "no tease for a cutscene"
    has_beat = beat is not None and 0 < beat < dur
    anchor = beat if has_beat else pm
    impact, how = find_impact(env, anchor, dur)
    lead = float(cfg.get("lead", 0.3))
    if how == "anchor":  # no clear loudness jump: only the editor's beat second, which is ~1 frame step precise
        if not has_beat:
            return None, "no clear impact in the audio"
        how, lead = "gate beat_at", lead + 0.7
    end = impact - lead
    if end < float(cfg.get("min_payoff_s", 8.0)):
        return None, f"payoff at {impact:.1f}s: the clip already opens on it"
    ln = min(float(cfg.get("len", 1.5)), end)
    if ln < float(cfg.get("min_len", 0.8)):
        return None, "too short"
    return {"at": round(end - ln, 2), "len": round(ln, 2), "impact": impact, "how": how}, "ok"


def shift_tease(t, a, b, min_payoff=8.0):
    """The tease on a recut [a, b]: shifted, or None when it no longer sits inside, at least min_payoff s in."""
    if not t or t["at"] < a or t["at"] + t["len"] > b or t["at"] + t["len"] - a < min_payoff:
        return None
    return dict(t, at=round(t["at"] - a, 2), impact=round(t["impact"] - a, 2))


def apply_tease(out, tease, stamp=""):
    """Rewrite OUT with the tease [at, at+len] of OUT itself (captions already burned) in front.
    stamp (30 Nov, formats search_mission / easter_egg): the top context line is drawn over the tease too, so a
    search viewer sees the mission / Easter egg name from the very first frame (the body carries the rest)."""
    at, ln = float(tease["at"]), float(tease["len"])
    tmp = os.path.splitext(out)[0] + ".tease.mp4"
    over, sass = "", ""
    if stamp:
        sass = os.path.splitext(out)[0] + ".stamp.ass"
        open(sass, "w").write(build_ass([], [], [], ln, "", "", 0, captions=False, stamp=stamp, stamp_len=ln + 0.05))
        over = f";[vc]ass={sass.replace(':', chr(92) + ':')}:fontsdir={FONTS.replace(':', chr(92) + ':')}[v]"
    fc = (f"[0:v]trim={at:.3f}:{at + ln:.3f},setpts=PTS-STARTPTS[v1];[0:a]atrim={at:.3f}:{at + ln:.3f},"
          f"asetpts=PTS-STARTPTS,afade=t=out:st={max(0.0, ln - 0.06):.3f}:d=0.06[a1];"
          f"[0:v]setpts=PTS-STARTPTS[v2];[0:a]asetpts=PTS-STARTPTS[a2];[v1][a1][v2][a2]concat=n=2:v=1:a=1"
          + ("[vc][a]" + over if stamp else "[v][a]"))
    try:
        sh(["ffmpeg", "-v", "error", "-y", "-i", out, "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
            "-c:v", "h264_videotoolbox", "-b:v", "10M", "-profile:v", "high", "-c:a", "aac", "-b:a", "192k",
            "-ar", "48000", "-movflags", "+faststart", tmp])
    finally:
        if sass and os.path.exists(sass):
            os.remove(sass)
    os.replace(tmp, out)


def review_shots(shots, tease):
    """[(start, end, layout)] on the posted clip's clock (the tease is prepended), kept in review.json so thumbs.py
    knows the layout after the .kit folder is cleaned up (24 Nov: v7 covers cropped the streamer's shirt)."""
    off = tease["len"] if tease else 0.0
    return [[round(float(a_) + off, 2), round(float(b_) + off, 2), k] for a_, b_, k in (shots or [])]


def teased_review(words, chat, pm, dur, tease):
    """review.json timeline for a teased clip: the tease's own words first, everything else shifted by its length,
    so the reviewers' transcript lines up with the video they see. dur still excludes the end card."""
    if not tease:
        return words, chat, pm, dur
    at, ln = tease["at"], tease["len"]
    head = [dict(w, s=round(max(0.0, w["s"] - at), 3), e=round(min(w["e"], at + ln) - at, 3)) for w in words
            if at - 0.05 <= w["s"] < at + ln]
    body = [dict(w, s=round(w["s"] + ln, 3), e=round(w["e"] + ln, 3)) for w in words]
    return head + body, [[m[0] + ln] + list(m[1:]) for m in chat], (pm + ln if pm is not None else None), dur + ln


def _src_fps(path):
    """Detect source video frame rate; preserve 60 fps when source is high-fps, else 30 fps."""
    try:
        raw = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                              "stream=r_frame_rate", "-of", "csv=p=0", path],
                             capture_output=True, text=True, timeout=15).stdout.strip().splitlines()[0]
        if "/" in raw:
            a_, b_ = raw.split("/", 1)
            fps = float(a_) / max(1.0, float(b_))
        else:
            fps = float(raw)
        return 60 if fps >= 48.0 else 30
    except Exception:
        return 30


def _loudnorm_filter(cut):
    """2-pass linear loudnorm (eliminates dynamic AGC pumping on screams vs quiet gameplay); falls back to 1-pass."""
    try:
        r = subprocess.run(["ffmpeg", "-v", "info", "-i", cut, "-vn",
                            "-af", "loudnorm=I=-14:TP=-1.5:LRA=7:print_format=json", "-f", "null", "-"],
                           capture_output=True, text=True, timeout=30)
        m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", r.stderr, re.S)
        if m:
            d = json.loads(m.group(0))
            if all(d.get(k) not in (None, "-inf", "inf", "nan") for k in ("input_i", "input_tp", "input_lra", "input_thresh")):
                return (f"loudnorm=I=-14:TP=-1.5:LRA=7:linear=true:"
                        f"measured_I={d['input_i']}:measured_TP={d['input_tp']}:"
                        f"measured_LRA={d['input_lra']}:measured_thresh={d['input_thresh']}")
    except Exception:
        pass
    return "loudnorm=I=-14:TP=-1.5:LRA=7"


def final_render(cut, kit, ass, out):
    """Shots + ASS overlay + end card -> final vertical mp4 (shared by the first render and every re-render)."""
    gx, gy, gw, gh = map(int, kit["game"].split(",")) if kit["game"] else (0, 0, kit["sw"], kit["sh"])
    cx, cy, cw, ch = map(int, kit["cam"].split(",")) if cam_usable(kit["cam"]) else (gx, gy, gw, gh)
    camc, gamc = f"crop={cw}:{ch}:{cx}:{cy}", f"crop={gw}:{gh}:{gx}:{gy}"
    fill = lambda w_, h_: f"scale={w_}:{h_}:force_original_aspect_ratio=increase:flags=lanczos,crop={w_}:{h_},setsar=1"
    dark = "gblur=sigma=36,eq=brightness=-0.46:saturation=0.5"
    hr = HEADROOM.get((kit.get("streamer") or "").lower(), 0.0)
    def camfill(w_, h_):
        if not hr:
            return f"{fill(w_, h_)},unsharp=5:5:0.6"
        fh = int(h_ * (1 - hr)) & ~1
        return (f"split[h1][h2];[h1]{fill(w_, h_)},gblur=sigma=30,eq=brightness=-0.1[hb];"
                f"[h2]{fill(w_, fh)},unsharp=5:5:0.6[hf];[hb][hf]overlay=0:{h_ - fh}")
    lay = {
        # 12 Dec (owner): full crisp 16:9 horizontal stream centered in 9:16 (1080x608 at y=580..1188) with black bars
        # above & below + 4px progress bar at y=1188..1192. Zero zoom-in, zero horizontal crop, clear of TikTok side icons.
        "letterbox": f"[{{0}}]{gamc},scale={W}:608:force_original_aspect_ratio=decrease:flags=lanczos,pad={W}:{H}:(ow-iw)/2:580:black,setsar=1",
        # gameplay top, streamer bottom
        "split": f"[{{0}}]split[a][b];[a]{gamc},{fill(W, SEAM)}[t];[b]{camc},{camfill(W, H - SEAM)}[u];[t][u]vstack",
        # v7: streamer top, gameplay bottom, 50/50, fixed for the whole clip
        "stack": f"[{{0}}]split[a][b];[a]{camc},{camfill(W, SEAM)}[t];[b]{gamc},{fill(W, H - SEAM)}[u];[t][u]vstack",
        # streamer only (clean)
        "cam": f"[{{0}}]{camc},split[a][b];[a]{fill(W, H)},gblur=sigma=40,eq=brightness=-0.15[bg];"
               f"[b]{fill(W, 1180)},unsharp=5:5:0.8,eq=contrast=1.04:saturation=1.08[fg];[bg][fg]overlay=0:(H-h)/2-80",
        # gameplay only (clean)
        "game": f"[{{0}}]{gamc},split[a][b];[a]{fill(W, H)},gblur=sigma=30,eq=brightness=-0.08[bg];"
                f"[b]scale={int(W*1.35)}:-2,crop={W}:ih[fg];[bg][fg]overlay=0:(H-h)/2",
        # fix 4: no usable facecam -> gameplay 3:4 centre crop, 1080x1440, sharp from y=240 down, blurred margins
        "full": f"[{{0}}]{gamc},split[a][b];[a]{fill(W, H)},gblur=sigma=30,eq=brightness=-0.12[bg];"
                f"[b]crop='min(iw,ih*3/4)':ih,{fill(W, 1440)},unsharp=5:5:0.5[fg];[bg][fg]overlay=0:240",
        # face zoom with black bars
        "punch": f"[{{0}}]{camc},{fill(W, 820)},pad={W}:{H}:0:(oh-ih)/2:black",
        # chat only (clean): dark blurred gameplay as paper
        "chat": f"[{{0}}]{gamc},{fill(W, H)},{dark}",
        # chat only on pure black (no gameplay at all)
        "blackchat": f"[{{0}}]{gamc},{fill(W, H)},drawbox=x=0:y=0:w=iw:h=ih:color=black:t=fill",
        # streamer top, chat bottom
        "camchat": f"[{{0}}]{camc},split[a][b];[a]{fill(W, 1040)},unsharp=5:5:0.6[t];[b]{fill(W, H - 1040)},{dark}[u];[t][u]vstack",
        # reaction: gameplay strip, streamer, chat
        "react": f"[{{0}}]split[a][b];[a]{gamc},{fill(W, 620)}[g];[b]{camc},split[c][d];[c]{fill(W, 700)},unsharp=5:5:0.6[f];"
                 f"[d]{fill(W, H - 1320)},{dark}[u];[g][f][u]vstack=inputs=3",
    }
    shots = kit["shots"]
    g = f"[0:v]split={len(shots)}" + "".join(f"[s{i}]" for i in range(len(shots))) + ";" if len(shots) > 1 else "[0:v]null[s0];"
    seq = ""
    for i, (s, e, k) in enumerate(shots):
        g += f"[s{i}]trim={s:.3f}:{e:.3f},setpts=PTS-STARTPTS[x{i}];"
        g += lay[k].replace("{0}", f"x{i}").replace("[a]", f"[a{i}]").replace("[b]", f"[b{i}]").replace("[c]", f"[c{i}]") \
            .replace("[d]", f"[d{i}]").replace("[t]", f"[t{i}]").replace("[u]", f"[u{i}]").replace("[bg]", f"[bg{i}]") \
            .replace("[fg]", f"[fg{i}]").replace("[g]", f"[g{i}]").replace("[f]", f"[f{i}]") \
            .replace("[h1]", f"[h1{i}]").replace("[h2]", f"[h2{i}]").replace("[hb]", f"[hb{i}]").replace("[hf]", f"[hf{i}]") + f"[c{i}o];"
        seq += f"[c{i}o]"
    fontsdir = FONTS.replace(":", "\\:")
    out_fps = _src_fps(cut)
    ln_af = _loudnorm_filter(cut)
    g += (f"{seq}concat=n={len(shots)}:v=1:a=0,fps={out_fps},"
          + (f"tpad=stop_mode=clone:stop_duration={kit['end_len']},"
             f"gblur=sigma=28:enable='gte(t,{kit['dur']:.3f})',eq=brightness=-0.22:saturation=0.7:enable='gte(t,{kit['dur']:.3f})',"
             if kit["end_len"] > 0 else "")
          + f"ass={ass}:fontsdir={fontsdir}[vout];"
          + (f"[0:a]apad=pad_dur={kit['end_len']}," if kit["end_len"] > 0 else "[0:a]")
          + f"{ln_af}[aout]")
    sh(["ffmpeg", "-v", "error", "-y", "-i", cut, "-filter_complex", g, "-map", "[vout]", "-map", "[aout]",
        "-c:v", "h264_videotoolbox", "-b:v", "10M", "-profile:v", "high", "-c:a", "aac", "-b:a", "192k",
        "-ar", "48000", "-movflags", "+faststart", out])
    if kit.get("tease"):
        try:
            apply_tease(out, kit["tease"], kit.get("stamp") or "")
        except SystemExit as e:  # sh() exits on ffmpeg errors: a failed tease must never cost the clip
            print(f"tease failed, clip kept without it: {str(e)[:200]}", flush=True)
            kit["tease"] = None


# ---------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("src", nargs="?"); ap.add_argument("--out")
    ap.add_argument("--cam", help="facecam rect in source px: x,y,w,h")
    ap.add_argument("--game", help="gameplay rect x,y,w,h (default full frame)")
    ap.add_argument("--start", type=float, default=0.0); ap.add_argument("--len", type=float, default=50)
    ap.add_argument("--type", choices=["auto", "talk", "game"], default="auto")
    ap.add_argument("--hint", default="game", help="chat-based guess, used if Claude fails")
    ap.add_argument("--chat", help="chat.json for the window"); ap.add_argument("--spike", type=float)
    ap.add_argument("--banner", default="auto"); ap.add_argument("--streamer", default="")
    ap.add_argument("--category", default="", help="stream category (Twitch game_name, e.g. 'Minecraft', 'Just Chatting'); "
                    "default: the streamer's current category from output/live/streams.json")
    ap.add_argument("--link", default="", help="end-card link, default twitch.tv/STREAMER")
    ap.add_argument("--end-len", type=float, default=None, help="end card seconds; default 0 (no card), 2 with --ad")
    ap.add_argument("--style", choices=["kailive", "kaispeed", "chatjump"], default="kailive",
                    help="kailive (v7, default): fixed 50/50 streamer/gameplay stack, one-word boxed captions, red flashes. "
                         "kaispeed (v6): Kai/Speed cuts + chat. chatjump: v5 black-chat cutaways")
    ap.add_argument("--chat-jumps", type=float, default=None,
                    help="one black-screen chat cutaway per N s at chat bursts (0 = off; default 6; kailive: 12 = one short 0.8 s jump max)")
    ap.add_argument("--game-only", action="store_true", help="gameplay only: no facecam, no streamer name in title/banner "
                    "(credit stays in the description). 24 Nov test: 77%% of winning GTA 6 Shorts name no streamer")
    ap.add_argument("--meme", action="store_true", help="JANK meme clip (implies --game-only): one meme line on top, "
                    "no speech captions/flashes/chat. research/GTA6-JANK-PLAN.md")
    ap.add_argument("--ending", action="store_true", help="picked as an ending / final-mission moment: manual hold")
    ap.add_argument("--format", default=None, help="format preset (config/clipping.json formats): feed_short, easter_egg, "
                    "jank, search_mission. Unset: choose_format() decides (jank / easter_egg / search_mission / "
                    "feed_short, see its docstring)")
    ap.add_argument("--ad", action="store_true", help="paid campaign clip: add #ad #Werbung to the caption + AD line")
    ap.add_argument("--kit", help="keep cut + plan in this folder for review repairs (rerender / recut / fallback)")
    ap.add_argument("--rerender-kit", help="second chance: re-render the EN clip from a kit (review.py)")
    ap.add_argument("--no-cam", action="store_true", help="with --rerender-kit: gameplay-only shots")
    ap.add_argument("--drop-words", default="", help="with --rerender-kit: comma list of caption words to remove")
    ap.add_argument("--min-p", type=float, default=0.0, help="with --rerender-kit: drop caption words below this whisper probability")
    ap.add_argument("--trim", default="", help="with --rerender-kit: A,B keep only A..B seconds of the cut (recut)")
    ap.add_argument("--context", default="", help="extra context for the context gate, e.g. the Twitch clip title")
    ap.add_argument("--keep-cut", action="store_true", help="SRC is already an edited multi-cut story (vodstory.py): "
                    "keep it whole, no AI re-cut / silence trim / 58 s cap")
    ap.add_argument("--window", default="", help="A,B: force this cut window (window seconds), skip boundary selection "
                    "(review.py fallback re-render of the longer candidate)")
    ap.add_argument("--trigger", default="", help="JSON with the trigger's signal values (live.py/vod.py) for the "
                    "clip's decision record")
    ap.add_argument("--no-gate", action="store_true", help="skip the context gate (moment.py); exit 3 = gate skipped it")
    a = ap.parse_args()
    if a.end_len is None:
        a.end_len = 2.0 if a.ad else 0.0
    if a.out and JANK_RE.search(os.path.basename(a.out)):
        a.meme = True  # 29 Nov: a *_jk.mp4 output is always rendered as a jank meme clip (no speech captions)
    if a.meme:
        a.format = "jank"
    a.format_routed = a.format is None  # no --format: auto-routed after the context gate (route_format)
    if a.format:
        fp0 = format_preset(a.format)
        if fp0["name"] != a.format:
            print(f"unknown format {a.format!r}: using default", flush=True)
        a.format = fp0["name"]
        apply_format_args(a, fp0)
    if a.meme:
        a.game_only = True
    if a.game_only:
        a.cam = "none"
    if not a.category and a.streamer:
        import topic
        a.category = topic.stream_category(a.streamer)
    if a.rerender_kit:
        tr = tuple(float(x) for x in a.trim.split(",")) if a.trim else None
        rerender(a.rerender_kit, a.no_cam, [w for w in a.drop_words.split(",") if w.strip()], a.min_p, tr)
        sys.exit(0)
    if not (a.src and a.out and a.cam):
        ap.error("SRC, --out and --cam are required")

    def _probe_dur(path):
        for args in (["-show_entries", "format=duration"], ["-select_streams", "v:0", "-show_entries", "stream=duration"]):
            raw = sh(["ffprobe", "-v", "error", *args, "-of", "csv=p=0", path]).strip().splitlines()
            for ln in raw:
                try:
                    v = float(ln.strip())
                    if v > 0:
                        return v
                except ValueError:
                    pass
        raise RuntimeError(f"ffprobe returned no valid duration for {path}")

    total = _probe_dur(a.src)
    sw, sh_h = map(int, sh(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                            "stream=width,height", "-of", "csv=p=0", a.src]).strip().split(","))
    tmp = tempfile.mkdtemp(prefix="seam_", dir=os.path.dirname(os.path.abspath(a.out)))
    start, length = a.start, min(a.len, total - a.start)
    chat = sorted(json.load(open(a.chat))) if a.chat else []
    bots = {"fossabot", "nightbot", "streamelements", "moobot", "streamlabs", "sery_bot", "wizebot", "botrixoficial", "kofistreambot"}
    chat = [m for m in chat if 0 <= m[0] <= length and m[1].lower() not in bots and not m[3].lstrip().startswith("!")]
    try:  # slurs, sexual content, links, personal info never reach the screen or the LLM (idea from Clippy)
        from chatfilter import filter_chat
        chat, dropped = filter_chat(chat)
        if dropped:
            print(f"chat filter: dropped {dropped} unsafe msg(s)", flush=True)
    except Exception as e:  # never lose the clip over the filter; render without chat instead
        print(f"chat filter failed ({e}); rendering without chat", flush=True)
        chat = []
    chat_src = [list(m) for m in chat]  # window clock, filtered: kept in the kit for a fallback re-render

    try:  # post-mortem pause (postmortem.py -> output/live/tuning.json); here so it works without restarting live.py
        from postmortem import paused, tuning
        if a.streamer and paused(a.streamer) and os.environ.get("MOMENT_GATE", "1") != "0" and not a.no_gate:
            why = tuning()["pause"].get(a.streamer.lower().removeprefix("yt:"), {}).get("why", "")
            print(f"skipped by context gate: {a.streamer} paused by the post-mortem ({why[:120]})", file=sys.stderr, flush=True)
            shutil.rmtree(tmp, ignore_errors=True)
            sys.exit(3)
    except SystemExit:
        raise
    except Exception:
        pass
    # FACE GATE (post-mortem 18 Nov 23:31): the v7 stack needs the streamer's face on top. Check the cam on 8 frames
    # of this window at 2x (given box -> cached per streamer -> corner search, facecam.check_cam). No face in >= 4/8
    # -> skip (exit 3) instead of the blurred no-cam fill, which never passed review.
    if os.environ.get("FACE_GATE", "1") != "0" and not a.no_gate and not a.game_only:
        try:
            import facecam
            fc = facecam.check_cam(a.src, start, start + length, a.cam, a.streamer)
            print(f"face gate: {fc['how']} {fc['rect']} face in {fc['hits']}/{fc['n']} frames", flush=True)
            if fc["rect"]:
                a.cam = ",".join(map(str, fc["rect"]))
            elif fc["n"]:
                why = f"no streamer face in {fc['n'] - fc['hits']}/{fc['n']} frames ({fc['how']}, given cam {a.cam})"
                try:
                    import moment as mg
                    mg.log_skip(a.out, a.streamer, {"skip": "no_face", "reason": why})
                except Exception:
                    pass
                if os.environ.get("NOFACE_SKIP") == "1":  # old behaviour
                    print(f"skipped by context gate: no_face | {why}", file=sys.stderr, flush=True)
                    shutil.rmtree(tmp, ignore_errors=True)
                    sys.exit(3)
                # fix 4 (19 Nov): a good moment without a findable face is still a good moment -> gameplay-only
                print(f"face gate: {why} -> gameplay-only layout (no facecam)", flush=True)
                a.cam = "none"
        except SystemExit:
            raise
        except Exception as e:  # never lose a render over the gate; the review gate still checks the layout
            print(f"face gate failed ({e})", flush=True)
    words = transcribe(a.src, start, length, tmp)
    env0 = audio_rms(a.src, start, length)
    moment = find_moment(env0, a.spike, length)
    floor, react = reaction_floor(env0, moment, length)
    print(f"reaction floor: {floor:.1f}s (reaction calms at {react:.1f}s, moment {moment:.1f}s)", flush=True)
    # CONTEXT GATE (owner 18 Nov 23:40, after 55/56 rejections): understand the moment and WHY it is funny before
    # rendering. No clear reason, beat not visible, menus or nudity -> skip, exit 3, nothing rendered.
    brief = None
    if os.environ.get("MOMENT_GATE", "1") != "0" and not a.no_gate:
        try:
            import moment as mg
            brief = mg.understand(a.src, start, length, words, chat, a.spike, moment, a.streamer, tmp, a.context,
                                  learned(), category=a.category)
            print(f"context gate ({brief.get('model', '-')}, {brief.get('secs', '?')}s): score {brief.get('score', '?')}"
                  f" | why: {brief.get('why', brief.get('error', ''))}", flush=True)
            if brief.get("skip"):
                mg.log_skip(a.out, a.streamer, brief)
                print(f"SKIP: {brief['skip']} | {brief.get('reason', '')}", flush=True)
                print(f"skipped by context gate: {brief['skip']}", file=sys.stderr, flush=True)
                shutil.rmtree(tmp, ignore_errors=True)
                sys.exit(mg.SKIP_EXIT)
        except SystemExit:
            raise
        except Exception as e:  # the gate must never crash a render; the review gate is still fail-closed
            print(f"context gate failed ({e}); rendering without a brief", flush=True)
            brief = None
    # 20 Dec: an ending clip stays held even if the gate failed or did not say spoiler
    ending = a.ending or bool(brief and brief.get("hold") == "spoiler")
    talk_gate = a.type == "auto" and not a.no_gate and _formats().get("skip_talk_clips", True)
    if talk_gate and brief and not brief.get("error") and brief.get("kind") == "talk":  # before VOD OCR & meta call
        _skip_talk(a, tmp, brief, "context gate kind talk")
    # FORMAT (30 Nov): the searched mission / Easter egg decides the preset when no --format was given
    mission = find_mission(a)
    gb = brief if brief and not brief.get("error") else None
    route_hit = search_hit(a.category, mission, gb, a.context, words)
    if a.format_routed:
        a.format = choose_format(gb, route_hit, cam_usable(a.cam), a.meme, None, a.category)
        apply_format_args(a, format_preset(a.format))
    fp = format_preset(a.format)
    print(f"format: {fp['name']}{' (auto)' if a.format_routed else ''}"
          + (f" | {route_hit.get('kind')} '{route_hit.get('term')}'" if route_hit.get("term") else ""), flush=True)
    meta = claude_meta(words, chat, a.spike, moment, a.hint if a.type == "auto" else a.type, a.streamer,
                       os.path.splitext(a.out)[0] + ".txt",
                       link=a.link or (f"twitch.tv/{a.streamer}" if a.streamer else ""), ad=a.ad, brief=brief,
                       category=a.category)
    # (the old pre-cut title check was removed 19 Nov: titles are now written AFTER the cut by titler.py, below)
    if brief and not brief.get("error") and not ai_cut(meta, words, moment, length, meta["type"], floor)[0]:
        meta["start"], meta["end"] = str(brief.get("start", "")), str(brief.get("end", ""))  # editor's cut as fallback
    fixes = parse_fixes(meta.get("fixes"), words)
    if fixes:
        words = apply_fixes(words, fixes)
        print("caption fixes: " + ", ".join(f"{k}>{v}" for k, v in fixes.items()), flush=True)
    kind = meta["type"] if a.type == "auto" else a.type
    banner = meta["banner"] if a.banner == "auto" else a.banner
    print(f"type: {kind}\nbanner: {banner}\nmoment: {moment:.1f}s spike: {a.spike}", flush=True)
    if talk_gate and kind == "talk":
        _skip_talk(a, tmp, brief, "type talk")

    # story window: short build-up, the moment, the reaction. The LLM picks the edges; fixed windows are the fallback.
    kai, live = a.style == "kaispeed", a.style == "kailive"
    if a.chat_jumps is None:
        a.chat_jumps = 12.0 if live else 6.0
    if live and a.banner == "auto" and render_layout() != "letterbox":
        banner = ""  # stack puts the streamer's face on top; letterbox keeps the hook in the top black bar
    cut_ai, why = ai_cut(meta, words, moment, length, kind, floor)
    # v7 keeps its 12 s loop for game moments; a story needs its setup + payoff (18 Nov: Kai/Lucia cut mid-explanation)
    # 18 Nov (user): Kai/CaseOh clips cut off too soon → v7 uses the story cut for game moments too (no 12 s loop)
    if kai:
        cut_ai, why = None, "kaispeed: fixed 18 s loop"
    print(f"meta cut: {'ai ' if cut_ai else 'none ('}{why}{'' if cut_ai else ')'}", flush=True)
    # BOUNDARY SELECTION (20 Nov audit): the spike is only an anchor. short/normal/extended windows + the editor's and
    # the meta writer's suggestions are refined onto story-safe edges and scored (boundary.py); best wins, a longer
    # fallback is kept for the review repair. Decision -> CLIP.decision.json (decision.py).
    import boundary, decision
    fbcfg = {k: v for k, v in (fp.get("boundary") or {}).items() if not k.startswith("_")}
    bcfg = {**boundary.clipcfg.get("boundary"), **fbcfg}  # search_mission keeps the full payoff (36 / 48 s)
    sel, keep_until, cap = None, floor, bcfg["final_max"]
    if a.keep_cut:  # vodstory.py already picked the cuts from the whole context; render them as they are
        lo, hi = 0.0, length
        segs = [[lo, hi]]
        print("cut: keep (pre-edited story)", flush=True)
    elif kai:
        lo, hi = max(0.0, moment - 11), min(length, max(moment + 7, floor))
        segs = [[lo, hi]]
    elif a.window:  # forced window (review.py fallback re-render): keep it, only silences cut
        lo, hi = (max(0.0, min(length, float(x))) for x in a.window.split(",")[:2])
        keep_until, cap = max(floor, min(hi, moment + 6)), bcfg["final_max_extended"]
        segs = trim_silence(words, lo, hi, kind, moment, a.src, start, floor=floor, limit=cap,
                            min_setup=bcfg["min_setup"])
        print(f"cut: forced window {lo:.1f}-{hi:.1f}s", flush=True)
        sel = {"selected": "forced", "window": [lo, hi], "rationale": "forced window (fallback re-render)",
               "candidates": [], "cap": cap}
    else:
        sel = boundary.select(words, env0, length, anchor=a.spike, moment=moment, kind=kind, floor=floor,
                              brief=brief if brief and not brief.get("error") else None, editor=cut_ai,
                              cfg=fbcfg or None)
        lo, hi = sel["window"]
        keep_until, cap = max(floor, sel["keep_until"]), sel["cap"]
        print("cut candidates:\n" + boundary.summary(sel), flush=True)
        print(f"cut: {sel['rationale']} | cap {cap:.0f}s"
              + (f" | fallback {sel['fallback']['name']} {sel['fallback']['window'][0]:.1f}-{sel['fallback']['window'][1]:.1f}s"
                 if sel.get("fallback") else ""), flush=True)
        segs = trim_silence(words, lo, hi, kind, moment, a.src, start, floor=floor, limit=cap,
                            min_setup=bcfg["min_setup"])
        # Recompute keep_until AFTER capping so an uncapped 180 s boundary winner never disables black/menu tail trimming
        capped_hi = segs[-1][1] if segs else hi
        keep_until = min(capped_hi, max(floor, min(keep_until, moment + 12.0)))
    win_words = list(words)  # full source-window transcript: the grounding check flags claims from trimmed footage
    segs = drop_black(a.src, start, length, segs, keep=(moment, keep_until))
    if os.environ.get("EDGE_TRIM", "1") != "0":  # post-mortem 18 Nov 23:31: no dark / menu / blurred open or end
        try:
            trimmed, note = clean_edges(a.src, start, segs, words, moment, a.cam, sw, sh_h, floor=keep_until,
                                        min_keep=6.0 if a.meme else 10.0)  # jank clips are 7-22 s by design
            print(f"edge trim: {note}", flush=True)
            if trimmed is None and not a.no_gate:
                try:
                    import moment as mg
                    mg.log_skip(a.out, a.streamer, {"skip": "dark_or_menu", "reason": note})
                except Exception:
                    pass
                print(f"skipped by context gate: dark_or_menu | {note}", file=sys.stderr, flush=True)
                shutil.rmtree(tmp, ignore_errors=True)
                sys.exit(3)
            if trimmed:
                segs = trimmed
                lo, hi = max(lo, segs[0][0]), min(hi, segs[-1][1])
        except SystemExit:
            raise
        except Exception as e:  # never lose a render over the trim pass
            print(f"edge trim failed ({e})", flush=True)
    words = [w2 for w in words if any(s0 <= w["s"] < e0 for s0, e0 in segs)
             for w2 in [dict(w, s=remap(w["s"], segs), e=remap(w["e"], segs))] if w2["e"] > w2["s"] + 0.01]
    chat = [[remap(m[0], segs)] + list(m[1:]) for m in chat if m[0] <= hi]  # earlier msgs fill the panel history
    pm = remap(moment, segs)
    dur = sum(e - s for s, e in segs)
    print(f"window {lo:.1f}-{hi:.1f}s -> {dur:.1f}s, {len(words)} words, {len(chat)} chat msgs", flush=True)

    parts = "".join(f"[0:v]trim={start+s:.3f}:{start+e:.3f},setpts=PTS-STARTPTS[v{i}];"
                    f"[0:a]atrim={start+s:.3f}:{start+e:.3f},asetpts=PTS-STARTPTS[a{i}];" for i, (s, e) in enumerate(segs))
    parts += "".join(f"[v{i}][a{i}]" for i in range(len(segs))) + f"concat=n={len(segs)}:v=1:a=1[v][a]"
    cut = os.path.join(tmp, "cut.mp4")
    sh(["ffmpeg", "-v", "error", "-y", "-i", a.src, "-filter_complex", parts, "-map", "[v]", "-map", "[a]",
        "-c:v", "h264_videotoolbox", "-b:v", "12M", "-c:a", "aac", "-b:a", "192k", cut])
    # TITLER (owner 19 Nov, title_mismatch = #1 rejection): TITLE/BANNER/CAPTION/PIN are rewritten LAST, from 12 frames
    # of this final cut + the cut's own transcript (+ brief, Twitch/VOD context, draft, chat as slang only), then
    # claim-checked on the same cut-only evidence. Before the captions are burned, so the banner matches too.
    titled = False
    try:
        import titler
        draft = {k: meta.get(k, "") for k in titler.FIELDS}
        trimmed_words = [w for w in win_words if not any(s0 <= w["s"] < e0 for s0, e0 in segs)]
        vodish = a.keep_cut or f"{os.sep}output{os.sep}vod{os.sep}" in os.path.abspath(a.out)
        tmode = "jank" if a.meme else (fp.get("title_mode") if fp.get("title_mode") == "game_only" else "")
        fields, trep = titler.write(cut, words, [m for m in chat if m[0] >= 0], a.streamer, tmp, brief=brief,
                                    context=(a.context or "") + (VOD_NOTE if vodish else ""), draft=draft,
                                    owner=MEME_NOTE.strip() if a.meme else GAME_NOTE.strip() if a.game_only else "",
                                    category=a.category, trimmed_words=trimmed_words, source=a.link, mission=mission,
                                    fmt=tmode, search_target=(json.loads(a.trigger) if a.trigger else {}).get("search_target"))
        if a.game_only and a.streamer:  # the game is the star: no streamer name in what the viewer sees first
            fields = {k: (no_name(v, a.streamer) if k in ("title", "banner") and isinstance(v, str) else v)
                      for k, v in fields.items()}
        if vodish:  # 24 Nov: backlog footage, posted days later: never claim it is live / happening now
            fields = {k: (not_live(v) if k in ("title", "banner", "caption") and isinstance(v, str) else v)
                      for k, v in fields.items()}
        if a.ad and not fields["caption"].startswith(AD_LABEL):
            fields["caption"] = f"{AD_LABEL} {fields['caption']}".strip()
        meta.update(fields)
        meta["draft"], meta["titler"] = draft, trep
        # 3 Dec: a titler error means no model wrote the text, even when post-processing (no_name, not_live) changed
        # the draft a little; comparing fields == draft let 39 placeholder clips through unflagged on 2-3 Dec
        titled = not trep.get("error")
        vr = trep.get("verify") or {}
        print(f"titler ({trep.get('model')}, {trep.get('secs')}s, conf {trep.get('confidence')}): "
              f"{draft['title']!r} -> {meta['title']!r} | main event: {trep.get('main_event')} | unverified "
              f"{[c['claim'] for c in vr.get('claims', []) if not c.get('ok')] or 'none'}"
              f"{' | ' + trep['error'] if trep.get('error') else ''}", flush=True)
        write_sidecar(os.path.splitext(a.out)[0] + ".txt", meta, a.streamer,
                      a.link or (f"twitch.tv/{a.streamer}" if a.streamer else ""), a.ad)
        if a.banner == "auto" and (not live or a.meme or render_layout() == "letterbox"):
            banner = meta["banner"]
    except Exception as e:  # fail open: the draft stays, the review gate still checks the text
        print(f"titler failed ({e}); keeping the draft title", flush=True)
        titled = False
    # 2 Dec: no model wrote this clip's text (usage limit): the sidecar holds the generic placeholder. Flag it, so
    # review.py re-titles it from the clip once the model is back, and nothing posts it before that.
    if meta.get("llm_failed") and not titled:
        mark_title_pending(a.out, meta["llm_failed"])

    env = audio_rms(cut, 0, dur)
    word_energy(words, env)
    has_cam = cam_usable(a.cam)
    flashes = []
    if live:
        acts = []  # owner 18 Nov 23:20: *LAUGHS* came from CHAT words ("lol"), not from the streamer. Off.
        flashes = fx_flash(meta, words, moment, segs, dur, env=env, mot=motion_env(cut))
        shots = plan_live(dur)
        if a.chat_jumps:  # minimal (user, 18 Nov): streamer + gameplay stay the focus. At most ONE short black-chat
            # flash per clip, only on a real burst (>= 2x the clip's chat rate), never in the hook or over the moment
            shots = add_chat_jumps(shots, chat, dur, pm, a.chat_jumps, length=0.8, strength=2.0,
                                   max_n=1 if a.chat_jumps >= 6 else None, start=2.0)
    elif kai:
        acts = []  # chat-guessed *LAUGHS*/*REACTS* were wrong (owner, 18 Nov 23:20)
        shots = plan_kai(kind, dur, pm, bool(chat), env=env, has_cam=has_cam)
        shots = add_chat_jumps(shots, chat, dur, pm, a.chat_jumps)  # chat back (18 Nov): black-screen chat at bursts
    else:
        acts = []
        shots = plan_story(kind, dur, pm, words, bool(chat))
        shots = add_chat_jumps(shots, chat, dur, pm, a.chat_jumps)
    if not has_cam:
        print(f"facecam {a.cam!r} unusable (too small / wrong shape): no face zooms", flush=True)
        shots = strip_cam(shots, bool(chat))
    if a.meme:  # one clean gameplay picture the whole clip, the meme line in the top band
        shots, flashes = [[0.0, dur, "letterbox" if render_layout() == "letterbox" else "full"]], []
        if a.banner == "auto" and not banner:
            banner = meta.get("banner", "")
    if not fp.get("flashes", True):  # easter_egg / jank: no red flashes (chat jumps are off via apply_format_args)
        flashes = []
    stamp = format_stamp(fp, route_hit, (meta.get("titler") or {}).get("search") or {}, meta.get("banner", ""))
    if fp.get("banner_mode") == "context_3s":
        banner = ""  # the context line is the 3 s stamp, never pinned over the whole clip
    print("shots:", " ".join(f"{k}@{s:.1f}" for s, e, k in shots), flush=True)

    beat_pm = None
    try:
        bt = float((brief or {}).get("beat_at"))
        if any(s0 <= bt <= e0 for s0, e0 in segs):
            beat_pm = remap(bt, segs)
    except (TypeError, ValueError):
        pass
    if fp.get("tease", True):
        tease, twhy = plan_tease(env, dur, pm, beat_pm, kind, brief if brief and not brief.get("error") else None)
    else:
        tease, twhy = None, f"off for format {fp['name']}"
    print(f"tease: {'%.1fs from %.1fs, impact %.1fs (%s)' % (tease['len'], tease['at'], tease['impact'], tease['how']) if tease else twhy}",
          flush=True)
    if stamp:
        print(f"stamp: {stamp!r} ({STAMP_S:.0f}s{', over the tease too' if tease else ''})", flush=True)
    ass = os.path.join(tmp, "caps.ass")
    open(ass, "w").write(build_ass(words, chat, shots, dur, banner, a.streamer, a.end_len, a.link, kai=kai, acts=acts,
                                   live=live, flashes=flashes, meme=a.meme, meme_at=pm,
                                   captions=bool(fp.get("captions", True)) and not a.meme, stamp=stamp,
                                   stamp_len=stamp_window(tease), stamp_pop=not tease,
                                   credit=credit_line(fp, a.streamer)))
    json.dump({"start": start, "segments": segs, "moment": moment, "shots": shots, "words": words, "meta": meta},
              open(os.path.join(tmp, "plan.json"), "w"))
    kit = {"out": os.path.abspath(a.out), "cam": a.cam, "game": a.game, "sw": sw, "sh": sh_h, "dur": dur, "tease": tease,
           "end_len": a.end_len, "shots": shots, "words": words, "chat": chat, "meta": meta, "streamer": a.streamer,
           "link": a.link, "style": a.style, "flashes": flashes, "meme": a.meme, "meme_at": pm, "sidecar_link": a.link or (f"twitch.tv/{a.streamer}" if a.streamer else ""), "ad": a.ad,
           "format": fp["name"], "stamp": stamp}
    final_render(cut, kit, ass, a.out)
    print(f"done: {a.out} ({dur + a.end_len:.1f}s)  plan: {tmp}/plan.json", flush=True)
    try:  # transcript + chat for the 3-agent review gate (pipeline/review.py)
        tease = kit.get("tease")  # final_render drops it if ffmpeg failed
        rw, rc, rpm, rd = teased_review(words, chat, pm, dur, tease)
        json.dump({"words": rw, "chat": rc, "meta": meta, "dur": rd, "pm": rpm, "tease": tease,
                   "flashes": [f_ + tease["len"] for f_ in flashes] if tease else flashes,
                   "shots": review_shots(shots, tease), "format": fp["name"]},
                  open(os.path.splitext(a.out)[0] + ".review.json", "w"), default=str)
    except Exception as e:
        print(f"review.json not written: {e}", flush=True)
    try:  # per-clip decision record (decision.py): trigger, candidates, chosen edges, metadata evidence
        trig = json.loads(a.trigger) if a.trigger else {}
        trep = meta.get("titler") or {}
        decision.update(a.out, {
            "format": fp["name"], "legible": (brief or {}).get("legible"),
            "format_route": {"auto": bool(a.format_routed), "kind": route_hit.get("kind"), "term": route_hit.get("term"),
                             "stamp": stamp},
            "trigger": {**trig, "spike_s": a.spike, "moment_s": round(moment, 2), "source_len": round(length, 1)},
            ("boundary_repair" if a.window else "boundary"):
                decision.compact_boundary(sel) if sel else {"selected": "keep_cut" if a.keep_cut else "kaispeed"},
            "final": {"segments": [[round(x, 2) for x in s_] for s_ in segs], "window": [round(lo, 2), round(hi, 2)],
                      "duration": round(dur, 1), "moment_in_clip": round(pm, 1),
                      "ends_after_payoff_s": round(dur - pm, 1), "tease": kit.get("tease")},
            "metadata": {"title": meta.get("title"), "banner": meta.get("banner"), "caption": meta.get("caption"),
                         "pin": meta.get("pin"), "grounding": trep.get("grounding"),
                         "search_lead": trep.get("search_lead"),
                         "transcript": " ".join(f"[{w['s']:.1f}] {w['w']}" for w in words)[:4000],
                         "scan": trep.get("scan", "")},
            "gate": {k: (brief or {}).get(k) for k in ("score", "verdict", "why", "beat_at", "start", "end", "soft",
                                                    "payoff_pts", "stakes", "legible", "surprise", "kind", "cutscene", "streamer_caused", "hold")
                     if (brief or {}).get(k) is not None},
            **({"ending": True} if ending else {}),
        })
    except Exception as e:
        print(f"decision record not written: {e}", flush=True)
    if ending:  # in the sidecar text too: publishers still running the old rights.py hold on the word 'spoiler'
        try:
            with open(os.path.splitext(a.out)[0] + ".txt", "a", encoding="utf-8") as fh:
                fh.write("\nHOLD: spoiler (ending clip, owner clears it)\n")
        except OSError as e:
            print(f"ending hold line not written ({e})", flush=True)
    if a.kit:
        kit["args"] = {"cam": a.cam, "start": start, "len": length, "type": a.type, "hint": a.hint, "spike": a.spike,
                       "streamer": a.streamer, "category": a.category, "link": a.link, "style": a.style, "ad": a.ad,
                       "meme": a.meme, "format": fp["name"], "chat": chat_src, "fallback": (sel or {}).get("fallback"), "selected": (sel or {}).get("window")}
        save_kit(a.kit, cut, kit, src=a.src if not a.keep_cut and not kai else None)


if __name__ == "__main__":
    main()
