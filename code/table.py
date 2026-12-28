"""
table.py - read tables that have ruling lines, cell by cell (WP2, extension).

Problem
    Tesseract and layout.py read a page line by line. In a table one line of the
    image crosses several cells, so the text of neighbouring cells gets mixed:
        "Network Managed / Private IP network Public Internet. type controlled by a provider."
    and the ruling lines are read as "|" (docs/nhat-ky-loi.md E15).

Idea (one step each)
 1. Find the ruling lines. Turn the dark pixels white (adaptive threshold). Keep
    only long, thin horizontal runs (opening with a wide, flat kernel) and long,
    thin vertical runs (opening with a tall, narrow kernel). Letters are short,
    so they disappear; only the lines stay.
 2. A table is a group of lines that touch each other, with at least 2 rows
    and at least one row cut into 2 or more cells.
 3. Rows: the horizontal lines inside the table. Cells: inside each row, the
    vertical lines that cross that row (so a merged cell in one row is fine).
 4. Erase the lines (paint them white; without them there is no "|"). Run Tesseract on the
    page with the tables painted white, and separately on every table, cut out, as ONE block
    of text (table.psm: 6). On the whole page Tesseract skips short words that stand alone in
    a cell ("4", "Yes"): a real page lost 18 of 45 cells (docs/nhat-ky-loi.md E19).
    table.psm: 0 = one OCR of the whole page, as before 28/12.
 5. A word whose centre is inside a cell belongs to that cell. Words outside the
    tables are ordered as before (Tesseract's order, or layout.py), in pieces
    above / between / below the tables.
 6. Speak the table row by row. The header is the first row that has the usual
    number of cells. table.style in config.yaml:
        header  header row once, then for every row: its first cell, then
                "column name: cell" for the other cells (default; the listener
                always knows which column a value belongs to)
                    "Feature, IPTV, OTT."
                    "Network type. IPTV: Managed / Private IP network controlled
                     by a provider. OTT: Public Internet."
        cells   every row: its cells one after another.

A page without a table gives None, and ocr.page_text() reads it exactly as before.
"""
import statistics
import time
from collections import Counter

import cv2
import numpy as np

END = ".!?:;"

DEFAULTS = {
    "enabled": False,
    "style": "header",        # header | cells
    "psm": 6,                 # Tesseract page mode for a table cut out of the page; 0 = whole page once
    "scale": 0.5,             # find the lines on a smaller image (faster); 1.0 = full size
    "h_len": 0.06,            # shortest horizontal line, as a part of the page width
    "v_len": 0.02,            # shortest vertical line piece, as a part of the page height
    "line_cover": 0.5,        # a horizontal line must cover this part of the table width
    "min_row": 0.008,         # lowest row, as a part of the page height
    "min_cell": 0.02,         # narrowest cell, as a part of the page width
    "min_width": 0.15,        # narrowest table, as a part of the page width
    "min_rows": 2,            # fewest rows of a table
    "max_thick": 0.0045,      # thickest line, as a part of the (small) image size, at least 7 px; thicker = filled area
}


def options(cfg):
    o = dict(DEFAULTS)
    o.update((cfg or {}).get("table", {}) or {})
    return o


# --------------------------------------------------------------------------- 1. lines
def line_masks(gray, o=None):
    """Return (horizontal, vertical) line masks (uint8 0/255) at the size of `gray`."""
    o = o or DEFAULTS
    H, W = gray.shape[:2]
    s = float(o.get("scale", 0.5))
    small = cv2.resize(gray, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) if s != 1 else gray
    h, w = small.shape
    block = max(15, (int(0.012 * max(h, w)) // 2) * 2 + 1)
    bw = cv2.adaptiveThreshold(small, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, block, 10)

    hl = max(10, int(o["h_len"] * w))
    vl = max(10, int(o["v_len"] * h))
    # Thicken across the line first (3 px), so a thin line that is slightly tilted or wavy in a
    # photo stays one long run. No thickening ALONG the line: that would glue the letters of a
    # word into one long run.
    hor = cv2.dilate(bw, np.ones((3, 1), np.uint8))
    hor = cv2.morphologyEx(hor, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (hl, 1)))
    ver = cv2.dilate(bw, np.ones((1, 3), np.uint8))
    ver = cv2.morphologyEx(ver, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_RECT, (1, vl)))
    # A ruling line is THIN. A wide dark area (a filled header cell, the dark background next to the
    # page edge, a photo) also survives the opening: remove whatever is thicker than t pixels.
    # The 3 px thickening above adds 2 px at every image size, so t must not shrink with a smaller
    # page: at long_side 2400 it was 5, and normal lines of a photo were removed (E17). Never below 7.
    t = max(7, round(o.get("max_thick", 0.0045) * max(h, w)))
    thick_h = cv2.dilate(cv2.erode(hor, np.ones((t, 1), np.uint8)), np.ones((t + 4, 3), np.uint8))
    thick_v = cv2.dilate(cv2.erode(ver, np.ones((1, t), np.uint8)), np.ones((3, t + 4), np.uint8))
    hor[thick_h > 0] = 0
    ver[thick_v > 0] = 0
    m = max(2, int(0.01 * min(h, w)))                 # the page edge (dark background) is not a table line
    for mask in (hor, ver):
        mask[:m, :] = 0
        mask[-m:, :] = 0
        mask[:, :m] = 0
        mask[:, -m:] = 0
    if s != 1:
        hor = cv2.resize(hor, (W, H), interpolation=cv2.INTER_NEAREST)
        ver = cv2.resize(ver, (W, H), interpolation=cv2.INTER_NEAREST)
    return hor, ver


def _runs(flags, max_gap=2):
    """Positions where flags is True, grouped: [(start, end)] (end inclusive)."""
    idx = np.flatnonzero(flags)
    if idx.size == 0:
        return []
    runs, start, prev = [], idx[0], idx[0]
    for i in idx[1:]:
        if i - prev > max_gap + 1:
            runs.append((int(start), int(prev)))
            start = i
        prev = i
    runs.append((int(start), int(prev)))
    return runs


def _cuts(lines, lo, hi, min_size):
    """Line positions (run centres) -> sorted borders. The table edge (lo / hi) is used only
    where no line is close to it (in a photo the outer line is a little inside the box).
    Two lines closer than min_size count as one."""
    out = []
    pos = sorted((a + b) // 2 for a, b in lines)
    if not pos or pos[0] - lo >= min_size:
        out.append(lo)
    for c in pos:
        if out and c - out[-1] < min_size:
            continue
        out.append(c)
    if hi - out[-1] >= min_size or len(out) == 1:
        out.append(hi)
    return out


# --------------------------------------------------------------------------- 2-3. tables
def find_tables(gray, o=None):
    """Return (tables, hor, ver). A table: {"box": (x0, y0, x1, y1), "rows": [[cell box, ...], ...]}."""
    o = o or DEFAULTS
    if gray.ndim == 3:
        gray = cv2.cvtColor(gray, cv2.COLOR_BGR2GRAY)
    H, W = gray.shape
    hor, ver = line_masks(gray, o)
    grid = cv2.dilate(cv2.bitwise_or(hor, ver), np.ones((7, 7), np.uint8))
    n, _, stats, _ = cv2.connectedComponentsWithStats(grid, 8)
    min_row, min_cell = max(8, int(o["min_row"] * H)), max(10, int(o["min_cell"] * W))
    tables = []
    for k in range(1, n):
        x, y, w, h, _ = stats[k]
        if w < o["min_width"] * W or h < 2 * min_row:
            continue
        x0, y0, x1, y1 = x, y, x + w, y + h
        hb = hor[y0:y1, x0:x1] > 0
        hlines = [(a + y0, b + y0) for a, b in _runs(hb.sum(axis=1) >= o["line_cover"] * w)]
        if not hlines:
            continue
        ys = _cuts(hlines, y0, y1, min_row)
        rows = []
        for ya, yb in zip(ys, ys[1:]):
            pad = max(2, (yb - ya) // 6)
            band = ver[ya + pad: yb - pad, x0:x1] > 0
            if band.shape[0] == 0:
                continue
            vlines = [r for r in _runs(band.mean(axis=0) >= 0.6, max_gap=3)
                      if r[1] - r[0] <= 0.02 * W]               # a line, not a filled area
            xs = _cuts([(a + x0, b + x0) for a, b in vlines], x0, x1, min_cell)
            rows.append([(xa, ya, xb, yb) for xa, xb in zip(xs, xs[1:])])
        if _looks_like_table(gray, rows, o):
            tables.append({"box": (int(x0), int(y0), int(x1), int(y1)), "rows": rows})
    tables.sort(key=lambda t: t["box"][1])
    return tables, hor, ver


def _looks_like_table(gray, rows, o):
    """Reject groups of lines that are not a table (page edges, a photo, a box around a paragraph):
     - at least min_rows rows, and the usual number of cells per row is >= 2 and found in
       at least half of the rows (a real table has regular columns);
     - most cells are paper inside: bright, with little ink (a photo or the background is not)."""
    if len(rows) < int(o.get("min_rows", 2)):
        return False
    usual, n_usual = Counter(len(r) for r in rows).most_common(1)[0]
    if usual < 2 or n_usual < 0.5 * len(rows):
        return False
    good = total = 0
    for row in rows:
        for x0, y0, x1, y1 in row:
            dx, dy = (x1 - x0) // 6, (y1 - y0) // 6
            inner = gray[y0 + dy: y1 - dy, x0 + dx: x1 - dx]
            if inner.size == 0:
                continue
            total += 1
            good += np.median(inner) >= 150 and (inner < 100).mean() <= 0.3
    return total > 0 and good >= 0.7 * total


def erase_lines(gray, hor, ver, tables, near=15):
    """Paint the ruling lines of the tables with paper colour, so Tesseract does not read them
    as "|". Only line pixels close to a row or cell border are painted: a letter like "I" that
    happens to look like a short line piece stays."""
    out = gray.copy() if gray.ndim == 2 else cv2.cvtColor(gray, cv2.COLOR_BGR2GRAY)
    mask = np.zeros_like(hor)
    for t in tables:
        x0, y0, x1, y1 = t["box"]
        for row in t["rows"]:
            ya, yb = row[0][1], row[0][3]
            for y in (ya, yb):                                   # row borders
                a, b = max(0, y - near), y + near + 1
                mask[a:b, x0:x1] |= hor[a:b, x0:x1]
            for cx in {c[0] for c in row} | {c[2] for c in row}:  # cell borders
                a, b = max(0, cx - near), cx + near + 1
                mask[ya:yb, a:b] |= ver[ya:yb, a:b]
    mask = cv2.dilate(mask, np.ones((5, 5), np.uint8))
    out[mask > 0] = 255
    return out


# --------------------------------------------------------------------------- 5. words -> cells
def _centre(w):
    return w["x"] + w["w"] / 2, w["y"] + w["h"] / 2


def _inside(px, py, box):
    x0, y0, x1, y1 = box
    return x0 <= px < x1 and y0 <= py < y1


def cell_text(words):
    """Words of one cell -> text: lines top to bottom, words left to right."""
    from layout import join_lines
    if not words:
        return ""
    med_h = statistics.median(w["h"] for w in words) or 1
    words = sorted(words, key=lambda w: _centre(w)[1])
    lines, cur, cur_y = [], [], None
    for w in words:
        cy = _centre(w)[1]
        if cur and abs(cy - cur_y) > 0.6 * med_h:
            lines.append(cur)
            cur = []
        cur.append(w)
        cur_y = sum(_centre(v)[1] for v in cur) / len(cur)
    lines.append(cur)
    texts = [" ".join(w["text"] for w in sorted(ln, key=lambda w: w["x"])) for ln in lines]
    return join_lines(texts)


def assign(words, tables):
    """Split words: cells[t][r][c] = list of words, rest = words outside all tables."""
    cells = [[[[] for _ in row] for row in t["rows"]] for t in tables]
    rest = []
    for w in words:
        px, py = _centre(w)
        placed = False
        for ti, t in enumerate(tables):
            if not _inside(px, py, t["box"]):
                continue
            for ri, row in enumerate(t["rows"]):
                for ci, box in enumerate(row):
                    if _inside(px, py, box):
                        cells[ti][ri][ci].append(w)
                        placed = True
                        break
                if placed:
                    break
            placed = True                       # inside the table box (maybe on a line): not body text
            break
        if not placed:
            rest.append(w)
    return cells, rest


# --------------------------------------------------------------------------- 6. speak
def _end(s):
    s = s.strip().rstrip(",").strip()
    return s if not s or s[-1] in END else s + "."


def _bare(s):
    return s.strip().rstrip(END + ",").strip()


def table_paragraphs(rows, style="header"):
    """rows: list of rows, each a list of cell texts -> list of paragraphs (one per row)."""
    rows = [r for r in rows if any(c.strip() for c in r)]
    if not rows:
        return []
    usual = Counter(len(r) for r in rows).most_common(1)[0][0]
    head_i = next(i for i, r in enumerate(rows) if len(r) == usual)
    if style != "header" or usual < 2 or len(rows) - head_i < 2:
        return [" ".join(_end(c) for c in r if c.strip()) for r in rows]
    header = rows[head_i]
    out = [" ".join(_end(c) for c in r if c.strip()) for r in rows[:head_i]]   # title rows
    out.append(", ".join(_bare(c) for c in header if c.strip()) + ".")
    for r in rows[head_i + 1:]:
        if len(r) != usual:
            out.append(" ".join(_end(c) for c in r if c.strip()))
            continue
        parts = [_end(r[0])] if r[0].strip() else []
        for h, c in zip(header[1:], r[1:]):
            if c.strip():
                parts.append(f"{_bare(h)}: {_end(c)}" if _bare(h) else _end(c))
        out.append(" ".join(parts))
    return [p for p in out if p]


def _body_paragraphs(words, img_shape, cfg):
    """Words outside the tables -> paragraphs, with the reading order chosen in layout.method."""
    if not words:
        return []
    lay = cfg.get("layout", {}) or {}
    if lay.get("method", "tesseract") == "xycut":
        from layout import order_words
        return order_words(words, img_shape, lay)[0]
    from layout import join_lines, split_items        # Tesseract's own order: block / paragraph / line ids
    paras, order = {}, []
    for w in words:
        key = (w["block"], w["par"])
        if key not in paras:
            paras[key] = {}
            order.append(key)
        paras[key].setdefault(w["line"], []).append(w["text"])
    out = []
    for k in order:
        lines = [" ".join(t) for t in paras[k].values()]
        out += [join_lines(g) for g in (split_items(lines) if lay.get("lists", True) else [lines])]
    return out


def ocr_table(clean, table, ocr_fn, psm, border=20):
    """OCR of one table, cut out of the page (lines already erased), with a white border.
    Returns its words with the boxes in page coordinates."""
    x0, y0, x1, y1 = table["box"]
    crop = cv2.copyMakeBorder(clean[y0:y1, x0:x1], border, border, border, border,
                              cv2.BORDER_CONSTANT, value=255)
    return [{**w, "x": w["x"] + x0 - border, "y": w["y"] + y0 - border} for w in ocr_fn(crop, psm)]


# --------------------------------------------------------------------------- main
def read_with_tables(img, cfg, ocr_fn):
    """img: clean page. ocr_fn(image, psm=None) -> words (ocr.ocr_words with the language already
    set; psm None = ocr.psm of config.yaml).
    Returns (None, info) when the page has no table, else (paragraphs, info)."""
    o = options(cfg)
    gray = img if img.ndim == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    t = time.perf_counter()
    tables, hor, ver = find_tables(gray, o)
    t_find = time.perf_counter() - t
    if not tables:
        return None, {"tables": 0, "t_table_s": round(t_find, 3)}
    clean = erase_lines(gray, hor, ver, tables)
    if o["psm"]:
        in_tables = [w for tb in tables for w in ocr_table(clean, tb, ocr_fn, o["psm"])]
        cells, _ = assign(in_tables, tables)
        for tb in tables:                              # the page without its tables
            x0, y0, x1, y1 = tb["box"]
            clean[y0:y1, x0:x1] = 255
        rest = ocr_fn(clean)
        words = in_tables + rest
    else:
        words = ocr_fn(clean)
        cells, rest = assign(words, tables)

    pieces = [[] for _ in range(len(tables) + 1)]      # body text before table 1, between, after
    for w in rest:
        cy = _centre(w)[1]
        k = sum(1 for tb in tables if tb["box"][1] <= cy)
        pieces[k].append(w)
    paras = []
    for k in range(len(tables) + 1):
        paras += _body_paragraphs(pieces[k], img.shape, cfg)
        if k < len(tables):
            rows = [[cell_text(c) for c in row] for row in cells[k]]
            paras += table_paragraphs(rows, o.get("style", "header"))
    confs = [w["conf"] for w in words if w["conf"] >= 0]
    info = {"tables": len(tables),
            "table_cells": sum(len(r) for tb in tables for r in tb["rows"]),
            "t_table_s": round(t_find, 3),
            "mean_conf": round(sum(confs) / len(confs), 1) if confs else 0.0}
    return paras, info


if __name__ == "__main__":
    # Try:  python code/table.py processed_out/test_clean.png        (an image that is already clean)
    #       python code/table.py captures/test.jpeg --photo          (a photo: find page + clean first)
    import sys
    import config
    from ocr import ocr_words, tessdata_dir
    cfg = config.load()
    img = cv2.imread(sys.argv[1])
    if "--photo" in sys.argv:
        from pipeline import clean_page, find_page
        page, _ = find_page(img, cfg)
        img, _ = clean_page(page if page is not None else img, cfg)
    lang = config.lang_info(cfg)["ocr"]
    oc = cfg["ocr"]
    paras, info = read_with_tables(img, cfg, lambda im, psm=None: ocr_words(
        im, lang, oc["oem"], psm or oc["psm"], tessdata_dir(cfg)))
    print(info)
    for p in paras or []:
        print("-", p)
