# Design System: Clip Panel

The control panel at `pipeline/panel.html` (served by `panel.py` on :8790, also opened from a phone on the same Wi-Fi).
This file is the source of truth for how it looks.

## 1. Visual Theme & Atmosphere

A dark, quiet operations console: the room you sit in at 2 a.m. to approve clips while streams record.
Density **7/10 (Cockpit, leaning Daily App)**: lots of numbers on screen, separated by hairlines and spacing
rather than boxes inside boxes. Variance **4/10 (Offset, mostly predictable)**: a fixed left rail, a wide work
area and a narrow sticky inspector. Nothing decorative competes with the clip thumbnails, which are the only
colourful things on the page. Motion **4/10 (Fluid CSS)**: short, weighted transitions that confirm an action;
nothing loops except things that are actually live (recording dot, running analysis).

The feeling to hit: a broadcast monitor wall with a well-labelled mixing desk. Neutral zinc everywhere, one
cool accent for "this is selected / focused", and status colour only where a status exists.

## 2. Color Palette & Roles

One neutral family (Zinc). No warm/cool grey mixing. Dark only: the panel is used at night and next to video.

- **Canvas** (#0C0C0E) — page background. Never pure black.
- **Rail** (#111113) — left navigation rail, mobile top bar and bottom tab bar.
- **Surface** (#151518) — panels, cards, the inspector.
- **Surface Raised** (#1C1C20) — inputs inside panels, segmented-control thumb, table row hover.
- **Surface Hover** (#232328) — hovered buttons.
- **Hairline** (#26262B) — 1px structural lines, card borders, table rules.
- **Hairline Strong** (#3A3A41) — hovered borders, axis lines.
- **Bone Ink** (#F2F2F3) — primary text; also the fill of the one primary button per area.
- **Muted Zinc** (#A1A1AA) — secondary text, labels, metadata.
- **Subtle Zinc** (#6E6E78) — tertiary text, separators, timestamps.
- **Letterbox** (#060607) — behind video and covers.
- **Monitor Cyan** (#67C3D3) — the single accent: active nav item, selected clip ring, focus rings,
  links, segmented "on" marker, progress fills. Saturation about 55%.

Status colours (meaning only, never decoration; each has a 13% tint for backgrounds):

- **Pass Green** (#5CB97E) — approved, posted, AI pass, hits, recorder running.
- **Hold Yellow** (#D8B04C) — on hold, notes pending, "mid" posts.
- **Reject Red** (#E1645C) — rejected, failed gates, dead posts, live-recording dot.

Chart series (categorical, platform identity): **YouTube** #E1645C-adjacent coral (#E07862), **Instagram**
dusty rose (#CF83B0), **TikTok** Monitor Cyan (#67C3D3). Engagement parts: likes cyan, comments yellow,
shares green.

Banned: purple/blue neon, glow shadows, gradients on text, pure #000000, a second accent.

## 3. Typography Rules

- **UI and display:** `Geist` (400/500/600). Headlines are small and tight (page title 22px, tracking -0.02em);
  hierarchy comes from weight and Bone vs Muted colour, not size.
- **Numbers and metadata:** `Geist Mono` (400/500) with tabular figures for every count, score, duration,
  timestamp, view number and KPI value. At this density all numbers are monospace.
- **Body:** 13.5px / 1.5, long text capped at 65ch (takeaways, AI notes, comment text).
- **Labels:** 11px uppercase, +0.08em tracking, Subtle Zinc. Used for section heads and stat captions.
- **Banned:** Inter, DM Sans, Plus Jakarta Sans, any serif. No font sizes above 28px except the Home queue count.

## 4. Component Stylings

- **Buttons:** 32px tall (40px on touch), 6px radius, 1px Hairline border on Surface Raised. Hover lightens the
  border. Active state presses down 1px (tactile push). One **primary** per area: Bone fill, Canvas text.
  Verdict buttons (Approve / Hold / Reject) are tinted with their status colour at 13%, text in the status
  colour; an active Approve becomes a solid Pass Green fill. No glows, no custom cursors.
- **Segmented controls:** a Canvas track with a 2px inset; the active option gets Surface Hover fill and Bone text.
- **Platform switches:** pill buttons with a 6px state dot (green on, red off). An "off" platform shows red text.
- **Cards:** used only for clips (the thumbnail needs a frame) and moments in Produce. 10px radius, Hairline
  border, no shadow. Selected clip: 1px Monitor Cyan border plus a 1px cyan inner ring.
- **Panels:** Surface with Hairline border, 10px radius, 18px padding. Panels never nest panels; inside a
  panel, group with hairline dividers and spacing.
- **Chips / pills:** 20px tall, fully rounded, 11px text. Format chips carry a 6px dot in the format's colour
  (Feed short neutral, Search mission cyan, Easter egg yellow, Jank rose, Ranking green). No emoji icons.
- **Inputs:** label above (12px Muted), field below on Canvas with Hairline border, cyan border on focus.
  Selects use a drawn chevron. Checkboxes use the accent colour.
- **AI notes:** a 2px status-coloured left rule on a 13% tint, 65ch max.
- **Tables:** no outer border, Hairline row rules, Mono right-aligned numbers, sticky-feeling uppercase heads.
- **Loaders:** shimmer skeletons sized like the content they replace. No spinners except the rotating
  "run analysis" glyph while a job runs.
- **Empty states:** dashed Hairline box, short sentence that says how the list fills up.
- **Toast:** Bone pill bottom-right, rises 8px into place.

## 5. Layout Principles

- **Desktop (≥ 900px):** a 216px sticky left rail (brand, six views with counts, live recorder status) and a work area capped at 1440px. Each view opens with a page head: title + one-line meta on the left,
  that view's actions on the right.
- **One question per view (2 Dec):**
  - **Home, "Right now":** what needs me, which pipelines are up, what was just made, what is posting, the last
    7-day verdict per platform. A 12-column bento with `grid-auto-flow: dense` (4+8, 8+4, 12): no empty cells.
  - **Review:** decide on clips. Master–detail: auto-fill cards (min 232px) and a 432px sticky inspector split
    into Decide / Text / Details tabs so it never becomes one long scroll. Below 1240px it drops under the grid.
  - **Pipelines:** what runs and how to stop it. Posting switches per platform, one row per clip pipeline
    (status, what it does, 24 h / 7 d / posted, last video, Start / Stop per service), support services, latest output.
  - **Produce:** on-demand only. Find a moment, then each job as one row with a 6-step track
    (queued, cut, context gate, render, 3 reviewers, you). Viewer requests below.
  - **Insights:** per platform (YouTube, Instagram, TikTok each judged on its own), 7-day verdicts first, then
    totals and charts; "All platforms" and "Pipeline cost" for the cross-cut views.
- **Chapters:** each job-to-be-done is one `.block` surface (14px radius) with 22px between blocks; inside a block,
  hairlines and spacing group things, never nested cards.
- **Grids, not flex math:** KPI rows, bento tiles and channel cards are CSS grid with `minmax`. Table rows use fixed
  numeric columns so values line up row to row.
- **Phone (< 900px):** the rail becomes a slim top bar (brand + live status) and the views move to a fixed bottom
  tab bar with icons and labels, clear of the home indicator. Everything collapses to one column. No horizontal
  page scroll; wide tables scroll inside their own wrapper. Tap targets at least 44px.
- Full-height surfaces use `100dvh`, never `100vh`.

## 6. Motion & Interaction

- Easing `cubic-bezier(.16,1,.3,1)` (a soft spring: quick start, long settle), 160–240ms for UI, 600–800ms for
  bars growing into place on Home.
- The inspector fades and rises 4px when the selected clip changes. Toasts rise in. Buttons press 1px.
- GSAP 3.12.5 (cdnjs) for two things only: blocks of a view rise in with a 50ms stagger when the view opens, and
  the Home queue number counts up. The panel works the same without it (offline, reduced motion).
- Hover: thumbnails scale 1.06 inside their frame over 700ms; links nudge their arrow 3px.
- Perpetual motion only for live truth: the red recording dot pulses while a recorder runs; the analysis dot
  pulses while analysis runs. Nothing else loops.
- Animate only `transform` and `opacity`. All motion is removed under `prefers-reduced-motion`.

## 7. Anti-Patterns (Banned)

- No emojis anywhere in the UI (format icons, likes, gender markers): use words, dots or inline SVG.
- No Inter, no serif fonts, no pure black, no second accent colour, no purple/blue neon, no glow shadows.
- No gradient text, no custom cursors, no bouncing chevrons or "scroll to explore".
- No panels inside panels; no 3 equal cards in a row as decoration.
- No text over video except the play control.
- No AI copy clichés ("Elevate", "Seamless", "Unleash", "Next-Gen"); say what the button does.
- No fake round numbers or placeholder names in empty states.
