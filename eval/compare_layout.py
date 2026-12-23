"""
compare_layout.py - reading order: Tesseract's own order vs our layout.py (WP2).

    python eval/compare_layout.py                                   # the hard pages, as images
    python eval/compare_layout.py dataset/en/en_h*.jpg --tag photo  # photos of the printed pages

For every image and both methods (layout.method = tesseract | xycut):
    order   share of paragraphs read in the right order
    CER     character error rate against the ground truth
The ground truth is dataset/ground_truth/<page_id>.txt, where page_id is the
start of the file name (en_h01_L0_A0.jpg -> en_h01).
Output: eval/results/laptop/layout_compare[_tag].csv and a table on the screen.
"""
import argparse
import copy
import csv
import glob
import re
import sys
import unicodedata
from pathlib import Path

import cv2
import jiwer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
sys.path.insert(0, str(ROOT / "eval"))
import config                            # noqa: E402
from ocr import page_text                # noqa: E402
from preprocess import preprocess        # noqa: E402
from reading_order import order_score    # noqa: E402

METHODS = ["tesseract", "xycut"]


def norm(s):
    s = unicodedata.normalize("NFC", s).replace("’", "'").replace("|", "I")
    return re.sub(r"\s+", " ", s).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("images", nargs="*", help="default: dataset/pages/en_h*.png")
    ap.add_argument("--tag", default="")
    ap.add_argument("--set", action="append", default=[])
    args = ap.parse_args()
    cfg = config.load(overrides=args.set)
    dataset = config.path(cfg, cfg["dataset_dir"])
    files = args.images or sorted(glob.glob(str(dataset / "pages" / "en_h*.png")))
    if not files:
        raise SystemExit("no images: run  python tools/make_hard_pages.py  first")

    out = config.path(cfg, cfg["log_dir"]) / "laptop" / f"layout_compare{'_' + args.tag if args.tag else ''}.csv"
    rows = []
    for fpath in files:
        name = Path(fpath).name
        pid = "_".join(name.split("_")[:2]).split(".")[0]
        gt_raw = (dataset / "ground_truth" / f"{pid}.txt").read_text(encoding="utf-8")
        img = cv2.imread(fpath)
        clean, _ = preprocess(img, cfg["preprocess"]["steps"], cfg["preprocess"]["long_side"])
        for m in METHODS:
            c = copy.deepcopy(cfg)
            c.setdefault("layout", {})["method"] = m
            text, info = page_text(clean, c)
            order = order_score(gt_raw, text)
            cer = jiwer.cer(norm(gt_raw), norm(text)) if text.strip() else 1.0
            rows.append({"image": name, "page_id": pid, "method": m,
                         "order": round(order, 3) if order is not None else "",
                         "cer": round(cer, 4), "t_ocr_s": round(info["t_ocr"], 2)})
            print(f"{name:28s} {m:10s} order {100 * (order or 0):5.1f} %   CER {100 * cer:5.1f} %")
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("\nMean over all images:")
    for m in METHODS:
        r = [x for x in rows if x["method"] == m]
        o = [x["order"] for x in r if x["order"] != ""]
        print(f"  {m:10s} order {100 * sum(o) / len(o):5.1f} %   CER {100 * sum(x['cer'] for x in r) / len(r):5.1f} %")
    print(f"-> {out}")


if __name__ == "__main__":
    main()
