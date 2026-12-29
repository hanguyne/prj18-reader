"""
eval_tables.py - are tables read cell by cell, in the right order?  (WP2, layout.py part 4)

    python tools/make_table_pages.py              # once: the test pages + answers
    python eval/eval_tables.py                    # all pages in dataset/tables/
    python eval/eval_tables.py --set preprocess.steps="[page, deskew, shear, light]"

Images (dataset/tables/):
    <id>.png        page drawn by code  -> clean_page() -> OCR
    <id>_photo.jpg  the same page as a photo -> find_page() -> clean_page() -> OCR
    real_*.jpg      real photos, answer typed by hand in real_*.json
Answer: <id>.json  blocks = paragraphs and tables (rows of cell texts), in reading order.

Every image is read twice: table.enabled false (as before) and true (layout.py part 4).
Measures (one idea each):
    cells    share of table cells found WHOLE in the text (its words one after another,
             >= 80 % alike). A cell mixed with its neighbour line by line is not found.
    order    paragraphs + cells found in the right order: the longest chain of increasing
             positions / all of them (like reading_order.py)
    spoken   like cells, but in the sentences the voice really gets (after to_sentences(), which
             drops junk lines). spoken < cells = cells were recognized but never read aloud (E18)
    bars     "|" characters in the text (ruling lines read as letters)
    t_ocr_s  time of OCR + table finding
Output: eval/results/laptop/tables_compare[_tag].csv and a table on the screen.
"""
import argparse
import copy
import csv
import difflib
import json
import re
import sys
import unicodedata
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
sys.path.insert(0, str(ROOT / "eval"))
import config                                    # noqa: E402
from pipeline import clean_page, find_page, to_sentences   # noqa: E402
from ocr import page_text                        # noqa: E402
from reading_order import lis_length             # noqa: E402

KEY = 6                                          # words used to find a paragraph


def words(s):
    return re.findall(r"\w+", unicodedata.normalize("NFC", s).lower())


def find(unit, hyp, start, need):
    """Position of `unit` (list of words) in `hyp`: first place at or after `start` that is
    `need`-alike, else the best place anywhere, else None."""
    n = len(unit)
    best, best_pos = 0.0, None
    for s in range(0, max(1, len(hyp) - n + 1)):
        r = difflib.SequenceMatcher(None, unit, hyp[s:s + n], autojunk=False).ratio()
        if r >= need and s >= start:
            return s
        if r > best:
            best, best_pos = r, s
    return best_pos if best >= need else None


def score(gt, text):
    hyp = words(text)
    units = []                                    # (kind, words, how alike)
    for b in gt["blocks"]:
        if "para" in b:
            units.append(("para", words(b["para"])[:KEY], 0.66))
        else:
            for row in b["table"]:
                for c in row:
                    w = words(c)
                    if w:
                        units.append(("cell", w, 0.8 if len(w) > 2 else 0.99))
    pos, last = [], 0
    for kind, w, need in units:
        p = find(w, hyp, last, need)
        pos.append((kind, p))
        if p is not None:
            last = p + 1
    cells = [p for k, p in pos if k == "cell"]
    found = [p for _, p in pos if p is not None]
    return {"cells": sum(p is not None for p in cells) / max(1, len(cells)),
            "order": lis_length(found) / max(1, len(units)),
            "n_cells": len(cells)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("images", nargs="*", help="default: everything in dataset/tables/")
    ap.add_argument("--tag", default="")
    ap.add_argument("--set", action="append", default=[], help="config override, e.g. ocr.psm=6")
    args = ap.parse_args()
    cfg = config.load(overrides=args.set)
    folder = config.path(cfg, cfg["dataset_dir"]) / "tables"
    files = [Path(f) for f in args.images] or sorted(
        list(folder.glob("*.png")) + list(folder.glob("*_photo.jpg")) + list(folder.glob("real_*.jp*g")))
    if not files:
        raise SystemExit("no images: run  python tools/make_table_pages.py  first")

    rows = []
    for f in files:
        pid = f.stem.replace("_photo", "")
        kind = "photo" if f.stem.endswith("_photo") or pid.startswith("real_") else "page"
        gt = json.loads((f.parent / f"{pid}.json").read_text(encoding="utf-8"))
        img = cv2.imread(str(f))
        found = True
        if kind == "photo":
            page, _ = find_page(img, cfg)
            found = page is not None
            img = page if found else img
        for mode in ("off", "on"):
            c = copy.deepcopy(cfg)
            c.setdefault("table", {})["enabled"] = mode == "on"
            c["language"] = gt.get("lang", c["language"])
            clean, _ = clean_page(img, c)
            text, info = page_text(clean, c)
            s = score(gt, text)
            spoken = score(gt, " ".join(to_sentences(text, c)))["cells"]
            rows.append({"image": f.name, "kind": kind, "mode": mode, "page_found": found,
                         "tables_found": info.get("tables", ""), "cells": round(s["cells"], 3), "spoken": round(spoken, 3),
                         "order": round(s["order"], 3), "bars": text.count("|"),
                         "n_cells": s["n_cells"], "t_ocr_s": round(info["t_ocr"], 2)})
            print(f"{f.name:22s} {mode:3s} tables {str(info.get('tables', '-')):2s}  cells {100 * s['cells']:5.1f} %"
                  f"  spoken {100 * spoken:5.1f} %  order {100 * s['order']:5.1f} %  '|' {text.count('|'):2d}  OCR {info['t_ocr']:.2f} s")

    out = config.path(cfg, cfg["log_dir"]) / "laptop" / f"tables_compare{'_' + args.tag if args.tag else ''}.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("\nMean (cells found whole / cells spoken / order / '|' per page / OCR time):")
    for kind in ("page", "photo"):
        for mode in ("off", "on"):
            r = [x for x in rows if x["kind"] == kind and x["mode"] == mode]
            if r:
                n = len(r)
                print(f"  {kind:5s} {mode:3s} ({n:2d} images)  cells {100 * sum(x['cells'] for x in r) / n:5.1f} %"
                      f"  spoken {100 * sum(x['spoken'] for x in r) / n:5.1f} %"
                      f"  order {100 * sum(x['order'] for x in r) / n:5.1f} %"
                      f"  '|' {sum(x['bars'] for x in r) / n:4.1f}  OCR {sum(x['t_ocr_s'] for x in r) / n:.2f} s")
    print(f"-> {out}")


if __name__ == "__main__":
    main()
