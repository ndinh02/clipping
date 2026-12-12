#!/usr/bin/env python3
"""Free local thumbnails for finished shorts (no AI image credits), gameplay-first, WCAG-checked.

  .venv/bin/python pipeline/thumbs.py output/live              # every short under a folder
  .venv/bin/python pipeline/thumbs.py clip.mp4 --title "BRO BROKE THE GAME" --alts 2

Frame (ffmpeg + numpy only): the game is the hero. Every sampled frame is classified by render_seam layout (its hard edges)
  game  = blurred fill + sharp gameplay band (rows 550-1370)   -> hero source rows 556-1250
  split = gameplay on top of the seam                          -> hero source rows banner+8 .. 900
and scored by gameplay detail + colourfulness + loudness - skin. Talk clips with no gameplay fall back to the
full frame (caption labels blurred). End card skipped, pinned banner auto-detected and cropped.

Layout (1080x1920): blurred, dimmed gameplay background / title (Impact, off-white + one amber line, charcoal
stroke) on an adaptive scrim / charcoal @streamer pill with amber text / sharp gameplay hero with an amber
top rule, ending at y=1600 (Shorts UI zone below stays plain background).

Colour rules: no pink, no red-with-white; all tones are range-compressed to 14..238 so nothing clips to pure
black/white; the scrim is raised until every title line has >= 4.5:1 (WCAG AA) against the worst 5 % of its
backdrop. Each thumbnail gets CLIP.thumb.json with the measured checks (contrast, clipping, collisions).
"""
import argparse, glob, json, os, re, subprocess, sys, tempfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
IMPACT = "/System/Library/Fonts/Supplemental/Impact.ttf"
WIDE = "/System/Library/Fonts/Supplemental/Arial Bold.ttf"  # bold sans with full Latin + umlauts
MONO = os.path.join(HERE, "fonts", "DepartureMono-Regular.otf")
W, H = 1080, 1920
SW, SH, FPS = 108, 192, 4  # scoring resolution / rate (1 scoring row = 10 source rows)
END_CARD = 2.3
LABEL_Y = [960, 1000, 1290, 1390, 1500, 1690, 1800]  # render_seam caption label rows (all layouts)
GAME_ROWS = (556, 1250)  # sharp gameplay band of the "game" layout, above the serif emphasis word (y 1340) + label (1390)
SPLIT_END = 900          # gameplay half of the "split" layout, minus the seam label
STACK_ROWS = (1040, 1920)  # v7 "stack" (kailive): streamer top, gameplay bottom; skip the boxed word on the seam (~900-1020)
UI_TOP = 1600            # Shorts title/buttons cover everything below this
SAFE_X = (54, W - 54)
FILLER = re.compile(r"[.!]?\s*(WATCH THIS( ONE)?|WAIT FOR IT|NO WAY)[.!]*$")
HYPE = set("bro bruh crazy insane broke broken bug bugged glitch lag tpose dead never nobody everyone literally actually "
           "wait stop help police cops money rockstar gta jet car npc chat why what how not modder submarine".split())

# palette (hex RGB). Nothing at 0/255, text colours pass WCAG AA on the scrim.
TEXT = "FBF6EC"    # warm off-white, easier at night than #FFFFFF
ACCENT = "FFC24A"  # amber; replaces the old pink (pink on mid-tones failed 4.5:1)
INK = "1C1F25"     # stroke / pill / scrim charcoal instead of pure black
SCRIM = "15181E"
ALPHAS = (0.25, 0.35, 0.45, 0.55, 0.65, 0.75, 0.85, 0.92)
LUT = "lutrgb=r='18+val*0.84':g='18+val*0.84':b='18+val*0.84'"  # 0..255 -> 18..232, applied last (after text)


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, **kw)


def duration(f):
    return float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], text=True).stdout)


def z(x):
    return (x - x.mean()) / (x.std() + 1e-6)


def is_letterbox_clip(f):
    """12 Dec letterbox layout (full 16:9 at y=630..1238 with black bars above & below)? -> [(start, end)] or None."""
    base, shots = os.path.splitext(f)[0], None
    try:
        shots = json.load(open(base + ".review.json")).get("shots")
    except Exception:
        pass
    try:
        if not shots:
            kit = json.load(open(base + ".kit/kit.json"))
            off = (kit.get("tease") or {}).get("len", 0.0)
            shots = [(a + off, b + off, k) for a, b, k in kit.get("shots") or []]
        if shots:
            iv = [(float(a), float(b)) for a, b, k in shots if k == "letterbox"]
            tot = max(float(sh[1]) for sh in shots)
            return iv if sum(b - a for a, b in iv) >= 0.6 * tot else None
    except Exception:
        pass
    return None


def is_stack_clip(f, y, skin):
    """v7 kailive stack? -> [(start, end)] stack intervals on the clip clock, or None. kit.json's shots are
    authoritative (a short blackchat/punch shot can sit between stacks); else seam at y=960 + face above it."""
    base, shots = os.path.splitext(f)[0], None
    try:  # review.json shots are on the posted clock; kit.json's are before the prepended tease
        shots = json.load(open(base + ".review.json")).get("shots")
    except Exception:
        pass
    try:
        if not shots:
            kit = json.load(open(base + ".kit/kit.json"))
            off = (kit.get("tease") or {}).get("len", 0.0)
            shots = [(a + off, b + off, k) for a, b, k in kit.get("shots") or []]
        if shots:
            iv = [(float(a), float(b)) for a, b, k in shots if k == "stack"]
            tot = max(float(sh[1]) for sh in shots)
            return iv if sum(b - a for a, b in iv) >= 0.6 * tot else None
    except Exception:
        pass
    vd = np.abs(np.diff(y, axis=1)).mean(2)
    vd = vd / (np.median(vd, 1, keepdims=True) + 0.5)
    seam = (vd[:, 93:98].max(1) > 4).mean()
    if seam < 0.6:
        return None
    # face above the seam on most sampled frames (skin tone alone misreads sunny/desert gameplay as skin)
    import cv2
    sys.path.insert(0, HERE)
    try:
        from facecam import faces_2x
    except Exception:
        return None
    d, hits = duration(f), 0
    for k in range(5):
        raw = run(["ffmpeg", "-v", "error", "-ss", f"{d * (k + 1) / 6:.2f}", "-i", f, "-frames:v", "1", "-vf",
                   "scale=540:960", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]).stdout
        if len(raw) == 540 * 960 * 3:
            img = np.frombuffer(raw, np.uint8).reshape(960, 540, 3)
            hits += bool(faces_2x(img, (0, 0, 540, 480))) and not faces_2x(img, (0, 500, 540, 460))
    return [(0.0, 1e9)] if hits >= 3 else None


def analyse(f, n):
    """-> [(t, kind, (row0, row1))...] up to n ranked frames, banner_h. kind: game | split | full."""
    dur = duration(f)
    raw = run(["ffmpeg", "-v", "error", "-i", f, "-vf", f"fps={FPS},scale={SW}:{SH}", "-f", "rawvideo",
               "-pix_fmt", "rgb24", "-"]).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, SH, SW, 3).astype(np.float32)
    t = np.arange(len(fr)) / FPS
    sr, hop = 16000, 16000 // FPS
    a = np.frombuffer(run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"]).stdout,
                      np.int16).astype(np.float32) / 32768
    m = min(len(a) // hop, len(fr))
    rms = np.sqrt((a[: m * hop].reshape(m, -1) ** 2).mean(1) + 1e-9)
    rms = np.convolve(np.pad(rms, (0, len(fr) - m)), np.ones(3) / 3, "same")
    r, g, b = fr[..., 0], fr[..., 1], fr[..., 2]
    y = 0.299 * r + 0.587 * g + 0.114 * b
    cb, cr = 128 - 0.169 * r - 0.331 * g + 0.5 * b, 128 + 0.5 * r - 0.419 * g - 0.081 * b
    skin = (cb > 77) & (cb < 127) & (cr > 136) & (cr < 173) & (y > 60)
    grad = np.abs(np.diff(y, axis=2)).mean(2)  # per-row horizontal detail (blurred fill ~1-2, footage 4+)

    # 24 Nov (owner: "covers badly cut"): the v7 stack puts the FACE on top and gameplay below the seam. The old split
    # logic read the streamer's white shirt as a pinned banner and zoomed rows 628-900 (his chest) into the hero.
    lb_iv = is_letterbox_clip(f)
    if lb_iv:
        ok = (t >= 0.4) & (t <= dur - END_CARD) & np.array([any(a + 0.3 <= x <= b - 0.3 for a, b in lb_iv) for x in t])
        score = np.where(ok, z(grad[:, 58:119].mean(1)) + 0.6 * z(sat[:, 58:119].mean(1)), -9e9)
        picks = []
        for i in np.argsort(score)[::-1]:
            if score[i] < -1e8 or len(picks) >= n:
                break
            if all(abs(t[i] - t[j]) >= 1.2 for j in picks):
                picks.append(i)
        return [(float(t[i]), "letterbox", (580, 1188)) for i in picks or [int(len(t) / 3)]], 0
    stack = is_stack_clip(f, y, skin)
    if stack:
        sd = grad[:, STACK_ROWS[0] // 10:]
        rg, yb = r - g, 0.5 * (r + g) - b
        s0 = STACK_ROWS[0] // 10
        colour = np.sqrt(rg[:, s0:].std((1, 2)) ** 2 + yb[:, s0:].std((1, 2)) ** 2)
        score = 0.6 * z(rms) + z(np.log(sd.mean(1) + 1)) + 0.8 * z(colour) - 3.0 * (y[:, s0:].mean((1, 2)) < 30)
        ok = (t >= 0.4) & (t <= dur - END_CARD) & np.array([any(a + 0.3 <= x <= b - 0.3 for a, b in stack) for x in t])
        score[~ok] = -1e9
        picks = []
        for i in np.argsort(-score):
            if score[i] < -1e8 or len(picks) >= n:
                break
            if all(abs(t[i] - t[j]) >= 2.5 for j in picks):
                picks.append(i)
        return [(float(t[i]), "stack", STACK_ROWS) for i in picks or [int(len(t) / 3)]], 0

    white = (np.median(y, 0)[:60, 10:-10] > 200).mean(1)
    rows = [i for i in range(60) if white[i] > 0.25]
    banner_h = (rows[-1] + 3) * 10 if rows else 0
    split_rows = (banner_h + 8, SPLIT_END)

    def region_stats(r0, r1):
        s0, s1 = r0 // 10, r1 // 10
        rg, yb = r[:, s0:s1] - g[:, s0:s1], 0.5 * (r[:, s0:s1] + g[:, s0:s1]) - b[:, s0:s1]
        colour = np.sqrt(rg.std((1, 2)) ** 2 + yb.std((1, 2)) ** 2) + 0.3 * np.sqrt(rg.mean((1, 2)) ** 2 + yb.mean((1, 2)) ** 2)
        return grad[:, s0:s1].mean(1), colour, skin[:, s0:s1].mean((1, 2)), y[:, s0:s1].mean((1, 2))

    gd, gc, gs, gy = region_stats(*GAME_ROWS)
    sd, sc, ss, sy = region_stats(*split_rows)
    # layout from render_seam's hard edges (scoring rows): game band 55..137, split seam 96, cam 29..147
    vd = np.abs(np.diff(y, axis=1)).mean(2)
    vd = vd / (np.median(vd, 1, keepdims=True) + 0.5)
    edge = lambda r0, r1: vd[:, r0:r1].max(1)
    is_cam = (edge(27, 31) > 4) & (edge(144, 149) > 4)
    is_punch = y[:, 5:50].mean((1, 2)) < 12  # face zoom: same band edges, but black bars instead of blurred game
    is_game = (edge(53, 57) > 4) & (edge(134, 139) > 4) & (edge(93, 98) < 4) & ~is_cam & ~is_punch \
        & (gd > 4) & (gs < 0.2) & (gy > 45)
    # serif emphasis word (white Instrument Serif, centred) can leak into any shot: skip those frames
    wm = (fr.min(3) > 225) & (fr.max(3) - fr.min(3) < 25)
    xs = np.arange(SW)
    has_word = np.zeros(len(fr), bool)
    for r in range(18, 160, 2):
        blk = wm[:, r: r + 15]
        cnt = blk.sum((1, 2))
        cx = (blk.sum(1) * xs).sum(1) / np.maximum(cnt, 1)
        has_word |= (cnt / blk[0].size > 0.03) & (np.abs(cx - SW / 2) < 12)
    chunks = np.stack([c.mean(1) for c in np.array_split(grad[:, split_rows[0] // 10: split_rows[1] // 10], 4, axis=1)], 1)
    is_split = ~is_game & ~is_cam & (edge(93, 98) > 4) & (sd > 4.5) & (chunks.min(1) > 3.0) & (ss < 0.2) & (sy > 45)
    detail = np.where(is_game, gd, sd)
    colour = np.where(is_game, gc, sc)
    score = 0.6 * z(rms) + z(np.log(detail + 1)) + 0.8 * z(colour) - 3 * np.where(is_game, gs, ss) + 0.3 * is_game
    ok = (is_game | is_split) & ~has_word & (t >= 0.4) & (t <= dur - END_CARD)
    if not ok.any():  # talk clip without gameplay: best face/full frame instead
        fd = grad[:, banner_h // 10: 132].mean(1)
        score = 1.0 * z(rms) + 0.7 * z(skin[:, 20:132].mean((1, 2))) + 0.4 * z(np.log(fd + 1)) - 3.0 * (y.mean((1, 2)) < 45)
        ok = ~has_word & (t >= 0.4) & (t <= dur - END_CARD)
    score[~ok] = -1e9
    picks = []
    for i in np.argsort(-score):
        if score[i] < -1e8 or len(picks) >= n:
            break
        if all(abs(t[i] - t[j]) >= 2.5 for j in picks):
            picks.append(i)
    out = []
    for i in picks or [int(len(t) / 3)]:
        kind = "game" if is_game[i] else "split" if is_split[i] else "full"
        out.append((float(t[i]), kind, GAME_ROWS if kind == "game" else split_rows if kind == "split" else (banner_h + 8, 1320)))
    return out, banner_h


def labels(f, t):
    """Rows of render_seam caption labels (black box + white mono text, centred) visible at t."""
    sw, shh = 216, 384
    raw = run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", f, "-frames:v", "1", "-vf", f"scale={sw}:{shh}",
               "-f", "rawvideo", "-pix_fmt", "gray", "-"]).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(shh, sw).astype(np.float32)
    hits = []
    for Y in LABEL_Y:
        band = fr[Y // 5 - 6: Y // 5 + 7]
        cols = np.where((band < 30).mean(0) > 0.85)[0]
        if len(cols) >= 15 and abs((cols.min() + cols.max()) / 2 - sw / 2) <= 20 \
                and (band[:, cols.min(): cols.max() + 1] > 180).mean() > 0.04:
            hits.append(Y)
    return hits


def clean_title(s):
    s = re.sub(r"[^\w\s'?!.,&$#%-]", "", s, flags=re.UNICODE)  # emoji / symbols Impact can't draw
    s = re.sub(r"\s+", " ", s).strip().upper()
    from profanity import clean_text  # 24 Nov: 'FUCK' on the cover -> age restriction; masked AFTER the symbol strip
    s = clean_text(s)
    return FILLER.sub("", s).strip(" .") or s


def wrap(s, width):
    lines, cur = [], ""
    for w in s.split():
        if cur and len(cur) + 1 + len(w) > width:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    return lines + [cur] if cur else lines


def fit(title):
    for width, size in ((11, 150), (13, 132), (16, 112), (19, 96)):
        lines = wrap(title, width)
        if len(lines) <= 3:
            return lines, size
    return lines[:4], 96


def esc(p):
    return p.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")


def plan(title):
    lines, size = fit(title)
    hot = max(range(len(lines)), key=lambda i: sum(w.strip("?!.,'").lower() in HYPE for w in lines[i].split()) + 0.01 * i)
    lh = int(size * 1.08)
    y0 = 190
    pill_y = y0 + lh * len(lines) + 30
    hero_y = pill_y + 50 + 2 * 16 + 48
    return dict(lines=lines, size=size, hot=hot if len(lines) > 1 else -1, lh=lh, y0=y0, pill_y=pill_y, hero_y=hero_y)


def graph(L, kind, rows, blur_rows, alpha, text, tmp, streamer):
    r0, r1 = rows
    hh = UI_TOP - L["hero_y"]
    src = f"[0:v]crop={W}:{r1 - r0}:0:{r0},format=rgb24,split=3[g1][g2][g3];"
    bg = f"[g1]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},gblur=sigma=42,eq=brightness=-0.06:saturation=0.85[bg];"
    hero = f"[g2]scale={W}:{hh}:force_original_aspect_ratio=increase,crop={W}:{hh},eq=contrast=1.04:saturation=1.04,unsharp=5:5:0.5[h0];"
    if blur_rows:  # caption labels inside a full-frame hero: blur them out
        sc = max(W / W, hh / (r1 - r0))
        yoff = ((r1 - r0) * sc - hh) / 2
        bands = "+".join(f"between(Y,{int((Y - r0) * sc - yoff) - 70},{int((Y - r0) * sc - yoff) + 70})" for Y in blur_rows)
        hero += (f"[g3]scale={W}:{hh}:force_original_aspect_ratio=increase,crop={W}:{hh},boxblur=26:2,format=rgba,"
                 f"geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)':a='255*min(1,{bands})'[hb];[h0][hb]overlay=0:0:format=rgb[hero];")
    else:
        hero += "[g3]nullsink;[h0]null[hero];"
    comp = (f"[bg]drawbox=x=0:y=0:w={W}:h={L['hero_y'] - 20}:color=0x{SCRIM}@{alpha}:t=fill[bgs];"
            f"[bgs][hero]overlay=0:{L['hero_y']},drawbox=x=0:y={L['hero_y']}:w={W}:h=6:color=0x{ACCENT}:t=fill")
    vf = []
    if text:
        for i, ln in enumerate(L["lines"]):
            p = os.path.join(tmp, f"l{i}.txt")
            open(p, "w").write(ln)
            col = ACCENT if i == L["hot"] else TEXT
            font = IMPACT if all(ord(ch) < 0x180 for ch in ln) else WIDE
            vf.append(f"drawtext=fontfile='{esc(font)}':textfile='{esc(p)}':expansion=none:fontsize={L['size'] if font == IMPACT else int(L['size'] * 0.74)}"
                      f":fontcolor=0x{col}:borderw=8:bordercolor=0x{INK}:shadowx=0:shadowy=6:shadowcolor=0x15181E@0.5"
                      f":x=(w-tw)/2:y={L['y0'] + i * L['lh']}")
        if streamer:
            p = os.path.join(tmp, "s.txt")
            open(p, "w").write(f"@{streamer.upper()}")
            vf.append(f"drawtext=fontfile='{esc(MONO)}':textfile='{esc(p)}':expansion=none:fontsize=50:fontcolor=0x{ACCENT}"
                      f":box=1:boxcolor=0x{INK}@0.95:boxborderw=16:x=(w-tw)/2:y={L['pill_y']}")
    return src + bg + hero + comp + ("," + ",".join(vf) if vf else "") + "," + LUT


def ffrender(f, t, fg, out):
    r = run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", f, "-frames:v", "1", "-filter_complex", fg,
             "-qmin", "1", "-q:v", "1", "-pix_fmt", "yuvj444p", out], text=True)
    if r.returncode:
        sys.exit(f"ffmpeg failed on {f}: {r.stderr[-800:]}")


def load(p):
    return np.frombuffer(run(["ffmpeg", "-v", "error", "-i", p, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]).stdout,
                         np.uint8).reshape(H, W, 3).astype(np.float32)


def lum(rgb):
    c = rgb / 255
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return c[..., 0] * 0.2126 + c[..., 1] * 0.7152 + c[..., 2] * 0.0722


def hexrgb(h):
    """Colour as it lands in the file (after the final LUT)."""
    return 18 + 0.84 * np.array([int(h[i: i + 2], 16) for i in (0, 2, 4)], np.float32)


def measure(full_p, back_p, L, streamer):
    full, back = load(full_p), load(back_p)
    mask = np.abs(full - back).max(2) > 40  # every pixel the text layer changed (fill + stroke + shadow)
    res = {"lines": []}
    fills = []
    for i, ln in enumerate(L["lines"]):
        ya, yb = L["y0"] + i * L["lh"], L["y0"] + (i + 1) * L["lh"]
        col = hexrgb(ACCENT if i == L["hot"] else TEXT)
        m = np.zeros_like(mask)
        m[ya:yb] = mask[ya:yb]
        fill = m & (np.abs(full - col).max(2) < 40)
        ys, xs = np.where(m)
        fy, fx = np.where(fill)
        bbox = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if len(xs) else None
        fbox = [int(fx.min()), int(fy.min()), int(fx.max()), int(fy.max())] if len(fx) else None
        lb = lum(back[bbox[1]: bbox[3] + 1, bbox[0]: bbox[2] + 1]) if bbox else np.array([0.0])
        lf = float(np.median(lum(full[fill]))) if fill.any() else float(lum(col[None])[0])
        res["lines"].append({"text": ln, "colour": "#%02X%02X%02X" % tuple(int(round(v)) for v in col), "bbox": bbox, "fill_bbox": fbox,
                             "contrast_p95": round((lf + 0.05) / (float(np.percentile(lb, 95)) + 0.05), 2),
                             "contrast_mean": round((lf + 0.05) / (float(lb.mean()) + 0.05), 2)})
        fills.append(fbox)
    res["min_contrast"] = min(x["contrast_p95"] for x in res["lines"])
    pm = np.zeros_like(mask)
    pm[L["pill_y"] - 10: L["hero_y"]] = mask[L["pill_y"] - 10: L["hero_y"]]
    ys, xs = np.where(pm)
    res["pill_bbox"] = [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())] if streamer and len(xs) else None
    if res["pill_bbox"]:
        pb = res["pill_bbox"]
        inner = full[pb[1] + 4: pb[3] - 3, pb[0] + 4: pb[2] - 3]
        txt = np.abs(inner - hexrgb(ACCENT)).max(2) < 40
        res["pill_contrast"] = round((float(np.median(lum(inner[txt]))) + 0.05) / (float(np.median(lum(inner[~txt]))) + 0.05), 2)
    # clipping: pure white / pure black pixels anywhere
    lo, hi = full.max(2) <= 2, full.min(2) >= 253
    res["clip"] = {"black_px": int(lo.sum()), "white_px": int(hi.sum()),
                   "channel_px_at_0": int((full <= 0).any(2).sum()), "channel_px_at_255": int((full >= 255).any(2).sum()),
                   "min": int(full.min()), "max": int(full.max()), "mean_L": round(float(lum(full).mean()), 3)}
    # collisions
    boxes = [b for b in fills if b]
    issues = []
    for a_, b_ in zip(boxes, boxes[1:]):
        if a_[3] >= b_[1]:
            issues.append(f"title lines overlap ({a_[3]} >= {b_[1]})")
    allx = [x for b in [x["bbox"] for x in res["lines"]] + [res["pill_bbox"]] if b for x in (b[0], b[2])]
    if allx and (min(allx) < SAFE_X[0] or max(allx) > SAFE_X[1]):
        issues.append(f"text outside safe x {SAFE_X}: {min(allx)}..{max(allx)}")
    tb = max(x["bbox"][3] for x in res["lines"] if x["bbox"])
    if res["pill_bbox"] and res["pill_bbox"][1] - tb < 8:
        issues.append(f"pill touches title (gap {res['pill_bbox'][1] - tb}px)")
    last = res["pill_bbox"][3] if res["pill_bbox"] else tb
    if last > L["hero_y"] - 8:
        issues.append(f"text runs into gameplay hero (y {last} vs hero {L['hero_y']})")
    if mask[UI_TOP:].any():
        issues.append("text in Shorts UI zone")
    res["gaps"] = {"title_to_pill": (res["pill_bbox"][1] - tb) if res["pill_bbox"] else None, "text_to_hero": L["hero_y"] - last}
    res["collisions"] = issues
    return res


def render(f, t, kind, rows, banner_h, title, streamer, out, tmp):
    L = plan(title)
    blur = [Y for Y in labels(f, t) if rows[0] - 60 < Y < rows[1] + 60] if kind == "full" else []
    back = os.path.join(tmp, "back.png")
    for alpha in ALPHAS:
        ffrender(f, t, graph(L, kind, rows, blur, alpha, False, tmp, streamer), back)
        ffrender(f, t, graph(L, kind, rows, blur, alpha, True, tmp, streamer), out)
        res = measure(out, back, L, streamer)
        if res["min_contrast"] >= 4.5:
            break
    lab_left = [] if kind == "stack" else [Y for Y in labels(f, t) if rows[0] <= Y <= rows[1] and Y not in blur]
    res.update(frame=round(t, 2), kind=kind, source_rows=list(rows), banner_cropped=banner_h, scrim_alpha=alpha,
               labels_in_hero=lab_left, labels_blurred=blur)
    ok_c = res["min_contrast"] >= 4.5 and res.get("pill_contrast", 99) >= 4.5
    ok_k = not (res["clip"]["black_px"] or res["clip"]["white_px"] or res["clip"]["channel_px_at_0"] or res["clip"]["channel_px_at_255"])
    ok_l = not res["collisions"] and not lab_left
    res["pass"] = {"contrast": ok_c, "no_clipping": ok_k, "layout": ok_l}
    json.dump(res, open(os.path.splitext(out)[0] + ".json", "w"), indent=1)
    return res


LABEL_STOP = set("a an the and or but of in on at to for with from by into onto over after before then than as is are "
                 "was were be been it its his her he she they them this that these those just so very really says said "
                 "calls called asks tells yells gets got goes went makes made right left new old gta 6 vi".split())


def _words(s):
    return re.findall(r"[a-z0-9']+", (s or "").lower().replace("’", "'"))


def thumb_label(f, title, streamer=""):
    """27 Nov (owner: 'the one word does not make sense'): competitors label the moment, never a random spoken word
    ('*KAI'S ENDING*', '*EVIL LAUGH*', 'THE PERFECT HEIST', 'BREAKFAST RUN'). Our winner only worked because the
    karaoke word happened to be 'TRAILER'. -> 1-3 words, ALL CAPS: the grounded mission name, else the key thing or
    emotion taken ONLY from words of the fact-checked TITLE (the text model proposes, this checks it)."""
    base = os.path.splitext(f)[0]
    try:
        hit = json.load(open(base + ".mission.json")) or {}
        if hit.get("term"):
            return hit["term"].upper()
    except Exception:
        pass
    tw = set(_words(title))
    handle = re.sub(r"[^a-z0-9]", "", (streamer or "").lower())
    bad = {w for w in tw if len(w) >= 3 and handle and w in handle} | set(_words(streamer)) | {"gta", "6", "vi"}
    # a short quoted shout in the title is the label ('Yells 'NEON!'' -> NEON!), like competitors' '*EVIL LAUGH*'
    # Avoid splitting on internal contraction apostrophes (e.g. "She's 'Literally Fine'", "'Let's Rubberneck!'")
    q_rx = r'"([^"]{2,24})"|“([^”]{2,24})”|(?<!\w)\'((?:[^\']|(?<=\w)\'(?=\w)){2,24})\'(?!\w)|(?<!\w)‘((?:[^’]|(?<=\w)’(?=\w)){2,24})’(?!\w)'
    for m_q in re.finditer(q_rx, title or ""):
        q = next(g for g in m_q.groups() if g is not None)
        if 1 <= len(_words(q)) <= 3 and not set(_words(q)) & bad:
            return q.strip().upper()
    try:
        sys.path.insert(0, HERE)
        import llm
        note = ""
        for _ in range(2):   # a bare number ('99') or a word not in the title -> ask once more
            txt, _b = llm.ask("Thumbnail label for a GTA 6 Short. Title: \"" + title + "\"\nReply with ONE label of 1-3 "
                              "words naming the concrete thing or emotion of the moment, like WRONG EXIT, PLANE CRASH, "
                              "TIGER ATTACK, NEON!, BANK HEIST, GOOD RNG. Use ONLY words that appear in the title. No "
                              "streamer name, no 'GTA 6', no emoji, not just a number." + note + " Reply with the label only.",
                              timeout=60)
            lab = re.sub(r"[^A-Za-z0-9' !?]", "", (txt or "").strip().splitlines()[0] if txt else "").strip(" '").upper()
            ws = _words(lab)
            if (1 <= len(ws) <= 3 and len(lab) <= 18 and set(ws) <= tw and not set(ws) & bad
                    and not set(ws) <= LABEL_STOP and any(re.search(r"[a-z]{3}", w) for w in ws)):
                return lab
            note = f" Your last answer '{lab}' broke these rules."
    except Exception:
        pass
    keep = [w for w in _words(title) if w not in LABEL_STOP and w not in bad and len(w) > 2]
    return " ".join(sorted(keep, key=len, reverse=True)[:1]).upper()


def render_frame(f, t, out, label="", kind="stack"):
    """27 Nov (Studio): the image that earned our 8.6% search CTR (30K impressions, 'GTA 6 breakfast run') was NOT the
    designed cover: YouTube's vertical Shorts thumbnail (i.ytimg.com/vi/ID/oar2.jpg) is a frame of the video itself.
    For stack clips the label sits on the seam (y=898); for letterbox clips (16:9 at y=630..1238) it sits in the
    bottom black bar (y=1280) so it never covers the 16:9 video."""
    end, red = max(0.0, duration(f) - END_CARD - 0.2), None
    for dt in np.arange(0.0, 2.5, 0.3):
        tt = min(t + dt, end)
        raw = run(["ffmpeg", "-v", "error", "-ss", f"{tt:.2f}", "-i", f, "-frames:v", "1", "-vf", "scale=108:192",
                   "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]).stdout
        if len(raw) == 108 * 192 * 3:
            px = np.frombuffer(raw, np.uint8).reshape(192, 108, 3).astype(np.float32).mean((0, 1))
            red = round(float(px[0] / (0.5 * (px[1] + px[2]) + 1)), 2)
            if red < 1.35:
                t = tt
                break
    vf = []
    if label:
        txt = label.replace("\\", "").replace("'", "’").replace(":", "\\:").replace("%", "\\%")
        bar_y = 1240 if kind == "letterbox" else 898
        txt_y = bar_y + 67
        vf = [f"drawbox=x=0:y={bar_y}:w=iw:h=134:color=0x111111:t=fill",
              f"drawtext=fontfile={IMPACT}:text='{txt}':fontsize=104:fontcolor=white:x=(w-text_w)/2:y={txt_y}-text_h/2"]
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", f, "-frames:v", "1", "-q:v", "2"]
        + (["-vf", ",".join(vf)] if vf else []) + [out])
    res = {"frame": round(t, 2), "kind": kind, "style": "frame", "label": label, "red_ratio": red,
           "pass": {"exists": os.path.exists(out)}}
    json.dump(res, open(os.path.splitext(out)[0] + ".json", "w"), indent=1)
    return res


def meta(f):
    """Title + streamer from the renderer's sidecar .txt (🎥 @name) or the folder name.
    Post-mortem 18 Nov 23:31: the thumbnail text comes ONLY from the verified TITLE (titlecheck.py checked every claim
    in it against the transcript / what was seen), minus the ' - streamer' ending. BANNER/HOOK only if there is no TITLE."""
    title, banner, streamer = "", "", os.path.basename(os.path.dirname(f))
    txt = os.path.splitext(f)[0] + ".txt"
    found_credit = False
    if os.path.exists(txt):
        for ln in open(txt, encoding="utf-8"):
            if ln.startswith("TITLE:"):
                title = ln.split(":", 1)[1].strip()
            if ln.startswith(("BANNER:", "HOOK:")):  # HOOK: = renderer v2 sidecars
                banner = ln.split(":", 1)[1].strip()
            if not found_credit and "🎥" in ln:
                m = re.search(r"@(\w+)", ln)
                if m:
                    streamer, found_credit = m.group(1), True
    if title:
        title = re.sub(r"\s+[-–—|]\s+@?" + re.escape(streamer) + r"\s*\W*$", "", title, flags=re.I).strip()
        title = re.sub(r"\s+[-–—|]\s+[^-–—|]{2,30}$", "", title).strip()  # any other ' - name' ending
    return title or banner, streamer


def vet(f, cands, payoff=None):
    """Post-mortem 18 Nov 23:31: thumbnails showed dark, blurred and menu frames. Drop those (dark: hero or whole frame
    too dim; blurred: sharpness < 35 % of the candidates' median; menu: frozen + flat colour), then prefer frames with
    a visible face and frames on the payoff (the beat + the 4 s after it). -> (reordered cands, notes)"""
    import cv2
    sys.path.insert(0, HERE)
    try:
        from facecam import faces_2x
    except Exception:
        faces_2x = None
    rows_, notes = [], []
    for i, (t, kind, rows) in enumerate(cands):
        raw = run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", f, "-frames:v", "2", "-vf", "fps=4,scale=540:960",
                   "-f", "rawvideo", "-pix_fmt", "bgr24", "-"]).stdout
        n = len(raw) // (540 * 960 * 3)
        if not n:
            continue
        fr = np.frombuffer(raw[: n * 540 * 960 * 3], np.uint8).reshape(n, 960, 540, 3)
        img = fr[0]
        r0, r1 = rows[0] // 2, rows[1] // 2
        g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        hero = g[r0:r1]
        lap = float(cv2.Laplacian(hero, cv2.CV_32F).var())
        sat = float((img[r0:r1].max(2).astype(np.int16) - img[r0:r1].min(2)).mean())
        motion = float(np.abs(fr[1].astype(np.int16) - fr[0]).mean()) if n > 1 else 99.0
        face = bool(faces_2x and faces_2x(img, (0, 0, 540, 960)))
        rows_.append(dict(i=i, t=t, luma=float(hero.mean()), full=float(g.mean()), lap=lap, sat=sat, motion=motion, face=face))
    if not rows_:
        return cands, ["vet: no frames read"]
    med = float(np.median([r["lap"] for r in rows_]))
    keep = []
    for r in rows_:
        why = ("dark" if r["luma"] < 40 or r["full"] < 30 else "blurred" if r["lap"] < 0.35 * med
               else "menu" if r["motion"] < 0.6 and r["sat"] < 30 else "")
        if why:
            notes.append(f"{why}@{r['t']:.1f}")
            continue
        near = payoff is not None and payoff - 0.5 <= r["t"] <= payoff + 4.0
        r["score"] = -0.04 * r["i"] + 1.0 * r["face"] + 0.8 * near
        keep.append(r)
    if not keep:  # every candidate failed: least-bad by brightness, never crash the thumbnail
        notes.append("all candidates dark/blurred/menu: brightest kept")
        keep = sorted(rows_, key=lambda r: -r["full"])[:1]
        keep[0]["score"] = 0
    keep.sort(key=lambda r: -r["score"])
    notes.append("picked " + ", ".join(f"{r['t']:.1f}s{' face' if r['face'] else ''}" for r in keep[:3]))
    return [cands[r["i"]] for r in keep], notes


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("paths", nargs="+", help="short .mp4 files or folders (searched recursively)")
    ap.add_argument("--title", help="override thumbnail text (default: BANNER/HOOK line of the .txt)")
    ap.add_argument("--streamer", help="override the @name pill ('' to hide)")
    ap.add_argument("--alts", type=int, default=0, help="extra candidate thumbnails from other moments")
    ap.add_argument("--force", action="store_true", help="redo clips that already have a thumbnail")
    ap.add_argument("--style", choices=["auto", "frame", "design"], default="auto",
                    help="frame = the clip's own frame at the reaction (default for stack/v7 clips, the 27 Nov "
                         "search winner); design = title text over the gameplay hero (other layouts)")
    ap.add_argument("--label", help="frame style: the 1-3 word seam label (default: mission name, else from the title; '' = none)")
    a = ap.parse_args()
    files = []
    for p in a.paths:
        files += sorted(glob.glob(os.path.join(p, "**", "*.mp4"), recursive=True)) if os.path.isdir(p) else [p]
    files = [f for f in files if not f.endswith("-phone.mp4") and ".thumb" not in f]
    with tempfile.TemporaryDirectory() as tmp:
        for f in files:
            base = os.path.splitext(f)[0]
            if os.path.exists(base + ".thumb.jpg") and not a.force:
                continue
            title, streamer = meta(f)
            raw_title, lab_cache = title, ""
            title = clean_title(a.title or title or "WAIT FOR IT")
            streamer = a.streamer if a.streamer is not None else streamer
            ranked, banner_h = analyse(f, 12 + a.alts)
            # a caption label inside a gameplay hero means the layout guess was wrong: take the next frame
            picks = [c for c in ranked if c[1] in ("full", "stack", "letterbox") or not [Y for Y in labels(f, c[0]) if c[2][0] <= Y <= c[2][1]]]
            payoff = None
            try:  # the beat on the clip clock (render_seam writes pm + the red-flash beats into CLIP.review.json)
                rj = json.load(open(base + ".review.json"))
                payoff = (rj.get("flashes") or [None])[0]
                payoff = rj.get("pm") if payoff is None else payoff
            except Exception:
                pass
            picks = picks or ranked
            if payoff is not None and not any(payoff - 0.5 <= c[0] <= payoff + 4.0 for c in picks):
                tp = min(payoff + 1.0, duration(f) - END_CARD - 0.2)  # the reaction right after the beat
                if tp > 0.4:
                    picks = picks + ([(tp, "letterbox", (580, 1188))] if ranked[0][1] == "letterbox"
                                     else [(tp, "stack", STACK_ROWS)] if ranked[0][1] == "stack"
                                     else [(tp, "full", (banner_h + 8, 1320))])
            picks, notes = vet(f, picks, payoff)
            print(f"{os.path.basename(f)}: frame vet ({'payoff %.1fs' % payoff if payoff is not None else 'no payoff time'}): "
                  + "; ".join(notes))
            picks = picks[: 1 + a.alts]
            for k, (t, kind, rows) in enumerate(picks):
                out = base + (".thumb.jpg" if k == 0 else f".thumb{k + 1}.jpg")
                if a.style == "frame" or (a.style == "auto" and kind in ("stack", "letterbox")):
                    lab = a.label if a.label is not None else (lab_cache if k else thumb_label(f, raw_title, streamer))
                    lab_cache = lab
                    res = render_frame(f, t, out, lab, kind=kind)
                    print(f"{out}  frame@{t:.2f}s label '{lab}'")
                    continue
                res = render(f, t, kind, rows, banner_h, title, streamer, out, tmp)
                p = res["pass"]
                print(f"{out}  {kind}@{t:.2f}s  contrast {res['min_contrast']}:1 pill {res.get('pill_contrast')}:1  "
                      f"range {res['clip']['min']}-{res['clip']['max']} meanL {res['clip']['mean_L']}  "
                      f"collisions {len(res['collisions'])}  -> {'PASS' if all(p.values()) else 'FAIL ' + str(p)}")


if __name__ == "__main__":
    main()
