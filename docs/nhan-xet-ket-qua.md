# Kết quả đo trên thiết bị và nhận xét (23/12/2026)

Dùng cho phần đánh giá và phần mô hình hóa của báo cáo.

## 1. Cách đo

- Raspberry Pi 5, Camera Module 3 Wide, đèn chỉ sáng lúc chụp (chờ 2 s cho camera lấy nét), cấu hình trong `config.yaml`, chạy bằng `deploy/run_pi.sh`.
- 10 trang in A4 (5 tiếng Anh, 5 tiếng Việt; 1, 2 và 3 cột; cỡ chữ 10, 12, 14), mỗi trang chụp 5 lần, đặt thẳng. Tổng cộng 50 lần chụp.
- Độ trễ: đo trong lúc chạy. "Bấm đến khi nghe" là từ lúc bấm CHỤP đến khi loa phát câu đầu.
- CER, WER: tỉ lệ ký tự, từ đọc sai so với đáp án. Tính bằng cách đọc lại đúng ảnh `_clean` của lần chụp đó, cùng cấu hình.

Số liệu gốc ở `eval/results/pi_20261223/`: `device_captures.csv` (từng lần chụp), `device_summary.md` (bảng), `timings.csv` (từng bước), `timings_chon_cau_hinh.csv` (các lần thử để chọn cấu hình).

## 2. Kết quả chung

| | Tiếng Anh | Tiếng Việt | Cả hai |
|---|---|---|---|
| Số lần chụp | 25 | 25 | 50 |
| Đọc được | 25 | 25 | 50 |
| Nhận đúng ngôn ngữ | 25 | 25 | 50 |
| CER trung bình | 0,10 % | 0,29 % | 0,20 % |
| CER cao nhất | 0,29 % | 0,52 % | 0,52 % |
| WER trung bình | 0,52 % | 1,16 % | 0,84 % |
| Bấm đến khi nghe, trung bình | 7,49 s | 7,13 s | 7,31 s |
| Bấm đến khi nghe, chậm nhất | 8,28 s | 8,28 s | 8,28 s |

Tiếng píp phản hồi sau khi bấm: trung bình 39 ms, lâu nhất 167 ms. CPU nóng nhất 55,6 °C.

## 3. Nhận xét về độ chính xác

- Cả 50 lần đều đọc được và nhận đúng ngôn ngữ; 10 lần không sai ký tự nào.
- Tiếng Việt sai nhiều hơn tiếng Anh khoảng 3 lần, chủ yếu vì dấu: 132 trong 202 ký tự sai chỉ sai dấu thanh, dấu mũ hoặc đ/d (ví dụ "là" thành "la", "dễ" thành "dé").
- Tiếng Anh: 53 trong 80 ký tự sai là dấu chấm bị đọc thành dấu phẩy. Chữ vẫn đúng nhưng hai câu bị nối làm một, nên chỗ nghỉ khi nghe bị ngắn lại.
- WER cao hơn CER vì một ký tự sai làm cả từ bị tính là sai, kể cả khi chỉ sai dấu câu dính vào từ.
- Trang nhiều chữ nhỏ sai nhiều nhất trong mỗi ngôn ngữ: `en_p11` (3 cột, chữ 10) 0,24 %, `vi_p01` (1 cột, chữ 10) 0,44 %. Tuy vậy không phải cứ chữ to hơn là ít sai hơn: trung bình cỡ 10 là 0,21 %, cỡ 12 là 0,35 % (chỉ có 2 trang, đều tiếng Việt), cỡ 14 là 0,10 %.

## 4. Nhận xét về độ trễ

| Bước | Trung bình (s) | Phần của tổng |
|---|---|---|
| Chụp ảnh (gồm 2 s chờ lấy nét) | 3,12 | 43 % |
| Làm sạch ảnh | 0,39 | 5 % |
| Nhận dạng chữ (OCR) | 3,43 | 47 % |
| Tạo giọng câu đầu | 0,33 | 5 % |
| Còn lại (chuyển luồng, đưa ra loa) | 0,05 | 1 % |
| **Bấm đến khi nghe** | **7,31** | |

- Chụp ảnh và OCR chiếm 90 % thời gian. Chụp gần như không đổi (3,05 đến 3,19 s); OCR đổi theo trang (2,54 đến 4,51 s).
- OCR phụ thuộc số chữ trên trang: khoảng 1,30 s cố định cộng 0,79 s cho mỗi 1000 ký tự. Vì vậy trang chữ 14 nhanh hơn (6,7 s) trang chữ 10 (8,0 s).
- 2 s chờ lấy nét là phần lớn nhất có thể rút ngắn, nhưng nhóm giữ lại để ảnh nét ổn định.

## 5. Mô hình SystemC so với thực tế

Mô hình ở `modeling/systemc/`: Nút bấm → Chụp → Làm sạch → OCR → Tạo giọng → Loa, mỗi khối là một `SC_MODULE`, nối bằng `sc_fifo`. Kết quả đầy đủ: `modeling/systemc/compare_summary.md`.

| Phép thử | Sai lệch so với Pi |
|---|---|
| Đưa vào thời gian đo của chính lần chụp đó | trung bình −0,05 s, lớn nhất 0,09 s |
| Dự đoán một trang chưa biết, chỉ từ số ký tự và độ dài câu (tham số lấy từ 9 trang còn lại) | trung bình 0,19 s (2,5 %), lớn nhất 0,58 s |

- Phép thử đầu chỉ xác nhận mô hình có đủ các bước: 0,05 s thiếu là phần chuyển luồng và đưa ra loa mà mô hình không có. Phép thử thứ hai mới là dự đoán.
- Lợi ích của cách đang dùng, theo mô hình với một trang trung bình: vừa phát vừa tạo giọng câu sau thì nghe câu đầu sau **7,3 s**; nếu tạo giọng cả trang rồi mới phát thì phải chờ **22,8 s**.
- Theo mô hình, loa không lần nào phải chờ giọng đọc giữa các câu (tạo giọng chỉ mất khoảng 11 % thời gian phát). Điều này và con số 22,8 s là kết quả mô phỏng, chưa đo trên Pi.

## 6. Giới hạn của lần đo

- Chỉ đo trang đặt thẳng, một điều kiện ánh sáng, giấy in rõ. Chưa đo trang đặt nghiêng, thiếu sáng, giấy nhàu, hoặc sách báo thật.
- Mỗi trang chỉ có 5 lần chụp, nên khác biệt nhỏ giữa các trang chưa chắc có ý nghĩa.
- Độ dài câu dùng cho mô hình được tính trên laptop với cùng giọng Piper.

## 7. Tính lại các số này

```bash
.venv/bin/python modeling/systemc/sentence_lengths.py
```

```bash
make -C modeling/systemc compare
```

## 8. Lần đo sau khi giảm độ trễ (29/12/2026)

Các mục 1–7 là lần đo 23/12, dùng trong báo cáo cuối kỳ. Mục này là phiên bản mới hơn (giai đoạn 2).

**Cách đo:** như mục 1, trừ hai điểm. `vi_p03` (1 cột, chữ 12) thay cho `vi_p01` (1 cột, chữ 10); `en_p01` và `en_p05` chụp 10 lần, các trang khác 5 lần, tổng cộng 60 lần. CER, WER tính trên chữ máy thật sự nói ra, gồm cả chỗ nối giữa phần đọc sớm và phần còn lại.

**Kết quả chung**

| | Tiếng Anh | Tiếng Việt | Cả hai |
|---|---|---|---|
| Số lần chụp, đọc được, nhận đúng ngôn ngữ | 35 / 35 / 35 | 25 / 25 / 25 | 60 / 60 / 60 |
| CER trung bình | 0,07 % | 0,14 % | 0,10 % |
| CER cao nhất | 0,36 % | 0,48 % | 0,48 % |
| Bấm đến khi nghe, trung bình | 4,10 s | 3,96 s | **4,04 s** |
| Bấm đến khi nghe, chậm nhất | 5,85 s | 5,64 s | 5,85 s |

**So với 23/12, chỉ tính 9 trang có ở cả hai lần, mỗi trang tính như nhau**

| | 23/12 | 29/12 |
|---|---|---|
| Bấm đến khi nghe | 7,21 s | 4,06 s (giảm 44 %) |
| CER | 0,17 % | 0,11 % |

**Nhận xét**

- Nhanh hơn nhờ hai thay đổi: chỉ nhận chữ 35 % đầu trang rồi nói ngay (1,42 s thay cho 3,43 s), và từ trang thứ hai không chờ 2 s cho camera quen đèn (chụp trung bình 1,84 s thay cho 3,12 s).
- Nhận chữ cả trang lâu hơn trước (4,83 s so với 3,43 s) vì chạy cùng lúc với giọng đọc, nhưng người nghe không phải chờ: trong cả 60 lần, khi đọc xong cả trang loa vẫn còn ít nhất 8 s để nói.
- Trang đầu tiên sau khi mở chương trình chậm hơn vì vẫn chờ 2 s cho camera quen đèn: trung bình 5,45 s (12 lần). Các trang sau: trung bình 3,69 s, chậm nhất 4,42 s (48 lần).
- Tiếng Việt ít lỗi hơn. Lý do có thể là phần còn lại của trang chỉ nhận chữ bằng đúng một ngôn ngữ, thay cho cả hai.
- `en_p10` là trang duy nhất trong 9 trang sai rõ hơn lần trước (0,20 % so với 0,02 %): 3 trong 5 lần có CER 0,26–0,36 %. Chưa tìm nguyên nhân.
- Giới hạn như mục 6. Hai lần đo cách nhau 6 ngày, chưa kiểm tra vị trí camera và ánh sáng phòng có giống hệt nhau không.

Số liệu gốc: `eval/results/pi_20261229/` (chép từ Pi về).

**Mô hình SystemC có "nói sớm"** (`modeling/systemc/`, `mode=early`; kết quả đầy đủ: `modeling/systemc/compare_early_summary.md`)

| Phép thử | Sai lệch so với Pi |
|---|---|
| Nghe câu đầu, đưa vào thời gian đo của chính lần chụp đó | trung bình −0,04 s, lớn nhất 0,09 s |
| Nghe câu đầu, trang chưa biết (tham số từ 9 trang còn lại) | trung bình 0,15 s (3,9 %), lớn nhất 0,71 s |

Mỗi thay đổi giúp được bao nhiêu, theo mô phỏng với trang trung bình:

| Cách chạy | Nghe câu đầu sau |
|---|---|
| Như 23/12 | 7,4 s |
| Chỉ chụp nhanh | 5,7 s |
| Chỉ nói sớm (trang đầu sau khi mở máy) | 5,4 s |
| Cả hai (từ trang thứ hai) | 3,6 s |

- Hai thay đổi giúp gần như nhau, mỗi cái khoảng 1,8–2 s.
- Loa không phải chờ lần nào, cả trên Pi lẫn trong mô hình. Với trang trung bình, đọc cả trang phải lâu tới khoảng 28 s (hiện 4,8 s) thì loa mới im lặng giữa trang.
- Mô hình chỉ ra số "loa còn nói được" (`t_spare`) của Pi hơi cao, vì Pi ước lượng độ dài những câu chưa tạo giọng (14 chữ mỗi giây). Trường hợp `en_p01`: Pi ghi 67 s, tính theo độ dài thật là 56 s. Mức thấp nhất vẫn khoảng 8 s nên kết luận không đổi.
- Dự đoán kém nhất là `vi_p06` (thấp hơn thực tế 11 %): trang tiếng Việt 2 cột đọc phần đầu lâu hơn mức mô hình suy ra từ số ký tự.

**Thay đổi sau lần đo này** (cùng ngày, chưa đo lại): đọc A5, A4 in ngang và sách mở 2 trang nhiều cột. Trang A4 dọc không đi qua phần tách cột mới; trên 47 ảnh trang dọc (máy thử), chữ đọc ra không đổi. Độ chính xác và độ trễ của trang nằm ngang chưa có số đo trên Pi.
