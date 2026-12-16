"""
preprocess.py - make a photo of a page clean and straight before OCR (WP1).

Steps (each one can be switched off, for the ablation study in week 5):
    page      find the 4 corners of the page and flatten it (perspective warp)
    deskew    rotate so that the text lines are horizontal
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

ALL_STEPS = ["page", "deskew", "light", "clahe", "binarize"]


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
    """Sort the 4 corners: top-left, top-right, bottom-right, bottom-left."""
    s = q.sum(axis=1)
    d = np.diff(q, axis=1).ravel()
    return np.float32([q[s.argmin()], q[d.argmin()], q[s.argmax()], q[d.argmax()]])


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
def preprocess(img, steps=None, long_side=3200):
    """img: BGR (or gray) photo.  Returns (clean gray image, info dict)."""
    steps = ALL_STEPS if steps is None else steps
    t = {}
    t0 = time.perf_counter()
    g = img if img.ndim == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    info = {"page_found": False, "quad": None, "skew_deg": 0.0}
    t["gray"] = time.perf_counter() - t0

    def timed(name, fn):
        nonlocal g
        a = time.perf_counter()
        g = fn(g)
        t[name] = time.perf_counter() - a

    if "page" in steps:
        a = time.perf_counter()
        quad = find_page_quad(g)
        if quad is not None:
            info["page_found"], info["quad"] = True, quad.tolist()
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
        raise SystemExit("usage: python code/preprocess.py photo.jpg out.png")
    img = cv2.imread(sys.argv[1])
    if img is None:
        raise SystemExit(f"Cannot read {sys.argv[1]}")
    out, info = preprocess(img)
    cv2.imwrite(sys.argv[2], out)
    print({k: info[k] for k in ("page_found", "skew_deg", "t_total")}, info["t_steps"])
