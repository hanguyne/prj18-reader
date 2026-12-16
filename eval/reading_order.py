"""
reading_order.py - is the page read in the right order? (roadmap target: >= 90 %)

Idea: every paragraph of the ground truth starts with a few words. Look for
those first 6 words in the OCR text. If the page is read in the right order,
the paragraphs are found one after another (positions increase).

score = (paragraphs in the longest increasing chain of positions) / (all paragraphs)
A paragraph that cannot be found (e.g. two columns mixed line by line) counts
as wrong.
"""
import bisect
import re
import unicodedata

KEY = 6          # number of words used to find a paragraph


def words(s):
    s = unicodedata.normalize("NFC", s).lower()
    return re.findall(r"\w+", s)


def find(key, ws, min_hits):
    best, pos = 0, None
    for s in range(len(ws) - len(key) + 1):
        hits = sum(a == b for a, b in zip(key, ws[s:s + len(key)]))
        if hits > best:
            best, pos = hits, s
    return pos if best >= min_hits else None


def lis_length(seq):
    tails = []
    for x in seq:
        i = bisect.bisect_left(tails, x)
        if i == len(tails):
            tails.append(x)
        else:
            tails[i] = x
    return len(tails)


def order_score(gt_text, ocr_text):
    paras = [p for p in re.split(r"\n\s*\n", gt_text) if p.strip()]
    hyp = words(ocr_text)
    positions = []
    for p in paras:
        key = words(p)[:KEY]
        if len(key) < 2:
            continue
        pos = find(key, hyp, min_hits=max(2, len(key) - 2))
        positions.append(pos)
    if not positions:
        return None
    found = [p for p in positions if p is not None]
    return lis_length(found) / len(positions)
