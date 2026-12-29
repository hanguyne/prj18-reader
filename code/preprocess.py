"""
preprocess.py - make a photo of a page clean and straight before OCR (WP1).

Steps (each one can be switched off, for the ablation study in week 5):
    page      find the 4 corners of the page and flatten it (perspective warp)
    deskew    rotate so that the text lines are horizontal
    shear     straighten text lines whose angle changes along the page (fan-shaped skew)
    light     remove shadows: divide the image by the paper background
    clahe     raise local contrast
    binarize  black text on white paper (adaptive threshold)

Try it on one photo:
    python code/preprocess.py dataset/en/en_p03_L1_A20.jpg out.png
"""
import sys
import time

import cv2
import numpy as np

ALL_STEPS = ["page", "deskew", "shear", "light", "clahe", "binarize"]


# ---------------------------------------------------------------- 1. page
def find_page_quad(gray, min_area_ratio=0.25):
    """Return the 4 corners of the page (float32, original pixels) or None.

    Work on a small copy (1000 px high) - much faster, and enough to find edges.
    """
    s = 1000.0 / gray.shape[0]
    small = cv2.resize(gray, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    blur = cv2.GaussianBlur(small, (5, 5), 0)

    candidates = []
    # a) edges of the page
    edges = cv2.Canny(blur, 50, 150)
    edges = cv2.dilate(edges, np.ones((5, 5), np.uint8))
    candidates += cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]
    # b) bright area (paper is lighter than the table)
    _, bright = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    bright = cv2.morphologyEx(bright, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    candidates += cv2.findContours(bright, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]

    for c in sorted(candidates, key=cv2.contourArea, reverse=True)[:8]:
        if cv2.contourArea(c) < min_area_ratio * small.size:
            break
        peri = cv2.arcLength(c, True)
        for eps in (0.02, 0.03, 0.05):             # try a few simplification levels
            approx = cv2.approxPolyDP(c, eps * peri, True)
            if len(approx) == 4 and cv2.isContourConvex(approx):
                if _is_frame(approx.reshape(4, 2), small.shape):
                    continue                     # the photo border, not a page
                return approx.reshape(4, 2).astype(np.float32) / s
    return None


def _is_frame(quad, shape, margin=0.01):
    """True if all 4 corners lie on the edge of the photo: the "page" found is
    just the photo border (e.g. only the table is in view -> error 2)."""
    h, w = shape
    m = margin * max(h, w)
    return all(min(x, y, w - 1 - x, h - 1 - y) <= m for x, y in quad)


def order_corners(q):
    """Sort the 4 corners: top-left, top-right, bottom-right, bottom-left.
    Clockwise around the centre, starting at the corner nearest to the top left. (Until 28/12 each
    corner was picked by x + y and y - x: a page lying at exactly 45 degrees gave the same corner twice.)"""
    q = np.asarray(q, np.float32)
    c = q - q.mean(axis=0)
    q = q[np.argsort(np.arctan2(c[:, 1], c[:, 0]))]         # y points down: this is clockwise
    return np.float32(np.roll(q, -int(q.sum(axis=1).argmin()), axis=0))


# ----------------------------------------------- 1b. page finder v2 (trial)
# find_page_quad() above is "v1" and is kept unchanged, so that going back is one
# line in config.yaml (preprocess.page_finder: v1). v2 changes three things:
#   1. a quad must look like an A4 page: short/long side = 0.707 (+-15 %) and every
#      corner close to 90 degrees (+-15); otherwise the next candidate is tried;
#   2. the page may be smaller in the photo: 10 % of the photo instead of 25 %;
#   3. if v1 finds no valid quad, a 2-level Otsu is tried: the 2nd threshold is
#      computed only on the bright pixels, so a grey background (chair, cloth)
#      is separated from the white paper.
# See docs/nhat-ky-loi.md (E2, E5) and CLAUDE.md 1.4a.
A4_RATIO = 210.0 / 297.0


def quad_ratio(quad):
    """Short side / long side of a 4-corner shape (A4 = 0.707). A page turned by
    90 degrees gives the same value."""
    tl, tr, br, bl = order_corners(np.asarray(quad, np.float32))
    w = (np.linalg.norm(tr - tl) + np.linalg.norm(br - bl)) / 2
    h = (np.linalg.norm(bl - tl) + np.linalg.norm(br - tr)) / 2
    return float(min(w, h) / max(w, h, 1e-6))


def corner_angles(quad):
    """The 4 inner angles (degrees) of the quad, in the order tl, tr, br, bl."""
    pts = order_corners(np.asarray(quad, np.float32))
    out = []
    for i in range(4):
        a, b = pts[i - 1] - pts[i], pts[(i + 1) % 4] - pts[i]
        c = float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-9))
        out.append(float(np.degrees(np.arccos(np.clip(c, -1.0, 1.0)))))
    return out


def _shape_ok(quad, ratio_tol, angle_tol):
    """Looks like a page: A4 side ratio and (nearly) right angles. A page tilted
    towards the camera is a trapezoid, so a few degrees of error are allowed."""
    if ratio_tol and abs(quad_ratio(quad) - A4_RATIO) > ratio_tol * A4_RATIO:
        return False
    if angle_tol and max(abs(a - 90.0) for a in corner_angles(quad)) > angle_tol:
        return False
    return True


def _pick_quad(contours, shape, min_area_ratio, ratio_tol, angle_tol, hull=False):
    """First contour (largest first) that simplifies to a convex quad which is not
    the photo border and has the shape of a page. Coordinates of the small image."""
    for c in sorted(contours, key=cv2.contourArea, reverse=True)[:8]:
        if cv2.contourArea(c) < min_area_ratio * shape[0] * shape[1]:
            break
        if hull:
            c = cv2.convexHull(c)                  # fills dents made by shadows
        peri = cv2.arcLength(c, True)
        for eps in (0.02, 0.03, 0.05):
            approx = cv2.approxPolyDP(c, eps * peri, True)
            if len(approx) == 4 and cv2.isContourConvex(approx):
                q = approx.reshape(4, 2)
                if _is_frame(q, shape) or not _shape_ok(q, ratio_tol, angle_tol):
                    continue
                return q.astype(np.float32)
    return None


def find_page_quad_v2(gray, min_area_ratio=0.10, ratio_tol=0.15, angle_tol=15.0):
    """4 corners of the page (float32, original pixels) or None. Same idea as v1."""
    s = 1000.0 / gray.shape[0]
    small = cv2.resize(gray, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    blur = cv2.GaussianBlur(small, (5, 5), 0)
    shape = small.shape

    # path 1: the candidates of v1 (edges, bright area), with the new checks
    edges = cv2.dilate(cv2.Canny(blur, 50, 150), np.ones((5, 5), np.uint8))
    cands = list(cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0])
    t1, bright = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    bright = cv2.morphologyEx(bright, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    cands += cv2.findContours(bright, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]
    q = _pick_quad(cands, shape, min_area_ratio, ratio_tol, angle_tol)
    if q is not None:
        return q / s

    # path 2: 2-level Otsu = threshold again, only among the pixels above t1
    vals = blur[blur > t1]
    if vals.size < 1000:
        return None
    t2, _ = cv2.threshold(vals.reshape(-1, 1), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    mask = ((blur > t2) * 255).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    cs = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]
    for hull in (False, True):
        q = _pick_quad(cs, shape, min_area_ratio, ratio_tol, angle_tol, hull=hull)
        if q is not None:
            return q / s
    return None


# ----------------------------------------------- 1c. page finder v3 (trial)
# v2 returns the first shape that looks like a page. Sometimes one corner of it is
# too far out, because a bright strip of the table touches the paper (E16, Pi, 23/12):
# the text is then bent and about 5 % of the letters are read wrong. v3 starts from
# the v2 result and only replaces it when another outline of the SAME page clearly
# fits the paper better: bright paper just inside every side, darker table just outside.
def _side_contrast(small, quad, d=8):
    """Brightness just inside minus just outside each side of the quad (d pixels
    from the side); the smallest of the 4 sides. A wrong corner gives a low value."""
    q = order_corners(quad)
    h, w = small.shape
    centre, out = q.mean(axis=0), []
    for i in range(4):
        a, b = q[i], q[(i + 1) % 4]
        p = a + (b - a) * np.linspace(0.05, 0.95, 60)[:, None]
        n = np.array([a[1] - b[1], b[0] - a[0]]) / (np.linalg.norm(b - a) + 1e-9)
        if np.dot(centre - a, n) < 0:
            n = -n                                       # n points into the page
        side = []
        for pts in (p + n * d, p - n * d):
            x = np.clip(pts[:, 0].astype(int), 0, w - 1)
            y = np.clip(pts[:, 1].astype(int), 0, h - 1)
            side.append(small[y, x].astype(np.float32).mean())
        out.append(side[0] - side[1])
    return float(min(out))


def find_page_quad_v3(gray, min_area_ratio=0.10, ratio_tol=0.15, angle_tol=15.0,
                      min_gain=25.0, max_move=0.12):
    """The v2 page with a wrong corner corrected, or None (exactly when v2 gives None).
    min_gain: how much better (grey levels) another outline must be; max_move: its
    corners may be at most this far from the v2 corners (part of the photo height)."""
    quad = find_page_quad_v2(gray, min_area_ratio, ratio_tol, angle_tol)
    if quad is None:
        return None
    s = 1000.0 / gray.shape[0]
    small = cv2.resize(gray, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    blur = cv2.GaussianBlur(small, (5, 5), 0)
    first = order_corners(quad * s)
    base = _side_contrast(small, first)

    t1, _ = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    vals = blur[blur > t1]
    if vals.size < 1000:
        return quad
    t2, _ = cv2.threshold(vals.reshape(-1, 1), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    best, best_score = None, base + min_gain
    for thr in (t1, t2):
        mask = ((blur > thr) * 255).astype(np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
        cs = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]
        for c in sorted(cs, key=cv2.contourArea, reverse=True)[:8]:
            if cv2.contourArea(c) < min_area_ratio * small.size:
                break
            for eps in (0.01, 0.02, 0.03, 0.05):
                q = cv2.approxPolyDP(c, eps * cv2.arcLength(c, True), True)
                if len(q) != 4 or not cv2.isContourConvex(q):
                    continue
                q = order_corners(q.reshape(4, 2).astype(np.float32))
                if (_is_frame(q, small.shape) or not _shape_ok(q, ratio_tol, angle_tol)
                        or np.linalg.norm(q - first, axis=1).max() > max_move * 1000):
                    continue
                score = _side_contrast(small, q)
                if score > best_score:
                    best, best_score = q, score
    return quad if best is None else best / s


# ----------------------------------------------- 1d. other paper sizes
# Receipts, cards, leaflets, square flyers: not the shape of an A4 page, often much smaller.
# Only looked for when no A4-shaped page was found, so an A4 page gives the same result as before.
# Without the A4 ratio more things look like paper, so the proof is stricter: all 4 corners inside
# the photo (a page cut off by the photo is still error 2), and along EVERY side the paper is
# clearly brighter than the table.
def find_other_paper(gray, min_area_ratio=0.015, min_ratio=0.25, angle_tol=10.0, min_contrast=30.0):
    """4 corners of a sheet of any size (float32, original pixels) or None."""
    s = 1000.0 / gray.shape[0]
    small = cv2.resize(gray, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    blur = cv2.GaussianBlur(small, (5, 5), 0)
    h, w = blur.shape
    t1, _ = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    vals = blur[blur > t1]
    thresholds = [t1]
    if vals.size >= 1000:
        thresholds.append(cv2.threshold(vals.reshape(-1, 1), 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[0])
    best, best_area = None, 0.0
    for thr in thresholds:
        mask = ((blur > thr) * 255).astype(np.uint8)
        mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
        for c in cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]:
            area = cv2.contourArea(c)
            if area < max(best_area, min_area_ratio * h * w):
                continue
            hull = cv2.convexHull(c)
            if area < 0.93 * cv2.contourArea(hull):
                continue                                 # dents: not a sheet of paper
            for eps in (0.01, 0.02, 0.03, 0.05):
                q = cv2.approxPolyDP(hull, eps * cv2.arcLength(hull, True), True).reshape(-1, 2).astype(np.float32)
                if len(q) != 4:
                    continue
                m = 0.01 * max(h, w)
                if ((q < m) | (q > [w - 1 - m, h - 1 - m])).any() or quad_ratio(q) < min_ratio \
                        or not _shape_ok(q, 0, angle_tol) or _side_contrast(small, q) < min_contrast:
                    continue
                best, best_area = q, area
                break
    return None if best is None else best / s


def find_quad(gray, finder="v1", min_area_ratio=0.10, ratio_tol=0.15, angle_tol=15.0):
    """The page finder chosen in config.yaml (preprocess.page_finder: v1 | v2 | v3)."""
    if finder == "v3":
        return find_page_quad_v3(gray, min_area_ratio, ratio_tol, angle_tol)
    if finder == "v2":
        return find_page_quad_v2(gray, min_area_ratio, ratio_tol, angle_tol)
    return find_page_quad(gray)


def warp_page(gray, quad, long_side=3200):
    tl, tr, br, bl = order_corners(quad)
    w = max(np.linalg.norm(tr - tl), np.linalg.norm(br - bl))
    h = max(np.linalg.norm(bl - tl), np.linalg.norm(br - tr))
    k = long_side / max(w, h)                       # keep the shape, set the size
    W, H = int(round(w * k)), int(round(h * k))
    dst = np.float32([[0, 0], [W - 1, 0], [W - 1, H - 1], [0, H - 1]])
    M = cv2.getPerspectiveTransform(np.float32([tl, tr, br, bl]), dst)
    return cv2.warpPerspective(gray, M, (W, H), flags=cv2.INTER_CUBIC,
                               borderMode=cv2.BORDER_REPLICATE)


# -------------------------------------------------------------- 2. deskew
def estimate_skew(gray, max_angle=25.0):
    """Angle (degrees) that makes the text lines horizontal.

    Idea: when lines are horizontal, the sum of dark pixels per row is very
    high on text rows and ~0 between rows -> the variance is largest.
    Search every 1 deg, then every 0.1 deg around the best angle.
    """
    s = 800.0 / max(gray.shape)
    small = cv2.resize(gray, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    bw = cv2.adaptiveThreshold(small, 255, cv2.ADAPTIVE_THRESH_MEAN_C,
                               cv2.THRESH_BINARY_INV, 15, 10)
    h, w = bw.shape
    c = (w / 2, h / 2)

    def score(a):
        M = cv2.getRotationMatrix2D(c, a, 1.0)
        rot = cv2.warpAffine(bw, M, (w, h), flags=cv2.INTER_NEAREST)
        return np.var(rot.sum(axis=1, dtype=np.float64))

    best = max(np.arange(-max_angle, max_angle + 0.5, 1.0), key=score)
    best = max(np.arange(best - 1.0, best + 1.05, 0.1), key=score)
    return float(round(best, 1))


def rotate(gray, angle):
    h, w = gray.shape
    M = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
    return cv2.warpAffine(gray, M, (w, h), flags=cv2.INTER_CUBIC,
                          borderMode=cv2.BORDER_REPLICATE)


# --------------------------------------------------------------- 2b. shear
def _band_angle(bw, max_angle=3.0):
    """Angle (degrees) that makes the text lines of one horizontal band flat.
    Same idea as estimate_skew(): when lines are horizontal the row sums are
    "spiky" (large variance).  Here the band is sheared (rows shifted by
    tan(angle) * (x - centre)) instead of rotated.
    Returns (angle, peak ratio) or (None, 0) if the band has no clear peak."""
    h, w = bw.shape
    cx = w / 2.0

    def score(a):
        t = float(np.tan(np.radians(a)))
        M = np.float32([[1, 0, 0], [t, 1, -t * cx]])
        r = cv2.warpAffine(bw, M, (w, h), flags=cv2.INTER_NEAREST | cv2.WARP_INVERSE_MAP)
        return float(np.var(r.sum(axis=1, dtype=np.float64)))

    angles = np.arange(-max_angle, max_angle + 0.01, 0.25)
    sc = np.array([score(a) for a in angles])
    i = int(sc.argmax())
    if i == 0 or i == len(angles) - 1:                  # peak at the border: not resolved
        return None, 0.0
    ratio = float(sc[i] / (np.median(sc) + 1e-9))
    fine = np.arange(angles[i] - 0.25, angles[i] + 0.26, 0.05)
    best = max(fine, key=score)
    return float(best), ratio


def estimate_shear(gray, bands=8, max_band_angle=3.0, min_bands=4, min_span=0.5,
                   min_ink=0.005, max_ink=0.40, min_peak=1.5, max_resid=0.6):
    """Measure how the angle of the text lines changes along the page.
    Fits  angle(y) = a + b*y  (y in pixels of `gray`) through the angles of
    several horizontal bands (Theil-Sen: median of slopes, robust to bad bands).
    Returns (a, b, info).  a is None when the measurement is not reliable;
    info["reason"] then tells why (the caller leaves the image unchanged)."""
    H, W = gray.shape
    s = 1200.0 / max(H, W)
    small = cv2.resize(gray, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    bw = cv2.adaptiveThreshold(small, 255, cv2.ADAPTIVE_THRESH_MEAN_C,
                               cv2.THRESH_BINARY_INV, 15, 10)
    hs = bw.shape[0]
    step = hs / bands
    ys, angs = [], []
    for i in range(bands):
        y0 = int(max(0, (i + 0.5) * step - 0.75 * step))
        y1 = int(min(hs, (i + 0.5) * step + 0.75 * step))
        band = bw[y0:y1]
        ink = float(np.count_nonzero(band)) / band.size
        if not (min_ink <= ink <= max_ink):
            continue
        a, ratio = _band_angle(band, max_band_angle)
        if a is None or ratio < min_peak:
            continue
        ys.append((y0 + y1) / 2.0 / s)                  # back to pixels of `gray`
        angs.append(a)
    info = {"bands_ok": len(ys)}
    if len(ys) < min_bands:
        info["reason"] = "few_bands"
        return None, None, info
    ys, angs = np.array(ys), np.array(angs)
    if (ys.max() - ys.min()) < min_span * H:
        info["reason"] = "short_span"
        return None, None, info
    slopes = [(angs[j] - angs[i]) / (ys[j] - ys[i])
              for i in range(len(ys)) for j in range(i + 1, len(ys)) if ys[j] > ys[i]]
    b = float(np.median(slopes))
    a = float(np.median(angs - b * ys))
    inl = np.abs(angs - (a + b * ys)) <= max_resid
    if int(inl.sum()) < min_bands:
        info["reason"] = "inconsistent"
        return None, None, info
    if int(inl.sum()) < len(ys):                        # refit on the good bands only
        slopes = [(angs[j] - angs[i]) / (ys[j] - ys[i]) for i in np.flatnonzero(inl)
                  for j in np.flatnonzero(inl) if ys[j] > ys[i]]
        b = float(np.median(slopes))
        a = float(np.median(angs[inl] - b * ys[inl]))
    info["bands_used"] = int(inl.sum())
    return a, b, info


def shear_page(gray, a, b):
    """Make every text line horizontal: row y of the result is taken from
    row  y + tan(angle(y)) * (x - centre)  of the input (angle(y) = a + b*y).
    The map is computed at 1/4 size and enlarged (it is smooth)."""
    H, W = gray.shape
    q = 4
    h4, w4 = (H + q - 1) // q, (W + q - 1) // q
    y4 = (np.arange(h4, dtype=np.float32) * q)[:, None]
    x4 = (np.arange(w4, dtype=np.float32) * q)[None, :]
    ang = np.radians(a + b * y4)
    map_y4 = y4 + np.tan(ang) * (x4 - W / 2.0)
    map_y = cv2.resize(map_y4, (w4 * q, h4 * q), interpolation=cv2.INTER_LINEAR)[:H, :W]
    map_x = np.broadcast_to(np.arange(W, dtype=np.float32)[None, :], (H, W)).copy()
    return cv2.remap(gray, map_x, np.ascontiguousarray(map_y), cv2.INTER_LINEAR,
                     borderMode=cv2.BORDER_REPLICATE)


def shear_step(gray, min_change=0.3, max_angle=4.0, **kw):
    """The "shear" step.  Returns (image, info).  Only changes the image when
    the measurement is reliable and the angle really changes by >= min_change
    degrees from the top to the bottom of the page; otherwise returns the
    image as it is (info["skip"] = why)."""
    H = gray.shape[0]
    a, b, m = estimate_shear(gray, **kw)
    info = dict(m)
    if a is None:
        info["skip"] = m["reason"]
        return gray, info
    info.update(a_deg=round(a, 2), slope_deg_per_1000px=round(b * 1000, 2),
                change_deg=round(abs(b) * H, 2))
    if abs(b) * H < min_change:
        info["skip"] = "small"
        return gray, info
    if max(abs(a), abs(a + b * H)) > max_angle:
        info["skip"] = "too_big"
        return gray, info
    info["applied"] = True
    return shear_page(gray, a, b), info


# --------------------------------------------------------------- 3. light
def correct_illumination(gray, k_ratio=0.02):
    """Divide by the paper background, so shadows and dark corners become white.

    Background = the image with the text removed. A "max" filter (dilate) larger
    than a letter removes the dark text; then blur. Done on a 1/4 size copy.
    """
    s = 0.25
    small = cv2.resize(gray, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    k = max(3, int(k_ratio * max(small.shape)) | 1)          # odd kernel size
    bg = cv2.dilate(small, cv2.getStructuringElement(cv2.MORPH_RECT, (k, k)))
    bg = cv2.GaussianBlur(bg, (0, 0), k)
    bg = cv2.resize(bg, (gray.shape[1], gray.shape[0]), interpolation=cv2.INTER_LINEAR)
    return cv2.divide(gray, np.maximum(bg, 1), scale=255)


# --------------------------------------------------------------- 4. clahe
def clahe(gray, clip=1.5, tiles=8):
    return cv2.createCLAHE(clipLimit=clip, tileGridSize=(tiles, tiles)).apply(gray)


# ------------------------------------------------------------ 5. binarize
def binarize(gray, block_ratio=0.012, C=20):
    """A small median filter first removes single noisy pixels (CLAHE makes them
    stronger); otherwise they become black dots that Tesseract reads as letters."""
    gray = cv2.medianBlur(gray, 3)
    block = max(11, int(block_ratio * max(gray.shape)) | 1)  # odd, ~1.2 % of the side
    return cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                 cv2.THRESH_BINARY, block, C)


# ------------------------------------------------------------- pipeline
def page_opts(pp):
    """Page finder and shear settings from the "preprocess:" block of config.yaml.
    Missing keys = the old behaviour (v1)."""
    return {"page_finder": pp.get("page_finder", "v1"),
            "page_min_area": pp.get("page_min_area", 0.10),
            "page_ratio_tol": pp.get("page_ratio_tol", 0.15),
            "page_angle_tol": pp.get("page_angle_tol", 15.0),
            "page_other_sizes": pp.get("page_other_sizes", False),
            "shear_min_change": pp.get("shear_min_change", 0.3),
            "shear_bands": pp.get("shear_bands", 8)}


def preprocess(img, steps=None, long_side=3200, page_finder="v1",
               page_min_area=0.10, page_ratio_tol=0.15, page_angle_tol=15.0, page_other_sizes=False,
               shear_min_change=0.3, shear_bands=8):
    """img: BGR (or gray) photo.  Returns (clean gray image, info dict)."""
    steps = ALL_STEPS if steps is None else steps
    t = {}
    t0 = time.perf_counter()
    g = img if img.ndim == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    info = {"page_found": False, "quad": None, "skew_deg": 0.0, "page_finder": page_finder}
    t["gray"] = time.perf_counter() - t0

    def timed(name, fn):
        nonlocal g
        a = time.perf_counter()
        g = fn(g)
        t[name] = time.perf_counter() - a

    if "page" in steps:
        a = time.perf_counter()
        quad = find_quad(g, page_finder, page_min_area, page_ratio_tol, page_angle_tol)
        if quad is None and page_other_sizes:
            quad = find_other_paper(g)
            info["other_size"] = quad is not None
        if quad is not None:
            info["page_found"], info["quad"] = True, quad.tolist()
            info["quad_ratio"] = round(quad_ratio(quad), 3)
            g = warp_page(g, quad, long_side)
        t["page"] = time.perf_counter() - a
    if not info["page_found"] and max(g.shape) > long_side * 1.2:
        k = long_side / max(g.shape)                # no page found: just resize
        g = cv2.resize(g, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    if "deskew" in steps:
        a = time.perf_counter()
        info["skew_deg"] = estimate_skew(g)
        if abs(info["skew_deg"]) >= 0.2:
            g = rotate(g, info["skew_deg"])
        t["deskew"] = time.perf_counter() - a
    if "shear" in steps:
        a = time.perf_counter()
        g, info["shear"] = shear_step(g, min_change=shear_min_change, bands=shear_bands)
        t["shear"] = time.perf_counter() - a
    if "light" in steps:
        timed("light", correct_illumination)
    if "clahe" in steps:
        timed("clahe", clahe)
    if "binarize" in steps:
        timed("binarize", binarize)

    info["t_total"] = round(time.perf_counter() - t0, 3)
    info["t_steps"] = {k: round(v, 3) for k, v in t.items()}
    return g, info


def sharpness(gray):
    """How sharp the page is (error 3 "Ảnh bị mờ", CLAUDE.md 1.4a).

    Variance of the Laplacian (edge strength): sharp text -> high, blurred -> low.
    Measured on the flattened page, resized to 1000 px so the value does not
    depend on the photo size, and only on its inner 80 % (no page border).
    """
    s = 1000.0 / max(gray.shape)
    g = cv2.resize(gray, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    h, w = g.shape
    inner = g[h // 10: 9 * h // 10, w // 10: 9 * w // 10]
    return float(cv2.Laplacian(inner, cv2.CV_64F).var())


def otsu_v0(img):
    """The week-1 preprocessing (demo_v0.py): grayscale + Otsu. Kept as a baseline."""
    g = img if img.ndim == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    return cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit("usage: python code/preprocess.py photo.jpg out.png [v1|v2]")
    img = cv2.imread(sys.argv[1])
    if img is None:
        raise SystemExit(f"Cannot read {sys.argv[1]}")
    # NOTE: this runs ALL 6 steps (incl. binarize), not the steps of config.yaml
    out, info = preprocess(img, page_finder=sys.argv[3] if len(sys.argv) > 3 else "v1")
    cv2.imwrite(sys.argv[2], out)
    print({k: info.get(k) for k in ("page_found", "page_finder", "quad_ratio", "skew_deg", "t_total")},
          info["t_steps"])
