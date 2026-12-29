# Mô hình SystemC có "nói sớm" so với số đo trên Pi (29/12/2026)

60 lần chụp, 10 trang. Trung bình từng trang, đơn vị giây. "Trang chưa biết": tham số chỉ lấy từ 9 trang còn lại.

| trang | nghe câu đầu: đo | mô hình, thời gian đo của chính lần chụp | mô hình, trang chưa biết | sai lệch % | loa còn nói: đo | mô hình, trang chưa biết |
|---|---|---|---|---|---|---|
| en_p01 | 4.29 | 4.26 | 4.33 | +0.9 | 66.7 | 55.5 |
| en_p05 | 3.85 | 3.81 | 3.90 | +1.4 | 37.4 | 30.8 |
| en_p07 | 4.05 | 4.01 | 4.34 | +7.3 | 22.5 | 19.4 |
| en_p10 | 3.99 | 3.94 | 4.01 | +0.6 | 11.2 | 10.2 |
| en_p11 | 4.39 | 4.33 | 4.17 | -4.9 | 14.2 | 14.2 |
| vi_p03 | 3.84 | 3.81 | 3.89 | +1.3 | 36.1 | 25.9 |
| vi_p04 | 3.65 | 3.59 | 3.71 | +1.6 | 24.4 | 21.4 |
| vi_p06 | 4.34 | 4.29 | 3.86 | -11.1 | 12.2 | 12.7 |
| vi_p07 | 4.09 | 4.04 | 3.92 | -4.1 | 16.1 | 15.1 |
| vi_p08 | 3.87 | 3.81 | 3.78 | -2.3 | 8.2 | 8.2 |

"Loa còn nói" = số giây loa còn để nói lúc máy đọc xong cả trang; về 0 thì loa im lặng giữa trang.

- Nghe câu đầu, cùng thời gian đo: sai lệch trung bình -0.044 s, lớn nhất 0.088 s.
- Nghe câu đầu, trang chưa biết: sai số tuyệt đối trung bình 0.15 s (3.9 %), lớn nhất 0.71 s (2026-12-29_18-09-18.jpg, vi_p06).
- Loa còn nói, cùng thời gian đo: sai số tuyệt đối trung bình 4.5 s, lớn nhất 11.2 s; trang chưa biết: 4.5 s, lớn nhất 11.5 s.
- Vì sao "loa còn nói" lệch: Pi không đo mà ước lượng, câu nào chưa tạo giọng thì tính 14 chữ mỗi giây. Tính đúng theo cách đó thì chỉ còn lệch trung bình 0.4 s, lớn nhất 3.5 s. Vậy số của Pi hơi cao, nhất là khi còn nhiều câu; số của mô hình (độ dài thật của từng câu) sát thực tế hơn.
- Khớp trên cả 10 trang: t_head = 0.70 + 0.28 s mỗi 1000 ký tự của trang; t_ocr = 1.36 + 1.36 s mỗi 1000 ký tự; t_tts = 0.017 + 0.117 x độ dài câu; chụp 3.26 s lần đầu, 1.48 s các lần sau.
- Số lần loa phải chờ theo mô hình: 0 trong 60 lần chụp.

## Mỗi thay đổi giúp được bao nhiêu (mô phỏng, trang trung bình 28 câu)

| cách chạy | nghe câu đầu sau (s) |
|---|---|
| như 23/12: chờ đèn 2 s, đọc xong cả trang rồi mới nói | 7.43 |
| chỉ chụp nhanh | 5.65 |
| chỉ nói sớm (trang đầu sau khi mở máy) | 5.42 |
| cả hai (từ trang thứ hai) | 3.64 |

Hai dòng đầu dùng thời gian OCR cả trang đo ngày 23/12 (3.43 s), vì khi đó OCR không phải chạy cạnh giọng đọc.

Với trang trung bình, OCR cả trang được phép lâu đến khoảng 28 s thì loa mới bắt đầu phải chờ (đang là 4.8 s).
