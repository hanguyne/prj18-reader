"""
compare_page_finder.py - before / after for the page finder (v1 = old, v2 = trial).

    python eval/compare_page_finder.py                 # dataset/en + captures/, with OCR (CER)
    python eval/compare_page_finder.py --no-ocr        # only: page found? shape? time (fast)
    python eval/compare_page_finder.py --dir dataset/en --limit 6
    python eval/compare_page_finder.py captures/2026-12-18_12-47-07.jpg   # given photos

For every photo and for both finders it prints: page found, short/long side ratio
(A4 = 0.707), time of the page search, and - when the two finders give a different
page - the CER of the whole pipeline (page -> clean -> OCR) against dataset/ground_truth.
When both give the same page, the OCR runs once. Photos without ground truth
(captures/) only get the page columns.

Output: eval/results/laptop/page_finder_compare.csv  (evidence for docs/nhat-ky-loi.md, E2/E5).
Go back to the old finder at any time:  preprocess.page_finder: v1  in config.yaml.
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
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
import config                                          # noqa: E402
import pipeline                                        # noqa: E402
from preprocess import find_quad, quad_ratio           # noqa: E402


def norm(s):
    s = unicodedata.normalize("NFC", s)
    return re.sub(r"\s+", " ", s).strip()


def gt_for(photo, cfg):
    """dataset/en/en_p03_L0_A0.jpg -> dataset/ground_truth/en_p03.txt (or None)."""
    m = re.match(r"([a-z]{2})_p(\d+)_", photo.name)
    if not m:
        return None
    f = config.path(cfg, cfg["dataset_dir"]) / "ground_truth" / f"{m.group(1)}_p{m.group(2)}.txt"
    return f if f.exists() else None


def run_pipeline(img, cfg, finder, lang):
    """photo -> text, with the given page finder. Returns (text or None, info)."""
    c = {**cfg, "preprocess": {**cfg["preprocess"], "page_finder": finder}}
    page, info = pipeline.find_page(img, c)
    if page is None:
        return None, info
    clean, _ = pipeline.clean_page(page, c)
    text, _ = pipeline.read_text(clean, c, lang)
    return text, info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("photos", nargs="*", help="photos (default: dataset/en/*.jpg and captures/*.jpg)")
    ap.add_argument("--dir", default=None, help="a folder of photos instead of the default ones")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--no-ocr", action="store_true")
    ap.add_argument("--lang", default="en")
    ap.add_argument("--set", action="append", default=[], help="config override, e.g. ocr.psm=6")
    args = ap.parse_args()

    cfg = config.load(overrides=args.set)
    if args.photos:
        files = [Path(p) for p in args.photos]
    elif args.dir:
        files = sorted(Path(args.dir).glob("*.jpg"))
    else:
        files = (sorted(config.path(cfg, cfg["dataset_dir"] + "/" + args.lang).glob("*.jpg"))
                 + sorted(config.path(cfg, "captures").glob("*.jpg")))
    if args.limit:
        files = files[:args.limit]
    if not files:
        raise SystemExit("no photos found")

    out = config.path(cfg, cfg["log_dir"]) / "laptop" / "page_finder_compare.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    fields = ["image", "v1_found", "v1_ratio", "v1_ms", "v2_found", "v2_ratio", "v2_ms",
              "same_page", "cer_v1", "cer_v2"]
    rows = []
    print(f"{len(files)} photos; settings: min_area {cfg['preprocess'].get('page_min_area', 0.10)}, "
          f"ratio_tol {cfg['preprocess'].get('page_ratio_tol', 0.15)}, "
          f"angle_tol {cfg['preprocess'].get('page_angle_tol', 15)}")
    print(f"{'photo':28s} {'v1':>16s} {'v2':>16s}   same  CER v1 -> v2")
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for f in files:
            img = cv2.imread(str(f))
            if img is None:
                print("  cannot read", f)
                continue
            gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
            res = {}
            for name in ("v1", "v2"):
                pp = cfg["preprocess"]
                t = time.perf_counter()
                q = find_quad(gray, name, pp.get("page_min_area", 0.10),
                              pp.get("page_ratio_tol", 0.15), pp.get("page_angle_tol", 15.0))
                res[name] = (q, (time.perf_counter() - t) * 1000)
            q1, q2 = res["v1"][0], res["v2"][0]
            same = (q1 is None and q2 is None) or (
                q1 is not None and q2 is not None and np.allclose(q1, q2, atol=2.0))
            cer = {"v1": "", "v2": ""}
            gt_file = gt_for(f, cfg)
            if not args.no_ocr and gt_file is not None and not (q1 is None and q2 is None):
                gt = norm(gt_file.read_text(encoding="utf-8"))
                cache = {}
                for name in ("v1", "v2"):
                    q = res[name][0]
                    if q is None:
                        cer[name] = 1.0                      # no page = nothing is read (error 2)
                        continue
                    key = "same" if same else name
                    if key not in cache:
                        text, _ = run_pipeline(img, cfg, name, args.lang)
                        cache[key] = (jiwer.cer(gt, norm(text)) if text else 1.0)
                    cer[name] = cache[key]
            row = {"image": f.name,
                   "v1_found": q1 is not None, "v1_ratio": "" if q1 is None else round(quad_ratio(q1), 3),
                   "v1_ms": round(res["v1"][1]), "v2_found": q2 is not None,
                   "v2_ratio": "" if q2 is None else round(quad_ratio(q2), 3),
                   "v2_ms": round(res["v2"][1]), "same_page": same,
                   "cer_v1": "" if cer["v1"] == "" else round(cer["v1"], 4),
                   "cer_v2": "" if cer["v2"] == "" else round(cer["v2"], 4)}
            w.writerow(row)
            fh.flush()
            rows.append(row)

            def cell(found, ratio):
                return "None" if not found else f"ratio {ratio:.3f}"
            c = "" if row["cer_v1"] == "" else f"{100 * float(row['cer_v1']):5.1f} % -> {100 * float(row['cer_v2']):5.1f} %"
            print(f"{f.name:28s} {cell(row['v1_found'], row['v1_ratio'] or 0):>16s} "
                  f"{cell(row['v2_found'], row['v2_ratio'] or 0):>16s}   "
                  f"{'yes' if same else 'NO ':4s}  {c}")

    n = len(rows)
    f1 = sum(r["v1_found"] for r in rows)
    f2 = sum(r["v2_found"] for r in rows)
    diff = [r for r in rows if not r["same_page"]]
    both = [r for r in rows if r["cer_v1"] != "" and r["cer_v2"] != ""]
    print(f"\npage found:  v1 {f1}/{n}   v2 {f2}/{n}")
    print(f"photos where v2 gives another page than v1: {len(diff)}")
    for r in diff:
        print(f"   {r['image']}: v1 {'None' if not r['v1_found'] else r['v1_ratio']} -> "
              f"v2 {'None' if not r['v2_found'] else r['v2_ratio']}")
    if both:
        m1 = 100 * sum(float(r["cer_v1"]) for r in both) / len(both)
        m2 = 100 * sum(float(r["cer_v2"]) for r in both) / len(both)
        print(f"mean CER over {len(both)} photos with ground truth: v1 {m1:.2f} %   v2 {m2:.2f} %")
    print(f"time of the page search: v1 max {max(r['v1_ms'] for r in rows)} ms, "
          f"v2 max {max(r['v2_ms'] for r in rows)} ms")
    print(f"-> {out}")


if __name__ == "__main__":
    main()
