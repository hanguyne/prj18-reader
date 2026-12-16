"""
latency_report.py - summary of the measurements in eval/results/timings.csv
(latency report, CLAUDE.md 1.4b1).

    python eval/latency_report.py                       # all rows of this device
    python eval/latency_report.py --last                 # only the latest run of main.py
    python eval/latency_report.py --run 20261216-173000  # one run of main.py (run id prefix)
    python eval/latency_report.py --device pi5

Prints, for each stage: number of values, mean, standard deviation, slowest;
how many sessions read a page / ended with each error; and the TTFA target
(mean <= 3 s, slowest <= 6 s).
"""
import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
from metrics import device_name   # noqa: E402

STAGES = [("t_cap", "chụp ảnh (s)"), ("t_pre", "làm sạch ảnh (s)"), ("t_ocr", "OCR (s)"),
          ("t_tts1", "giọng câu đầu (s)"), ("ttfa", "TTFA (s)"), ("rtf", "RTF của TTS"),
          ("sharpness", "độ nét"), ("skew_deg", "góc nghiêng (độ)"),
          ("n_sentences", "số câu"), ("t_beep_ms", "bấm -> píp (ms)"),
          ("t_pause_ms", "tạm dừng -> tắt tiếng (ms)")]
ERRORS = {1: "lỗi camera", 2: "không thấy trang", 3: "ảnh mờ", 4: "không có chữ", 5: "chưa có trang"}


def report(csv_path, run=None, device=None, last=False):
    d = pd.read_csv(csv_path)
    device = device or device_name()
    d = d[d.device == device]
    if last and not d.empty:
        run = str(d.run_id.iloc[-1])[:15]          # "YYYYMMDD-HHMMSS" of the latest run
    if run:
        d = d[d.run_id.astype(str).str.startswith(run)]
    if d.empty:
        print(f"No rows for device {device}" + (f", run {run}" if run else ""))
        return
    sessions = d[~d.run_id.astype(str).str.endswith("-btn")].run_id.nunique()
    err = d[d.stage == "error"]
    n_err = err.value.astype(float).astype(int).value_counts().to_dict()
    n_read = d[d.stage == "ttfa"].run_id.nunique()

    print(f"\n=== Đánh giá: {device}" + (f", run {run}" if run else "") + " ===")
    print(f"Số lần chụp: {sessions}   đọc được: {n_read}   lỗi: "
          + (", ".join(f"{ERRORS.get(k, k)} x{v}" for k, v in sorted(n_err.items())) or "không"))
    num = d[d.stage != "error"].copy()
    num["value"] = pd.to_numeric(num.value, errors="coerce")
    print(f"\n{'bước':30s} {'n':>4s} {'trung bình':>11s} {'lệch chuẩn':>11s} {'chậm nhất':>10s}")
    for key, label in STAGES:
        v = num[num.stage == key].value.dropna()
        if len(v):
            sd = f"{v.std():11.3f}" if len(v) > 1 else f"{'-':>11s}"
            print(f"{label:30s} {len(v):4d} {v.mean():11.3f} {sd} {v.max():10.3f}")
    t = num[num.stage == "ttfa"].value.dropna()
    if len(t):
        ok_mean, ok_max = t.mean() <= 3.0, t.max() <= 6.0
        print(f"\nChỉ tiêu TTFA: trung bình {t.mean():.2f} s (≤ 3 s: {'ĐẠT' if ok_mean else 'CHƯA ĐẠT'}), "
              f"chậm nhất {t.max():.2f} s (≤ 6 s: {'ĐẠT' if ok_max else 'CHƯA ĐẠT'})")
    temp = pd.to_numeric(d.temp_c, errors="coerce").dropna()
    if len(temp):
        print(f"Nhiệt độ CPU: cao nhất {temp.max():.1f} °C")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--csv", default=str(ROOT / "eval" / "results" / "timings.csv"))
    ap.add_argument("--run", default=None, help="run id prefix, e.g. 20261216-173000")
    ap.add_argument("--device", default=None, help="default: this device")
    ap.add_argument("--last", action="store_true", help="only the latest run")
    a = ap.parse_args()
    report(a.csv, a.run, a.device, a.last)


if __name__ == "__main__":
    main()
