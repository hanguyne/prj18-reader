"""
layout.py - everything about the reading order of a page (WP2: layout ordering).

The words come from Tesseract (ocr.py); this file decides in which order, and in which pieces,
they are spoken. ocr.page_text() calls read_with_tables() and then, for a page without ruled
tables, read_page() or order_words().

    part                               what it is for                               config.yaml
    1. Columns        order_words()        our own column order (XY-cut)            layout.method: xycut
    2. Items          split_items()        lists, answers A B C D, forms            layout.lists
                      close_leaders()      contents pages: "Paper ........ 19"      layout.lists
    3. Aligned text   read_page()          tables WITHOUT lines, price lists,       layout.aligned
                                           receipts, letterheads, signatures
    4. Ruled tables   read_with_tables()   tables WITH ruling lines, cell by cell   table.*
    5. Top of a page  read_top()           the first sentences, spoken early        early.*
    6. Open book      unroll()             columns cut in the image, before the     layout.unroll
                      invert_dark()        OCR; white letters on a dark bar

Until 29/12 parts 3 and 4 were the files aligned.py and table.py.
Which kinds of page are read right: docs/giai-doan-2.md, parts A and E.
Tests: tests/test_layout.py (2), tests/test_aligned.py (3), tests/test_table.py (4).

    python code/layout.py photo.jpg             # what would be spoken
    python code/layout.py clean.png --clean     # an image that is already clean
"""
import bisect
import re
import statistics
import time
from collections import Counter

import cv2
import numpy as np


# ========================================================================================
# 1. COLUMNS: put the words in reading order
#
# How (one idea per step):
#  1. Build lines. Start from Tesseract's own lines, but cut a line in two where
#     the space between two words is much wider than a normal space: that wide
#     space is the gap between two columns.
#  2. Drop junk: lines with very low confidence and almost no letters, and the
#     page number at the top/bottom of the page ("- 3 -", "12").
#  3. Find "wide" lines (wider than 60 % of the text area): titles and the lines
#     of a 1-column page. They split the page into horizontal bands.
#  4. Inside a band, the narrow lines form columns: count how many lines cover
#     each x position; where (almost) no line passes, there is a gap between two
#     columns. Read the columns left to right, each one top to bottom.
#  5. Join lines into paragraphs (a bigger vertical gap = new paragraph) and
#     re-join words cut by a hyphen at the end of a line ("infor-" + "mation").
# ========================================================================================
PAGE_NUM = re.compile(r"^[-–—.\s]*(page|trang)?\s*\d{1,4}[-–—.\s]*$", re.I)


def _make_line(words):
    words = sorted(words, key=lambda w: w["x"])
    x0 = min(w["x"] for w in words)
    y0 = min(w["y"] for w in words)
    x1 = max(w["x"] + w["w"] for w in words)
    y1 = max(w["y"] + w["h"] for w in words)
    confs = [w["conf"] for w in words if w["conf"] >= 0]
    return {"words": words, "x0": x0, "y0": y0, "x1": x1, "y1": y1,
            "text": " ".join(w["text"] for w in words),
            "conf": sum(confs) / len(confs) if confs else 0.0}


def build_lines(words, gap_factor=1.2):
    groups = {}
    for w in words:
        groups.setdefault((w["block"], w["par"], w["line"]), []).append(w)
    hs = [w["h"] for w in words] or [1]
    med_h = statistics.median(hs)
    lines = []
    for g in groups.values():
        g.sort(key=lambda w: w["x"])
        cur = [g[0]]
        for prev, w in zip(g, g[1:]):
            if w["x"] - (prev["x"] + prev["w"]) > gap_factor * med_h:   # column gutter
                lines.append(_make_line(cur))
                cur = []
            cur.append(w)
        lines.append(_make_line(cur))
    return lines, med_h


def is_junk(line, min_conf):
    letters = sum(ch.isalnum() for ch in line["text"])
    return line["conf"] < min_conf and letters <= 3


def remove_page_number(lines, page_h, margin=0.08):
    keep, removed = [], []
    for ln in lines:
        cy = (ln["y0"] + ln["y1"]) / 2
        at_edge = cy < margin * page_h or cy > (1 - margin) * page_h
        if at_edge and PAGE_NUM.match(ln["text"]):
            removed.append(ln["text"])
        else:
            keep.append(ln)
    return keep, removed


def split_columns(lines, min_gap):
    """Group lines into columns, left to right.

    Coverage: for every x position, count how many lines pass over it. Inside a
    column the count is high; in the gap between two columns it is ~0. A title
    that runs over the gap only adds 1, so we accept a small count as a gap too.
    Each line belongs to the column where it starts (its left edge).
    """
    x_min = min(ln["x0"] for ln in lines)
    x_max = max(ln["x1"] for ln in lines)
    cov = np.zeros(x_max - x_min + 1, np.int32)
    for ln in lines:
        cov[ln["x0"] - x_min: ln["x1"] - x_min] += 1
    low = cov <= int(0.15 * cov.max())               # 0 for small bands, 1-2 for big ones
    cuts, start = [], None
    for x, is_low in enumerate(low):
        if is_low and start is None:
            start = x
        elif not is_low and start is not None:
            if start > 0 and x - start >= min_gap:     # inner gap, wide enough
                cuts.append(x_min + (start + x) // 2)
            start = None
    cols = [[] for _ in range(len(cuts) + 1)]
    for ln in lines:
        cols[bisect.bisect(cuts, ln["x0"])].append(ln)
    return [sorted(c, key=lambda ln: ln["y0"]) for c in cols if c]


def order_lines(lines, wide_ratio=0.6, col_gap_factor=0.8, med_h=20):
    """Return (lines in reading order with a 'col' id, number of columns found)."""
    if not lines:
        return [], 0
    left = min(ln["x0"] for ln in lines)
    right = max(ln["x1"] for ln in lines)
    span = max(1, right - left)
    lines = sorted(lines, key=lambda ln: ln["y0"])

    ordered, band, max_cols, col_id = [], [], 0, 0

    def flush():
        nonlocal band, max_cols, col_id
        if band:
            cols = split_columns(band, col_gap_factor * med_h)
            max_cols = max(max_cols, len(cols))
            for c in cols:
                col_id += 1
                for ln in c:
                    ln["col"] = col_id
                    ordered.append(ln)
            band = []

    for ln in lines:
        if (ln["x1"] - ln["x0"]) >= wide_ratio * span:      # wide line = band separator
            flush()
            col_id += 1
            ln["col"] = col_id
            ordered.append(ln)
            max_cols = max(max_cols, 1)
        else:
            band.append(ln)
    flush()
    return ordered, max_cols


def to_paragraphs(lines, med_h, para_gap=0.8):
    paras, cur, prev = [], [], None
    for ln in lines:
        new_para = prev is None or ln["col"] != prev["col"] and not _continues(prev, ln) \
            or (ln["col"] == prev["col"] and ln["y0"] - prev["y1"] > para_gap * med_h)
        if new_para and cur:
            paras.append(cur)
            cur = []
        cur.append(ln["text"])
        prev = ln
    if cur:
        paras.append(cur)
    return [join_lines(p) for p in paras]


def _continues(prev, ln):
    """A paragraph often continues at the top of the next column: if the previous
    line does not end a sentence, keep the same paragraph."""
    return not re.search(r"[.!?:\"')]$", prev["text"]) and ln["text"][:1].islower()


def join_lines(lines):
    out = ""
    for t in lines:
        if out.endswith("-") and t[:1].islower() and len(out) > 1 and out[-2].isalpha():
            out = out[:-1] + t                          # "infor-" + "mation"
        else:
            out = f"{out} {t}" if out else t
    return out


def order_words(words, img_shape, cfg=None):
    """Main function: words -> (paragraphs in reading order, info)."""
    cfg = cfg or {}
    page_h = img_shape[0]
    if not words:
        return [], {"columns": 0, "mean_conf": 0.0, "n_words": 0, "removed": []}
    lines, med_h = build_lines(words, cfg.get("gap_factor", 1.2))
    min_conf = cfg.get("min_line_conf", 30)
    junk = [ln["text"] for ln in lines if is_junk(ln, min_conf)]
    lines = [ln for ln in lines if not is_junk(ln, min_conf)]
    lines, removed = remove_page_number(lines, page_h)
    ordered, ncols = order_lines(lines, cfg.get("wide_ratio", 0.6),
                                 cfg.get("col_gap_factor", 0.8), med_h)
    paras = to_paragraphs(ordered, med_h, cfg.get("para_gap", 0.8))
    confs = [w["conf"] for w in words if w["conf"] >= 0]
    return paras, {"columns": ncols,
                   "mean_conf": round(sum(confs) / len(confs), 1) if confs else 0.0,
                   "n_words": len(words), "removed": removed + junk}


# ========================================================================================
# 2. ITEMS: lists, answers, contents, forms: lines that must NOT be joined into one paragraph
# ========================================================================================
BULLET = re.compile(r"^[•●○◦▪■‣·¢*«»°+–—-]\s+(?=\w)")
BULLET_AS_LETTER = re.compile(r"^[eo©]\s+(?=[A-ZÀ-ỸĐ])")          # Tesseract often reads a round bullet as e / o
NUMBER = re.compile(r"^(\(?\d{1,2}[.)]|\(?[A-Za-z][.)])\s+(?=\S)")
HEAD = re.compile(r"^(question|exercise|câu|bài)\s+\d{1,3}\s*[.:)]", re.I)
ANSWERS = re.compile(r"^[A-E][.)]\s.*\s(?:[B-F][.)]|\.)\s")          # Tesseract sometimes loses the letter: ". in sand"
LABEL = re.compile(r"^[^\W\d][^:.!?]{1,30}:\s+\S")
LEADER = re.compile(r"^(?P<title>\S.*?)(?:\s+[\d.]*|[.,]?\s*)(?:\.{4,}|…{2,}|(?:\.\s){4,}).*?\s(?P<page>\d{1,3})$")


def sheet_size(gray):
    """Long side of the sheet the image comes from: letter sizes are measured against it. An unrolled
    page (part 6) is much longer than the sheet was, but its letters are not bigger."""
    H, W = gray.shape
    return min(H, 2400) if H > 1.9 * W else max(H, W)


def close_leaders(gray, min_dots=8):
    """Contents pages and menus: "Paper and ink ........ 19". Tesseract drops the dots and the number
    with them. Erase the dots and move the number next to its title -> (image, number of such lines).
    A dotted line without a short number after it (a blank to fill in) stays as it is."""
    h, w = gray.shape
    _, bw = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    st = cv2.connectedComponentsWithStats(bw)[2][1:]
    big = max(4, int(0.006 * min(h, sheet_size(gray))))                            # a dot is smaller than this (14 px of 2400)
    dots = st[(st[:, 2] <= big) & (st[:, 3] <= big) & (st[:, 2] >= 2) & (st[:, 3] >= 2)]
    if len(dots) < min_dots:
        return gray, 0
    dots = dots[dots[:, 0].argsort()]
    runs = []                                               # dots side by side on one line
    for x, y, dw, dh, _ in dots:
        y += dh                                             # bottom of the dot = the text line
        for r in reversed(runs):
            if abs(r["y"] - y) <= big // 2 and 0 < x - r["x1"] <= 3 * big:
                r["x1"], r["y"], r["n"] = x + dw, y, r["n"] + 1
                r["at"].append(x)
                break
        else:
            runs.append({"x0": x, "x1": x + dw, "y": y, "n": 1, "at": [x]})
    out, found = gray, 0
    for r in runs:
        if r["n"] < min_dots or r["x1"] - r["x0"] < 0.08 * w:
            continue
        x0, x1 = int(r["x0"]) - 3, int(r["x1"]) + 3
        top, bottom = max(0, int(r["y"]) - 3 * big), min(h, int(r["y"]) + big)
        step = np.diff(r["at"])                             # printed dots: same distance, nothing above them;
        even = np.abs(step - np.median(step)) <= 0.25 * np.median(step) + 1    # specks in a dark photo: not
        above = bw[top:max(top + 1, int(r["y"]) - big), x0:x1]
        if even.mean() < 0.8 or (above > 0).any(axis=0).mean() > 0.03:
            continue
        ink = np.flatnonzero(bw[top:bottom, x1:].any(axis=0))
        if not len(ink) or not bw[top:bottom, max(0, x0 - 8 * big):x0].any():
            continue
        after = ink[:np.flatnonzero(np.diff(ink) > 2 * big)[0] + 1] if (np.diff(ink) > 2 * big).any() else ink
        if after[0] > 6 * big or after[-1] - after[0] > 0.06 * w:
            continue                                        # what follows is not a short number
        a, b = x1 + int(after[0]) - 2, min(w, x1 + int(after[-1]) + 3)
        if out is gray:
            out = gray.copy()
        number, paper = gray[top:bottom, a:b].copy(), int(np.median(gray[top:bottom, x0:b]))
        out[top:bottom, x0:b] = paper
        at = x0 + big
        out[top:bottom, at:at + b - a] = number[:, :max(0, w - at)]
        found += 1
    return out, found


TITLE_PAGE = re.compile(r"^(?P<title>.*[^\W\d].*?)[\s.,]+(?P<page>\d{1,3})$")


def split_items(lines, leaders=False):
    """The printed lines of one paragraph -> list of groups of lines, one group per spoken item.

    Normal text gives one group (the lines are joined as always). More groups only for
      a list           lines that start with a bullet, 1.  a)  Question 1.  (the first line, or two lines)
      answers          "A. ... B. ... C. ..." on one line -> one item per answer
      contents, menu   "Paper and ink ........ 19"        -> "Paper and ink, 19"
      a form           most lines are "Name: ..."
    leaders: close_leaders() found such lines, their dots are gone ("Paper and ink 19").
    """
    lines = [" ".join(ln.split()) for ln in lines]
    lines = [ln for ln in lines if ln]
    parts = _leaders_apart(lines, leaders)
    if len(parts) > 1 or (parts and parts[0][0]):
        return [g for is_leader, ls in parts for g in ([ls] if is_leader else split_items(ls))]

    letter = sum(bool(BULLET_AS_LETTER.match(ln)) for ln in lines) >= 2

    def starts(ln):
        return bool(BULLET.match(ln) or NUMBER.match(ln) or HEAD.match(ln) or (letter and BULLET_AS_LETTER.match(ln)))
    marks = [starts(ln) for ln in lines]
    labels = [bool(LABEL.match(ln)) for ln in lines]
    if len(lines) >= 2 and sum(labels) >= max(2, 0.6 * len(lines)):
        marks = [a or b for a, b in zip(marks, labels)]
    elif not (marks and (marks[0] or sum(marks) >= 2)):
        return [lines] if lines else []
    groups = []
    for ln, new in zip(lines, marks):
        ln = BULLET.sub("", ln)
        if letter:
            ln = BULLET_AS_LETTER.sub("", ln)
        if new and ANSWERS.match(ln):
            for a in re.split(r"\s+(?=(?:[B-F][.)]|\.)\s)", ln):
                if a.startswith(". "):                    # the letter after the one before it
                    a = chr(ord(groups[-1][0][0]) + 1) + a
                groups.append([a])
        elif new or not groups:
            groups.append([ln])
        else:
            groups[-1].append(ln)
    return groups


def _leaders_apart(lines, leaders=False):
    """[is_leader, lines]: a line with dot leaders is an item of its own, the lines between stay together."""
    parts = []
    for ln in lines:
        m = LEADER.match(ln) or (leaders and TITLE_PAGE.match(ln))
        if m:
            parts.append([True, [f"{m['title']}, {m['page']}"]])
        elif parts and not parts[-1][0]:
            parts[-1][1].append(ln)
        else:
            parts.append([False, [ln]])
    return parts


# ========================================================================================
# 3. ALIGNED TEXT: tables without ruling lines, price lists, receipts, letterheads, signatures
#
# Tesseract reads such a page line by line, straight across the wide spaces. Here the lines are
# cut again at the wide spaces, and lines below each other whose pieces stand in the same columns
# form a group:
#
#     3 columns or more          a table        -> "Printing. Monday: 10:00. Friday: 11:00."
#     2 columns, left-aligned    a price list   -> "Black coffee, 25.000."
#     2 columns, centred, or
#     only 2-3 lines             side by side   -> the whole left block, then the right block
#
# Tesseract often cuts such a table into vertical columns by itself and can even drop the column with
# the prices. So find_regions() first looks for them in the image (3 rows or more of short pieces in
# the same columns); each region is cut out and read separately as one block (psm 6), like the tables
# with ruling lines in part 4.
#
# Normal text never comes here: columns of a newspaper are different blocks for Tesseract, so
# their lines have no wide space inside. Everything else goes to split_items().
# ========================================================================================
WIDE = 1.6                      # a space wider than this x letter height separates two pieces


def _pieces(words, h):
    """One printed line -> pieces {x0, x1, text} between wide spaces."""
    words = sorted(words, key=lambda w: w["x"])
    out = [[words[0]]]
    for a, b in zip(words, words[1:]):
        if b["x"] - a["x"] - a["w"] > WIDE * h:
            out.append([])
        out[-1].append(b)
    return [{"x0": p[0]["x"], "x1": max(w["x"] + w["w"] for w in p), "text": " ".join(w["text"] for w in p)}
            for p in out]


def _tess_lines(words):
    """Tesseract's lines in its reading order: {par, y0, y1, h, pieces, text}."""
    groups, order = {}, []
    for w in words:
        k = (w["block"], w["par"], w["line"])
        if k not in groups:
            groups[k] = []
            order.append(k)
        groups[k].append(w)
    page_h = statistics.median(w["h"] for w in words) if words else 1
    out = []
    for k in order:
        ws = groups[k]
        h = max(statistics.median(w["h"] for w in ws), 0.7 * page_h)
        out.append({"par": k[:2], "y0": min(w["y"] for w in ws), "y1": max(w["y"] + w["h"] for w in ws), "h": h,
                    "pieces": _pieces(ws, h), "text": " ".join(w["text"] for w in ws)})
    return out


def _columns(rows, gap):
    """x ranges covered by the pieces of all rows, merged when they overlap: the columns."""
    spans = sorted((p["x0"], p["x1"]) for r in rows for p in r["pieces"])
    cols = [list(spans[0])]
    for a, b in spans[1:]:
        if a < cols[-1][1] + gap:
            cols[-1][1] = max(cols[-1][1], b)
        else:
            cols.append([a, b])
    return cols


def _group(lines, i):
    """The longest group of aligned lines that starts at line i -> (rows, columns) or None."""
    best, need = None, len(lines[i]["pieces"])
    if need < 2:
        return None
    rows = [lines[i]]
    for ln in lines[i + 1:] + [None]:
        cols = _columns(rows, 0.5 * rows[0]["h"])
        # every row must keep its pieces apart: as many columns as the fullest row has pieces
        if len(cols) < max(len(r["pieces"]) for r in rows):
            break
        if len(rows) >= 2 and len(cols) >= 2:
            best = (list(rows), cols)
        if ln is None or len(ln["pieces"]) < 2 or not 0 < ln["y0"] - rows[-1]["y0"] < \
                (9 if len(ln["pieces"]) == len(rows[-1]["pieces"]) == 2 else 5) * rows[-1]["h"]:   # room to sign
            break
        rows.append(ln)
    return best


def _cells(row, cols):
    cells = [""] * len(cols)
    for p in row["pieces"]:
        c = next(k for k, (a, b) in enumerate(cols) if a <= p["x0"] <= b)
        cells[c] = f"{cells[c]} {p['text']}".strip()
    return cells


def _side_by_side(rows, cols):
    """Two blocks to read one after the other, not two columns of a table?"""
    if len(cols) != 2 or any(NUMBER.match(p["text"]) for r in rows for p in r["pieces"]):
        return False                                    # "A. ...   B. ..." is read across
    right = [r["pieces"][-1] for r in rows]
    left = [r["pieces"][0] for r in rows]
    if any(p["text"].endswith(":") for p in left):      # "Name:     Peter"
        return False
    if sum(not re.search(r"[^\W\d]{2}", p["text"]) for p in right) >= 0.5 * len(right):
        return False                                    # prices, times
    if len(rows) <= 2:
        return True

    def spread(ps, f):
        return max(map(f, ps)) - min(map(f, ps))
    h = rows[0]["h"]
    centre = [spread(ps, lambda p: (p["x0"] + p["x1"]) / 2) for ps in (left, right)]
    start = [spread(ps, lambda p: p["x0"]) for ps in (left, right)]
    return len(rows) <= 6 and max(centre) < h and max(start) > max(centre)


def _is_header(cells):
    """The first row names the columns: no digits in it, except in the first cell."""
    return all(c and not re.search(r"\d", c) for c in cells[1:])


def _stop(s):
    return s if s[-1:] in ".!?:" else s + "."


def _speak(rows, cols, style):
    cells = [_cells(r, cols) for r in rows]
    if _side_by_side(rows, cols):
        return [join_lines([_stop(c[k]) for c in cells if c[k]]) for k in (0, 1)]
    if len(cols) >= 3 and _is_header(cells[0]) and style == "header":
        return table_paragraphs(cells, "header")
    out = []
    for c in cells:
        c = [x for x in c if x]
        out.append(_stop(c[0] + "".join((" " if a.endswith(":") else ", ") + b for a, b in zip(c, c[1:]))))
    return out


def paragraphs(words, cfg, leaders=False):
    """Words of Tesseract -> list of paragraphs / items, in Tesseract's reading order."""
    if not words:
        return []
    lines = _tess_lines(words)
    style = (cfg.get("table") or {}).get("style", "header")
    out, normal, i = [], [], 0

    def flush():
        for k, ln in enumerate(normal):                 # lines of one paragraph together
            if k == 0 or ln["par"] != normal[k - 1]["par"]:
                pars.append([])
            pars[-1].append(ln["text"])
        for p in pars:
            out.extend(" ".join(g) for g in split_items(p, leaders))
        pars.clear()
        normal.clear()
    pars = []
    while i < len(lines):
        g = _group(lines, i)
        if g and (len(g[1]) == 2 or len(g[0]) >= 3) and not all(NUMBER.match(r["text"]) for r in g[0]):
            flush()
            out += _speak(*g, style)
            i += len(g[0])
        else:
            normal.append(lines[i])
            i += 1
    flush()
    return out


# find the regions in the image
def _image_lines(gray):
    """Rows of ink pieces, top to bottom: like _tess_lines(), but from the image, without text."""
    bw = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 51, 25)
    st = cv2.connectedComponentsWithStats(bw)[2][1:]
    size = sheet_size(gray)
    letters = st[(st[:, 3] >= 0.004 * size) & (st[:, 3] < 0.06 * size) & (st[:, 2] < 4 * st[:, 3])]
    if len(letters) < 20:
        return []
    h = float(np.percentile(letters[:, 3], 60))              # between a small and a capital letter
    joined = cv2.morphologyEx(bw, cv2.MORPH_CLOSE, np.ones((1, int(WIDE * h) | 1), np.uint8))
    joined = cv2.morphologyEx(joined, cv2.MORPH_CLOSE, np.ones((max(3, int(0.3 * h)) | 1, 1), np.uint8))
    boxes = [b for b in cv2.connectedComponentsWithStats(joined)[2][1:].tolist()
             if b[3] >= 0.6 * h and b[2] >= 0.3 * h]
    rows = []
    for x, y, w, bh, _ in sorted(boxes, key=lambda b: b[1] + b[3] / 2):
        cy = y + bh / 2
        if rows and abs(cy - rows[-1]["cy"]) < 0.6 * h:
            r = rows[-1]
        else:
            r = {"cy": cy, "y0": y, "y1": y + bh, "h": h, "pieces": []}
            rows.append(r)
        r["y0"], r["y1"] = min(r["y0"], y), max(r["y1"], y + bh)
        r["pieces"].append({"x0": x, "x1": x + w})
    for r in rows:
        r["pieces"].sort(key=lambda p: p["x0"])
    return rows


def find_regions(gray, min_rows=3):
    """[{"box": (x0, y0, x1, y1), "rows", "cols"}] of the tables without ruling lines. Columns of normal text are not
    taken: their pieces are long. Here every column after the first must be short (a price, a time,
    one or two words)."""
    rows, out, i = _image_lines(gray), [], 0
    while i < len(rows):
        g = _group(rows, i)
        if g is None or len(g[0]) < min_rows:
            i += 1
            continue
        rs, cols = g
        h = rs[0]["h"]
        width = [statistics.median([p["x1"] - p["x0"] for r in rs for p in r["pieces"] if a <= p["x0"] <= b])
                 for a, b in cols]
        flat = all(0.7 * h < r["y1"] - r["y0"] < 2.6 * h for r in rs) \
            and all(b["cy"] - a["cy"] > 1.2 * h for a, b in zip(rs, rs[1:]))      # lines of print, not specks
        longest = max(p["x1"] - p["x0"] for r in rs for p in r["pieces"])        # a line of normal text
        full = sum(len(r["pieces"]) for r in rs) >= 0.6 * len(rs) * len(cols)       # most cells are there
        if flat and full and longest < 28 * h and width[0] < 25 * h and max(width[1:]) < 11 * h:
            above = rows[i - 1] if i else None               # column names that stand closer than the columns
            if (above and len(cols) >= 3 and len(above["pieces"]) >= 2 and rs[0]["cy"] - above["cy"] < 4 * h
                    and 0.7 * h < above["y1"] - above["y0"] < 2.6 * h):
                rs = [{**above, "pieces": [{"x0": a, "x1": b} for a, b in cols]}] + rs
            pad = int(0.5 * h)
            out.append({"rows": rs, "cols": cols, "box": (
                max(0, cols[0][0] - pad), max(0, rs[0]["y0"] - pad),
                min(gray.shape[1], cols[-1][1] + pad), min(gray.shape[0], rs[-1]["y1"] + pad))})
        i += len(rs)
    return out


def _fill(region, words):
    """Put the words of a region into the ink pieces found in the image (nearest row, then nearest piece)."""
    for r in region["rows"]:
        for p in r["pieces"]:
            p["words"] = []
    for w in words:
        cx, cy = w["x"] + w["w"] / 2, w["y"] + w["h"] / 2
        r = min(region["rows"], key=lambda r: abs(r["cy"] - cy))
        p = min(r["pieces"], key=lambda p: max(p["x0"] - cx, cx - p["x1"], 0))
        p["words"].append(w)
    rows = []
    for r in region["rows"]:
        ps = [{**p, "text": " ".join(w["text"] for w in sorted(p["words"], key=lambda w: w["x"]))}
              for p in r["pieces"] if p["words"]]
        if ps:
            rows.append({**r, "pieces": ps})
    return rows


def read_page(gray, cfg, ocr_fn, leaders=False):
    """The whole page -> (paragraphs, number of regions). ocr_fn(image, psm=None) -> words."""
    regions = find_regions(gray)
    if not regions:
        return paragraphs(ocr_fn(gray), cfg, leaders), 0
    style = (cfg.get("table") or {}).get("style", "header")
    page, inside, pad = gray.copy(), [], 20
    for reg in regions:
        x0, y0, x1, y1 = reg["box"]
        paper = int(np.percentile(gray[y0:y1, x0:x1], 90))
        crop = cv2.copyMakeBorder(gray[y0:y1, x0:x1], pad, pad, pad, pad, cv2.BORDER_CONSTANT, value=paper)
        words = [{**w, "x": w["x"] + x0 - pad, "y": w["y"] + y0 - pad} for w in ocr_fn(crop, 6)]
        confs = [w["conf"] for w in words if w["conf"] >= 0]
        if not confs or statistics.mean(confs) < 60:         # specks, a pattern: not a table
            inside.append(None)
            continue
        inside.append(_fill(reg, words))
        page[y0:y1, x0:x1] = paper
    regions = [r for r, rows in zip(regions, inside) if rows is not None]
    inside = [rows for rows in inside if rows is not None]
    if not regions:
        return paragraphs(ocr_fn(gray), cfg, leaders), 0
    # Few lines left (a menu, a receipt): automatic page layout drops them, so read them as one block.
    left = [r for r in _image_lines(page) if r["y1"] - r["y0"] < 2.6 * r["h"]]
    few = len(left) <= 10 and all(len(r["pieces"]) == 1 for r in left)
    pieces = [[] for _ in range(len(regions) + 1)]            # text before region 1, between, after
    for w in ocr_fn(page, 6 if few else None):
        pieces[sum(r["box"][1] <= w["y"] + w["h"] / 2 for r in regions)].append(w)
    out = paragraphs(pieces[0], cfg, leaders)
    for reg, rows, rest in zip(regions, inside, pieces[1:]):
        if rows:
            out += _speak(rows, reg["cols"], style)
        out += paragraphs(rest, cfg, leaders)
    return out, len(regions)


# ========================================================================================
# 4. RULED TABLES: read cell by cell
#
# Problem
#     Tesseract and order_words() read a page line by line. In a table one line of the
#     image crosses several cells, so the text of neighbouring cells gets mixed:
#         "Network Managed / Private IP network Public Internet. type controlled by a provider."
#     and the ruling lines are read as "|" (docs/nhat-ky-loi.md E15).
#
# Idea (one step each)
#  1. Find the ruling lines. Turn the dark pixels white (adaptive threshold). Keep
#     only long, thin horizontal runs (opening with a wide, flat kernel) and long,
#     thin vertical runs (opening with a tall, narrow kernel). Letters are short,
#     so they disappear; only the lines stay.
#  2. A table is a group of lines that touch each other, with at least 2 rows
#     and at least one row cut into 2 or more cells.
#  3. Rows: the horizontal lines inside the table. Cells: inside each row, the
#     vertical lines that cross that row (so a merged cell in one row is fine).
#  4. Erase the lines (paint them white; without them there is no "|"). Run Tesseract on the
#     page with the tables painted white, and separately on every table, cut out, as ONE block
#     of text (table.psm: 6). On the whole page Tesseract skips short words that stand alone in
#     a cell ("4", "Yes"): a real page lost 18 of 45 cells (docs/nhat-ky-loi.md E19).
#     table.psm: 0 = one OCR of the whole page, as before 28/12.
#  5. A word whose centre is inside a cell belongs to that cell. Words outside the
#     tables are ordered as before (Tesseract's order, or order_words()), in pieces
#     above / between / below the tables.
#  6. Speak the table row by row. The header is the first row that has the usual
#     number of cells. table.style in config.yaml:
#         header  header row once, then for every row: its first cell, then
#                 "column name: cell" for the other cells (default; the listener
#                 always knows which column a value belongs to)
#                     "Feature, IPTV, OTT."
#                     "Network type. IPTV: Managed / Private IP network controlled
#                      by a provider. OTT: Public Internet."
#         cells   every row: its cells one after another.
#
# A page without a table gives None, and ocr.page_text() reads it exactly as before.
# ========================================================================================
END = ".!?:;"

TABLE_DEFAULTS = {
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


def table_options(cfg):
    o = dict(TABLE_DEFAULTS)
    o.update((cfg or {}).get("table", {}) or {})
    return o


# step 1: lines
def line_masks(gray, o=None):
    """Return (horizontal, vertical) line masks (uint8 0/255) at the size of `gray`."""
    o = o or TABLE_DEFAULTS
    H, W = gray.shape[:2]
    s = float(o.get("scale", 0.5))
    small = cv2.resize(gray, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) if s != 1 else gray
    h, w = small.shape
    if h > 1.9 * w:                                   # an unrolled page (part 6): sizes of the sheet it was
        h = min(h, int(2400 * s))
        w = max(w, int(0.7 * h))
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


# 2-3. tables
def find_tables(gray, o=None):
    """Return (tables, hor, ver). A table: {"box": (x0, y0, x1, y1), "rows": [[cell box, ...], ...]}."""
    o = o or TABLE_DEFAULTS
    if gray.ndim == 3:
        gray = cv2.cvtColor(gray, cv2.COLOR_BGR2GRAY)
    H, W = gray.shape
    hor, ver = line_masks(gray, o)
    if H > 1.9 * W:                                   # an unrolled page (part 6): sizes of the sheet it was
        H = min(H, 2400)
        W = max(W, int(0.7 * H))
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
            if len(xs) > 3 and xs[-1] - xs[-2] < 0.04 * W:       # a sliver at the edge is not a column
                xs.pop(-2)
            if len(xs) > 3 and xs[1] - xs[0] < 0.04 * W:
                xs.pop(1)
            rows.append([(xa, ya, xb, yb) for xa, xb in zip(xs, xs[1:])])
        rows = _follow_lines(hor, _faint_borders(gray, rows))
        if _looks_like_table(gray, rows, o):
            tables.append({"box": (int(x0), int(y0), int(x1), int(y1)), "rows": rows})
    tables.sort(key=lambda t: t["box"][1])
    return tables, hor, ver


def _faint_borders(gray, rows):
    """A row where a vertical line was too faint has fewer cells than the others: cut its cell at the
    border of the other rows, when nothing is printed there and there is text on both sides."""
    if len(rows) < 3:
        return rows
    usual, n = Counter(len(r) for r in rows).most_common(1)[0]
    if usual < 3 or n < 2:
        return rows
    model = next(r for r in rows if len(r) == usual)
    r = max(4, gray.shape[1] // 200)
    out = []
    for row in rows:
        if 2 <= len(row) < usual:
            for x in [c[0] for c in model[1:]]:
                k = next((k for k, c in enumerate(row) if c[0] + 5 * r < x < c[2] - 5 * r), None)
                if k is None:
                    continue
                xa, ya, xb, yb = row[k]
                p = (yb - ya) // 5
                dark = gray[ya + p:yb - p, xa + 2 * r:xb - 2 * r] < 130
                at = x - xa - 2 * r
                if dark.size and not dark[:, max(0, at - r):at + r].any() and dark[:, :at].any() and dark[:, at:].any():
                    row = row[:k] + [(xa, ya, x, yb), (x, ya, xb, yb)] + row[k + 1:]
        out.append(row)
    return out


def _follow_lines(hor, rows):
    """On curved paper (a book) a ruling line is higher at one end than at the other: give every
    cell the height of the line in its own column instead of one height for the whole row."""
    if not rows:
        return rows
    borders = [r[0][1] for r in rows if r] + [rows[-1][0][3]] if rows[-1] else []
    if len(borders) != len(rows) + 1:
        return rows
    gaps = [b - a for a, b in zip(borders, borders[1:])]

    def local(k, xa, xb):
        y = borders[k]
        up = int(0.45 * gaps[k - 1]) if k else int(0.45 * gaps[0])
        down = int(0.45 * gaps[k]) if k < len(gaps) else int(0.45 * gaps[-1])
        reach = int(0.04 * hor.shape[1])
        a, b = max(0, y - min(up, reach)), y + min(down, reach) + 1
        ys = np.where(hor[a:b, xa:xb] > 0)[0]
        return a + int(np.median(ys)) if len(ys) >= 0.4 * (xb - xa) else y
    return [[(xa, local(k, xa, xb), xb, local(k + 1, xa, xb)) for xa, _, xb, _ in row] for k, row in enumerate(rows)]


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
            ya, yb = min(c[1] for c in row), max(c[3] for c in row)
            for xa, c0, xb, c1 in row:                           # row borders (in every column: curved paper)
                xa, xb = max(x0, xa - near), min(x1, xb + near)
                for y in (c0, c1):
                    a, b = max(0, y - near), y + near + 1
                    mask[a:b, xa:xb] |= hor[a:b, xa:xb]
            for cx in {c[0] for c in row} | {c[2] for c in row}:  # cell borders
                a, b = max(0, cx - near), cx + near + 1
                mask[ya:yb, a:b] |= ver[ya:yb, a:b]
    mask = cv2.dilate(mask, np.ones((5, 5), np.uint8))
    out[mask > 0] = 255
    return out


# step 5: words -> cells
def _centre(w):
    return w["x"] + w["w"] / 2, w["y"] + w["h"] / 2


def _inside(px, py, box):
    x0, y0, x1, y1 = box
    return x0 <= px < x1 and y0 <= py < y1


def cell_text(words):
    """Words of one cell -> text: lines top to bottom, words left to right."""
    if len(words) > 1:                                       # rests of ruling lines
        words = [w for w in words if not re.fullmatch(r"[|_—–=“”\"'`.,:;¬~\[\]]+", w["text"])]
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


# step 6: speak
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
        return order_words(words, img_shape, lay)[0]
    if lay.get("lists", True) and lay.get("aligned", True):
        return paragraphs(words, cfg)
    # Tesseract's own order: block / paragraph / line ids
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


# main
def read_with_tables(img, cfg, ocr_fn):
    """img: clean page. ocr_fn(image, psm=None) -> words (ocr.ocr_words with the language already
    set; psm None = ocr.psm of config.yaml).
    Returns (None, info) when the page has no table, else (paragraphs, info)."""
    o = table_options(cfg)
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


# ============================================================================================
# 5. THE TOP OF THE PAGE, read early so that the voice starts sooner (docs/giai-doan-2.md D2)
# ============================================================================================
def read_top(gray, cfg, ocr_fn, part=0.35):
    """Read only the top of the clean page -> (text, its words), or (None, words) when the top must
    not be spoken before the whole page is known:
      * layout.method: xycut, or the top holds a table / aligned text (its end is not visible yet)
      * no text there
    The text stops before the first line that touches the cut: that line, and everything
    Tesseract read after it (the next column), may continue below."""
    lay = cfg.get("layout") or {}
    if lay.get("method", "tesseract") == "xycut":
        return None, []
    h = gray.shape[0]
    w = gray.shape[1]
    if w > h:                                        # printed landscape: lower page, as much text as always
        part = min(0.6, part * w / h)
    top = gray[:int(part * h)]
    o = table_options(cfg)
    if o["enabled"]:
        # sizes in TABLE_DEFAULTS are parts of the page: look at the top on a page of full height
        sheet = np.full_like(gray, 255)
        sheet[:len(top)] = top
        if find_tables(sheet, o)[0]:
            return None, []
    n = 0
    if lay.get("lists", True):
        if lay.get("aligned", True) and find_regions(top, min_rows=2):
            return None, []
        top, n = close_leaders(top)
    words = ocr_fn(top)
    if not words:
        return None, []
    limit = len(top) - 1.5 * statistics.median(w["h"] for w in words)
    keep, cut = [], set()
    for w in words:
        if w["y"] + w["h"] > limit:
            cut.add((w["block"], w["par"], w["line"]))
    for w in words:
        if (w["block"], w["par"], w["line"]) in cut:
            break
        keep.append(w)
    if not keep:
        return None, words
    paras = paragraphs(keep, cfg, n > 0)
    return "\n".join(paras), keep


# ============================================================================================
# 6. COLUMNS IN THE IMAGE: one long column before the OCR (books, narrow gutters, curved paper)
# ============================================================================================
# Tesseract finds the columns of a flat page well. It fails when the gutter is narrow and the paper
# is curved, e.g. an open book: two pages with two columns each (docs/nhat-ky-loi.md E24). Then it
# reads straight across the gutter. So the columns are cut here, in the image:
#   1. A gutter is a white path from top to bottom that may bend with the paper but not jump
#      (dynamic programming: for every pixel the longest white path from above that has text on
#      both sides).
#   2. The best path cuts the page: what is above it, left, right, below it. Again in every part.
#   3. The parts are put below each other in reading order, each one straightened by itself.
# A page with one column has no such path and is returned unchanged.
def _white_path(ink, ink_core, blocks, h):
    """The best white path in `ink` (bool, rows x columns; ink_core: without the closed word spaces) -> (first row, columns per row) or None."""
    H, W = ink.shape
    k = max(1, int(0.8 * h))
    near = cv2.dilate(blocks.astype(np.uint8), np.ones((2 * k + 1, 1), np.uint8)) > 0
    left = np.maximum.accumulate(near, axis=1)
    right = np.maximum.accumulate(near[:, ::-1], axis=1)[:, ::-1]
    d = cv2.distanceTransform(np.where(ink, 0, 255).astype(np.uint8), cv2.DIST_L1, 3)
    gain = (left & right) * (1.0 + 0.3 * np.minimum(d / h, 1.0))         # the middle of the gutter is best
    # Between two words the path may pass too (a line that nearly fills the gutter), but it costs:
    # a gutter pays for a few such lines, a row of word spaces inside a column never does.
    # White without text on both sides (one column is longer) adds almost nothing, but it adds: so the
    # path goes on to the end of the white.
    gain = np.where(ink, -2.0, np.maximum(gain, 0.02)).astype(np.float32)
    free = ~cv2.dilate(blocks.astype(np.uint8) | ink_core.astype(np.uint8), np.ones((1, 5), np.uint8)).astype(bool)
    S = np.zeros((H, W), np.float32)
    from_ = np.zeros((H, W), np.int8)
    prev = np.zeros(W, np.float32)
    for y in range(H):
        if y % 4 == 0:                                       # at most 1 column aside every 4 rows
            a = np.concatenate(([-1.0], prev[:-1]))
            b = np.concatenate((prev[1:], [-1.0]))
            best = np.maximum(np.maximum(prev, a), b)
            from_[y] = np.where(best == prev, 0, np.where(best == a, -1, 1))
            prev = best
        prev = np.where(free[y], np.maximum(np.maximum(prev, 0) + gain[y], 0), 0).astype(np.float32)
        S[y] = prev
    y1, x = np.unravel_index(int(S.argmax()), S.shape)
    xs, y = [], y1
    while y >= 0 and S[y, x] > 0:
        xs.append(x)
        x = int(np.clip(x + int(from_[y, x]), 0, W - 1))
        y -= 1
    xs.reverse()
    y0 = y + 1
    xs = np.array(xs)
    rows = np.arange(y0, y1 + 1)
    both = left[rows, xs] & right[rows, xs] & ~ink[rows, xs]
    return (y0, xs) if both.sum() >= 14 * h else None        # about 10 lines side by side


def _text_width(m):
    """Width of the text in a mask: from the 5 % to the 95 % point of its ink."""
    p = np.cumsum(m.sum(axis=0))
    return 0 if p[-1] < 100 else int(np.searchsorted(p, 0.95 * p[-1]) - np.searchsorted(p, 0.05 * p[-1]))


def find_columns(gray):
    """Masks (small image) of the parts of the page in reading order, or [] for one column."""
    k = min(1.0, 1200.0 / max(gray.shape))                   # find the gutters in a small image
    g = cv2.resize(gray, None, fx=k, fy=k, interpolation=cv2.INTER_AREA) if k < 1 else gray
    bw, st, letter, h = _ink(g)
    if letter.sum() < 100:
        return []
    # shadows at the edge or in the fold of a book and lines between columns do not stop a gutter
    edge = ((st[:, 0] <= 1) | (st[:, 1] <= 1) | (st[:, 0] + st[:, 2] >= g.shape[1] - 1)
            | (st[:, 1] + st[:, 3] >= g.shape[0] - 1)) & (st[:, 3] > 3 * h)
    solid = (((bw > 0) & ~(edge | ((st[:, 3] > 10 * h) & (st[:, 2] < 2 * h)))[bw]) * 255).astype(np.uint8)
    for r in find_regions(g):                                # aligned text is one block, no gutter in it
        x0, y0, x1, y1 = r["box"]
        solid[y0:y1, x0:x1] = 255
    s = 10.0 / h                                             # letters 10 px high
    size = (max(1, int(g.shape[1] * s)), max(1, int(g.shape[0] * s)))
    small = cv2.resize(solid, size, interpolation=cv2.INTER_AREA) > 40
    # what counts as text beside a gutter: letters, not the dark edge of the paper or a picture
    text = cv2.resize((letter[bw] * 255).astype(np.uint8), size, interpolation=cv2.INTER_AREA) > 40
    # only letters that stand in a line with others: specks in the margin are no column
    n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(small.astype(np.uint8), np.ones((1, 11), np.uint8)))
    _, _, ls, at = cv2.connectedComponentsWithStats(text.astype(np.uint8))
    at = at[1:][ls[1:, 3] >= 5].astype(int)
    letters = np.bincount(lab[at[:, 1], at[:, 0]], minlength=n)
    good = (st[:, 2] >= 4.5 * 10) & ((letters >= 3) | (st[:, 3] > 3 * 10))      # a word, or a table / picture
    good[0] = False
    small &= good[lab]
    text &= good[lab]
    ink = cv2.dilate(small.astype(np.uint8), np.ones((1, 11), np.uint8))             # word spaces closed
    ink = cv2.morphologyEx(ink, cv2.MORPH_OPEN, np.ones((6, 1), np.uint8)) > 0        # flat specks stop nothing
    core = small & ink
    H, W = small.shape
    parts = []

    def cut(mask, depth):
        """mask: the area (bool, small image) of this part."""
        ys, xs = np.where(small & mask)
        if len(ys) == 0:
            return
        a, b, c, d = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        words = text & mask
        for _ in range(4 if depth < 8 and d - c >= 16 * 10 and b - a >= 9 * 10 else 0):
            path = _white_path((ink & mask)[a:b, c:d], (core & mask)[a:b, c:d], words[a:b, c:d], 10)
            if path is None:
                break
            y0, px = path[0] + a, path[1] + c
            rows = np.arange(y0, y0 + len(px))
            side, band = np.zeros_like(mask), np.zeros_like(mask)
            side[rows] = np.arange(W)[None, :] < px[:, None]
            band[rows] = True
            lm, rm = mask & side, mask & band & ~side
            wide = [_text_width(words & m) for m in (lm, rm)]
            if min(wide) >= 8 * 10:                          # both sides look like columns of text
                over, under = mask.copy(), mask.copy()
                over[y0:] = False
                under[:y0 + len(px)] = False
                # what stands above or below one column only (the other one is shorter) belongs to it
                for m, x in ((over, px[0]), (under, px[-1])):
                    yy, xx = np.where(text & m)
                    if len(yy) == 0:                         # nothing, or one short word: by its side
                        west = np.zeros_like(mask)
                        west[:, :max(0, x)] = True
                        lm, rm, m[:] = lm | (m & west), rm | (m & ~west), False
                    else:
                        if np.percentile(xx, 97) <= x + 5:
                            lm, m[:] = lm | m, False
                        elif np.percentile(xx, 3) >= x - 5:
                            rm, m[:] = rm | m, False
                for m in (over, lm, rm, under):
                    cut(m, depth + 1)
                return
            words = words & ~(lm if wide[0] < wide[1] else rm)     # marks at the edge: look for another path
        parts.append(mask)
    cut(np.ones((H, W), bool), 0)
    return parts if len(parts) > 1 else []


def _ink(gray):
    """(label image without specks, stats, which labels are letters, letter height)."""
    k = max(gray.shape) / 2400.0
    bw = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, int(51 * k) | 1, 15)
    n, lab, st, _ = cv2.connectedComponentsWithStats(bw)
    big = max(gray.shape)
    some = st[(st[:, 3] >= 0.005 * big) & (st[:, 3] < 0.04 * big) & (st[:, 2] < 3 * st[:, 3])]
    if len(some) < 20:
        return lab, st, np.zeros(n, bool), 1.0
    h = float(np.percentile(some[:, 3], 60))
    keep = np.maximum(st[:, 2], st[:, 3]) >= 0.3 * h
    keep[0] = False
    letter = keep & (st[:, 3] >= 0.5 * h) & (st[:, 3] < 3 * h) & (st[:, 2] < 5 * h)
    return np.where(keep[lab], lab, 0), st, letter, h


def straighten(img):
    """One part of a page: its own small rotation and slant (the two pages of a book differ)."""
    from preprocess import estimate_skew, rotate, shear_step
    a = estimate_skew(img, 6.0)
    if 0.2 <= abs(a) < 6.0:
        img = rotate(img, a)
    return shear_step(img)[0]


def unroll(gray):
    """The page as ONE column -> (image, number of parts). One column already: (gray, 1)."""
    masks = find_columns(gray)
    if not masks:
        return gray, 1
    lab, st, letter, h = _ink(gray)
    H, W = masks[0].shape
    cx = np.clip(((st[:, 0] + st[:, 2] / 2) * W / gray.shape[1]).astype(int), 0, W - 1)
    cy = np.clip(((st[:, 1] + st[:, 3] / 2) * H / gray.shape[0]).astype(int), 0, H - 1)
    pad, images = int(1.2 * h), []
    for m in masks:
        mine = m[cy, cx]                                     # a letter belongs to the part of its centre
        s = st[mine & letter]
        if len(s) < 3:
            continue
        x0, y0 = max(0, s[:, 0].min() - pad), max(0, s[:, 1].min() - pad)
        x1, y1 = (s[:, 0] + s[:, 2]).max() + pad, (s[:, 1] + s[:, 3]).max() + pad
        img, part = gray[y0:y1, x0:x1].copy(), lab[y0:y1, x0:x1]
        paper = int(np.percentile(img, 85))
        other = ((part > 0) & ~mine[part]).astype(np.uint8)
        img[cv2.dilate(other, np.ones((5, 5), np.uint8)) > 0] = paper
        img = cv2.copyMakeBorder(img, 0, 0, pad, pad, cv2.BORDER_CONSTANT, value=paper)
        images.append(straighten(img) if len(img) > 8 * h else img)
    if len(images) < 2:
        return gray, 1
    width = max(i.shape[1] for i in images)
    return np.vstack([cv2.copyMakeBorder(i, 0, int(1.5 * h), 0, width - i.shape[1], cv2.BORDER_CONSTANT,
                                         value=int(np.percentile(i, 85))) for i in images]), len(images)


def invert_dark(gray):
    """White letters on a dark or coloured bar (heading of a table, a banner) -> dark letters on white,
    with a thin line above and below, so that a table keeps its ruling lines."""
    H, W = gray.shape
    u = max(H, W) / 2400.0
    small = cv2.resize(gray, None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA)
    k = max(3, int(8 * u) | 1)
    bar_ = (cv2.medianBlur(small, k) < 0.86 * np.percentile(small, 70)).astype(np.uint8)   # darker than the paper
    bar_ = cv2.morphologyEx(bar_, cv2.MORPH_CLOSE, np.ones((3, int(15 * u) | 1), np.uint8))
    out = gray
    for x, y, w, h, area in cv2.connectedComponentsWithStats(bar_)[2][1:] * [4, 4, 4, 4, 16]:
        if h < 30 * u or h > 200 * u or w < 3 * h or area < 0.6 * w * h or x < 8 or x + w > W - 8:
            continue
        x0, y0, x1, y1 = max(0, x - 4), max(0, y - 2), min(W, x + w + 4), min(H, y + h + 1)
        bar = gray[y0:y1, x0:x1].astype(np.int16)
        m = min(255, int(1.2 * h)) | 1                       # the bar without its letters
        pad = cv2.copyMakeBorder(gray[y0 + 8:y1 - 8, x0:x1], m, m, m, m, cv2.BORDER_REPLICATE)
        back = cv2.medianBlur(pad, m)[m:-m, m:-m]
        back = cv2.copyMakeBorder(back, 8, y1 - y0 - 8 - len(back), 0, 0, cv2.BORDER_REPLICATE).astype(np.int16)

        def letters(diff):
            s = cv2.connectedComponentsWithStats((diff > 25).astype(np.uint8))[2][1:]
            return int(((s[:, 3] > 0.2 * h) & (s[:, 3] < 0.9 * h) & (s[:, 2] < 2 * h)).sum())
        light = letters(bar - back)
        if light < 4 or light < 2 * letters(back - bar):
            continue                                         # no letters, or dark ones on a light tint
        if out is gray:
            out = gray.copy()
        soft = cv2.GaussianBlur(gray[y0:y1, x0:x1], (5, 5), 0).astype(np.int16) - back
        new = np.clip(245 - 3.5 * np.maximum(soft - 20, 0), 0, 245).astype(np.uint8)
        new[:8], new[-8:] = 245, 245                         # the rim of the bar
        line = np.concatenate(([0], ((back - bar > 25)[8:-8].mean(axis=0) > 0.7).astype(np.int8), [0]))
        for a, b in zip(np.flatnonzero(np.diff(line) == 1), np.flatnonzero(np.diff(line) == -1)):
            if b - a <= 0.25 * h:
                new[:, a:b] = 30                             # a ruling line across the bar
        new[1:4], new[-4:-1] = 30, 30                        # ruling lines above and below
        out[y0:y1, x0:x1] = new
    return out


if __name__ == "__main__":
    import sys
    import config
    from ocr import page_text
    from pipeline import clean_page, find_page
    cfg = config.load()
    img = cv2.imread(sys.argv[1])
    if img is None:
        raise SystemExit(f"Cannot read {sys.argv[1]}")
    if "--clean" in sys.argv:
        img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    else:
        page, _ = find_page(img, cfg)
        img, _ = clean_page(page if page is not None else img, cfg)
    text, info = page_text(img, cfg)
    print(info)
    print(text)
