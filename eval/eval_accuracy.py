"""
eval_accuracy.py - T7/T8: OCR accuracy (CER, WER) on the dataset photos.

    python eval/eval_accuracy.py                         # en, phone photos, raw v0 v1
    python eval/eval_accuracy.py --variants v1 v1-binarize
    python eval/eval_accuracy.py --limit 3               # quick test on 3 photos

Variants (what is done to the photo before Tesseract):
    raw            the photo as it is
    v0             grayscale + Otsu (week 1, demo_v0.py)
    v1             full preprocessing (all steps in preprocess.py)
    v1-<step>      v1 without one step, e.g. v1-binarize, v1-clahe (ablation)

CER = (insertions + deletions + substitutions) / number of characters in the
ground truth. Before comparing, both texts are normalized (Unicode NFC, same
quotes and dashes, all line breaks and spaces -> one space).

Also measured:
    order     reading-order score (multi-column pages), see reading_order.py
    cer_nodia CER after removing all accents/tone marks (Vietnamese): the part
              of the errors that is NOT about diacritics
    The OCR settings come from config.yaml (ocr.psm, ocr.tessdata, layout.method)
    and can be changed with --set, e.g.  --set layout.method=tesseract

Output: eval/results/laptop/accuracy_<lang>_<source>.csv  + OCR text of every photo
        in eval/results/laptop/ocr_text/... ; tables are printed by summarize.py.
"""
import argparse
import csv
import re
import sys
import time
import unicodedata
from pathlib import Path

import cv2
import jiwer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
import config                                    # noqa: E402
from ocr import page_text                        # noqa: E402
from reading_order import order_score            # noqa: E402
from preprocess import ALL_STEPS, otsu_v0, page_opts, preprocess   # noqa: E402
from summarize import summarize                  # noqa: E402

PUNCT = {"‘": "'", "’": "'", "“": '"', "”": '"',
         "–": "-", "—": "-", "…": "...", "|": "I"}


def norm(s):
    s = unicodedata.normalize("NFC", s)
    for a, b in PUNCT.items():
        s = s.replace(a, b)
    return re.sub(r"\s+", " ", s).strip()


def strip_diacritics(s):
    s = unicodedata.normalize("NFD", s.replace("đ", "d").replace("Đ", "D"))
    return unicodedata.normalize("NFC", "".join(c for c in s if unicodedata.category(c) != "Mn"))


def apply_variant(img, variant, cfg):
    """Return (image for Tesseract, info)."""
    if variant == "raw":
        return img, {"page_found": "", "skew_deg": ""}
    if variant == "v0":
        return otsu_v0(img), {"page_found": "", "skew_deg": ""}
    if variant.startswith("v1"):
        off = variant.split("-")[1:]                     # v1-clahe-binarize -> off
        bad = [s for s in off if s not in ALL_STEPS]
        if bad:
            raise SystemExit(f"unknown step(s) {bad}; steps are {ALL_STEPS}")
        steps = [s for s in cfg["preprocess"]["steps"] if s not in off]
        return preprocess(img, steps, cfg["preprocess"]["long_side"], **page_opts(cfg["preprocess"]))
    raise SystemExit(f"unknown variant {variant}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", default=None, help="en | vi (default: language in config)")
    ap.add_argument("--source", default="phone", choices=["phone", "cam"])
    ap.add_argument("--variants", nargs="+", default=["raw", "v0", "v1"])
    ap.add_argument("--limit", type=int, default=0, help="only the first N photos")
    ap.add_argument("--tag", default="", help="added to the output file name")
    ap.add_argument("--set", action="append", default=[], help="config override, e.g. ocr.psm=6")
    args = ap.parse_args()

    cfg = config.load(overrides=args.set)
    lang = args.lang or cfg["language"]
    tess_lang = config.lang_info(cfg, lang)["ocr"]
    oc = cfg["ocr"]
    method = cfg.get("layout", {}).get("method", "tesseract")
    dataset = config.path(cfg, cfg["dataset_dir"])
    meta = dataset / "metadata.csv"
    if not meta.exists():
        raise SystemExit(f"{meta} not found: run  python tools/build_metadata.py  first")
    with open(meta, encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["lang"] == lang and r["source"] == args.source]
    if args.limit:
        rows = rows[:args.limit]
    if not rows:
        raise SystemExit(f"no {lang}/{args.source} photos in metadata.csv")

    name = f"accuracy_{lang}_{args.source}" + (f"_{args.tag}" if args.tag else "")
    res_dir = config.path(cfg, cfg["log_dir"]) / "laptop"
    text_dir = res_dir / "ocr_text" / name
    out_csv = res_dir / f"{name}.csv"
    res_dir.mkdir(parents=True, exist_ok=True)
    print(f"{len(rows)} photos x {len(args.variants)} variants, tesseract {tess_lang} "
          f"--oem {oc['oem']} --psm {oc['psm']}, tessdata {oc.get('tessdata', 'apt')}, "
          f"layout {method}")

    fields = ["image", "page_id", "columns", "font_pt", "light", "led", "angle_deg",
              "variant", "cer", "wer", "cer_nodia", "order", "mean_conf",
              "t_pre_s", "t_ocr_s", "page_found", "skew_deg"]
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for k, r in enumerate(rows, 1):
            img = cv2.imread(str(dataset / r["image"]))
            if img is None:
                print("  cannot read", r["image"])
                continue
            gt_raw = (dataset / r["gt"]).read_text(encoding="utf-8")
            gt = norm(gt_raw)
            for v in args.variants:
                t = time.perf_counter()
                proc, info = apply_variant(img, v, cfg)
                t_pre = time.perf_counter() - t
                hyp, oinfo = page_text(proc, cfg, lang)
                t_ocr = oinfo["t_ocr"]
                d = text_dir / v
                d.mkdir(parents=True, exist_ok=True)
                (d / (Path(r["image"]).stem + ".txt")).write_text(hyp, encoding="utf-8")
                h = norm(hyp)
                cer = jiwer.cer(gt, h) if h else 1.0
                wer = jiwer.wer(gt, h) if h else 1.0
                cer_nd = jiwer.cer(strip_diacritics(gt), strip_diacritics(h)) if h else 1.0
                order = order_score(gt_raw, hyp) if int(r["columns"]) > 1 else ""
                w.writerow({"image": r["image"], "page_id": r["page_id"],
                            "columns": r["columns"], "font_pt": r["font_pt"],
                            "light": r["light"], "led": r["led"], "angle_deg": r["angle_deg"],
                            "variant": v, "cer": round(cer, 4), "wer": round(wer, 4),
                            "cer_nodia": round(cer_nd, 4),
                            "order": round(order, 3) if order != "" and order is not None else "",
                            "mean_conf": oinfo.get("mean_conf", ""),
                            "t_pre_s": round(t_pre, 3), "t_ocr_s": round(t_ocr, 3),
                            "page_found": info.get("page_found", ""),
                            "skew_deg": info.get("skew_deg", "")})
                f.flush()
                print(f"[{k:2d}/{len(rows)}] {Path(r['image']).name:24s} {v:12s} "
                      f"CER {100 * cer:6.1f} %  WER {100 * wer:6.1f} %  "
                      + (f"order {order:.2f}  " if isinstance(order, float) else "")
                      + f"({t_pre:.2f} + {t_ocr:.2f} s)")
    print(f"-> {out_csv}\n")
    summarize(out_csv)


if __name__ == "__main__":
    main()
