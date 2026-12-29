"""
eval_device.py - accuracy AND latency of the real device (Pi camera, light, whole program).

1. On the Pi, measure one page at a time (N automatic captures of the same page):
       bash deploy/run_pi.sh --bench 5 --page en_p01
       bash deploy/run_pi.sh --bench 5 --page vi_p07 --angle 10      # page turned by about 10 degrees
2. When all pages are done, still on the Pi:
       bash deploy/eval_pi.sh

Only captures made with --page are used (eval/results/timings.csv). The text is what was really
spoken, processed_out/<name>_spoken.txt (since 29/12; without that file the text is read again from
<name>_clean.png, the image Tesseract read during the session), compared with dataset/ground_truth/<page>.txt. CER / WER: see eval_accuracy.py.
A capture that ended with an error (e.g. "page not found") has no text: it is counted in
the column "đọc được", not in the CER.

Output: eval/results/device_captures.csv (one row per photo) and device_summary.md (tables).
"""
import argparse
import sys
from pathlib import Path

import cv2
import jiwer
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
import config                                    # noqa: E402
from eval_accuracy import norm                   # noqa: E402
from pipeline import read_text                   # noqa: E402

TIMES = ["t_cap", "t_pre", "t_head", "t_tts1", "ttfa", "t_ocr", "t_spare"]


def sessions(csv_path, since=None):
    """One dict per capture made with --page."""
    d = pd.read_csv(csv_path, dtype={"value": str})
    if since:
        d = d[d.time >= since]
    out = []
    for sid, g in d.groupby("run_id", sort=True):
        v = g.drop_duplicates("stage").set_index("stage").value
        if "page" not in v:
            continue
        cap = g[g.stage == "t_cap"].image
        r = {"session": sid, "device": g.device.iloc[0], "page": v["page"], "angle": int(v.get("angle", 0)),
             "image": cap.iloc[0] if len(cap) else "", "error": v.get("error", ""),
             "lang": next((s[5:] for s in v.index if s.startswith("lang_")), "")}
        r.update({k: float(v[k]) if k in v else None for k in TIMES})
        out.append(r)
    return out


def table(d, by):
    """Markdown table: one line per group."""
    head = ["số lần chụp", "đọc được", "đúng ngôn ngữ", "CER %", "CER cao nhất %", "WER %",
            "chụp (s)", "làm sạch (s)", "OCR đầu trang (s)", "giọng câu đầu (s)",
            "bấm đến khi nghe (s)", "OCR cả trang (s)", "loa còn nói được (s)", "lệch chuẩn", "chậm nhất (s)"]
    lines = [f"| {' | '.join(by + head)} |", "|" + "---|" * (len(by) + len(head))]
    num = lambda x, n=2: "-" if pd.isna(x) else f"{x:.{n}f}"  # noqa: E731
    for key, g in d.groupby(by):
        ok = g[g.cer.notna()]
        cells = [str(k) for k in (key if isinstance(key, tuple) else (key,))]
        cells += [str(len(g)), str(len(ok)), str(int(ok.lang_ok.sum())), num(100 * ok.cer.mean()),
                  num(100 * ok.cer.max()), num(100 * ok.wer.mean())]
        cells += [num(g[k].mean()) for k in TIMES] + [num(g.ttfa.std()), num(g.ttfa.max())]
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", help="only captures from this time on, e.g. 2026-12-23T14:00")
    ap.add_argument("--set", action="append", default=[], help="config override (same as while measuring)")
    a = ap.parse_args()
    cfg = config.load(overrides=["language=auto"] + a.set)
    res = config.path(cfg, cfg["log_dir"])
    clean = config.path(cfg, cfg["debug"].get("processed_dir") or "processed_out")
    log = res / "timings.csv"
    rows = sessions(log, a.since) if log.exists() else []
    if not rows:
        raise SystemExit("No capture with --page in timings.csv. First: bash deploy/run_pi.sh --bench 5 --page en_p01")

    for k, r in enumerate(rows, 1):
        r["cer"] = r["wer"] = r["lang_ok"] = None
        note = f"error {r['error']}"
        if not r["error"]:
            f = clean / f"{Path(r['image']).stem}_clean.png"
            if not f.exists():                   # photo from a file (laptop): named after the session
                f = clean / f"{r['session']}_clean.png"
            img = cv2.imread(str(f), cv2.IMREAD_GRAYSCALE)
            if img is None:
                raise SystemExit(f"Missing image: {f}  (do not delete processed_out/ before this step)")
            gt = norm((config.path(cfg, cfg["dataset_dir"]) / "ground_truth" / f"{r['page']}.txt")
                      .read_text(encoding="utf-8"))
            spoken = f.with_name(f.name.replace("_clean.png", "_spoken.txt"))
            text = norm(spoken.read_text(encoding="utf-8") if spoken.exists() else read_text(img, cfg)[0])
            r["cer"] = jiwer.cer(gt, text) if text else 1.0
            r["wer"] = jiwer.wer(gt, text) if text else 1.0
            r["lang_ok"] = r["lang"] == r["page"][:2]
            note = f"CER {100 * r['cer']:.2f} %"
        print(f"[{k}/{len(rows)}] {r['page']} {r['angle']} deg  {r['image']}  {note}", flush=True)

    d = pd.DataFrame(rows)
    for c in ("cer", "wer", *TIMES):
        d[c] = pd.to_numeric(d[c])
    d["ngôn ngữ"] = d.page.str[:2]
    d = d.rename(columns={"page": "trang", "angle": "góc"})
    d.round(4).to_csv(res / "device_captures.csv", index=False)
    text = "\n\n".join([
        "# Kết quả đo trên thiết bị",
        f"{len(d)} lần chụp, {d.trang.nunique()} trang, thiết bị: {', '.join(sorted(d.device.unique()))}. "
        "CER, WER: tỉ lệ ký tự, từ đọc sai so với đáp án, tính trên các lần đọc được.",
        "## Theo ngôn ngữ và góc đặt trang", table(d, ["ngôn ngữ", "góc"]),
        "## Theo từng trang", table(d, ["trang", "góc"])]) + "\n"
    (res / "device_summary.md").write_text(text, encoding="utf-8")
    print("\n" + text + f"\n-> {res / 'device_captures.csv'}\n-> {res / 'device_summary.md'}")


if __name__ == "__main__":
    main()
