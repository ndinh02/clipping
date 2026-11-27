"""What a clip is about. The pipeline clips ANY stream: games, Just Chatting, IRL, music, sports...

Every clip carries the category its stream was in when it was recorded (Twitch `game_name`, or the YouTube live
title). live.py writes the current category of every live channel to output/live/streams.json; render_seam.py stores
it in the clip's kit and as a `GAME:` line in the clip's .txt sidecar, so titler / reviewers / publishers all read it
from there. Prompts use label(), hashtag() and title_shape() instead of a hardcoded game.

Optional focus (config/topic.json), e.g. for a big release where one game should win the recording slots:
    {"focus": "GTA 6", "match": "grand theft auto vi\\b|\\bgta ?(6|vi)\\b", "tag": "gta6", "only": false}
  focus  short name used in titles/hashtags for matching streams ("Grand Theft Auto VI" -> "GTA 6")
  match  regex over category + stream title; matching streams are recorded first
  only   true = record/clip ONLY matching streams (the old GTA 6-only behaviour)
  aliases  extra short names for long categories, e.g. {"Escape from Tarkov": "Tarkov"}
No file (or {}) = no focus: every stream is equal, ordered by the watchlist.
"""
import json, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
CONFIG = os.path.join(ROOT, "config", "topic.json")
STREAMS = os.path.join(ROOT, "output", "live", "streams.json")

# Twitch categories that are not a game: titles lead with the streamer / what happens, not a game name
NON_GAME = {"just chatting", "irl", "music", "talk shows & podcasts", "sports", "art", "asmr", "travel & outdoors",
            "food & drink", "special events", "pools, hot tubs, and beaches", "science & technology",
            "software and game development", "makers & crafting", "fitness & health", "beauty & body art",
            "politics", "animals, aquariums, and zoos", "co-working & studying", "dj", "chess", "poker", "slots",
            "virtual casino", "watch party", "", "?"}


# official Twitch category names are long; titles have 70 characters. Config "aliases" adds to / overrides these.
ALIASES = {"grand theft auto vi": "GTA 6", "grand theft auto v": "GTA 5", "counter-strike": "CS2",
           "counter-strike 2": "CS2", "league of legends": "LoL", "call of duty: warzone": "Warzone",
           "tom clancy's rainbow six siege": "R6", "red dead redemption 2": "RDR2", "world of warcraft": "WoW",
           "ea sports fc 25": "FC 25", "ea sports fc 26": "FC 26", "the elder scrolls v: skyrim": "Skyrim"}


def _load():
    """config/topic.json, with the active lane's lanes/<CLIP_LANE>/topic.json keys on top (a lane can pin its game)."""
    cfg = {}
    try:
        with open(CONFIG, encoding="utf-8") as fh:
            cfg = json.load(fh) or {}
    except (OSError, ValueError):
        pass
    lane = os.environ.get("CLIP_LANE", "").strip()
    if lane:
        try:
            with open(os.path.join(ROOT, "lanes", lane, "topic.json"), encoding="utf-8") as fh:
                cfg.update({k: v for k, v in (json.load(fh) or {}).items() if not k.startswith("_")})
        except (OSError, ValueError):
            pass
    return cfg


CFG = _load()
FOCUS = (CFG.get("focus") or "").strip()
ALIASES.update({k.lower(): v for k, v in (CFG.get("aliases") or {}).items()})
_MATCH = re.compile(CFG["match"], re.I) if CFG.get("match") else (re.compile(re.escape(FOCUS), re.I) if FOCUS else None)
ONLY = bool(CFG.get("only")) and _MATCH is not None


def is_focus(*texts):
    """True when a stream's category/title matches the configured focus (always False without a focus)."""
    return bool(_MATCH and _MATCH.search(" ".join(t or "" for t in texts)))


def is_game(category):
    return (category or "").strip().lower() not in NON_GAME


def label(category):
    """Short display name of a category for titles: the focus name if it matches, else the category itself."""
    category = (category or "").strip()
    if is_focus(category):
        return FOCUS
    return "" if category in ("?",) else ALIASES.get(category.lower(), category)


def title_label(category):
    """The name to put in a TITLE: the game's name on game streams, '' on Just Chatting / IRL / unknown."""
    return label(category) if is_game(category) else ""


def hashtag(category):
    """'#gta6', '#minecraft', '#justchatting'; '' when the category is unknown."""
    if is_focus(category) and CFG.get("tag"):
        return "#" + CFG["tag"]
    slug = re.sub(r"[^a-z0-9]", "", label(category).lower())
    return f"#{slug}" if slug else ""


def broad_tag(category):
    return "#gaming" if is_game(category) and label(category) else "#twitch"


def what(category):
    """Phrase for prompts: 'a Minecraft livestream', 'a Just Chatting livestream', 'a livestream'."""
    lb = label(category)
    return f"a {lb} livestream" if lb else "a livestream"


def title_shape(category, name="name"):
    """The title rule for a clip's category, shared by every title writer and checker."""
    lb = label(category)
    # 24 Nov (owner: titles too repetitive): the top GTA 6 streamer Shorts lead with the NAME + a verb and put the
    # game late; ours all started 'GTA 6 ...' and ended ' - Name'. Full rules + variety guard: titlestyle.py.
    g = f" in {lb}" if lb and is_game(category) else ""
    return (f"NAME FIRST + A VERB, Title Case: what {name} did, found, failed at or how he reacted, the game late "
            f"('{name} Checked Lucia's Phone{g or ' ...'}', '{name} Got Humbled By An NPC{g}', '{name} Finds The "
            f"Weirdest Car{g} 💀'). Third-person event over a quote; quote only when his short line IS the joke. "
            f"Never end in ' - {name}', never 'had him', 0-2 varied emoji.")


# ---------- per-channel / per-clip category ----------

def save_streams(info):
    """live.py: {channel_name_lower: {"category": ..., "title": ...}} for every live channel."""
    os.makedirs(os.path.dirname(STREAMS), exist_ok=True)
    tmp = STREAMS + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(info, fh, ensure_ascii=False)
    os.replace(tmp, STREAMS)


def stream_category(streamer):
    try:
        with open(STREAMS, encoding="utf-8") as fh:
            return (json.load(fh).get((streamer or "").lower()) or {}).get("category", "")
    except (OSError, ValueError):
        return ""


def clip_category(clip, streamer=""):
    """The clip's category: GAME: line of its .txt sidecar, else the streamer's current stream, else ''."""
    try:
        with open(os.path.splitext(clip)[0] + ".txt", encoding="utf-8") as fh:
            txt = fh.read()
            m = re.search(r"^GAME: *(.*)$", txt, re.M)
            if m:
                return m.group(1).strip()
            # VOD story clips have no GAME: line; their #gta6 tag / old GTA 6 title says it (24 Nov retitle)
            if re.search(r"^(TAGS|TITLE):.*(#gta6\b|\bgta ?(6|vi)\b)", txt, re.M | re.I):
                return "Grand Theft Auto VI"
    except OSError:
        pass
    return stream_category(streamer) if streamer else ""
