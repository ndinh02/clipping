"""Find a streamer's facecam: the face that stays in the same spot across frames.

.venv/bin/python pipeline/facecam.py VIDEO  ->  prints x,y,w,h (or 'none')
"""
import json, os, re, subprocess, sys, time
import cv2
import numpy as np

CASCADE = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")


def frames(video, n=12, t0=0.0, t1=None):
    dur = 0.0
    for entry in ("format=duration", "stream=duration"):   # 1 Dec: a broken download gave 'N/A' and crashed vod.py
        out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", entry, "-of", "csv=p=0", video],
                             capture_output=True, text=True).stdout
        vals = []
        for tok in out.replace(",", "\n").split():
            try:
                vals.append(float(tok))
            except ValueError:
                pass
        dur = max(vals, default=0.0)
        if dur > 0:
            break
    if dur <= 0:
        return   # unreadable video: no frames, the caller falls back to no facecam
    t1 = dur if t1 is None else min(t1, dur)
    for i in range(n):
        t = t0 + (t1 - t0) * (i + 0.5) / n
        raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1", "-f", "image2pipe",
                              "-vcodec", "png", "-"], capture_output=True).stdout
        img = cv2.imdecode(np.frombuffer(raw, np.uint8), cv2.IMREAD_COLOR) if raw else None
        if img is not None:
            yield img


def find_panel(imgs, min_score=0.35, contains=None):
    """Fallback for cams cropped so tightly the eyes are cut off (Jynxzi): the cam overlay is a rectangle in a frame
    corner whose inner border stays put across frames while the game behind it changes. Returns (x,y,w,h), score.
    With contains=(x, y) (a face centre) it returns the TIGHTEST valid panel around that point instead of the biggest."""
    H, W = imgs[0].shape[:2]
    acc = np.zeros((H, W), np.float32)
    grays = []
    for img in imgs:
        g = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (3, 3), 0)
        grays.append(g)
        acc += cv2.dilate(cv2.Canny(g, 40, 120), np.ones((5, 5), np.uint8)) > 0
    P = (acc / len(imgs) >= 0.75).astype(np.float32)  # edges present in >= 75% of frames
    best = None
    for fx in (False, True):
        for fy in (False, True):
            Q = P[::-1 if fy else 1, ::-1 if fx else 1]  # flip so the candidate corner is bottom-left
            row = np.cumsum(Q, axis=1)                    # row[y, x] = edge px in row y, columns 0..x
            col = np.cumsum(Q[::-1], axis=0)[::-1]        # col[y, x] = edge px in column x, rows y..H-1
            ys = np.arange(H)[:, None]
            xs = np.arange(W)[None, :]
            top = row / (xs + 1)                          # top border of rect (0..x, y..H)
            side = col / (H - ys)                         # right border
            score = np.minimum(top, side)
            ok = ((xs >= 0.15 * W) & (xs <= 0.5 * W) & (H - ys >= 0.15 * H) & (H - ys <= 0.6 * H) &
                  ((xs + 1) / (H - ys) >= 0.8) & ((xs + 1) / (H - ys) <= 2.4))
            if contains:
                px = W - 1 - contains[0] if fx else contains[0]
                py = H - 1 - contains[1] if fy else contains[1]
                ok &= (xs >= px) & (ys <= py)
                area = np.where(ok & (score >= min_score), (xs + 1.0) * (H - ys), np.inf)
                y, x = np.unravel_index(np.argmin(area), area.shape)
                if not np.isfinite(area[y, x]):
                    continue
                w, h = x + 1, H - y
                cand = ((W - w) if fx else 0, 0 if fy else y, w, h)
                if best is None or w * h < best[0]:
                    best = (w * h, cand, score[y, x])
                continue
            score = np.where(ok, score, 0)
            y, x = np.unravel_index(np.argmax(score), score.shape)
            if score[y, x] < min_score:
                continue
            w, h = x + 1, H - y
            rx, ry = (W - w) if fx else 0, (0 if fy else y)
            # the cam must show something moving (a person), not a static HUD box
            motion = np.mean([np.abs(a[ry:ry + h, rx:rx + w].astype(np.int16) - b[ry:ry + h, rx:rx + w]).mean()
                              for a, b in zip(grays, grays[1:])])
            rank = score[y, x] * np.sqrt(w * h / (W * H))  # cams are big; small HUD/chat boxes lose ties
            if motion < 2 or (best and rank <= best[0]):
                continue
            best = (rank, (rx, ry, w, h), score[y, x])
    return (tuple(int(v) & ~1 for v in best[1]), float(best[2])) if best else (None, 0.0)


def minimap(r, W, H):
    """A game minimap (GTA, most open-world games) is a static bordered box with moving content in the bottom-left corner, exactly what
    find_panel looks for. 18 Nov: xQc clips came out with the minimap where his face should be."""
    return bool(r) and r[0] < 0.06 * W and r[1] >= 0.72 * H and r[2] <= 0.3 * W


def find_cam(video, t0=0.0, t1=None, near=None):
    r, W, H = _find_cam(video, t0, t1, near)
    if r and W and minimap(r, W, H):
        return None  # never crop a minimap as the "face"
    return r


# ---------------------------------------------------------------- the channel's own cam spot ("home")
# 24 Nov, kaicenat 205515 (KAI VS SPEED co-stream): Kai's screen showed his own cam bottom-left AND a Speed
# picture-in-picture (Speed's cam + game) top-right. Speed's face was detected in more frames, both halves of the
# sample agreed, so it was "confirmed", replaced Kai's box and every Kai clip that night showed Speed's face under a
# Kai title. Now the face cluster nearest the channel's usual cam spot wins whenever it is still on screen in enough
# frames; a face elsewhere only takes over when the home spot has no face (real layout change, or the owner is away).
HOME_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "output", "live", "cam_home.json")
HOME_KEEP = 40


def _homes():
    try:
        return json.load(open(HOME_FILE))
    except Exception:
        return {}


def home(streamer):
    """(cx, cy) of the channel's usual facecam: the centre of the biggest cluster of its confirmed boxes, or None."""
    h = _homes().get((streamer or "").lower()) or []
    pts = [(r[0] + r[2] / 2, r[1] + r[3] / 2) for r in h if len(r) >= 4]
    if len(pts) < 2:
        return None
    near = lambda a, b: abs(a[0] - b[0]) < 250 and abs(a[1] - b[1]) < 200
    best = max(pts, key=lambda a: sum(near(a, b) for b in pts))
    cl = [b for b in pts if near(best, b)]
    return float(np.median([c[0] for c in cl])), float(np.median([c[1] for c in cl]))


def note_home(streamer, rect):
    """Record a confirmed cam box for the channel (only confirmed boxes; the last HOME_KEEP are kept)."""
    if not streamer or not rect:
        return
    try:
        d = _homes()
        k = streamer.lower()
        d[k] = (d.get(k) or [])[-(HOME_KEEP - 1):] + [[int(v) for v in rect[:4]] + [int(time.time())]]
        tmp = HOME_FILE + ".tmp"
        json.dump(d, open(tmp, "w"))
        os.replace(tmp, HOME_FILE)
    except Exception:
        pass


def seed_homes(log_glob):
    """One-off: fill cam_home.json from live logs' '[ch] facecam: (x, y, w, h) (confirmed)' lines."""
    import glob as _g
    d = _homes()
    pat = re.compile(r"\[([\w:.-]+)\] facecam: \((\d+), (\d+), (\d+), (\d+)\) \(confirmed\)")
    seen = {}
    for p in sorted(_g.glob(log_glob), key=os.path.getmtime):
        for ln in open(p, encoding="utf-8", errors="replace"):
            m = pat.search(ln)
            if m:
                seen.setdefault(m.group(1).lower(), []).append([int(v) for v in m.groups()[1:]] + [0])
    for k, v in seen.items():
        d[k] = (v + (d.get(k) or []))[-HOME_KEEP:]
    json.dump(d, open(HOME_FILE, "w"))
    return {k: len(v) for k, v in d.items()}


def _find_cam(video, t0=0.0, t1=None, near=None):
    hits, size = [], None
    imgs = list(frames(video, n=16, t0=t0, t1=t1))
    fallback = find_panel(imgs)[0] if imgs else None  # used only if no face is found
    W, H = (imgs[0].shape[1], imgs[0].shape[0]) if imgs else (0, 0)
    if imgs and minimap(fallback, W, H):
        fallback = None
    for img in imgs:
        size = img.shape[1], img.shape[0]
        g = cv2.equalizeHist(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY))
        for (x, y, w, h) in CASCADE.detectMultiScale(g, 1.1, 6, minSize=(int(size[1] * 0.06),) * 2):
            hits.append((x + w / 2, y + h / 2, w))
    if not hits or size is None:
        return fallback, W, H
    # the facecam face is the cluster that shows up in most frames (game faces move around)
    sup = {a: sum(1 for b in hits if abs(a[0] - b[0]) < a[2] * 0.5 and abs(a[1] - b[1]) < a[2] * 0.5) for a in hits}
    need = max(3, int(0.18 * len(imgs)))
    best = max(hits, key=sup.get)
    if near:  # a guest / co-streamer PIP must not beat the owner's own cam while that is still on screen
        home_side = [a for a in hits if sup[a] >= need and abs(a[0] - near[0]) < 0.2 * size[0]
                     and abs(a[1] - near[1]) < 0.25 * size[1]]
        if home_side:
            best = max(home_side, key=sup.get)
    cl = [b for b in hits if abs(best[0] - b[0]) < best[2] * 0.5 and abs(best[1] - b[1]) < best[2] * 0.5]
    if len(cl) < need:  # xQc looks down a lot: 3 of 12 frames was a real face, not noise
        return fallback, W, H
    cx, cy, fw = (float(np.median([c[i] for c in cl])) for i in range(3))
    w, h = fw * 2.4, fw * 1.95  # head + shoulders, roughly the 9:8 bottom half of the split
    x, y = cx - w / 2, cy - fw * 0.9
    x, y = max(0, min(x, size[0] - w)), max(0, min(y, size[1] - h))
    panel = find_panel(imgs, min_score=0.25, contains=(int(cx), int(cy)))[0]
    if panel and panel[0] <= cx < panel[0] + panel[2] and panel[1] <= cy < panel[1] + panel[3]:
        # face found inside a detected cam panel: keep the crop inside the panel (no game strip above the head)
        x0, y0 = max(x, panel[0]), max(y, panel[1])
        x1, y1 = min(x + w, panel[0] + panel[2]), min(y + h, panel[1] + panel[3])
        # 18 Nov: a too-tight 'panel' (an edge inside the cam) clipped xQc/Speed to a 96 px strip through the face.
        # Only trust the clamp if it still leaves a head-and-shoulders shape.
        if (y1 - y0) >= 0.7 * h and (x1 - x0) >= 0.6 * w:
            x, y, w, h = x0, y0, x1 - x0, y1 - y0
    return tuple(int(round(v)) & ~1 for v in (x, y, w, h)), W, H


# ---------------------------------------------------------------- corner facecam + face gate
# Post-mortem 18 Nov 23:31 (research/POSTMORTEM-LOG.md): trymacs-style keyed / small corner cams were missed (a face on
# an in-game TV won the cluster vote, live.py then said "unsure" -> no cam -> blurred no_cam fill, which never passed
# review). Now render_seam checks the cam on 8 frames of the clip window at 2x, searches the corners when it fails,
# caches the box per streamer, and skips the clip (exit 3) when no face shows up in >= 4/8 frames.
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, "output", "live", "facecam_cache.json")
PROFILE = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_profileface.xml")
CORNERS = (("br", (0.50, 0.40, 1.0, 1.0)), ("bl", (0.0, 0.40, 0.50, 1.0)),  # (x0, y0, x1, y1) as frame fractions
           ("tr", (0.50, 0.0, 1.0, 0.60)), ("tl", (0.0, 0.0, 0.50, 0.60)))


YUNET = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models", "yunet.onnx")


def _yunet():
    if not hasattr(_yunet, "d"):
        try:
            _yunet.d = cv2.FaceDetectorYN.create(YUNET, "", (320, 320), 0.7) if os.path.exists(YUNET) else None
        except Exception:
            _yunet.d = None  # old OpenCV / broken model: Haar fallback
    return _yunet.d


def faces_2x(img, box):
    """Faces inside box (x, y, w, h in source px), detected on a 2x upscale so small corner cams still register.
    -> [(cx, cy, fw)] in source px."""
    H, W = img.shape[:2]
    x, y, w, h = (int(v) for v in box)
    x, y = max(0, x), max(0, y)
    w, h = min(W - x, w), min(H - y, h)
    if w < 24 or h < 24:
        return []
    m = max(48, int(H * 0.045 * 2))  # >= ~4.5 % of the frame height: smaller "faces" are HUD noise
    big = cv2.resize(img[y:y + h, x:x + w], (w * 2, h * 2), interpolation=cv2.INTER_CUBIC)
    det = _yunet()
    if det is not None:  # DNN detector: 8/8 on CaseOh (beard + beanie + headset) where Haar found 3/8
        det.setInputSize((big.shape[1], big.shape[0]))
        _, fs = det.detect(big)
        return [(x + (f[0] + f[2] / 2) / 2, y + (f[1] + f[3] / 2) / 2, f[2] / 2)
                for f in (fs if fs is not None else []) if f[2] >= m * 0.6]
    g = cv2.equalizeHist(cv2.cvtColor(big, cv2.COLOR_BGR2GRAY))
    found = list(CASCADE.detectMultiScale(g, 1.12, 5, minSize=(m, m)))
    if not found:  # streamers look at a second monitor / at chat a lot: try side faces (the cascade only knows one side)
        found = list(PROFILE.detectMultiScale(g, 1.12, 5, minSize=(m, m)))
        gw = g.shape[1]
        found += [(gw - fx - fw, fy, fw, fh) for (fx, fy, fw, fh) in PROFILE.detectMultiScale(cv2.flip(g, 1), 1.12, 5, minSize=(m, m))]
    return [(x + (fx + fw / 2) / 2, y + (fy + fh / 2) / 2, fw / 2) for (fx, fy, fw, fh) in found]


def head_box(cx, cy, fw, W, H):
    """Head + shoulders around a face, never smaller than render_seam.cam_usable allows (it gets upscaled)."""
    w = max(fw * 2.4, 0.13 * W, 200)
    h = w / 1.23
    x, y = cx - w / 2, cy - fw * 0.9
    x, y = max(0, min(x, W - w)), max(0, min(y, H - h))
    return tuple(int(round(v)) & ~1 for v in (x, y, min(w, W), min(h, H)))


def face_frames(imgs, box, margin=0.15):
    """Frames with a face whose centre lies inside box (searched with a small margin around it)."""
    x, y, w, h = box
    mx, my = w * margin, h * margin
    hits = 0
    for img in imgs:
        fs = faces_2x(img, (x - mx, y - my, w + 2 * mx, h + 2 * my))
        hits += any(x <= cx < x + w and y <= cy < y + h for cx, cy, _ in fs)
    return hits


def region_cam(imgs, reg):
    """The face that stays put inside reg (x, y, w, h) at 2x. -> (head box, frames with it) or (None, 0)."""
    H, W = imgs[0].shape[:2]
    per = [faces_2x(img, reg) for img in imgs]
    hits = [(i, f) for i, fs in enumerate(per) for f in fs]
    if not hits:
        return None, 0
    near = lambda a, b: abs(a[0] - b[0]) < a[2] * 0.6 and abs(a[1] - b[1]) < a[2] * 0.6
    anchor = max((f for _, f in hits), key=lambda a: len({i for i, b in hits if near(a, b)}))
    cl = [(i, b) for i, b in hits if near(anchor, b)]
    cx, cy, fw = (float(np.median([b[k] for _, b in cl])) for k in range(3))
    return head_box(cx, cy, fw, W, H), len({i for i, _ in cl})


def home_cam(imgs, streamer):
    """Search around the channel's usual cam spot (home) at 2x. -> (head box, frames) or (None, 0)."""
    hm = home(streamer)
    if not imgs or not hm:
        return None, 0
    H, W = imgs[0].shape[:2]
    return region_cam(imgs, (int(hm[0] - 0.2 * W), int(hm[1] - 0.25 * H), int(0.4 * W), int(0.5 * H)))


def at_home(r, streamer, W, H):
    hm = home(streamer)
    return bool(hm and r) and abs(r[0] + r[2] / 2 - hm[0]) < 0.2 * W and abs(r[1] + r[3] / 2 - hm[1]) < 0.25 * H


def corner_cam(imgs, need):
    """Search each corner quadrant at 2x for a face that stays put (the corner facecam). -> (box, frames, corner)."""
    if not imgs:
        return None, 0, ""
    H, W = imgs[0].shape[:2]
    best = (None, 0, "")
    for name, (fx0, fy0, fx1, fy1) in CORNERS:
        reg = (int(fx0 * W), int(fy0 * H), int((fx1 - fx0) * W), int((fy1 - fy0) * H))
        per = [faces_2x(img, reg) for img in imgs]
        hits = [(i, f) for i, fs in enumerate(per) for f in fs]
        if not hits:
            continue
        near = lambda a, b: abs(a[0] - b[0]) < a[2] * 0.6 and abs(a[1] - b[1]) < a[2] * 0.6
        anchor = max((f for _, f in hits), key=lambda a: len({i for i, b in hits if near(a, b)}))
        cl = [(i, b) for i, b in hits if near(anchor, b)]
        n = len({i for i, _ in cl})
        if n > best[1]:
            cx, cy, fw = (float(np.median([b[k] for _, b in cl])) for k in range(3))
            best = (head_box(cx, cy, fw, W, H), n, name)
        if best[1] >= need and name in ("br", "bl"):
            break  # bottom corners are where cams live; skip the top search once one is solid
    return best



def grow_to_panel(imgs, r, max_frac=0.22, dens=0.55):
    """Fix 4 (19 Nov): cams.json held FACE-sized boxes (CaseOh 210x158 inside a ~375x315 cam), blown up 5x into
    the blurry "tiny face" the reviewers rejected.
    Expand a face-sized box outward to the facecam panel's border: the nearest row/column, in each direction,
    whose pixels are a persistent edge (present in >= 75% of frames) over most of the box's span. A side with no
    border before the frame edge or the search limit snaps to the frame edge if that is close, else stays."""
    H, W = imgs[0].shape[:2]
    acc = np.zeros((H, W), np.float32)
    for img in imgs:
        g = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (3, 3), 0)
        acc += cv2.dilate(cv2.Canny(g, 40, 120), np.ones((3, 3), np.uint8)) > 0
    P = acc / len(imgs) >= 0.75
    x, y, w, h = r
    lim_x, lim_y = int(0.22 * W), int(0.25 * H)
    def scan(rng, line):
        for i in rng:
            if line(i) >= dens:
                return i
        return None
    L = scan(range(x, max(-1, x - lim_x), -1), lambda i: P[y:y + h, i].mean())
    R = scan(range(x + w, min(W, x + w + lim_x)), lambda i: P[y:y + h, i].mean())
    T = scan(range(y, max(-1, y - lim_y), -1), lambda i: P[i, x:x + w].mean())
    B = scan(range(y + h, min(H, y + h + lim_y)), lambda i: P[i, x:x + w].mean())
    L = L if L is not None else (0 if x < lim_x else x)
    R = R if R is not None else (W if W - (x + w) < lim_x else x + w)
    T = T if T is not None else (0 if y < lim_y else y)
    B = B if B is not None else (H if H - (y + h) < lim_y else y + h)
    nx, ny, nw, nh = L + 2, T + 2, R - L - 4, B - T - 4   # stay inside the border line
    if nw < w or nh < h or nw * nh > max_frac * W * H:
        return r, "kept"
    if nw / nh > 2.2:  # too wide: centre on the face
        cw = int(nh * 2.0); nx = max(nx, min(x + w // 2 - cw // 2, nx + nw - cw)); nw = cw
    if nw / nh < 0.9:
        ch = int(nw / 1.0); ny = max(ny, min(y + h // 2 - ch // 2, ny + nh - ch)); nh = ch
    return tuple(int(v) & ~1 for v in (nx, ny, nw, nh)), "panel"


def widen(r, W, H, min_w_frac=0.15):
    """Never hand render_seam a cam narrower than 15 % of the frame (288 px at 1080p): grow around its centre."""
    x, y, w, h = r
    if w >= min_w_frac * W:
        return r
    nw = int(min_w_frac * W); nh = max(h, int(nw / 1.2))
    nx = max(0, min(x + w // 2 - nw // 2, W - nw)); ny = max(0, min(y + h // 2 - nh // 2, H - nh))
    return tuple(int(v) & ~1 for v in (nx, ny, nw, nh))


def _cache():
    try:
        return json.load(open(CACHE))
    except Exception:
        return {}


def cached(streamer, max_age=6 * 3600, size=None):
    c = _cache().get((streamer or "").lower())
    if not (c and time.time() - c.get("ts", 0) < max_age and c.get("rect")):
        return None
    r = tuple(int(v) for v in c["rect"][:4])
    src_sz = c.get("size")
    if size and src_sz and len(src_sz) == 2 and src_sz[0] > 0 and src_sz[1] > 0 and tuple(src_sz) != tuple(size):
        sx, sy = size[0] / src_sz[0], size[1] / src_sz[1]
        r = (int(r[0] * sx) & ~1, int(r[1] * sy) & ~1, max(2, int(r[2] * sx) & ~1), max(2, int(r[3] * sy) & ~1))
    return r


def remember(streamer, rect, hits, size=None):
    if not streamer:
        return
    try:
        d = _cache()
        entry = {"rect": [int(v) for v in rect], "ts": time.time(), "hits": hits}
        if size and len(size) == 2:
            entry["size"] = [int(size[0]), int(size[1])]
        d[streamer.lower()] = entry
        tmp = CACHE + ".tmp"
        json.dump(d, open(tmp, "w"))
        os.replace(tmp, CACHE)
    except Exception:
        pass


def parse(cam):
    try:
        r = tuple(int(v) for v in str(cam).split(","))
        return r if len(r) == 4 and r[2] > 0 and r[3] > 0 else None
    except ValueError:
        return None


def check_cam(video, t0=0.0, t1=None, cam=None, streamer="", n=8, need=4):
    """Face gate for render_seam. Tries the given cam, then the streamer's cached box, then a 2x corner search;
    the best box with a face in >= need of n frames wins (and is cached for the streamer).
    -> {"rect": (x,y,w,h) | None, "hits": int, "n": frames read, "how": str}"""
    imgs = list(frames(video, n=n, t0=t0, t1=t1))
    if not imgs:
        return {"rect": parse(cam), "hits": 0, "n": 0, "how": "no frames read"}
    H, W = imgs[0].shape[:2]
    best = {"rect": None, "hits": 0, "n": len(imgs), "how": "no face"}
    # given box (live.py's panel-clamped crop) first, then the streamer's cached box, then the 2x corner search.
    # A given/cached box sitting mid-frame is double-checked against the corners: 18 Nov, a face on an in-game TV in
    # the middle of a trymacs cutscene won the vote while his real cam sat bottom-right.
    cands = []
    for rank, how, r in ((2, "given", parse(cam)), (1, "cached", cached(streamer, size=(W, H)))):
        if r and not minimap(r, W, H) and r not in [c[2] for c in cands]:
            cands.append((face_frames(imgs, r), rank, r, how))
    top = max(cands) if cands else None
    mid = lambda r: 0.3 * W < r[0] + r[2] / 2 < 0.7 * W and 0.25 * H < r[1] + r[3] / 2 < 0.75 * H
    if not top or top[0] < need or mid(top[2]):
        box, h, corner = corner_cam(imgs, need)
        if box:
            cands.append((h, 3 if top and mid(top[2]) else 0, box, f"corner {corner}"))
    if not cands:
        return best
    # 24 Nov (KAI VS SPEED): the channel's usual cam spot beats a co-streamer PIP that has more face hits
    if not any(at_home(c[2], streamer, W, H) for c in cands):
        hb, hh = home_cam(imgs, streamer)
        if hb:
            cands.append((hh, 4, hb, "home spot"))
    h, _, r, how = max(cands, key=lambda c: (c[0] >= need and at_home(c[2], streamer, W, H), c[0], c[1]))
    if h >= need:
        try:  # fix 4: the whole cam panel, not just the face
            r2 = widen(grow_to_panel(imgs, r)[0], W, H)
            h2 = face_frames(imgs, r2)
            if r2 != r and h2 >= need:
                r, h, how = r2, h2, how + " +panel"
        except Exception:
            pass
        remember(streamer, r, f"{h}/{len(imgs)}", size=(W, H))
        return {"rect": r, "hits": h, "n": len(imgs), "how": how}
    best.update(hits=h, how=f"{how}: too few faces")
    return best


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--seed-home":  # facecam.py --seed-home 'output/live/logs/*.log'
        print(seed_homes(sys.argv[2]))
        sys.exit(0)
    if len(sys.argv) > 2 and sys.argv[1] == "--check":  # facecam.py --check VIDEO [STREAMER] [T0 T1]
        v = sys.argv[2]
        s = sys.argv[3] if len(sys.argv) > 3 else ""
        t0, t1 = (float(sys.argv[4]), float(sys.argv[5])) if len(sys.argv) > 5 else (0.0, None)
        print(check_cam(v, t0, t1, streamer=s))
        sys.exit(0)
    r = find_cam(sys.argv[1])
    print(",".join(map(str, r)) if r else "none")
