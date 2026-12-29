"""
orient.py - which way up is the page? (docs/giai-doan-2.md B)

find_page() cuts the page out and flattens it at any angle on the table. What is left is
a page that may be upside down or lie on its side: turned by 0, 90, 180 or 270 degrees.

    turn = Turn(page, cfg)      # starts at once, in the background
    deg = turn.result()         # 0 | 90 | 180 | 270: turn the page by this (clockwise) to read it
    page = rotate(page, deg)

1. Tesseract OSD (orientation detection) on the whole flattened page. Do not make the image
   smaller: at half size OSD was right in 29 of 52 cases only, at full size in 52 of 52.
2. OSD not sure (confidence below orient.min_conf, or too few letters): read one strip of text
   both ways and take the way in which Tesseract is more confident.
3. Still not sure: 0 = keep the page as it is. This is never an error: a page without text
   ends with error 4 as before.
"""
import re
from concurrent.futures import ThreadPoolExecutor

import cv2
import numpy as np

import config

TURN = {90: cv2.ROTATE_90_CLOCKWISE, 180: cv2.ROTATE_180, 270: cv2.ROTATE_90_COUNTERCLOCKWISE}


def rotate(img, deg):
    """Turn by deg clockwise (0, 90, 180, 270)."""
    return cv2.rotate(img, TURN[deg]) if deg else img


def osd(page):
    """(degrees to turn clockwise, confidence) from Tesseract, or (None, 0)."""
    from ocr import run_tesseract
    try:
        out = run_tesseract(page, "osd", ["--psm", "0"], threads=1)
    except Exception:                                    # too few letters, or osd.traineddata missing
        return None, 0.0
    deg, conf = re.search(r"Rotate: (\d+)", out), re.search(r"Orientation confidence: ([\d.]+)", out)
    return (int(deg[1]) % 360, float(conf[1])) if deg and conf else (None, 0.0)


def lines_across(page, n=500):
    """0 ... 1: do the text lines run across the page (1) or down (0)? 0.5 = cannot tell.
    Inside a line the next letter is nearer than the line below. So look from every letter to its
    nearest letter and count how often that one lies beside it and not above or below.
    29/12, 81 photos, each also turned by 90 deg: across 0.64-1.00, down 0.00-0.36; about 0.02 s."""
    s = 1600.0 / max(page.shape)
    im = cv2.resize(page, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) if s < 1 else page
    bw = cv2.adaptiveThreshold(cv2.GaussianBlur(im, (3, 3), 0), 255, cv2.ADAPTIVE_THRESH_MEAN_C,
                               cv2.THRESH_BINARY_INV, 31, 12)
    H, W = bw.shape
    bw = bw[int(0.05 * H):int(0.95 * H), int(0.05 * W):int(0.95 * W)]        # not the page edge
    _, _, st, at = cv2.connectedComponentsWithStats(bw)
    st, at = st[1:], at[1:].astype(np.float32)
    size = np.maximum(st[:, 2], st[:, 3])
    ok = (size >= 7) & (size <= 60) & (st[:, 4] >= 12)
    size, at = size[ok], at[ok]
    if len(at) < 40:
        return 0.5
    m = float(np.median(size))
    at = at[(size > 0.6 * m) & (size < 2.2 * m)]             # letters, no dots and accents
    if len(at) < 40:
        return 0.5
    some = at[np.linspace(0, len(at) - 1, min(n, len(at))).astype(int)]
    d = some[:, None] - at[None]
    dist = (d ** 2).sum(axis=2)
    dist[dist < 1] = 1e9                                     # the letter itself
    j = dist.argmin(axis=1)
    v = np.abs(d[np.arange(len(some)), j])[dist.min(axis=1) < (3 * m) ** 2]
    return float((v[:, 0] > v[:, 1]).mean()) if len(v) >= 30 else 0.5


def on_its_side(page):
    """True when the text surely runs down the page: turn it by 90 deg before cleaning it."""
    return lines_across(page) < 0.4


def _strip(page, part=0.14):
    """The horizontal strip with the most ink (a few text lines)."""
    H, W = page.shape
    m, k = int(0.05 * W), int(part * H)
    bw = cv2.adaptiveThreshold(page, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 31, 15)
    ink = np.convolve((bw[:, m:W - m] > 0).sum(axis=1).astype(np.float64), np.ones(k), "valid")
    edge = int(0.05 * H)                                 # not the page edge (table, shadow)
    y = edge + int(ink[edge:max(edge + 1, len(ink) - edge)].argmax())
    return page[y:y + k, m:W - m]


def by_reading(page, lang):
    """(degrees, how sure: 1 = both ways the same) by reading a strip both ways."""
    from ocr import ocr_words
    base = 0 if lines_across(page) >= 0.5 else 90
    up = rotate(page, base)

    def score(img):
        words = [w for w in ocr_words(_strip(img), lang, 1, 6) if sum(c.isalpha() for c in w["text"]) >= 3]
        return sum(max(0.0, w["conf"]) * len(w["text"]) for w in words)
    with ThreadPoolExecutor(2) as ex:
        a, b = ex.map(score, (up, rotate(up, 180)))
    return (base if a >= b else base + 180), (max(a, b) + 1) / (min(a, b) + 1)


def find_turn(page, cfg):
    """(degrees to turn clockwise, info)."""
    o = cfg.get("orient") or {}
    deg, conf = osd(page)
    info = {"osd": deg, "osd_conf": round(conf, 1), "how": "osd"}
    if deg is not None and conf >= o.get("min_conf", 2.0):
        return deg, info
    try:
        deg2, ratio = by_reading(page, config.lang_info(cfg)["ocr"])
    except Exception as e:
        return 0, {**info, "how": f"none ({e})"}
    if ratio < o.get("min_ratio", 1.5):
        return 0, {**info, "how": "not sure"}
    return deg2, {**info, "how": "reading", "ratio": round(ratio, 1)}


class Turn:
    """find_turn() in the background, while the page is cleaned and read."""

    def __init__(self, page, cfg):
        self._ex = ThreadPoolExecutor(1)
        self._f = self._ex.submit(find_turn, page, cfg)
        self._ex.shutdown(wait=False)

    def when_done(self, fn):
        self._f.add_done_callback(lambda _: fn())

    def result(self):
        """(degrees, info). A failure is not an error for the user: the page stays as it is."""
        try:
            return self._f.result()
        except Exception as e:
            return 0, {"how": f"none ({e})"}


def start(page, cfg):
    """A Turn, or None when orient.enabled is false."""
    return Turn(page, cfg) if (cfg.get("orient") or {}).get("enabled") else None
