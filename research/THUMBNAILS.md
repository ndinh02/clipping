# Thumbnail research: what the best creators do (18 Nov 2026)

Raw material (transcripts, 60 long-form thumbnails, 30 Shorts covers, video lists) was removed in the 19 Nov cleanup.

## Sources
| Source | What it is | Status |
|---|---|---|
| `WCrgpGYkyHg` *19 Reasons Your Thumbnails Look BAD (ft. Ludwig)* | Ludwig reviewing small-creator thumbnails (clip channel) | transcript read |
| `3eURUBIrhRY` *How To Edit Thumbnail Faces Like MrBeast* (Dill Toma) | a thumbnail designer with 10 years of experience compares the MrBeast and Ryan Trahan face styles | transcript read |
| `KE4zqD0ONDI` *give me 9 minutes, I'll make your thumbnails 81% better* (Aprilynne Alter, 717k views) | the most common notes from her thumbnail reviews | **transcript blocked** (YouTube 429 / "page needs reload"); only the description was read |
| `@ryan` (Ryan Trahan) | last 30 long-form videos + 15 Shorts | thumbnails measured + viewed |
| `@IShowSpeed` | last 30 long-form videos + 15 Shorts, including *iSHOWSPEED x GTA 6 OFFICIAL TRAILER* | thumbnails measured + viewed |

## Ludwig: what makes a thumbnail look like a small creator's
1. **Face too small, and not posed.** A blurry screenshot from the video reads as amateur. Posing is fine.
2. **More than 3 things to look at.** Keep it to three focal points or fewer.
3. **No clear story.** Thumbnail + title together must tell one idea that a broad audience gets.
4. **Busy background.** Blur it so the subject and text read.
5. **Text problems:** bad font, outline too thin, bad colour, text too thin or small, **too much text**, text that **repeats the title**, a big episode number.
6. Clashing colours, **no colour correction**, wrong resolution.
7. **A plain game screenshot or game/company logo** as the thumbnail (bad unless the video is about that game/company).

## MrBeast vs Ryan Trahan faces (Dill Toma)
- **MrBeast:** clean, flat even lighting, smooth skin, eyes and teeth pushed toward white, warm/pink skin, high vibrance. Emotion reads instantly; aimed at young viewers.
- **Ryan Trahan:** real skin texture, eyes and teeth **not** pushed to pure white, nothing over-processed, natural daylight. "It pops because it feels real." Aimed at viewers who want authenticity and story.
- Shared steps: even out the lighting first (lift shadows), warm the skin toward orange, raise vibrance (not saturation), a little dehaze, then dodge and burn to pull attention to the centre of the face.

## What the channels actually do
**Long-form (16:9).** One big expressive face (Ryan fills about a third of the frame), one scene that *is* the story (Grand Canyon, a giant potato, a train). Text is 0–2 words, usually a place name or a count ("day 6", "Hawaii", a number badge). Bright daylight, saturated blues and warm skin.
Speed's **GTA 6 thumbnail** is a split: on the left, an IRL action scene (a fight in a parking lot); on the right, Speed's face with a big expression, holding a controller. The only text is a small "VI × Speed" logo bottom-left. No title text.

**Shorts covers (9:16) — the important finding for us.** All 30 covers from both channels are **a plain frame from the video**: the face mid-reaction, natural colour, usually no added text. Where there is text, it's the video's own small caption, or one tiny label ("$1,500", "HOUR SIX", a stopwatch). Nobody puts a 3-line block title on a Shorts cover; the feed already shows the title under it.

## Measured (avg per image)
| Set | Brightness (mean L) | Contrast (L std) | Saturation | % clipped white | % clipped black | % warm/red |
|---|---|---|---|---|---|---|
| Ryan long-form (30) | **0.48** | 0.23 | 0.47 | 2.1 | 3.1 | 13.4 |
| Speed long-form (30) | **0.43** | 0.27 | 0.41 | 2.4 | 3.0 | 14.3 |
| Ryan + Speed Shorts covers (30) | **0.44** | 0.22 | 0.32 | 0.2 | 2.5 | 9.6 |
| **Our thumbs.py v1 (11)** | **0.23** | 0.22 | 0.37 | 2.1 | **16.5** | 5.1 |

Our thumbnails are **about half as bright** as the pros', with **5–6× more pure black**. The cause is the top shade, the dark bottom band and the label shades. Their Shorts covers are less saturated than their long-form (0.32 vs 0.41–0.47), i.e. close to natural.

## What this means for `pipeline/thumbs.py` (ranked)
1. **Brighten.** Target mean L ≈ 0.42–0.48 and black clip < 3 %. Drop the heavy stepped shades; use a light blur only where a label must go, and lift shadows (`eq` gamma / `curves`) instead of darkening.
2. **Shorts covers carry almost no text.** Replace the 3-line hook title with **≤ 3 words** (a count, the object, the reaction: "SUBMARINE??", "JET BROKE"), or none at all. Never repeat the post title (Ludwig). This also fixes the readability problems of long titles.
3. **The face is the subject.** Prefer frames where the streamer's face is large and expressive (open mouth, wide eyes), then zoom in so it fills about ⅓ of the frame. Not a tiny cam corner.
4. **For GTA clips use Speed's split:** GTA 6 scene (the moment) + the streamer's reaction face. Our seam layout already gives this; the thumbnail should keep both halves visible instead of covering the top with text.
5. **At most 3 elements:** scene, face, ≤ 3-word label. The `@streamer` pill is a 4th; drop it (the credit is in the post caption) or shrink it a lot.
6. **Grade like Ryan, not MrBeast:** these are raw stream frames, and polish can't be faked on them. Slight warm shift on skin, vibrance over saturation, light dehaze/contrast. No pure-white eyes and teeth, no pure-white or pure-black clipping.
7. **Text style if used:** thick font, thick dark outline, white or a high-contrast colour (≥ 4.5:1 against what's behind it). Big enough to read at feed size.
8. **Don't** use a GTA logo or a plain game wallpaper as the whole thumbnail. The game scene must show *the moment*.
