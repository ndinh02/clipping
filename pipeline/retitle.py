#!/usr/bin/env python3
"""Re-title finished clips with the current titler rules (title = what the streamer said/did), rebuild their cover and
their Instagram / TikTok caption files. Nothing is re-rendered and nothing is posted.

  .venv/bin/python pipeline/retitle.py CLIP.mp4 [CLIP2.mp4 ...]
  .venv/bin/python pipeline/retitle.py --ig-queue          # every clip publish_ig.py would still post
  add --dry-run to only print old -> new

Per clip: CLIP.txt gets the new TITLE/BANNER/CAPTION/PIN (old file kept as CLIP.txt.before-retitle2), CLIP.thumb.jpg is
rebuilt from the new title, CLIP.ig.txt / CLIP.tiktok.txt are regenerated. YouTube titles of clips that are already
public are NOT touched (that needs a videos.update call), so YouTube and Instagram can differ for old clips.
"""
import argparse, json, os, re, shutil, subprocess, sys, tempfile, types

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)


def field(txt, k):
    m = re.search(rf"^{k}:\s*(.*?)(?=^[A-Z]+:|^LINK:|^🎥|\Z)", txt, re.M | re.S)
    return m.group(1).strip() if m else ""


PROFANE = re.compile(r"fuck|shit|bitch|nigg|cunt|pussy|\bdick|fag|retard|slut|whore", re.I)


def retitle(f, dry):
    import titler
    base = os.path.splitext(f)[0]
    if not os.path.exists(base + ".txt"):
        return f"skip (no {os.path.basename(base)}.txt)"
    txt = open(base + ".txt", encoding="utf-8").read()
    old = {k: field(txt, k.upper()) for k in titler.FIELDS}
    streamer = (re.search(r"^🎥 @(.+)$", txt, re.M) or [None, ""])[1].strip()
    rj = json.load(open(base + ".review.json")) if os.path.exists(base + ".review.json") else {}
    kit = base + ".kit"
    cut = os.path.join(kit, "cut.mp4") if os.path.exists(os.path.join(kit, "cut.mp4")) else f
    import topic
    category = topic.clip_category(f, streamer)
    lb = topic.label(category) if topic.is_game(category) else ""   # game clips must keep the game name in the title
    tmp = tempfile.mkdtemp(prefix="retitle_")
    try:
        new, rep = titler.write(cut, rj.get("words", []), rj.get("chat", []), streamer or (rj.get("meta") or {}).get("streamer", ""),
                                tmp, (rj.get("meta") or {}).get("brief"), draft=old, category=category)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if rep.get("error") or not new.get("title"):
        return f"failed ({rep.get('error')})"
    print(f"  {os.path.relpath(f, ROOT)}\n    was: {old['title']}\n    now: {new['title']}", flush=True)
    bad = [k for k in titler.FIELDS if PROFANE.search(new.get(k) or "")]
    no_game = bool(lb) and lb.lower() not in new["title"].lower()
    if no_game or bad:   # the reviewers' rule + the cover shows this text: keep the old one
        return f"kept old title ({'no ' + lb if no_game else 'profanity in ' + ', '.join(bad)})"
    if dry:
        return "dry-run"
    shutil.copy(base + ".txt", base + ".txt.before-retitle2")
    out = txt
    for k in titler.FIELDS:   # CAPTION can span two lines (caption + question), so replace up to the next field
        val = (new.get(k) or old[k]).strip()
        out, n = re.subn(rf"^{k.upper()}:.*?(?=^[A-Z]+:|^LINK:|^🎥)", lambda m: f"{k.upper()}: {val}\n", out, count=1, flags=re.M | re.S)
        if not n:
            out += f"\n{k.upper()}: {val}\n"
    open(base + ".txt", "w", encoding="utf-8").write(out)
    if os.path.exists(base + ".thumb.jpg"):
        r = subprocess.run([sys.executable, os.path.join(HERE, "thumbs.py"), f, "--force"], capture_output=True, text=True, timeout=300)
        if r.returncode:
            print("    ⚠️ thumbnail rebuild failed:", (r.stderr or r.stdout)[-200:], flush=True)
    import render_seam
    ad = os.path.exists(base + ".ig.txt") and "Paid partnership" in open(base + ".ig.txt").read()
    link = (re.search(r"^LINK:\s*(.+)$", out, re.M) or [None, ""])[1].strip()
    meta = {"title": field(out, "TITLE"), "caption": field(out, "CAPTION"), "tags": field(out, "TAGS")}
    render_seam.write_social(base + ".txt", meta, f"@{streamer}" if streamer else "", link, ad)
    return "ok"


def set_text(f, fields):
    """Owner's hand edit from the panel (29 Nov): write TITLE / CAPTION as given, rebuild the cover and the IG / TikTok
    caption files. Same file layout as retitle(); the old text is kept as CLIP.txt.before-edit. Returns what changed."""
    base = os.path.splitext(f)[0]
    if not os.path.exists(base + ".txt"):
        raise ValueError(f"no {os.path.basename(base)}.txt")
    txt = open(base + ".txt", encoding="utf-8").read()
    out, changed = txt, []
    for k in ("title", "caption"):
        val = " ".join(str(fields.get(k) or "").split()) if k == "title" else str(fields.get(k) or "").strip()
        if k not in fields or not val or val == field(txt, k.upper()):
            continue
        if PROFANE.search(val):
            raise ValueError(f"profanity in {k}")
        out, n = re.subn(rf"^{k.upper()}:.*?(?=^[A-Z]+:|^LINK:|^🎥|\Z)", lambda m: f"{k.upper()}: {val}\n", out,
                         count=1, flags=re.M | re.S)
        if not n:
            out += f"\n{k.upper()}: {val}\n"
        changed.append(k)
    if not changed:
        return []
    shutil.copy(base + ".txt", base + ".txt.before-edit")
    open(base + ".txt", "w", encoding="utf-8").write(out)
    if "title" in changed and os.path.exists(base + ".thumb.jpg"):
        subprocess.run([sys.executable, os.path.join(HERE, "thumbs.py"), f, "--force"], capture_output=True, timeout=300)
    import render_seam
    streamer = (re.search(r"^🎥 @(.+)$", out, re.M) or [None, ""])[1].strip()
    ad = os.path.exists(base + ".ig.txt") and "Paid partnership" in open(base + ".ig.txt").read()
    link = (re.search(r"^LINK:\s*(.+)$", out, re.M) or [None, ""])[1].strip()
    meta = {"title": field(out, "TITLE"), "caption": field(out, "CAPTION"), "tags": field(out, "TAGS")}
    render_seam.write_social(base + ".txt", meta, f"@{streamer}" if streamer else "", link, ad)
    return changed


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("clips", nargs="*")
    ap.add_argument("--ig-queue", action="store_true", help="every clip publish_ig.py would still post")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    clips = [os.path.abspath(c) for c in a.clips]
    if a.ig_queue:
        import publish_ig
        q = types.SimpleNamespace(follow="en", gap=20, daily_max=20, max_age=0, delay=0, every=60, max_secs=42, dry_run=True)
        clips += [r["video"] for r in publish_ig.due(q)]
    if not clips:
        sys.exit("give clip paths or --ig-queue")
    for f in clips:
        try:
            print(f"    → {retitle(f, a.dry_run)}", flush=True)
        except Exception as ex:
            print(f"    → error {type(ex).__name__}: {ex}", flush=True)


if __name__ == "__main__":
    main()
