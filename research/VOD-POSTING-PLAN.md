# VOD farm + posting plan (24 Nov 2026, all times Berlin)

Plan only. Nothing here is built or rendered yet. Evidence: `output/perf/stats.json` (85 posts, settled = older than 24 h),
Twitch archive VODs 20–24 Nov for live coverage, `research/FARM-PLAN.md` for the VOD inventory.

## 1. When our posts actually got views (EN YouTube, settled posts)

| posted (Berlin) | = US time (ET) | posts | hits ≥100 | avg views | verdict |
|---|---|---|---|---|---|
| 00–03 | 18–21 evening | 6 | 2 | 348 | good |
| 03–09 | 21–03 late night | 8 | 0 | 1 | dead |
| 09–12 | 03–06 night | 6 | 1 | 32 | weak |
| **12–15** | **06–09 morning** | 4 | 2 | **660** | **best** |
| **15–18** | **09–12 late morning** | 10 | 2 | **268** | **good** |
| 18–21 | 12–15 afternoon | 7 | 0 | 0 | dead |
| 21–24 | 15–18 afternoon | 7 | 0 | 2 | dead |

- **12–18 is our best window, and it's the hours when most US streamers are asleep** (see §2). That's where VOD clips go.
- **18:00–24:00 got 0 views on 14 posts**, yet the current schedule (`publish.py _us_peak_days`) puts its biggest budget there
  ("US PEAK", 18:00–05:00, gap 12 min, cap 20). That needs to move.
- Caveat: 48 posts is a small sample, and time is confounded with streamer (all JasonTheWeen winners were posted 12–18).
  The plan keeps a few test posts in the weak windows so the data can correct itself.
- **We don't know where the viewers are.** Our YouTube tokens only have `upload` + `readonly` scopes. Country and
  "when your viewers are on YouTube" need the `yt-analytics.readonly` scope (one re-login, your action). Until then the
  windows above are inferred from views per post time, not from viewer geography.
- **DE channel: 12 posts, 6 views in total.** It has no audience yet, so "target German viewers while the US sleeps"
  through the DE channel won't work right now. Plan: reach EU viewers through the **EN channel** at 12–18
  (NL/Nordic/DE Gen Z watch English Shorts), and keep DE at a trickle until analytics shows any traction.

## 2. Who is live when (Berlin, 20–24 Nov)

```
hour            0  3  6  9  12 15 18 21
kaicenat        ▄▄▄▄▄▄▄··▄···············   US: mostly 00–09
caseoh_         █████████▄█▄··········███   US: 21–10
xqc             ▄▄████████▄█··········▄▄   US: 00–10
theburntpeanut  ▄█████████▄··············   US: 01–11
typicalgamer    ▄▄█████████▄···········▄   US: 02–11
jasontheween    ··▄▄▄▄▄········▄▄▄▄·····   US (finished)
agent00         ████▄····▄▄▄▄▄▄▄▄▄▄▄▄███   US (finished)
lacy            ▄▄▄▄▄▄▄▄▄████████████████   (finished)
ludwig          ████████████████████████   marathon, always on
darkviperau     ············▄▄██████████   AU, 12–24
ohnepixel       ·············▄█████████·   DK, 13–23
zerkaa          ············█████████▄··   UK, 12–21
quin69          ················███████▄   NZ, 16–24
DE group        montana 09–14 · trymacs/zarbex 09–24 · pietsmiet 10–24 · xrohat 24/7
```

**US gap = 11:00–21:00 Berlin.** Only Ludwig, the EU/AU streamers and the DE group are live then, so live clip supply
is thin. That gap overlaps our best posting window (12–18), and VOD backlog fills it. Live US clips arrive
00–10, and the good 00–03 window stays for them.

## 3. Which streamers to farm (our own results, not viewer-clip views)

| streamer | our EN posts | our views | VOD inventory | farm decision |
|---|---|---|---|---|
| **jasontheween** | 4 | **5116** (75 % hit) | 94 (≥20 views) | **priority 1.** Go deeper (floor 10 views), farm every stretch |
| lacy | 0 | — | 290 | **test**: 6 posts first, then decide |
| xqc | 6 | 201 | 122 | medium. Only stretches ≥100 viewer views (38). Watch Content ID: 1 xQc Short already blocked |
| agent00 | 0 | — | 35 | test: 4 posts |
| **kaicenat** | 17 | **4** | 209 | **excluded**: saturated by other clippers (matches the enabled `streamer-775db8` lesson) |
| caseoh_ | 2 | 1324 | 0 (no Twitch archives) | live only; not farmable from Twitch. Check his YouTube VODs later |
| ishowspeed | 2 | 0 | 3 YouTube VODs | parked: needs yt-dlp cookies (your call) and our Speed posts got 0 views |
| still playing: ludwig, zerkaa (482 views on 2 posts), darkviperau, ohnepixel, quin69 | | | | farm each the day after they finish; zerkaa first |

The current FARM-PLAN.md ranks Kai #1. That's wrong for us, and the ranking gets a weight per streamer:
`rank = viewer-clip score × streamer weight`, with weight = our perf lift (jason 3, untested 1, xqc 0.6, kai 0).
`perf.py` re-computes lift every collect, so a test streamer that hits moves up automatically.

"Peaks first": each streamer's list stays ranked by viewer-clip views (the stretches chat clipped most), and the
queue takes turns between streamers (max 2 VOD posts in a row from one streamer) so the variety keeps going.

## 4. Daily posting clock (EN channel, cap 20 per YouTube quota day)

| Berlin | live clips | VOD clips | gap | cap in window |
|---|---|---|---|---|
| 00–03 | first choice (US prime) | only if no live clip waits | 20 min | 6 |
| 03–09 | best-score only (sleep mode) | none | 60 min | 2 |
| 09–12 | EU/AU/Ludwig live | 1–2 test posts | 45 min | 3 |
| **12–18** | EU/AU/Ludwig live | **main VOD window, up to 6** | 30 min | 8 |
| 18–24 | any | 1 test post (to keep checking it's really dead) | 60 min | 1–2 |

- Live always goes first when both are waiting (live moments are time-sensitive, VOD isn't).
- That's about **6–9 VOD posts a day**. ~150 expected VOD clips last roughly 2–3 weeks, as long as the game is hot.
- **Render on demand, not all at once:** keep a buffer of about 12 approved VOD clips (1.5 days). The farm renders the
  next batch at night (03–09, when live load is lowest), so later batches use what perf.py learned from earlier ones.
- VOD clips are old footage: no "live / right now / today" in titles, banners or captions.

## 5. End card: remove it everywhere

Today every render ends with a 2 s card: frozen blurred frame, "● LIVE NOW", streamer name, twitch link, "FOLLOW FOR MORE".
For VOD footage "LIVE NOW" is false. The card also adds 2 s of dead time at the end, the moment a Short is judged on
loop or swipe.

- Plan: `render_seam.py --end-len` defaults to **0** (no card, no frozen pad) for live, overflow, VOD, story and DE renders.
  The streamer credit stays in the description (`🎥 @streamer` + link), as now.
- **Exception: Content Rewards / Rivet campaign renders (`--ad`, crsubmit) keep their CTA end card.** The campaign
  rules require one CTA.
- Small side effect: STYLE.md (v7) and the thumbnail picker mention the card; both get updated.

## 6. What gets built (after your OK)

1. `render_seam.py`: end card off by default (campaign keeps it). STYLE.md updated.
2. `publish.py`: new Berlin posting clock from §4 replaces `_us_peak_days`; `source=vod` clips only post inside their
   windows and only when no live clip waits; max 2 VOD in a row per streamer.
3. `vodstory.py farm`: streamer weights from `output/perf/report.json`, Kai excluded, Jason floor 10; a `--buffer 12`
   mode that renders only up to the buffer; run nightly 03–09.
4. `titler.py`: VOD clips never say live/today/right now.
5. `perf.py`: add a `post_berlin` bucket and a `source` split (VOD vs live) per streamer, so §4 corrects itself.
6. You: re-login YouTube with `yt-analytics.readonly` (EN + DE) for viewer countries and active hours. Optional:
   cookies for Speed's YouTube VODs.

## Open questions

- Shift the current "US PEAK 18:00–05:00 cap 20" budget to 12–18 + 00–03 now (live clips too), or only for VOD at first?
- DE channel: keep posting a trickle, or pause it until analytics shows an audience?
