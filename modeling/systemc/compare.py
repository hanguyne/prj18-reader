"""
compare.py - SystemC prediction against the real time on the Pi, capture by capture.

    cd modeling/systemc && make && make compare

Data: eval/results/pi_20261223/device_captures.csv (times measured on the Pi) and sentences.csv
(length of the text and of every sentence, made by sentence_lengths.py).

A. The model gets the step times measured for the same capture. This only checks the structure
   of the model: what is left is the time that belongs to no step (threads, audio blocks).
B. The model does not see the page it predicts. From the other 9 pages it takes
       t_cap, t_pre = means;   t_ocr = a + b * characters;   t_tts = c + rtf * audio length
   and gets only the text length and the sentence lengths of the new page. This is a prediction.
Then the average page: whole page synthesized first, against sentence by sentence.

Output: compare_captures.csv, compare_summary.md, params_pi.txt (the average page).
"""
import re
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RES = HERE.parents[1] / "eval" / "results" / "pi_20261223"


def run(params, mode="pipeline", name="params_run.txt"):
    """Run ./pipeline with these parameters; return (ttfa, total, underruns)."""
    f = HERE / name
    f.write_text("# made by compare.py\n" + "".join(
        f"{k} = {', '.join(f'{x:.2f}' for x in v) if isinstance(v, list) else f'{v:.4f}'}\n"
        for k, v in params.items()), encoding="utf-8")
    out = subprocess.run([str(HERE / "pipeline"), str(f), f"mode={mode}"], capture_output=True, text=True).stdout
    r = re.search(r"RESULT mode=\S+ ttfa=([\d.]+) total=([\d.]+) underruns=(\d+)", out)
    if name == "params_run.txt":
        f.unlink()
    return float(r[1]), float(r[2]), int(r[3])


def fit(d):
    """Parameters from measured captures: means and two straight lines."""
    b_ocr, a_ocr = np.polyfit(d.chars, d.t_ocr, 1)
    rtf, fixed = np.polyfit(d.first_s, d.t_tts1, 1)
    return dict(t_cap=d.t_cap.mean(), t_pre=d.t_pre.mean(), a=a_ocr, b=b_ocr, fixed=max(0, fixed), rtf=rtf)


def main():
    d = pd.read_csv(RES / "device_captures.csv").merge(pd.read_csv(HERE / "sentences.csv"), on="image")
    d["secs"] = d.sentence_s.str.split().apply(lambda v: [float(x) for x in v])
    d["first_s"] = d.secs.str[0]
    rows = []
    for r in d.itertuples():
        k = fit(d[d.page != r.page])
        same = run(dict(t_cap=r.t_cap, t_pre=r.t_pre, t_ocr=r.t_ocr, tts_fixed=r.t_tts1, rtf=0.0, sentence_s=r.secs))
        new = run(dict(t_cap=k["t_cap"], t_pre=k["t_pre"], t_ocr=k["a"] + k["b"] * r.chars,
                       tts_fixed=k["fixed"], rtf=k["rtf"], sentence_s=r.secs))
        rows.append(dict(image=r.image, page=r.page, measured=r.ttfa, same_times=same[0], new_page=new[0],
                         underruns=new[2]))
    c = pd.DataFrame(rows)
    c.round(3).to_csv(HERE / "compare_captures.csv", index=False)

    k, n = fit(d), int(round(d.secs.str.len().mean()))
    avg = float(np.mean([s for v in d.secs for s in v[1:]]))
    page = dict(t_cap=k["t_cap"], t_pre=k["t_pre"], t_ocr=d.t_ocr.mean(), tts_fixed=k["fixed"], rtf=k["rtf"],
                sentence_s=[float(d.first_s.mean())] + [avg] * (n - 1))
    pipe, seq = run(page, name="params_pi.txt"), run(page, "sequential", "params_pi.txt")

    out = ["# Mô hình SystemC so với số đo trên Pi", "",
           f"{len(c)} lần chụp, {c.page.nunique()} trang. Thời gian từ lúc bấm CHỤP đến khi nghe câu đầu (giây).", "",
           "| trang | đo trên Pi | mô hình, thời gian đo của chính lần chụp | mô hình, chưa biết trang này | sai lệch % |",
           "|---|---|---|---|---|"]
    for p, g in c.groupby("page"):
        m = g[["measured", "same_times", "new_page"]].mean()
        out.append(f"| {p} | {m.measured:.2f} | {m.same_times:.2f} | {m.new_page:.2f} | "
                   f"{100 * (m.new_page / m.measured - 1):+.1f} |")
    e_same, e_new = c.same_times - c.measured, c.new_page - c.measured
    out += ["", f"- Cùng thời gian đo: sai lệch trung bình {e_same.mean():+.3f} s, lớn nhất {e_same.abs().max():.3f} s.",
            f"- Trang chưa biết: sai số tuyệt đối trung bình {e_new.abs().mean():.2f} s "
            f"({100 * (e_new.abs() / c.measured).mean():.1f} %), lớn nhất {e_new.abs().max():.2f} s "
            f"({c.image[e_new.abs().idxmax()]}, {c.page[e_new.abs().idxmax()]}).",
            f"- Khớp trên cả 10 trang: t_ocr = {k['a']:.2f} + {1000 * k['b']:.2f} s mỗi 1000 ký tự; "
            f"t_tts = {k['fixed']:.3f} + {k['rtf']:.3f} x độ dài câu.",
            f"- Số lần loa phải chờ giọng đọc theo mô hình: {int(c.underruns.sum())} trong {len(c)} trang.", "",
            f"Trang trung bình ({n} câu), tốc độ 1.0:", "",
            "| cách đọc | nghe câu đầu sau (s) | đọc xong trang sau (s) |", "|---|---|---|",
            f"| tạo giọng cả trang rồi mới phát | {seq[0]:.2f} | {seq[1]:.1f} |",
            f"| vừa phát vừa tạo giọng câu sau (đang dùng) | {pipe[0]:.2f} | {pipe[1]:.1f} |", ""]
    (HERE / "compare_summary.md").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
