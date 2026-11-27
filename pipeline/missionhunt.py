#!/usr/bin/env python3
"""Mission hunter: which Twitch viewer clips of a VOD name a GTA 6 story mission.

27 Nov (Studio): our top Short got 98% of its views from people searching the mission name ('gta 6 breakfast run').
The farm (lanes/streamer/vodstory.py) picks VOD stretches by viewer-clip views and only learns the mission after a
stretch is chosen. A viewer who titles a clip 'caseoh pool boy 1' is telling us where a searched mission happens.

Matching is searchname.find() unchanged: a viewer clip title is TEXT (source 'said'), so the same rules apply as for
what a streamer says: 'also' spellings count, names under 4 characters never count, and 'generic' missions (mission
names that are also everyday phrases: 'Pool Boy', 'Moses', 'Gear Up') do NOT count from text. Those are reported
separately as generic=True when --generic is given, never used for ranking. Only kind 'mission' hits are kept
(places count from text too, but they don't mark a mission).

  python pipeline/missionhunt.py                     # every cached output/vod/stories/*.clips.json
  python pipeline/missionhunt.py --generic           # also list generic-name matches (not used for ranking)
  python pipeline/missionhunt.py FILE.clips.json ...
Writes output/vod/stories/missionhunt.json.
"""
import argparse, glob, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import searchname  # noqa: E402

CATEGORY = "Grand Theft Auto VI"
STORIES = os.path.join(ROOT, "output", "vod", "stories")
OUT = os.path.join(STORIES, "missionhunt.json")


def match(title, category=CATEGORY, generic=False):
    """One viewer clip title -> the mission hit {'term','kind','source','game'} or {}.
    generic=True: also accept generic mission names (title treated like on-screen text) and mark them generic."""
    hit = searchname.find(said=title, category=category)
    if hit.get("kind") == "mission":
        return hit
    if generic:
        hit = searchname.find(on_screen=title, category=category)
        if hit.get("kind") == "mission":
            return {**hit, "source": "said", "generic": True}
    return {}


def hunt(clips, category=CATEGORY, generic=False):
    """Viewer clips (Helix /clips records) -> one record per clip whose title names a mission, most-viewed first."""
    out = []
    for c in clips:
        hit = match(c.get("title", ""), category, generic)
        if not hit:
            continue
        out.append({"clip_id": c.get("id"), "vod_id": c.get("video_id"), "streamer": (c.get("broadcaster_name") or "").lower(),
                    "vod_offset": c.get("vod_offset"), "views": c.get("view_count", 0), "title": c.get("title", ""),
                    **hit, "boost": 0 if hit.get("generic") else searchname.boost(hit["term"], category)})
    return sorted(out, key=lambda r: -(r["views"] or 0))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*")
    ap.add_argument("--generic", action="store_true", help="also report generic-name matches (not used for ranking)")
    a = ap.parse_args()
    files = a.files or sorted(glob.glob(os.path.join(STORIES, "*.clips.json")))
    rows, n_clips = [], 0
    for p in files:
        try:
            clips = json.load(open(p))
        except (OSError, ValueError) as e:
            print(f"skip {os.path.basename(p)}: {e}")
            continue
        n_clips += len(clips)
        rows += hunt(clips, generic=a.generic)
    rows.sort(key=lambda r: -(r["views"] or 0))
    json.dump({"lists": len(files), "clips": n_clips, "matches": rows}, open(OUT, "w"), indent=1, ensure_ascii=False)
    strict = [r for r in rows if not r.get("generic")]
    print(f"{len(files)} clip lists, {n_clips} viewer clips -> {len(strict)} mission matches"
          + (f" (+{len(rows) - len(strict)} generic-name only)" if a.generic else "") + f"  -> {os.path.relpath(OUT, ROOT)}")
    for r in rows:
        print(f"  {r['clip_id']}  {r['streamer']:14} vod {r['vod_id']} @{r['vod_offset']}s  {r['views']:>5} views  "
              f"{r['term']}{' (generic)' if r.get('generic') else ''}{' +' + str(r['boost']) if r['boost'] else ''}  | {r['title'][:60]}")


if __name__ == "__main__":
    main()
