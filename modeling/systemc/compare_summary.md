# Mô hình SystemC so với số đo trên Pi

50 lần chụp, 10 trang. Thời gian từ lúc bấm CHỤP đến khi nghe câu đầu (giây).

| trang | đo trên Pi | mô hình, thời gian đo của chính lần chụp | mô hình, chưa biết trang này | sai lệch % |
|---|---|---|---|---|
| en_p01 | 7.66 | 7.62 | 7.91 | +3.1 |
| en_p05 | 6.91 | 6.87 | 6.67 | -3.5 |
| en_p07 | 7.98 | 7.92 | 8.14 | +2.0 |
| en_p10 | 6.90 | 6.85 | 6.91 | +0.1 |
| en_p11 | 8.00 | 7.95 | 7.85 | -1.9 |
| vi_p01 | 8.19 | 8.14 | 7.85 | -4.2 |
| vi_p04 | 6.56 | 6.52 | 6.45 | -1.7 |
| vi_p06 | 7.18 | 7.12 | 7.06 | -1.7 |
| vi_p07 | 7.27 | 7.21 | 7.19 | -1.1 |
| vi_p08 | 6.46 | 6.41 | 6.62 | +2.4 |

- Cùng thời gian đo: sai lệch trung bình -0.051 s, lớn nhất 0.090 s.
- Trang chưa biết: sai số tuyệt đối trung bình 0.19 s (2.5 %), lớn nhất 0.58 s (2026-12-23_10-30-04.jpg, en_p05).
- Khớp trên cả 10 trang: t_ocr = 1.30 + 0.79 s mỗi 1000 ký tự; t_tts = 0.032 + 0.110 x độ dài câu.
- Số lần loa phải chờ giọng đọc theo mô hình: 0 trong 50 trang.

Trang trung bình (29 câu), tốc độ 1.0:

| cách đọc | nghe câu đầu sau (s) | đọc xong trang sau (s) |
|---|---|---|
| tạo giọng cả trang rồi mới phát | 22.81 | 163.4 |
| vừa phát vừa tạo giọng câu sau (đang dùng) | 7.26 | 147.9 |
