#!/usr/bin/env python3
"""Title style learned from what top streamer-clip Shorts do, plus a variety guard so our titles stop repeating.

24 Nov (owner: "the video title is kinda repetitive, learn from other creators how to renew it"). Data: ~380 GTA 6
streamer Shorts from YouTube search (20 streamer queries, under 4 min, 17-24 Nov), ranked by views. See
research/TITLES.md. What the winners do (1M+ views) and we did not:
  - The NAME comes first, then a verb: "Kai Cenat Checked Lucia's Phone in GTA 6" (674K), "Caseoh Finds The Furry
    Liberation Army In GTA6" (1.8M), "Kai Cenat Got Humbled On GTA VI 😭" (1.5M). None ends in " - Name".
  - Third-person EVENT, not a quote. Quote titles are rare in the top 100 (only Ludwig's own channel uses them).
  - Title Case, one concrete noun people recognise (Lucia, the gym girl, a scooter, the ending), game name late
    ("... in GTA 6").
  - Emoji vary (😭 💀 ✌️ 🥀 💔 👀 😳 🔥 🤯 🙏), sometimes none; never the same one on every post.
Ours (last 60): 52 start with "GTA 6", ~45 end in " - Name", ~25 are quotes, 14 use "had him", 47 use 😭 or 💀.

  python pipeline/titlestyle.py          # how repetitive the last titles are
"""
import glob, os, re, sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

# 30 Nov (Nov Studio, 71 videos / 20.6K views): the audience is 95.5% male, 72.3% 25+ (62.8% men 25-44, 35-44 holds
# best), 57.3% Tier-1 English, only 7.2% 13-17. Gen Z / Gen Alpha slang talks past them. One voice block for every
# text writer (titler.py title/banner/caption/pin, render_seam.py claude_meta draft) + a hard filler ban.
VOICE = ("VOICE: sharp, dry, observant, gamer to gamer, for 25-44-year-old GTA veterans who have played every GTA. "
         "Concrete stakes, deadpan contrast and game-first observations ('13 years of development for this AI', "
         "'one pistol, no armor - solid plan', 'the cops showed up before the tow truck did'). Say the specific thing "
         "that happened, not how anyone felt about it. NO filler hype or kid slang: never 'ahh', 'bro was ...', "
         "'left speechless', 'had him speechless', 'gng', 'no cap', 'fr fr', 'skibidi', 'rizz', 'it's giving', "
         "'unc', 'chat is this real'.\n")
PIN_RULE = ("binary debate question the viewer answers with one word or a side, about THIS clip: 'Who's actually at "
            "fault here?', 'Genius AI or completely broken?', 'Skill or pure luck?', 'Fair arrest or not?'")
FILLER_RE = re.compile(r"\b(a+h{2,}|bro (?:was|is|really|just)|(?:left|had) (?:him |her |them |chat )?speechless|"
                       r"speechless|gng|no cap|fr fr|skibidi|rizz|it'?s giving)\b", re.I)


def filler(text):
    """The banned filler/slang phrases in a text ([] = clean)."""
    return sorted({m.group(0).lower() for m in FILLER_RE.finditer(text or "")})


# (id, how to write it, real example from the research with its views). {name} / {game} are filled in per clip.
SHAPES = [
    ("did", "{name} + past-tense verb + the concrete thing he did + 'in {game}'",
     "Kai Cenat Checked Lucia's Phone in GTA 6 (674K)"),
    ("finds", "{name} Finds / Meets / Discovers + the weird specific thing + 'in {game}'",
     "Caseoh Finds The Furry Liberation Army In GTA6 (1.8M)"),
    ("fail", "{name} Tried To / Couldn't + the simple thing he failed at (the wrong car, eye contact)",
     "Agent00 Couldn't Hold Eye Contact With Lucia From GTA 6! 😭✌️🥀 (670K)"),
    ("humbled", "{name} Got Humbled / Was NOT Ready For / Got Scammed By + what did it",
     "Kai Cenat Got Humbled On GTA VI 😭 (1.5M)"),
    ("feeling", "{name} Was Shocked That / Can't Stop Laughing At / Gets Emotional Over + the cause",
     "Kai Cenat Was Shocked That Vapes Were Added To GTA 6! 😭💀 (389K)"),
    ("thing", "the game thing is the subject: 'This {game} NPC ...' / '{game} Gave {name} ...' (name still in it)",
     "GTA 6 Gave Ludwig a Kill Choice. He Made a Pros and Cons List (3.8K, Ludwig's 2nd channel)"),
    ("who", "a viewer's reaction line: 'Who Let {name} ...' / 'Nobody Warned {name} About ...'",
     "Who Let IShowSpeed Play GTA 6 😂😭"),
    ("quote", "{name}: \"his short line, verbatim\" + where it happens; only when the line IS the joke",
     "ludwig hears 'I work for your DAD' in GTA 6 💀😭 (9.7K)"),
]
EMOJI = "😭 💀 ✌️ 🥀 💔 👀 😳 🔥 🤯 🙏 😂".split()
EMO_RE = re.compile("[\U0001F300-\U0001FAFF☀-➿️]+")


def recent_titles(n=25, root=None):
    """Newest-first TITLE lines of our English clips (the .txt next to each short)."""
    fs = [f for f in glob.glob(os.path.join(root or ROOT, "output", "live", "*", "*", "*.txt"))
          if not re.search(r"\.(de|ig|tiktok|[a-z]{2})\.txt$|\.ig\.txt$|\.tiktok\.txt$", f)]
    out = []
    for f in sorted(fs, key=os.path.getmtime, reverse=True):
        try:
            for ln in open(f, encoding="utf-8"):
                if ln.startswith("TITLE:"):
                    t = ln.split(":", 1)[1].strip()
                    if t:
                        out.append(t)
                    break
        except Exception:
            continue
        if len(out) >= n:
            break
    return out


def _plain(t):
    return re.sub(r"\s+", " ", EMO_RE.sub("", t)).strip().lower()


def shape_of(t, name=""):
    p = _plain(t)
    if re.search(r'["“”]|(?<!\w)\'(?:[^\']|(?<=\w)\'(?=\w)){3,}\'(?!\w)|\.\.\.', t) or (
            re.match(r"^[\w .]+:\s", p) and p.split(":", 1)[1].strip()[:1] in "\"'“"):
        return "quote"
    if re.search(r"\bhad (him|her|them)\b", p):
        return "had_him"
    if re.match(r"^(gta ?(6|vi)|grand theft)", p):
        return "game_first"
    if re.match(r"^(who let|nobody|bro\b|pov\b|this )", p):
        return "who"
    return "name_first"


def openers(t, k=2):
    return " ".join(re.findall(r"[a-z0-9']+", _plain(t))[:k])


def problems(title, recent, name="", game=""):
    """Why this title repeats our old pattern / the last titles. [] = fine."""
    p, out = _plain(title), []
    nm = (name or "").lower().strip()
    if nm and re.search(rf"\s[-–|]\s*@?{re.escape(nm)}\s*$", p):
        out.append(f"ends in ' - {name}': put the name FIRST instead")
    if re.search(r"\bhad (him|her|them)\b", p):
        out.append("'had him' is in too many of our titles: say what he DID")
    fl = filler(title)
    if fl:
        out.append(f"filler slang ({', '.join(fl)}): our audience is 25-44 gamers; name the concrete thing instead")
    if game and re.match(rf"^{re.escape(game.lower())}\s*[:\-]?\s", p):
        out.append(f"starts with '{game}': start with {name or 'the streamer'} + a verb, put '{game}' later")
    op = openers(title, 3)
    if op and sum(openers(r, 3) == op for r in recent[:15]) >= 1:
        out.append(f"same first words as a recent title ('{op}')")
    q = shape_of(title, name) == "quote"
    if q and sum(shape_of(r, name) == "quote" for r in recent[:8]) >= 4:
        out.append("too many quote titles lately: describe the event in third person")
    emo = EMO_RE.findall(title)
    last = [tuple(EMO_RE.findall(r)) for r in recent[:4]]
    if emo and last and all(e == tuple(emo) for e in last[:3]):
        out.append(f"same emoji as the last 3 titles ({''.join(emo)}): pick another or none")
    return out


def suggest(recent, k=2):
    """The k learned shapes we used least in the recent titles (deterministic, rotates as titles change)."""
    used = Counter(shape_of(t) for t in recent[:12])
    tilt = {"did": "name_first", "finds": "name_first", "fail": "name_first", "humbled": "name_first",
            "feeling": "name_first", "thing": "game_first", "who": "who", "quote": "quote"}
    seed = len(recent) + sum(len(t) for t in recent[:3])
    order = sorted(range(len(SHAPES)), key=lambda i: (used[tilt[SHAPES[i][0]]] + (2 if SHAPES[i][0] == "quote" else 0),
                                                       (i + seed) % len(SHAPES)))
    return [SHAPES[i] for i in order[:k]]


def prompt_block(name, game="", recent=None):
    """Title rules + this clip's two suggested shapes + the titles to avoid, for every title-writing prompt."""
    recent = recent if recent is not None else recent_titles()
    g = game or "the game"
    sg = suggest(recent)
    lines = [
        f"TITLE STYLE (learned from the top GTA 6 streamer Shorts, 1M+ views; ours were too repetitive):",
        f"- Start with '{name}' + a verb, Title Case, then the concrete thing, with '{g}' late in the title "
        f"('... in {g}'). Never ' - {name}' at the end, never start with '{g}:', never 'had him'.",
        "- A third-person EVENT (what he did / found / failed at / how he reacted) beats a quote. Quote only when "
        "his exact short line IS the joke.",
        "- One concrete noun a stranger recognises (a character, an NPC type, a car, the place), not a vague 'this'.\n"
        "- NO PUNCHLINE SPOILERS: frame the setup, stakes, or reaction so the viewer has to watch to see how it goes "
        "wrong — never summarize the entire joke and its ending in the title (still concrete and true, never vague "
        "'wait for it' clickbait).",
        f"- 0-2 emoji, varied ({' '.join(EMOJI)}); not the same emoji as the recent titles below.",
        "- For THIS clip prefer one of these shapes (only if the clip supports it, the facts come first):",
    ]
    for sid, how, ex in sg:
        lines.append(f"    * {how.format(name=name, game=g)}  e.g. {ex}")
    if recent:
        lines.append("- RECENT TITLES ON OUR CHANNEL: do NOT reuse their opening words, structure or emoji:")
        lines += [f"    · {t}" for t in recent[:10]]
    return "\n".join(lines) + "\n"


def report(recent):
    c = Counter(shape_of(t) for t in recent)
    e = Counter(x for t in recent for x in EMO_RE.findall(t))
    o = Counter(openers(t, 2) for t in recent)
    dash = sum(bool(re.search(r"\s[-–]\s*\S+\s*$", t)) for t in recent)
    return (f"{len(recent)} titles · shapes {dict(c.most_common())} · ' - Name' ending {dash} · "
            f"top openers {o.most_common(3)} · emoji {e.most_common(4)}")


if __name__ == "__main__":
    r = recent_titles(int(sys.argv[1]) if len(sys.argv) > 1 else 60)
    print(report(r))
