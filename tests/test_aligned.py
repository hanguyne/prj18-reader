"""
test_aligned.py - many kinds of paper: text lined up with spaces (code/layout.py, part 3) and
other paper sizes (preprocess.find_other_paper).

    python tests/test_aligned.py         # must print ALL PASS (no Tesseract, no photos)
"""
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
import preprocess as pp                                   # noqa: E402
from layout import  find_regions, paragraphs              # noqa: E402

fails = []


def check(name, ok, extra=""):
    print(("PASS  " if ok else "FAIL  ") + name + (f"  ({extra})" if extra and not ok else ""))
    if not ok:
        fails.append(name)


def words(rows, centred=False):
    """rows: list of [(x, text), ...] -> Tesseract words, 20 px per letter, letters 30 px high."""
    out = []
    for i, row in enumerate(rows):
        for x, text in row:
            if centred:
                x -= 10 * len(text)
            for t in text.split():
                out.append({"text": t, "conf": 90, "x": x, "y": 60 * i, "w": 20 * len(t) - 4, "h": 30,
                            "block": 1, "par": 1, "line": i})
                x += 20 * (len(t) + 1)
    return out


def spoken(rows, **k):
    return paragraphs(words(rows, **k), {"table": {"style": "header"}})


# --- P: how aligned text is spoken
got = spoken([[(0, "Room"), (400, "Monday"), (800, "Friday")], [(0, "Library"), (400, "08:00"), (800, "closed")],
              [(0, "Office"), (400, "09:00"), (800, "10:00")]])
check("P1 table without lines: column name + cell", got[1:] == ["Library. Monday: 08:00. Friday: closed.",
                                                                "Office. Monday: 09:00. Friday: 10:00."], got)
got = spoken([[(0, "Black coffee"), (800, "25.000")], [(0, "Milk tea"), (800, "35.000")], [(0, "Juice"), (800, "40.000")]])
check("P2 price list: line by line", got == ["Black coffee, 25.000.", "Milk tea, 35.000.", "Juice, 40.000."], got)
got = spoken([[(300, "ỦY BAN NHÂN DÂN"), (1100, "CỘNG HÒA XÃ HỘI")], [(300, "XÃ HÒA BÌNH"), (1100, "Độc lập - Tự do")],
              [(300, "Số: 25"), (1100, "Hà Nội, ngày 28")]], centred=True)
check("P3 letterhead: left block, then right block", len(got) == 2 and got[0].startswith("ỦY BAN NHÂN DÂN. XÃ HÒA BÌNH")
      and got[1].startswith("CỘNG HÒA"), got)
got = spoken([[(0, "Received by"), (800, "Director")], [(0, "Mary Green"), (800, "John Black")]])
check("P4 signatures", got == ["Received by. Mary Green.", "Director. John Black."], got)
got = spoken([[(0, "A. a book"), (800, "B. a stone")], [(0, "C. a spoon"), (800, "D. a shoe")]])
check("P5 answers in 2 x 2 stay A B C D", " ".join(got).index("B.") < " ".join(got).index("C."), got)
got = spoken([[(0, "The reader takes a photo")], [(0, "of the page and speaks")]])
check("P6 normal text: one paragraph", got == ["The reader takes a photo of the page and speaks"], got)
check("P7 no words", paragraphs([], {}) == [])

# --- R: regions in the image
FONT = cv2.FONT_HERSHEY_SIMPLEX


def sheet(cells):
    img = np.full((2400, 1700), 245, np.uint8)
    for x, y, t in cells:
        cv2.putText(img, t, (x, y), FONT, 1.3, 20, 3)
    return img


table = [(150 + 450 * c, 600 + 80 * r, "word" * (1 + (r + c) % 2)) for r in range(5) for c in range(3)]
check("R1 a table without lines is found", len(find_regions(sheet(table))) == 1)
line = "the reader takes a photo of"
prose = [(x, 300 + 60 * r, line) for r in range(25) for x in (100, 900)]
check("R2 two columns of normal text are not a table", find_regions(sheet(prose)) == [])
check("R3 empty page", find_regions(sheet([])) == [])

# --- S: other paper sizes
H, W = 3556, 2000
rng = np.random.default_rng(2)


def scene(w, h, angle=8, cx=1000, cy=1700, table=70, paper=225):
    img = np.full((H, W), table, np.uint8)
    q = cv2.boxPoints(((cx, cy), (w, h), angle))
    cv2.fillConvexPoly(img, q.astype(np.int32), paper)
    return np.clip(img + rng.normal(0, 4, img.shape), 0, 255).astype(np.uint8), q


for name, w, h in (("receipt", 600, 1450), ("card", 670, 410), ("square", 1100, 1100), ("long leaflet", 740, 1560)):
    img, q = scene(w, h)
    f = pp.find_other_paper(img)
    err = 9e9 if f is None else np.abs(pp.order_corners(f) - pp.order_corners(q)).max()
    check(f"S1 {name} is found", err < 25, err)
_, info = pp.preprocess(scene(600, 1450)[0], ["page"], 2400, page_finder="v3", page_other_sizes=True)
check("S2 switched on: receipt found", info["page_found"])
_, info = pp.preprocess(scene(600, 1450)[0], ["page"], 2400, page_finder="v3")
check("S2 switched off: A4 only, as before", not info["page_found"])
none = {"only the table": np.clip(rng.normal(90, 8, (H, W)), 0, 255).astype(np.uint8),
        "a page cut off by the photo": scene(1500, 2100, cx=1500)[0],
        "a corner outside the photo": scene(1300, 1840, 30, cx=1450)[0],
        "a very thin strip": scene(300, 2000)[0],
        "light that is not paper": scene(900, 900, paper=90)[0]}
round_, _ = scene(10, 10)
cv2.circle(round_, (1000, 1700), 500, 225, -1)
none["a round plate"] = round_
for name, img in none.items():
    check(f"S3 {name}: no paper", pp.find_other_paper(img) is None and pp.find_quad(img, "v3") is None)

print()
print("ALL PASS" if not fails else f"FAILED: {fails}")
sys.exit(1 if fails else 0)
