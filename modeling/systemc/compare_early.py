"""
compare_early.py - SystemC model with early speech (mode early) against the Pi, 29/12/2026.

    make -C modeling/systemc pipeline
    .venv/bin/python modeling/systemc/compare_early.py

Data: eval/results/pi_20261229/device_captures.csv (60 captures) and sentences_early.csv (made by
sentence_lengths_early.py). The comparison of 23/12, used in the final report, stays in compare.py.

A. The model gets the step times measured for the same capture: checks only its structure.
B. The model does not see the page it predicts. From the other pages it takes
       t_cap = mean of the first captures of a run, or of the later ones (fast photo);  t_pre = mean;
       t_head and t_ocr = a + b * letters of the page;   t_tts = c + rtf * audio length
   and gets only the text length and the sentence lengths of the new page.
Compared: time until the first sentence, and the speech left when the whole page has been read
(t_spare on the Pi: it says how far the voice is from a silence in the middle of the page).
Then what each change of 29/12 brings, for the average page.

Output: compare_early_captures.csv, compare_early_summary.md, params_early.txt (the average page).
"""
import re
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
RES = HERE.parents[1] / "eval" / "results"


def run(params, mode="early", name="params_run.txt"):
    """Run ./pipeline with these parameters; return its RESULT line as a dict."""
    f = HERE / name
    f.write_text("# made by compare_early.py\nmode = early\n" + "".join(
        f"{k} = {', '.join(f'{x:.2f}' for x in v) if isinstance(v, list) else v if isinstance(v, int) else f'{v:.4f}'}\n"
        for k, v in params.items()), encoding="utf-8")
    out = subprocess.run([str(HERE / "pipeline"), str(f), f"mode={mode}"], capture_output=True, text=True).stdout
    if name == "params_run.txt":
        f.unlink()
    return {k: float(v) for k, v in re.findall(r"(\w+)=([\d.]+)", out[out.index("RESULT"):])}


def fit(d):
    """Parameters from measured captures: means and straight lines."""
    rtf, fixed = np.polyfit(d.first_s, d.t_tts1, 1)
    return dict(cap_first=d.t_cap[d["first"]].mean(), cap_next=d.t_cap[~d["first"]].mean(), t_pre=d.t_pre.mean(),
                head=np.polyfit(d.chars, d.t_head, 1), ocr=np.polyfit(d.chars, d.t_ocr, 1),
                fixed=max(0, fixed), rtf=rtf)


def spare_like_pi(r, gap=0.15, lookahead=2):
    """Player.spare() as the program computes it: a sentence that is not synthesized yet is guessed
    from its letters (14 per second), only the others have their real length."""
    head = [s + gap for s in r.secs[:r.n_head]]
    letters = [int(x) for x in r.head_letters.split()]
    t, i = r.t_ocr, 0                                    # the OCR starts with the voice
    while i < len(head) and t >= head[i]:
        t, i = t - head[i], i + 1
    left = sum(head[j] if j <= i + lookahead else letters[j] / 14.0 + gap for j in range(i, len(head)))
    return max(0.0, left - t)


def main():
    d = pd.read_csv(RES / "pi_20261229" / "device_captures.csv").rename(columns={"trang": "page"})
    d = d.merge(pd.read_csv(HERE / "sentences_early.csv"), on="page")
    d["first"] = d.session.str.endswith("-001")          # first photo after the program was started
    d["secs"] = d.sentence_s.str.split().apply(lambda v: [float(x) for x in v])
    d["first_s"] = d.secs.str[0]
    rows = []
    for r in d.itertuples():
        k = fit(d[d.page != r.page])
        same = run(dict(t_cap=r.t_cap, t_pre=r.t_pre, t_head=r.t_head, t_ocr=r.t_ocr, n_head=int(r.n_head),
                        tts_fixed=r.t_tts1, rtf=0.0, sentence_s=r.secs))
        new = run(dict(t_cap=k["cap_first"] if r.first else k["cap_next"], t_pre=k["t_pre"],
                       t_head=np.polyval(k["head"], r.chars), t_ocr=np.polyval(k["ocr"], r.chars),
                       n_head=int(r.n_head), tts_fixed=k["fixed"], rtf=k["rtf"], sentence_s=r.secs))
        rows.append(dict(image=r.image, page=r.page, first=r.first, measured=r.ttfa, same_times=same["ttfa"],
                         new_page=new["ttfa"], spare_measured=r.t_spare, spare_same_times=same["spare"],
                         spare_like_pi=spare_like_pi(r),
                         spare_new_page=new["spare"], underruns=int(new["underruns"])))
    c = pd.DataFrame(rows).sort_values("image")
    c.round(3).to_csv(HERE / "compare_early_captures.csv", index=False)

    # the average page; t_ocr without early speech: measured on 23/12 (nothing else ran beside it)
    old = pd.read_csv(RES / "pi_20261223" / "device_captures.csv")
    k, n = fit(d), int(round(d.secs.str.len().mean()))
    avg = float(np.mean([s for v in d.secs for s in v[1:]]))
    page = dict(t_cap=k["cap_next"], t_pre=k["t_pre"], t_head=d.t_head.mean(), t_ocr=d.t_ocr.mean(),
                n_head=int(round(d.n_head.mean())), tts_fixed=k["fixed"], rtf=k["rtf"],
                sentence_s=[float(d.first_s.mean())] + [avg] * (n - 1))
    slow = dict(page, t_cap=k["cap_first"])
    alone = float(old.t_ocr.mean())
    neither = run(dict(slow, t_ocr=alone), "pipeline")
    fast_only = run(dict(page, t_ocr=alone), "pipeline")
    early_only = run(slow)
    both = run(page, name="params_early.txt")
    limit = both["spare"] + page["t_ocr"]

    out = ["# Mô hình SystemC có \"nói sớm\" so với số đo trên Pi (29/12/2026)", "",
           f"{len(c)} lần chụp, {c.page.nunique()} trang. Trung bình từng trang, đơn vị giây. \"Trang chưa biết\": tham số chỉ lấy "
           "từ 9 trang còn lại.", "",
           "| trang | nghe câu đầu: đo | mô hình, thời gian đo của chính lần chụp | mô hình, trang chưa biết | sai lệch % "
           "| loa còn nói: đo | mô hình, trang chưa biết |", "|---|---|---|---|---|---|---|"]
    for p, g in c.groupby("page"):
        m = g.drop(columns=["image", "page"]).mean()
        out.append(f"| {p} | {m.measured:.2f} | {m.same_times:.2f} | {m.new_page:.2f} | "
                   f"{100 * (m.new_page / m.measured - 1):+.1f} | {m.spare_measured:.1f} | {m.spare_new_page:.1f} |")
    e_same, e_new = c.same_times - c.measured, c.new_page - c.measured
    s_same, s_new = c.spare_same_times - c.spare_measured, c.spare_new_page - c.spare_measured
    s_pi = c.spare_like_pi - c.spare_measured
    worst = e_new.abs().idxmax()
    out += ["", "\"Loa còn nói\" = số giây loa còn để nói lúc máy đọc xong cả trang; về 0 thì loa im lặng giữa trang.", "",
            f"- Nghe câu đầu, cùng thời gian đo: sai lệch trung bình {e_same.mean():+.3f} s, lớn nhất {e_same.abs().max():.3f} s.",
            f"- Nghe câu đầu, trang chưa biết: sai số tuyệt đối trung bình {e_new.abs().mean():.2f} s "
            f"({100 * (e_new.abs() / c.measured).mean():.1f} %), lớn nhất {e_new.abs().max():.2f} s ({c.image[worst]}, {c.page[worst]}).",
            f"- Loa còn nói, cùng thời gian đo: sai số tuyệt đối trung bình {s_same.abs().mean():.1f} s, lớn nhất {s_same.abs().max():.1f} s; "
            f"trang chưa biết: {s_new.abs().mean():.1f} s, lớn nhất {s_new.abs().max():.1f} s.",
            f"- Vì sao \"loa còn nói\" lệch: Pi không đo mà ước lượng, câu nào chưa tạo giọng thì tính 14 chữ mỗi giây. Tính đúng theo "
            f"cách đó thì chỉ còn lệch trung bình {s_pi.abs().mean():.1f} s, lớn nhất {s_pi.abs().max():.1f} s. Vậy số của Pi hơi cao, "
            f"nhất là khi còn nhiều câu; số của mô hình (độ dài thật của từng câu) sát thực tế hơn.",
            f"- Khớp trên cả 10 trang: t_head = {k['head'][1]:.2f} + {1000 * k['head'][0]:.2f} s mỗi 1000 ký tự của trang; "
            f"t_ocr = {k['ocr'][1]:.2f} + {1000 * k['ocr'][0]:.2f} s mỗi 1000 ký tự; "
            f"t_tts = {k['fixed']:.3f} + {k['rtf']:.3f} x độ dài câu; chụp {k['cap_first']:.2f} s lần đầu, {k['cap_next']:.2f} s các lần sau.",
            f"- Số lần loa phải chờ theo mô hình: {int(c.underruns.sum())} trong {len(c)} lần chụp.", "",
            f"## Mỗi thay đổi giúp được bao nhiêu (mô phỏng, trang trung bình {n} câu)", "",
            "| cách chạy | nghe câu đầu sau (s) |", "|---|---|",
            f"| như 23/12: chờ đèn 2 s, đọc xong cả trang rồi mới nói | {neither['ttfa']:.2f} |",
            f"| chỉ chụp nhanh | {fast_only['ttfa']:.2f} |",
            f"| chỉ nói sớm (trang đầu sau khi mở máy) | {early_only['ttfa']:.2f} |",
            f"| cả hai (từ trang thứ hai) | {both['ttfa']:.2f} |", "",
            f"Hai dòng đầu dùng thời gian OCR cả trang đo ngày 23/12 ({alone:.2f} s), vì khi đó OCR không phải chạy cạnh giọng đọc.", "",
            f"Với trang trung bình, OCR cả trang được phép lâu đến khoảng {limit:.0f} s thì loa mới bắt đầu phải chờ (đang là "
            f"{page['t_ocr']:.1f} s).", ""]
    (HERE / "compare_early_summary.md").write_text("\n".join(out), encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
