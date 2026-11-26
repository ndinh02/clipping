"""Strong-swear masking shared by the upload text (publish.py), the burned-in banner (render_seam.py) and the
thumbnail headline (thumbs.py). 24 Nov: 8qzMq_mIXyc ("I wouldn't fuck with an electrician", 'FUCK' in title, banner
and thumbnail) was age-restricted 18+ by YouTube. Spoken swearing / word-by-word captions stay as they are (owner).
'fuck' -> 'f**k': first + last letter kept, so the line still reads."""
import re

SWEARS = re.compile(r"\b(f+u+c+k+(?:s|ed|er|ers|ing|in)?|motherf\w*|sh+i+t+(?:s|ty|ting)?|bullshit|bitch(?:es|ing)?|cunts?|"
                    r"n+i+g+g+(?:a|as|er|ers|uh)|dicks?|pussy|cocks?|"
                    r"schei(?:ß|ss)e?|fick(?:en|t|er)?|hurensohn|wichser|fotze)\b", re.I)


def clean_text(s):
    return SWEARS.sub(lambda m: m.group(0)[0] + "*" * (len(m.group(0)) - 2) + m.group(0)[-1], s or "")


def has_swear(s):
    return bool(SWEARS.search(s or ""))
