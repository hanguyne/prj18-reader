"""
layout.py - put the OCR words in reading order (WP2: layout ordering).

Input : words from ocr.ocr_words() (text, conf, box), image size.
Output: list of paragraphs, in the order a person reads the page.

How (one idea per step):
 1. Build lines. Start from Tesseract's own lines, but cut a line in two where
    the space between two words is much wider than a normal space: that wide
    space is the gap between two columns.
 2. Drop junk: lines with very low confidence and almost no letters, and the
    page number at the top/bottom of the page ("- 3 -", "12").
 3. Find "wide" lines (wider than 60 % of the text area): titles and the lines
    of a 1-column page. They split the page into horizontal bands.
 4. Inside a band, the narrow lines form columns: count how many lines cover
    each x position; where (almost) no line passes, there is a gap between two
    columns. Read the columns left to right, each one top to bottom.
 5. Join lines into paragraphs (a bigger vertical gap = new paragraph) and
    re-join words cut by a hyphen at the end of a line ("infor-" + "mation").
"""
import bisect
import re
import statistics

import cv2
import numpy as np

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


# --- lists, answers, contents, forms: lines that must NOT be joined into one paragraph ---------
BULLET = re.compile(r"^[•●○◦▪■‣·¢*«»°+–—-]\s+(?=\w)")
BULLET_AS_LETTER = re.compile(r"^[eo©]\s+(?=[A-ZÀ-ỸĐ])")          # Tesseract often reads a round bullet as e / o
NUMBER = re.compile(r"^(\(?\d{1,2}[.)]|\(?[A-Za-z][.)])\s+(?=\S)")
HEAD = re.compile(r"^(question|exercise|câu|bài)\s+\d{1,3}\s*[.:)]", re.I)
ANSWERS = re.compile(r"^[A-E][.)]\s.*\s(?:[B-F][.)]|\.)\s")          # Tesseract sometimes loses the letter: ". in sand"
LABEL = re.compile(r"^[^\W\d][^:.!?]{1,30}:\s+\S")
LEADER = re.compile(r"^(?P<title>\S.*?)(?:\s+[\d.]*|[.,]?\s*)(?:\.{4,}|…{2,}|(?:\.\s){4,}).*?\s(?P<page>\d{1,3})$")


def close_leaders(gray, min_dots=8):
    """Contents pages and menus: "Paper and ink ........ 19". Tesseract drops the dots and the number
    with them. Erase the dots and move the number next to its title -> (image, number of such lines).
    A dotted line without a short number after it (a blank to fill in) stays as it is."""
    h, w = gray.shape
    _, bw = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    st = cv2.connectedComponentsWithStats(bw)[2][1:]
    big = max(4, int(0.006 * h))                            # a dot is smaller than this (14 px of 2400)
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


if __name__ == "__main__":
    # Try:  python code/layout.py dataset/en/en_p07_L1_A0.jpg
    import sys
    import cv2
    import config
    from ocr import ocr_words
    from preprocess import preprocess
    cfg = config.load()
    img = cv2.imread(sys.argv[1])
    clean, _ = preprocess(img, cfg["preprocess"]["steps"], cfg["preprocess"]["long_side"])
    lang = sys.argv[2] if len(sys.argv) > 2 else config.lang_info(cfg)["ocr"]
    paras, info = order_words(ocr_words(clean, lang), clean.shape, cfg.get("layout"))
    print(info)
    for p in paras:
        print("-", p[:100] + ("..." if len(p) > 100 else ""))
