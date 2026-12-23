"""
compare_shear.py - before / after for the "shear" step (E9, docs/nhat-ky-loi.md section 8).

    python eval/compare_shear.py                       # dataset/en + captures/, with OCR (CER)
    python eval/compare_shear.py --dir dataset/en --limit 6
    python eval/compare_shear.py captures/2026-12-18_13-00-09.jpg dataset/en/en_p03_L0_A0.jpg
    python eval/compare_shear.py --truth dataset/ground_truth/en_p03.txt captures/2026-12-18_13-00-09.jpg

For every photo the page is found and flattened once (settings of config.yaml), then cleaned
twice: without the shear step and with it. It prints what the shear step measured (line angle
at the top and bottom of the page), whether it acted, its time, and the CER of both versions
against dataset/ground_truth (photos from captures/ have no ground truth: use --truth, or they
only get the shear columns; the file name 2026-..._13-00-09 is not a dataset name).

Output: eval/results/laptop/shear_compare.csv  (evidence for E9).
Go back at any time: remove "shear" from preprocess.steps in config.yaml.
"""
import argparse
import csv
import re
import sys
import unicodedata
from pathlib import Path

import cv2
import jiwer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
import config                                          # noqa: E402
import pipeline                                        # noqa: E402


def norm(s):
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", s)).strip()


def gt_for(photo, cfg):
    m = re.match(r"([a-z]{2})_p(\d+)_", photo.name)
    if not m:
        return None
    f = config.path(cfg, cfg["dataset_dir"]) / "ground_truth" / f"{m.group(1)}_p{m.group(2)}.txt"
    return f if f.exists() else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("photos", nargs="*")
    ap.add_argument("--dir", default=None)
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--truth", default=None, help="ground truth file for the given photos")
    ap.add_argument("--lang", default="en")
    ap.add_argument("--set", action="append", default=[], help="config override, e.g. ocr.psm=4")
    args = ap.parse_args()

    cfg = config.load(overrides=args.set)
    pp = cfg["preprocess"]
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

    steps_off = [s for s in pp["steps"] if s not in ("page", "shear")]
    steps_on = [s for s in pp["steps"] if s != "page"]
    if "shear" not in steps_on:                          # shear is off in config.yaml: still compare
        i = steps_on.index("deskew") + 1 if "deskew" in steps_on else 0
        steps_on = steps_on[:i] + ["shear"] + steps_on[i:]

    out = config.path(cfg, cfg["log_dir"]) / "laptop" / "shear_compare.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    fields = ["image", "page_found", "shear_applied", "skip", "angle_top", "angle_bottom",
              "change_deg", "shear_ms", "cer_off", "cer_on"]
    rows = []
    print(f"{len(files)} photos; steps off: {steps_off}   on: {steps_on}")
    print(f"{'photo':30s} {'angle top->bottom':>20s} {'shear':>9s} {'ms':>5s}   CER off -> on")
    with open(out, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        for f in files:
            img = cv2.imread(str(f))
            if img is None:
                print("  cannot read", f)
                continue
            page, _ = pipeline.find_page(img, cfg)
            row = dict.fromkeys(fields, "")
            row["image"], row["page_found"] = f.name, page is not None
            if page is None:
                w.writerow(row); fh.flush(); rows.append(row)
                print(f"{f.name:30s} {'no page (error 2)':>20s}")
                continue
            c_off, _ = pipeline.preprocess(page, steps_off, pp["long_side"], **pipeline.page_opts(pp))
            c_on, info = pipeline.preprocess(page, steps_on, pp["long_side"], **pipeline.page_opts(pp))
            sh = info.get("shear", {})
            H = c_on.shape[0]
            row["shear_applied"] = bool(sh.get("applied"))
            row["skip"] = sh.get("skip", "")
            if "a_deg" in sh:
                row["angle_top"] = sh["a_deg"]
                row["angle_bottom"] = round(sh["a_deg"] + sh["slope_deg_per_1000px"] * H / 1000, 2)
                row["change_deg"] = sh["change_deg"]
            row["shear_ms"] = round(info["t_steps"].get("shear", 0) * 1000)
            gt_file = Path(args.truth) if args.truth else gt_for(f, cfg)
            if gt_file is not None and gt_file.exists():
                gt = norm(gt_file.read_text(encoding="utf-8"))
                if row["shear_applied"]:
                    t_off, _ = pipeline.read_text(c_off, cfg, args.lang)
                    t_on, _ = pipeline.read_text(c_on, cfg, args.lang)
                    row["cer_off"] = round(jiwer.cer(gt, norm(t_off)), 4)
                    row["cer_on"] = round(jiwer.cer(gt, norm(t_on)), 4)
                else:                                    # image not changed: same text, OCR once
                    t_off, _ = pipeline.read_text(c_off, cfg, args.lang)
                    row["cer_off"] = row["cer_on"] = round(jiwer.cer(gt, norm(t_off)), 4)
            w.writerow(row); fh.flush(); rows.append(row)
            ang = "" if row["angle_top"] == "" else f"{row['angle_top']:+.2f} -> {row['angle_bottom']:+.2f}"
            sh_txt = "applied" if row["shear_applied"] else f"skip:{row['skip']}"
            cer = "" if row["cer_off"] == "" else f"{100*row['cer_off']:5.1f} % -> {100*row['cer_on']:5.1f} %"
            print(f"{f.name:30s} {ang:>20s} {sh_txt:>9s} {row['shear_ms']:>5} ms  {cer}")

    ok = [r for r in rows if r["page_found"]]
    both = [r for r in rows if r["cer_off"] != "" and r["cer_on"] != ""]
    print(f"\npages found {len(ok)}/{len(rows)};  shear applied on {sum(bool(r['shear_applied']) for r in ok)}")
    if both:
        m0 = 100 * sum(r["cer_off"] for r in both) / len(both)
        m1 = 100 * sum(r["cer_on"] for r in both) / len(both)
        worse = [r for r in both if r["cer_on"] - r["cer_off"] > 0.01]
        print(f"mean CER over {len(both)} photos with ground truth: off {m0:.2f} %   on {m1:.2f} %")
        print(f"photos where CER grows by more than 1 point: {len(worse)}"
              + "".join(f"\n   {r['image']}: {100*r['cer_off']:.1f} % -> {100*r['cer_on']:.1f} %" for r in worse))
    ms = [r["shear_ms"] for r in ok if r["shear_ms"] != ""]
    if ms:
        print(f"time of the shear step: mean {sum(ms)/len(ms):.0f} ms, max {max(ms)} ms (this computer, not the Pi)")
    print(f"-> {out}")


if __name__ == "__main__":
    main()
