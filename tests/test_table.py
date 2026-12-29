"""
test_table.py - check reading tables cell by cell (code/layout.py, part 4, docs/nhat-ky-loi.md E15).

    python tests/test_table.py          # must print ALL PASS

No camera and no photos are needed: pages are drawn with OpenCV. The test pages with
answers are measured by eval/eval_tables.py.

What is checked:
  T1 a 3 x 4 table is found, with 4 rows of 3 cells, at the right place;
  T2 a title row over the whole width (merged cell) is kept as a 1-cell row;
  T3 NOT a table: a page of text only, a box around a paragraph, a dark picture,
     a page with only horizontal lines (a form), the dark desk around a page;
  T4 erasing the lines removes the lines but not the letters;
  T5 words go to the right cell, words outside stay outside;
  T6 how a table is spoken: header row once, then "column name: cell", empty cells
     skipped, a merged title row read first, style "cells";
  T7 the border helper keeps real line positions;
  T8 (Tesseract installed) a drawn table is read cell by cell, and a page without a table
     gives exactly the same text with the switch on or off;
  T9 the table is also found on a 2400 px page (preprocess.long_side) with 6 px lines (E17);
  T11 every table is cut out and read separately (table.psm), its words land in the right cells (E19);
  T10 rows made mostly of digits reach the voice, junk lines and page numbers do not (E18).
"""
import shutil
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
import layout as tb                                       # noqa: E402

fails = []


def check(name, ok, detail=""):
    print(("PASS  " if ok else "FAIL  ") + name + (f"  ({detail})" if detail else ""))
    if not ok:
        fails.append(name)


W, H = 2293, 3200
rng = np.random.default_rng(3)


def scribble(img, x0, y0, x1, y1, lines=2):
    """Fake text: short dark strokes like letters (no long runs)."""
    for k in range(lines):
        y = y0 + 25 + k * 45
        x = x0 + 20
        while x < x1 - 40 and y < y1 - 15:
            wlen = int(rng.integers(40, 120))
            for cx in range(x, min(x + wlen, x1 - 30), 14):
                cv2.line(img, (cx, y), (cx + 6, y - 22), 30, 3)
                cv2.line(img, (cx + 6, y - 22), (cx + 10, y), 30, 3)
            x += wlen + 25


def text_page():
    img = np.full((H, W), 245, np.uint8)
    for y in range(250, 3000, 300):
        scribble(img, 200, y, W - 200, y + 280, lines=5)
    return img


def draw_table(img, x0, y0, col_w, row_h, n_cols, n_rows, line=3, title=False):
    xs = [x0 + sum(col_w[:k]) for k in range(n_cols + 1)]
    ys = [y0 + k * row_h for k in range(n_rows + 1)]
    for k, y in enumerate(ys):
        cv2.line(img, (xs[0], y), (xs[-1], y), 20, line)
    for c, x in enumerate(xs):
        top = ys[1] if (title and 0 < c < n_cols) else ys[0]     # title row: no inner lines
        cv2.line(img, (x, top), (x, ys[-1]), 20, line)
    for r in range(n_rows):
        if title and r == 0:
            scribble(img, xs[0], ys[0], xs[-1], ys[1], 1)
            continue
        for c in range(n_cols):
            scribble(img, xs[c], ys[r], xs[c + 1], ys[r + 1], 2)
    return xs, ys


# --- T1: a plain table ----------------------------------------------------------
page = text_page()
page[900:2100, :] = 245
xs, ys = draw_table(page, 250, 1000, [500, 750, 550], 220, 3, 4)
tables, hor, ver = tb.find_tables(page)
check("T1 one table found", len(tables) == 1, str(len(tables)))
if tables:
    t = tables[0]
    check("T1 4 rows of 3 cells", [len(r) for r in t["rows"]] == [3, 3, 3, 3], str([len(r) for r in t["rows"]]))
    x0, y0, x1, y1 = t["box"]
    check("T1 box at the table", abs(x0 - xs[0]) < 15 and abs(y0 - ys[0]) < 15 and abs(x1 - xs[-1]) < 15
          and abs(y1 - ys[-1]) < 15, str(t["box"]))
    mid = t["rows"][1][1]
    check("T1 middle cell borders", abs(mid[0] - xs[1]) < 12 and abs(mid[2] - xs[2]) < 12, str(mid))

# --- T2: merged title row --------------------------------------------------------
page2 = np.full((H, W), 245, np.uint8)
draw_table(page2, 250, 600, [600, 600, 600], 200, 3, 5, title=True)
tables2, _, _ = tb.find_tables(page2)
check("T2 table with a title row found", len(tables2) == 1)
if tables2:
    check("T2 rows: 1 cell, then 3 cells", [len(r) for r in tables2[0]["rows"]] == [1, 3, 3, 3, 3],
          str([len(r) for r in tables2[0]["rows"]]))

# --- T3: things that are not tables ----------------------------------------------
check("T3 text only: no table", tb.find_tables(text_page())[0] == [])
boxed = text_page()
cv2.rectangle(boxed, (200, 800), (W - 200, 1400), 20, 3)
check("T3 box around a paragraph: no table", tb.find_tables(boxed)[0] == [])
pic = text_page()
cv2.rectangle(pic, (300, 600), (1900, 2400), 50, -1)
noise = rng.normal(0, 40, (1800, 1600))
pic[600:2400, 300:1900] = np.clip(pic[600:2400, 300:1900] + noise, 0, 255).astype(np.uint8)
check("T3 dark picture: no table", tb.find_tables(pic)[0] == [])
form = text_page()
for y in range(800, 2000, 150):
    cv2.line(form, (250, y), (W - 250, y), 20, 3)
check("T3 only horizontal lines (a form): no table", tb.find_tables(form)[0] == [])
desk = np.full((H, W), 60, np.uint8)
desk[300:2900, 250:2050] = text_page()[300:2900, 250:2050]
check("T3 page on a dark desk: no table", tb.find_tables(desk)[0] == [])

# --- T4: erasing the lines ---------------------------------------------------------
if tables:
    clean = tb.erase_lines(page, hor, ver, tables)
    line_px = [clean[ys[1], (xs[0] + xs[1]) // 2], clean[(ys[1] + ys[2]) // 2, xs[1]]]
    check("T4 lines erased", all(v == 255 for v in line_px), str(line_px))
    inner = (slice(ys[1] + 20, ys[2] - 20), slice(xs[1] + 20, xs[2] - 20))
    check("T4 letters inside the cells kept", np.array_equal(clean[inner], page[inner]))
    outside = (slice(250, 850), slice(200, W - 200))
    check("T4 text outside the table kept", np.array_equal(clean[outside], page[outside]))


# --- T5: words -> cells -------------------------------------------------------------
def word(text, x, y, w=60, h=30):
    return {"text": text, "conf": 90.0, "x": x, "y": y, "w": w, "h": h, "block": 1, "par": 1, "line": 1}


if tables:
    ws = [word("a", xs[0] + 40, ys[1] + 40), word("b", xs[1] + 40, ys[1] + 40), word("c", xs[2] + 40, ys[3] + 40),
          word("outside", 300, 400)]
    cells, rest = tb.assign(ws, tables)
    check("T5 word in row 1 col 0", [w["text"] for w in cells[0][1][0]] == ["a"])
    check("T5 word in row 1 col 1", [w["text"] for w in cells[0][1][1]] == ["b"])
    check("T5 word in row 3 col 2", [w["text"] for w in cells[0][3][2]] == ["c"])
    check("T5 word outside stays outside", [w["text"] for w in rest] == ["outside"])
two_lines = [word("controlled", 100, 160), word("by", 300, 162), word("Managed", 100, 100), word("network", 300, 98)]
check("T5 cell text: lines top to bottom", tb.cell_text(two_lines) == "Managed network controlled by", tb.cell_text(two_lines))
hyph = [word("infor-", 100, 100), word("mation", 100, 160)]
check("T5 cell text: hyphen joined", tb.cell_text(hyph) == "information", tb.cell_text(hyph))

# --- T6: speaking a table ------------------------------------------------------------------
rows = [["Feature", "IPTV", "OTT"],
        ["Network type", "Managed network", "Public Internet."],
        ["Quality", "", "Varies,"]]
got = tb.table_paragraphs(rows, "header")
want = ["Feature, IPTV, OTT.",
        "Network type. IPTV: Managed network. OTT: Public Internet.",
        "Quality. OTT: Varies."]
check("T6 header style", got == want, str(got))
got = tb.table_paragraphs([["Table 2. Results"]] + rows, "header")
check("T6 merged title row read first", got[0] == "Table 2. Results." and got[1] == "Feature, IPTV, OTT.", str(got[:2]))
got = tb.table_paragraphs(rows, "cells")
check("T6 cells style", got[1] == "Network type. Managed network. Public Internet.", str(got))
check("T6 empty table", tb.table_paragraphs([["", ""], ["", ""]]) == [])
check("T6 one row only: no header", tb.table_paragraphs([["a", "b"]]) == ["a. b."])

# --- T7: borders -----------------------------------------------------------------------------
check("T7 lines inside + edges", tb._cuts([(98, 102), (498, 502)], 0, 900, 20) == [0, 100, 500, 900])
check("T7 line near the edge replaces the edge", tb._cuts([(5, 9), (495, 505), (890, 894)], 0, 900, 20) == [7, 500, 892])
check("T7 two close lines count once", tb._cuts([(98, 102), (108, 112)], 0, 900, 20) == [0, 100, 900])

# --- T8: with Tesseract -----------------------------------------------------------------------
if shutil.which("tesseract"):
    from PIL import Image, ImageDraw, ImageFont
    import config
    from ocr import page_text
    font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    try:
        font = ImageFont.truetype(font_path, 42)
    except OSError:
        font = ImageFont.load_default()
    im = Image.new("L", (W, H), 255)
    d = ImageDraw.Draw(im)
    d.text((200, 200), "Two ways to get television compared.", font=font, fill=0)
    cols, top, rh = [200, 700, 1400, 2093], 400, 160
    cells = [["Feature", "IPTV", "OTT"], ["Network", "Private network", "Public Internet"],
             ["Device", "Set-top box", "Any phone or TV"]]
    for r, row in enumerate(cells):
        for c, text in enumerate(row):
            d.text((cols[c] + 25, top + r * rh + 50), text, font=font, fill=0)
    for r in range(len(cells) + 1):
        d.line([(cols[0], top + r * rh), (cols[-1], top + r * rh)], fill=0, width=4)
    for x in cols:
        d.line([(x, top), (x, top + len(cells) * rh)], fill=0, width=4)
    img = np.array(im)
    cfg = config.load(overrides=["table.enabled=true", "language=en"])
    text, info = page_text(img, cfg)
    check("T8 table found by page_text", info.get("tables") == 1, str(info))
    check("T8 row read with column names", "Network. IPTV: Private network. OTT: Public Internet." in text, text)
    check("T8 no '|' in the text", "|" not in text, text)
    plain = np.array(Image.new("L", (W, H), 255))
    pd = ImageDraw.Draw(im := Image.fromarray(plain))
    pd.text((200, 300), "A page with words only, and no table at all.", font=font, fill=0)
    plain = np.array(im)
    t_on, i_on = page_text(plain, cfg)
    t_off, _ = page_text(plain, config.load(overrides=["table.enabled=false", "language=en"]))
    check("T8 page without a table: same text with the switch on or off", t_on == t_off, f"{t_on!r} / {t_off!r}")
    check("T8 page without a table: tables = 0 in info", i_on.get("tables") == 0, str(i_on))
else:
    print("SKIP  T8 (tesseract not installed)")

# --- T9: smaller page, normal line thickness (E17) ---------------------------------------------
W, H = 1720, 2400
page9 = np.full((H, W), 245, np.uint8)
draw_table(page9, 180, 700, [380, 560, 420], 180, 3, 4, line=6)
tables9, _, _ = tb.find_tables(page9)
check("T9 page of 2400 px, 6 px lines: 4 rows of 3 cells",
      len(tables9) == 1 and [len(r) for r in tables9[0]["rows"]] == [3, 3, 3, 3], str(len(tables9)))
filled = page9.copy()
cv2.rectangle(filled, (180, 700), (180 + 1360, 700 + 180), 40, -1)
check("T9 dark header row: still at most one table, no error", len(tb.find_tables(filled)[0]) <= 1)

# --- T10: from the table to the sentences (E18) -------------------------------------------------
from textproc import split_sentences                      # noqa: E402

nums = [["Year", "Q1", "Q2"], ["2023", "120", "135"], ["2024", "140", "155"]]
for style in ("header", "cells"):
    said = " ".join(split_sentences("\n".join(tb.table_paragraphs(nums, style))))
    check(f"T10 rows of numbers are read ({style})", all(c in said for r in nums for c in r), said)
said = split_sentences("Printing. Monday: 08:00 - 19:00. Friday: 08:00 - 16:00.")
check("T10 timetable row is read", "08:00 - 16:00" in " ".join(said), str(said))
check("T10 simple equation is read", split_sentences("x = 5") == ["x = 5"], str(split_sentences("x = 5")))
for junk in ("5 : ? ;", "- 3 -", "- h1 -", "-h2-", "12", "= ) ;", "š &", "|"):
    check(f"T10 junk {junk!r} is still dropped", split_sentences(junk) == [], str(split_sentences(junk)))

# --- T11: a separate OCR for every table (E19) ---------------------------------------------------
calls = []


def fake_ocr(im, psm=None):
    """Stands in for Tesseract: one word in the middle of the first cell of the cut-out table,
    one word above the table for the rest of the page."""
    calls.append((im.shape, psm, int(im.min())))
    return [word("cell", 60, 60)] if psm else [word("body", 300, 300)]


conf11 = {"table": {"enabled": True, "style": "cells"}, "layout": {"method": "tesseract"}}
paras11, info11 = tb.read_with_tables(page9, conf11, fake_ocr)
check("T11 two OCR calls: the table with psm 6, the rest with the normal psm",
      [c[1] for c in calls] == [6, None], str(calls))
check("T11 the table is cut out", calls[0][0][0] < H / 2 and calls[1][0] == (H, W), str(calls))
check("T11 the page is read without the table", calls[1][2] > 200, str(calls[1]))
check("T11 words of the table go to its cells, body text before it", paras11 == ["body", "cell."], str(paras11))
calls.clear()
conf11["table"]["psm"] = 0
tb.read_with_tables(page9, conf11, fake_ocr)
check("T11 table.psm: 0 -> one OCR of the whole page, as before", [c[1] for c in calls] == [None], str(calls))

print()
print("ALL PASS" if not fails else f"FAILED: {fails}")
sys.exit(1 if fails else 0)
