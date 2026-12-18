"""
eval_langid.py - measure the automatic language choice (CLAUDE.md 1.4c, item 2).

    python eval/eval_langid.py                      # phone photos, en + vi
    python eval/eval_langid.py --source cam         # photos of the device camera
    python eval/eval_langid.py --limit 4            # quick test

For every photo (cleaned once with the same steps as the product) it runs Tesseract:
    fixed    with the CORRECT language (eng or vie)      -> the best case, reference
    auto     with vie+eng                                -> one_pass: this text is kept
    detected the language guessed from the auto text, then OCR again with only that
             language                                    -> two_pass: this text is kept

and prints / saves:
    * how often the guess is right (target >= 95 %, CLAUDE.md 1.4b1), per language
    * vi_ratio of every photo, the largest of the English ones and the smallest of the
      Vietnamese ones, and how many photos would be right at several thresholds.
      Choose lang_detect.vi_threshold from this table (a number between the two groups).
    * mean CER of fixed / one_pass / two_pass, and the mean OCR time:
        one_pass = t_auto,   two_pass = t_auto + t_second   (the TTFA difference)

Output: eval/results/langid_<source>.csv. Numbers for the report come from this file
(measured on the laptop; the TTFA on the Pi must be measured with main.py --bench).
"""
import argparse
import csv
import sys
import time
from pathlib import Path

import cv2
import jiwer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
sys.path.insert(0, str(ROOT / "eval"))
import config                                    # noqa: E402
from eval_accuracy import apply_variant, norm    # noqa: E402
from langid import detect, vi_ratio              # noqa: E402
from ocr import page_text                        # noqa: E402

THRESHOLDS = [0.02, 0.05, 0.08, 0.10, 0.15, 0.20, 0.30, 0.40]


def cer_of(gt, hyp):
    h = norm(hyp)
    return jiwer.cer(gt, h) if h else 1.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", default="phone", choices=["phone", "cam"])
    ap.add_argument("--limit", type=int, default=0, help="only the first N photos of each language")
    ap.add_argument("--set", action="append", default=[], help="config override")
    args = ap.parse_args()

    cfg = config.load(overrides=args.set)
    ld = cfg.get("lang_detect", {})
    thr, min_words, default = ld.get("vi_threshold", 0.15), ld.get("min_words", 8), ld.get("default", "en")
    dataset = config.path(cfg, cfg["dataset_dir"])
    with open(dataset / "metadata.csv", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r["source"] == args.source and r["lang"] in ("en", "vi")]
    if args.limit:
        rows = [r for lg in ("en", "vi") for r in [x for x in rows if x["lang"] == lg][:args.limit]]
    if not any(r["lang"] == "vi" for r in rows):
        print("WARNING: no Vietnamese photos in metadata.csv (run tools/build_metadata.py after adding them)")
    if not rows:
        raise SystemExit("no photos")
    print(f"{len(rows)} photos ({args.source}), threshold {thr}, min_words {min_words}, default {default}")

    out_csv = config.path(cfg, cfg["log_dir"]) / f"langid_{args.source}.csv"
    out_csv.parent.mkdir(parents=True, exist_ok=True)
    fields = ["image", "true_lang", "angle_deg", "vi_ratio", "n_words", "guess", "correct",
              "cer_fixed", "cer_one", "cer_two", "t_fixed_s", "t_one_s", "t_two_s"]
    res = []
    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for k, r in enumerate(rows, 1):
            img = cv2.imread(str(dataset / r["image"]))
            if img is None:
                print("  cannot read", r["image"])
                continue
            gt = norm((dataset / r["gt"]).read_text(encoding="utf-8"))
            true = r["lang"]
            clean, _ = apply_variant(img, "v1", cfg)

            t = time.perf_counter()
            fixed, _ = page_text(clean, cfg, true)
            t_fixed = time.perf_counter() - t
            t = time.perf_counter()
            auto, _ = page_text(clean, cfg, "auto")
            t_one = time.perf_counter() - t
            guess, ratio, n = detect(auto, thr, min_words)
            chosen = guess or default
            t = time.perf_counter()
            second, _ = page_text(clean, cfg, chosen)
            t_second = time.perf_counter() - t
            row = {"image": r["image"], "true_lang": true, "angle_deg": r["angle_deg"],
                   "vi_ratio": round(ratio, 3), "n_words": n, "guess": guess or "none",
                   "correct": int(chosen == true),
                   "cer_fixed": round(cer_of(gt, fixed), 4), "cer_one": round(cer_of(gt, auto), 4),
                   "cer_two": round(cer_of(gt, second), 4),
                   "t_fixed_s": round(t_fixed, 2), "t_one_s": round(t_one, 2),
                   "t_two_s": round(t_one + t_second, 2)}
            w.writerow(row)
            f.flush()
            res.append(row)
            print(f"[{k:2d}/{len(rows)}] {Path(r['image']).name:26s} true {true} guess {row['guess']:4s} "
                  f"ratio {ratio:.2f} ({n} words)  CER fixed {100 * row['cer_fixed']:.1f} "
                  f"one {100 * row['cer_one']:.1f} two {100 * row['cer_two']:.1f} %")
    report(res, thr)
    print(f"-> {out_csv}")


def mean(rows, key):
    v = [float(r[key]) for r in rows]
    return sum(v) / len(v) if v else float("nan")


def report(res, thr):
    print("\n=== Is the language right? (threshold %.2f) ===" % thr)
    for lg in ("en", "vi"):
        g = [r for r in res if r["true_lang"] == lg]
        if g:
            print(f"  {lg}: {sum(r['correct'] for r in g)}/{len(g)} pages right "
                  f"({100 * sum(r['correct'] for r in g) / len(g):.0f} %)")
    if res:
        print(f"  all: {100 * sum(r['correct'] for r in res) / len(res):.1f} %   (target >= 95 %)")
    en = [float(r["vi_ratio"]) for r in res if r["true_lang"] == "en"]
    vi = [float(r["vi_ratio"]) for r in res if r["true_lang"] == "vi"]
    if en and vi:
        print(f"\n=== vi_ratio: largest English {max(en):.3f}, smallest Vietnamese {min(vi):.3f} ===")
        if max(en) < min(vi):
            print(f"  the two groups do not overlap; any threshold in ({max(en):.3f}, {min(vi):.3f}] is right "
                  f"for every photo, the middle is {(max(en) + min(vi)) / 2:.3f}")
        else:
            print("  the groups overlap: no single threshold is right for every photo")
        print("  threshold  pages right")
        for th in THRESHOLDS:
            ok = sum(x < th for x in en) + sum(x >= th for x in vi)
            print(f"     {th:5.2f}   {ok}/{len(en) + len(vi)}")
    print("\n=== CER (mean) and OCR time (mean), per language ===")
    print("  lang  fixed   one_pass  two_pass |  t fixed  t one_pass  t two_pass")
    for lg in ("en", "vi"):
        g = [r for r in res if r["true_lang"] == lg]
        if g:
            print(f"  {lg}   {100 * mean(g, 'cer_fixed'):5.2f}%  {100 * mean(g, 'cer_one'):6.2f}%  "
                  f"{100 * mean(g, 'cer_two'):6.2f}% |  {mean(g, 't_fixed_s'):6.2f}s  "
                  f"{mean(g, 't_one_s'):8.2f}s  {mean(g, 't_two_s'):8.2f}s")


if __name__ == "__main__":
    main()
