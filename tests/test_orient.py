"""
test_orient.py - a page may lie at any angle (code/orient.py, docs/giai-doan-2.md B).

    python tests/test_orient.py          # must print ALL PASS (needs Tesseract with eng and osd)

No camera and no photos are needed: pages are drawn, put on a dark table at 12 angles
(every 30 degrees, and 45 degrees) and go through the same steps as on the device.

  O1 the 4 corners are sorted right at every angle (45 degrees gave the same corner twice)
  O2 one-column page, two-column page and a page with a table: read right at every angle
  O3 switched off (orient.enabled: false): the page is read as it lies, as before
  O4 OSD not sure -> a strip is read both ways; still not sure -> the page is not turned
  O5 a page the right way up is read only once; an upside-down one is given up and read again
  O6 a blank page: no turn, no error (the device then says error 4)
"""
import sys
import tempfile
import threading
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
import config                                             # noqa: E402
import ocr                                                # noqa: E402
import orient                                             # noqa: E402
import pipeline                                           # noqa: E402
import preprocess as pp                                   # noqa: E402

sys.stdout.reconfigure(line_buffering=True)               # show every line at once, also through a pipe
fails = []


def check(name, ok, detail=""):
    print(("PASS  " if ok else "FAIL  ") + name + (f"  ({detail})" if detail else ""))
    if not ok:
        fails.append(name)


try:
    FONT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 40)
except OSError:
    FONT = ImageFont.load_default(40)
W, H = 1654, 2339                                         # A4 at 200 DPI
WORDS = ("The reader takes a photo of the page and speaks every sentence aloud so that people who cannot "
         "see the letters can still follow the story from the first line to the last line of the book").split()


def text(d, x, y, width, lines, start=0):
    k = start
    for i in range(lines):
        line = ""
        while d.textlength(line + " " + WORDS[k % len(WORDS)], font=FONT) < width:
            line = (line + " " + WORDS[k % len(WORDS)]).strip()
            k += 1
        d.text((x, y + 60 * i), line, font=FONT, fill=20)


def draw(kind):
    im = Image.new("L", (W, H), 240)
    d = ImageDraw.Draw(im)
    if kind == "blank":
        return np.array(im)
    d.text((150, 150), "Alpha begins this page.", font=FONT, fill=20)
    if kind == "columns":
        text(d, 150, 260, 620, 28)
        text(d, 890, 260, 620, 28, 9)
    elif kind == "table":
        text(d, 150, 260, W - 300, 10)
        rows = [["Room", "Monday", "Friday"], ["Library", "open", "closed"], ["Office", "closed", "open"]]
        for r, row in enumerate(rows):
            for c, t in enumerate(row):
                x, y = 150 + 450 * c, 1000 + 130 * r
                d.rectangle([x, y, x + 450, y + 130], outline=20, width=4)
                d.text((x + 30, y + 40), t, font=FONT, fill=20)
        text(d, 150, 1500, W - 300, 6, 5)
    else:
        text(d, 150, 260, W - 300, 28)
    d.text((150, 2100), "Omega ends this page.", font=FONT, fill=20)
    return np.array(im)


def photo(page, deg):
    """The page on a dark table, turned by deg clockwise, big enough to show all of it."""
    side = 3100
    M = cv2.getRotationMatrix2D((W / 2, H / 2), -deg, 1.0)
    M[:, 2] += (side - W) / 2, (side - H) / 2
    img = cv2.warpAffine(page, M, (side, side), borderValue=70)
    noise = np.random.default_rng(1).normal(0, 4, img.shape)
    return np.clip(img + noise, 0, 255).astype(np.uint8)


def read(img, cfg):
    """The steps of controller.py."""
    page, _ = pipeline.find_page(img, cfg)
    if page is None:
        return None, {}
    turn = orient.start(page, cfg)
    clean, _ = pipeline.clean_page(page, cfg)
    t, info, _, _ = pipeline.read_upright(page, clean, cfg, turn)
    return t, info


cfg = config.load(overrides=["language=en"])
ANGLES = list(range(0, 360, 30)) + [45, 135, 225, 315]

# --- O1 -------------------------------------------------------------------------------------
box = np.float32([[-105, -148], [105, -148], [105, 148], [-105, 148]])
bad = []
for a in np.arange(0, 360, 0.5):
    t = np.radians(a)
    q = box @ np.float32([[np.cos(t), np.sin(t)], [-np.sin(t), np.cos(t)]]) + 500
    o = pp.order_corners(q[[2, 0, 3, 1]])                 # given in any order
    area = 0.5 * sum(o[i][0] * o[(i + 1) % 4][1] - o[(i + 1) % 4][0] * o[i][1] for i in range(4))
    if len({tuple(p) for p in o.round(2)}) < 4 or area <= 0:
        bad.append(a)
check("O1 four different corners, clockwise, at 720 angles", not bad, str(bad[:5]))

# --- O2 -------------------------------------------------------------------------------------
for kind in ("one column", "columns", "table"):
    page = draw(kind)
    wrong = []
    for a in ANGLES:
        t, info = read(photo(page, a), cfg)
        ok = t is not None and "Alpha begins" in t[:60] and "Omega ends" in (t if kind == "columns" else t[-60:])
        if kind == "table":
            ok = ok and "Library. Monday: open. Friday: closed." in t
        if not ok:
            wrong.append((a, info.get("turn_deg"), info.get("turn"), (t or "")[:40]))
    check(f"O2 {kind}: read right at {len(ANGLES)} angles", not wrong, str(wrong))

# --- O3 -------------------------------------------------------------------------------------
page = draw("one column")
off = config.load(overrides=["language=en", "orient.enabled=false"])
t, info = read(photo(page, 180), off)
check("O3 switched off: an upside-down page is not turned", "Alpha begins" not in t and info["turn_deg"] == 0)

# --- O4 -------------------------------------------------------------------------------------
real = orient.osd
flat, _ = pipeline.find_page(photo(page, 0), cfg)
try:
    orient.osd = lambda p: (90, 0.3)
    got = [orient.find_turn(orient.rotate(flat, a), cfg) for a in (0, 90, 180, 270)]
    check("O4 OSD not sure: found by reading a strip", [g[0] for g in got] == [0, 270, 180, 90], str(got))
    empty, _ = pipeline.find_page(photo(draw("blank"), 0), cfg)
    check("O4 nothing to read: not turned", orient.find_turn(empty, cfg)[0] == 0, str(orient.find_turn(empty, cfg)))
finally:
    orient.osd = real

# --- O5 -------------------------------------------------------------------------------------
calls, page_text = [], pipeline.page_text


def counted(*a, **k):
    calls.append("start")
    try:
        return page_text(*a, **k)
    except ocr.Stopped:
        calls.append("given up")
        raise


pipeline.page_text = counted
try:
    read(photo(page, 0), cfg)
    check("O5 right way up: read once", calls == ["start"], str(calls))
    calls.clear()
    read(photo(page, 180), cfg)
    check("O5 upside down: read again", calls[-1] == "start" and calls.count("start") == 2, str(calls))
finally:
    pipeline.page_text = page_text
stop = threading.Event()
threading.Timer(0.1, stop.set).start()
try:
    ocr.run_tesseract(np.vstack([flat] * 4), "eng", ocr.tess_args(), stop)
    check("O5 a running Tesseract can be stopped", False)
except ocr.Stopped:
    check("O5 a running Tesseract can be stopped", True)

# A Tesseract that is slow to take the image, as on the Pi: Python 3.11 used to wait for ever (E22)
with tempfile.TemporaryDirectory() as d:
    slow, real = Path(d) / "slow", ocr.pytesseract.pytesseract.tesseract_cmd
    slow.write_text(f'#!/bin/sh\nsleep 0.3\nexec {real} "$@"\n')
    slow.chmod(0o755)
    ocr.pytesseract.pytesseract.tesseract_cmd = str(slow)
    got = []
    try:
        th = threading.Thread(target=lambda: got.append(ocr.run_tesseract(flat, "eng", ocr.tess_args(), threading.Event())),
                              daemon=True)
        th.start()
        th.join(60)
    finally:
        ocr.pytesseract.pytesseract.tesseract_cmd = real
check("O5 a slow Tesseract does not hang", bool(got) and len(got[0]) > 50)

# --- O7: do the lines run across or down? (letters, no OCR)
a, b = orient.lines_across(flat), orient.lines_across(orient.rotate(flat, 90))
check("O7 lines across / down", a > 0.7 and b < 0.3, (a, b))
check("O7 empty page: cannot tell, stays as it is", not orient.on_its_side(np.full((2400, 1700), 245, np.uint8)))

# --- O6 -------------------------------------------------------------------------------------
t, info = read(photo(draw("blank"), 0), cfg)
check("O6 blank page: no turn, no sentences", info["turn_deg"] == 0 and pipeline.to_sentences(t, cfg) == [], str(info))

print()
print("ALL PASS" if not fails else f"FAILED: {fails}")
sys.exit(1 if fails else 0)
