#!/usr/bin/env python3
"""Chat safety filter: drop chat lines that must never appear on screen in a Short.

Idea from Clippy (github.com/ancuong1610/Clippy, MIT): slurs, sexual content, links and personal info are blocked
before chat is drawn or shown to the LLM. One slur in the chat panel can get a Short removed or the channel struck.
Usage: chat = [m for m in chat if is_safe(m[3], m[1])]   (m = [t, user, color, text])
Self-test: .venv/bin/python pipeline/chatfilter.py
"""
import re

# leetspeak / look-alikes -> letters, so "n1gg@" and "f4g" are caught
_LEET = str.maketrans({"0": "o", "1": "i", "!": "i", "|": "i", "3": "e", "4": "a", "@": "a", "5": "s", "$": "s",
                       "7": "t", "+": "t", "8": "b", "9": "g", "€": "e", "¡": "i"})

# Hate slurs (EN + DE). Repeated letters are allowed ("niiiigga"). Matched on whole words unless noted.
_SLURS = [
    r"n+[i]+[g]+(?:a+|e+r+|u+h*|a+h+|e+r+s?|a+s|a+z|let+s?)s?",    # n-word family
    r"n+[i]+g+s?", r"n+[e]+g+[e]+r+s?", r"n+[e]+g+r+[o]+s?",
    r"f+[a]+g+(?:g+[o]+t+|g+[i]+t+|s|g+y+)?s?", r"f+[a]+g+[o]+t+s?",
    r"r+[e]+t+[a]+r+d+(?:s|e+d)?", r"t+r+[a]+n+(?:n+y+|n+i+e+s?|y+)s?",
    r"k+[i]+k+e+s?", r"c+h+[i]+n+k+s?", r"s+p+[i]+c+s?", r"w+e+t+b+a+c+k+s?", r"c+o+o+n+s?", r"g+o+o+k+s?",
    r"p+[a]+k+[i]+s?", r"b+e+a+n+e+r+s?", r"d+y+k+e+s?", r"r+a+g+h+e+a+d+s?", r"t+o+w+e+l+h+e+a+d+s?",
    r"j+i+g+a+b+o+o+s?", r"s+h+e+m+a+l+e+s?",
    # German
    r"n+e+g+e+r+(?:n|i+n)?", r"s+c+h+w+u+c+h+t+e+l+n?", r"k+a+n+a+k+e+n?", r"s+p+a+s+t+i?s?", r"z+i+g+e+u+n+e+r+",
    r"h+u+r+e+n+s+o+h+n+", r"f+o+t+z+e+n?", r"m+o+n+g+o+s?",
    # threats / self-harm bait
    r"k+y+s+", r"kill\s+(?:your|ur)\s*self", r"go\s+die", r"r+a+p+e+(?:d|s)?", r"r+a+p+i+n+g+",
]
# Sexual content
_SEX = [
    r"porn\w*", r"p+u+s+s+y+", r"d+i+c+k+s?", r"c+o+c+k+s?", r"c+u+m+(?:m+i+n+g+|s+h+o+t+)?", r"t+i+t+s+", r"t+i+t+t+i+e+s+",
    r"b+o+o+b+s+", r"n+u+d+e+s?", r"n+u+d+e+s+", r"onlyfans", r"o+n+l+y+\s*f+a+n+s+", r"h+e+n+t+a+i+", r"h+o+r+n+y+",
    r"s+e+x+(?:y+)?", r"p+e+n+i+s+", r"v+a+g+i+n+a+", r"b+l+o+w+j+o+b+s?", r"h+a+n+d+j+o+b+s?", r"d+i+l+d+o+s?",
    r"m+i+l+f+s?", r"b+o+o+b+i+e+s+", r"a+n+a+l+", r"o+r+g+a+s+m+", r"s+l+u+t+s?", r"w+h+o+r+e+s?", r"t+h+o+t+s?",
    r"f+i+c+k+e+n+", r"m+u+s+c+h+i+", r"t+i+t+t+e+n+", r"s+c+h+w+a+n+z+",
]
_WORDS = re.compile(r"(?<![a-z])(?:" + "|".join(_SLURS + _SEX) + r")(?![a-z])")
# Squashed check ("n i g g a", "f.a.g.g.o.t"): only the strongest slurs, so normal words that touch don't trigger
_SQUASHED = re.compile(r"n+i+g+(?:a+|e+r+)|f+a+g+o+t+|k+i+k+e+|t+r+a+n+n+y+|r+e+t+a+r+d+")

# Links and personal info
_LINK = re.compile(r"https?://|www\.|\b[a-z0-9-]{2,}\.(?:com|net|org|tv|gg|ly|io|me|xyz|co|de|ru|link|app|shop|store|"
                   r"live|site|club|info|biz|vip|bet|cc|to)\b(?:/|\b)|discord\s*\.?\s*gg|t\.me/", re.I)
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]{2,}")
_PHONE = re.compile(r"(?:\+?\d[\s().-]?){8,}")
_ADDRESS = re.compile(r"\b\d{1,5}\s+\w+\s+(?:street|st|avenue|ave|road|rd|drive|dr|lane|ln|blvd|straße|strasse|str)\b", re.I)
_IP = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}\b")
_DOX = re.compile(r"\b(?:dox+|doxx+ed|lives?\s+at|his\s+address|her\s+address|home\s+address|ssn)\b", re.I)


def _norm(s):
    return (s or "").lower().translate(_LEET)




def _squashed_hit(t):
    """Only letters spelled out one by one ("n i g g a", "f.a.g") are squashed; normal words like 'nigeria' aren't."""
    for run in re.finditer(r"(?<![a-z])[a-z](?:[^a-z]{1,3}[a-z](?![a-z])){3,}", t):
        if _SQUASHED.search(re.sub(r"[^a-z]", "", run.group(0))):
            return True
    return False


def is_safe(text, user=""):
    """False if the message (or the username) has slurs, sexual content, links or personal info, or is a spam wall."""
    if not text:
        return True
    if len(text) > 200:  # copy-paste walls
        return False
    t = _norm(text)
    if _WORDS.search(t) or _squashed_hit(t):
        return False
    if _LINK.search(text) or _EMAIL.search(text) or _PHONE.search(text) or _ADDRESS.search(text) or _IP.search(text) \
            or _DOX.search(text):
        return False
    u = _norm(user)
    if u and (_WORDS.search(u.replace("_", " ")) or _SQUASHED.search(re.sub(r"[^a-z]", "", u))) \
            and not re.fullmatch(r"[a-z0-9_]*(?:nigeria|snigger)[a-z0-9_]*", u):
        return False
    return True


def filter_chat(chat):
    """[t, user, color, text] rows -> (kept rows, number dropped)."""
    kept = [m for m in chat if is_safe(m[3], m[1])]
    return kept, len(chat) - len(kept)


if __name__ == "__main__":
    bad = ["n1gga", "NIIIGGA what", "n i g g a", "you f4ggot", "retard lol", "kys bro", "kill urself", "go die",
           "send nudes", "check my onlyfans", "pussy", "porn", "join discord.gg/abc", "www.site.com", "free vbucks bit.ly/x",
           "http://x.y", "mail me a@b.com", "call +49 151 2345 6789", "he lives at 12 Main Street", "192.168.0.1",
           "du hurensohn", "spast", "neger", "fotze", "sexy", "tits", "rape", "his home address is", "x" * 201]
    good = ["W", "KEKW", "LMAOOO", "bro got 5 stars 😭", "GTA 6 IS INSANE", "clip it", "no way", "chat is this real",
            "he's so cooked", "hi speed", "W speed", "Scarface", "MESSI", "grape", "therapist", "skyscraper",
            "classic", "assassin", "cocktail", "dickens", "analysis", "Sussex", "scunthorpe", "pakistan", "speed 1-10",
            "glitch at 1:23", "spicy", "coonhound", "nigeria", "snigger", "lucia is cool", "5 stars", "2026",
            "trash team", "Vice City", "night city", "big W in chat", "lol 100 percent", "1000 iq"]
    fails = [b for b in bad if is_safe(b)] + [g for g in good if not is_safe(g)]
    print("blocked", sum(not is_safe(b) for b in bad), "/", len(bad), "| passed", sum(is_safe(g) for g in good), "/", len(good))
    if fails:
        print("WRONG:", fails)
    print("user check:", is_safe("hi", "n1gg3r_lover") is False)
