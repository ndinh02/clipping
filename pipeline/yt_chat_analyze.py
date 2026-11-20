#!/usr/bin/env python3
"""Analyze a YouTube live-chat replay (yt-dlp --write-subs --sub-langs live_chat).

  python pipeline/yt_chat_analyze.py VIDEO.live_chat.json [--top 12]

Prints: overall chat style (emotes, words, length, caps), the biggest spikes with what chat
wrote during each one, and writes VIDEO.spikes.json (offsets in seconds) for transcript lookup.
"""
import argparse, json, re, statistics
from collections import Counter

STOP = set("the a an and or to of i you it is in on that this for be he his him so was are my me we at with just not no do its it's im i'm what like but have can get ur u lol".split())


def load(path):
    if not path.endswith(".live_chat.json"):  # chat-downloader output (Twitch VOD): a JSON list
        out = []
        for d in json.load(open(path, encoding="utf-8")):
            emos = [e.get("name", "") for e in d.get("emotes", [])]
            out.append(dict(t=d.get("time_in_seconds", 0), text=d.get("message", ""), emos=emos,
                            user=d.get("author", {}).get("display_name") or d.get("author", {}).get("name", ""),
                            paid=bool(d.get("money")), badges=[b.get("title", "") for b in d.get("author", {}).get("badges", [])]))
        return sorted(out, key=lambda m: m["t"])
    msgs = []
    for line in open(path, encoding="utf-8"):
        try:
            d = json.loads(line)
        except Exception:
            continue
        rep = d.get("replayChatItemAction", {})
        t = int(rep.get("videoOffsetTimeMsec", 0)) / 1000
        for a in rep.get("actions", []):
            item = a.get("addChatItemAction", {}).get("item", {})
            r = item.get("liveChatTextMessageRenderer") or item.get("liveChatPaidMessageRenderer")
            if not r:
                continue
            text, emos = "", []
            for run in r.get("message", {}).get("runs", []):
                if "text" in run:
                    text += run["text"]
                elif "emoji" in run:
                    e = run["emoji"]
                    sc = (e.get("shortcuts") or [e.get("emojiId", "")])[0]
                    emos.append(sc)
                    text += f" {sc} "
            badges = [b["liveChatAuthorBadgeRenderer"].get("tooltip", "") for b in r.get("authorBadges", [])]
            msgs.append(dict(t=t, text=text.strip(), emos=emos, user=r.get("authorName", {}).get("simpleText", ""),
                             paid="liveChatPaidMessageRenderer" in item, badges=badges))
    return sorted(msgs, key=lambda m: m["t"])


def words(text):
    return [w for w in re.findall(r"[a-z']+|\?+|!+", re.sub(r":[^:\s]+:", " ", text.lower())) if w not in STOP and len(w) > 1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("chat")
    ap.add_argument("--top", type=int, default=12)
    ap.add_argument("--bin", type=int, default=10)
    a = ap.parse_args()
    m = load(a.chat)
    if not m:
        print("no messages")
        return
    dur = m[-1]["t"]
    B = a.bin
    bins = [0] * (int(dur // B) + 1)
    for x in m:
        if x["t"] >= 0:
            bins[int(x["t"] // B)] += 1
    print(f"messages {len(m):,} over {dur/3600:.1f} h → {len(m)/dur*60:.0f}/min avg, median {statistics.median(bins)/B*60:.0f}/min")
    L = [len(x["text"]) for x in m]
    print(f"length: median {statistics.median(L):.0f} chars, {sum(1 for l in L if l <= 12)/len(L):.0%} ≤12 chars, "
          f"{sum(1 for x in m if x['emos'] and not words(x['text']))/len(m):.0%} emote-only, "
          f"{sum(1 for x in m if sum(c.isupper() for c in x['text']) > 0.6*max(1,sum(c.isalpha() for c in x['text'])) and len(x['text'])>3)/len(m):.0%} ALL CAPS, "
          f"{sum(1 for x in m if x['paid'])} superchats, {sum(1 for x in m if any('Member' in b for b in x['badges']))/len(m):.0%} members")
    print("top emotes:", ", ".join(f"{e}×{n}" for e, n in Counter(e for x in m for e in x["emos"]).most_common(20)))
    print("top words :", ", ".join(f"{w}×{n}" for w, n in Counter(w for x in m for w in set(words(x["text"]))).most_common(35)))
    print("copypastas:", " | ".join(f"{t[:50]}×{n}" for t, n in Counter(x["text"].lower() for x in m if len(x["text"]) > 15).most_common(6)))

    # spikes: bin vs. the 3 minutes before it
    W = 180 // B
    cand = []
    for i in range(W, len(bins)):
        base = bins[i - W:i - 1]
        mu, sd = statistics.mean(base), statistics.pstdev(base) or 1
        cand.append((round((bins[i] - mu) / sd, 1), round(bins[i] / max(mu, 1), 1), i))
    cand.sort(reverse=True)
    picked = []
    for z, ratio, i in cand:
        if all(abs(i - j) * B > 120 for _, _, j in picked):
            picked.append((z, ratio, i))
        if len(picked) >= a.top:
            break
    base_words = Counter(w for x in m for w in set(words(x["text"])))
    out = []
    print(f"\n=== top {a.top} spikes ({B}s bins) ===")
    for z, ratio, i in sorted(picked, key=lambda p: p[2]):
        t0 = i * B
        win = [x for x in m if t0 - 5 <= x["t"] < t0 + B + 10]
        wc = Counter(w for x in win for w in set(words(x["text"])))
        lift = sorted(wc, key=lambda w: -(wc[w] / (base_words[w] / len(m) * len(win) + 1)))[:10]
        em = Counter(e for x in win for e in x["emos"]).most_common(5)
        hh, mm, ss = int(t0 // 3600), int(t0 % 3600 // 60), int(t0 % 60)
        print(f"\n[{hh}:{mm:02d}:{ss:02d}] z={z} x{ratio} {bins[i]} msgs/{B}s | words: {', '.join(lift)} | emotes: {', '.join(f'{e}×{n}' for e, n in em)}")
        for x in win[:: max(1, len(win) // 14)][:14]:
            print(f"   {x['user'][:16]:>16}: {x['text'][:90]}")
        out.append(dict(t=t0, z=z, ratio=ratio, n=bins[i], words=lift, emotes=em, sample=[x["text"] for x in win][:40]))
    json.dump(out, open(re.sub(r"(\.live_chat)?\.json$", ".spikes.json", a.chat), "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
