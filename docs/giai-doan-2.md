# Giai đoạn 2: cải tiến máy đọc (đề #18)

**Lập:** 28/12/2026 · **Cập nhật:** 29/12/2026 · Nguồn chính cho yêu cầu, nhiệm vụ, tiêu chí và tiến độ của giai đoạn 2.
Giai đoạn 1 (báo cáo môn học): `docs/tien-do.md`, `docs/cong-viec-con-lai.md`.

## Cách dùng
- Xong một ô thì đổi `- [ ]` thành `- [x]`, sửa bảng tiến độ dưới đây và thêm một dòng vào "Lịch sử cập nhật" của `docs/tien-do.md`.
- Một mục chỉ **hoàn thành** khi đạt mọi tiêu chí của mục đó, có file số đo trong `eval/results/`.
- Các con số trong phần "Tiêu chí" **đã được nhóm chốt ngày 28/12**. Các con số trong phần "Hiện tại" là số đo thật, có ghi đo ở đâu.
- "Máy thử" là môi trường thử của Claude, không phải laptop của nhóm hay Pi.
- "Nhóm thử trên Pi" nghĩa là nhóm đã chạy và báo đọc ổn, nhưng **chưa có số đo**.

## Bảng tiến độ

| Mục | Nội dung | Ô xong | Trạng thái |
|---|---|---|---|
| A | Đọc bảng đủ ô, đúng thứ tự | 5/11 | 🔶 Code chạy được; chờ thử nhiều trang bảng thật |
| B | Đọc trang đặt xuôi, ngược, nằm ngang, hơi chéo (camera giữ nguyên độ cao, chốt 29/12) | 4/6 | 🔶 Nhóm thử trên Pi: ổn; chờ số đo |
| C | Cắm nguồn là chạy, hoàn toàn offline | – | ➖ Bỏ khỏi yêu cầu (28/12) |
| D | Giảm độ trễ | 6/6 | ✅ Xong: đo chính thức đạt mức chốt (4,04 s), mô hình SystemC đã cập nhật |
| E | Đọc đúng nhiều kiểu trình bày trang, nhiều loại giấy | 9/12 | 🔶 A5, A4 ngang, sách mở: nhóm thử trên Pi ổn; các loại giấy khác chưa thử thật |

**Việc tiếp theo:** chụp giấy thật (A5, E7) → đo trên Pi (A8, B7, E8).
Camera **giữ cố định ở độ cao hiện tại**. Vì vậy không yêu cầu đọc trang đặt chéo nhiều (dễ bị cắt góc); chỉ cần xuôi, ngược và hơi chéo.

---

## A. Đọc bảng

**Yêu cầu:** trang có bảng kẻ dòng phải đọc đủ mọi ô, theo từng hàng, mỗi giá trị kèm tên cột; chữ trước và sau bảng đúng thứ tự. Trang không có bảng đọc như cũ.

**Hiện tại**
- Đã tìm đúng khung bảng, chia ô và đọc kiểu "tên cột: nội dung" (`code/layout.py` phần 4).
- 8 ảnh chụp (7 giả lập, 1 thật), laptop: ô được đọc ra 96,4%, đúng thứ tự 96,1%.
- Trang in thật chụp bằng Pi, cùng một trang, đọc trên laptop: ảnh `19-46-02` đúng 45/45 ô, ảnh `19-28-03` **mất 18/45 ô** mà máy không báo (`docs/nhat-ky-loi.md` E19).

**Nhiệm vụ**
- [x] **A1** Không bỏ sót bảng ở cỡ trang 2400 (E17).
- [x] **A2** Không bỏ hàng toàn số (E18).
- [x] **A3** `eval_tables.py` đo số ô thật sự tới giọng đọc (`spoken`).
- [x] **A4** OCR riêng vùng bảng (`table.psm: 6`), chữ ngoài bảng OCR như cũ (E19). Đo trên máy thử, đã chạy trên laptop; chưa có số đo trên Pi (A8): xem E19.
- [ ] **A5** Thêm trang in thật vào bộ đo: ảnh `19-28-03`, `19-46-02` và ít nhất 4 trang bảng khác, có đáp án.
- [ ] **A6** Gạch đầu dòng thành từng câu riêng *(xong 28/12, xem E2)*; không ngắt câu khi đoạn văn bị tách ở cuối dòng hoặc khi sang cột mới *(chưa)*.
- [ ] **A7** Quyết định giữ hay bỏ `clahe`, so CER trên ảnh chụp từ Pi.
- [ ] **A8** Đo trên Pi.
- [ ] **A9** *(mở rộng)* Bảng không kẻ dòng *(xong, xem E4)*; bảng có tiêu đề chữ trắng nền đậm và bảng trên giấy cong *(xong, xem E12)*; ô gộp theo chiều dọc *(chưa)*.
- [x] **A10** Trang tiếng Anh bị lẫn chữ có dấu tiếng Việt ("Student" thành "Stuđent"): từ 29/12, sau khi biết ngôn ngữ từ phần đầu trang, phần còn lại chỉ OCR bằng đúng ngôn ngữ đó. Phần đầu trang, và trang không nói sớm được, vẫn OCR bằng `vie+eng` nên đôi khi còn lỗi này.
- [ ] **A11** Số thứ tự đơn lẻ đôi khi đọc sai thành chữ ("4" thành "A").

**Tiêu chí hoàn thành** (không tính A9)
- [ ] Ít nhất 5 trang bảng in thật × 3 lần chụp trên Pi: `spoken` trung bình ≥ 98%, và không lần nào mất quá 1 ô.
- [ ] Đúng thứ tự (`order`) trung bình ≥ 98%.
- [ ] Không trang thường nào bị nhận nhầm là có bảng (bộ 75 trang đã thử ngày 28/12).
- [ ] CER trang thường không tăng quá 0,1 điểm phần trăm.
- [ ] `tests/test_table.py` ALL PASS, có test cho A4 và A6.

---

## B. Đọc trang ở mọi hướng đặt

**Yêu cầu (sửa 29/12):** trang đặt xuôi, ngược đầu, nằm ngang hoặc hơi chéo đều đọc được, miễn là **cả 4 góc giấy nằm trong khung hình**. Trang đặt chéo nhiều không bắt buộc, vì dễ bị cắt góc ở độ cao camera hiện tại.

**Hiện tại**
- **Cách chạy từ 29/12:** `orient.lines_across()` xem dòng chữ chạy ngang hay dọc (0,02 s, đúng 81/81 ảnh) và xoay 90° nếu cần; xuôi hay ngược thì biết từ độ tin cậy khi đọc phần đầu trang (xuôi ≥ 94, ngược ≤ 63). Tesseract OSD chỉ còn dùng khi hai cách trên không chắc chắn. Nhóm thử trên Pi: ổn.
- **28/12, `code/orient.py`:** 4 trang thật (1, 2, 3 cột và đề thi có bảng) xoay bằng phần mềm ở 12 góc, máy thử: 48/48 lần đúng chiều, CER trung bình 0,3%. 47 ảnh đặt đúng chiều: chữ đọc ra không đổi, chậm thêm 0,11 s. Trang sai chiều chậm thêm khoảng 0,7 s. Chưa thử bằng ảnh chụp thật ở góc lớn.
- Thử trên máy thử, 3 trang thật xoay bằng phần mềm ở 11 góc: bước tìm trang và nắn phẳng chạy được ở **mọi góc**. Sau khi nắn, trang chỉ còn có thể sai chiều 90°, 180° hoặc 270°; những trang sai chiều phần lớn đọc ra chữ rác (CER trên 80%).
- Nhận chiều chữ bằng Tesseract OSD: đúng **52/52** lần (13 trang × 4 chiều) khi dùng ảnh nguyên cỡ, 0,66 s mỗi lần. Thu ảnh còn một nửa thì chỉ đúng 29/52, nên **không được thu nhỏ ảnh** cho bước này.
- **Giới hạn phần cứng:** cạnh ngắn của khung hình chỉ thấy khoảng 28,7 cm (ước tính từ ảnh 24/12), nên trang A4 đặt chéo nhiều, hoặc A4 in ngang đặt xuôi chữ, sẽ bị cắt mép.

**Nhiệm vụ**
- ➖ **B1** *(bỏ 29/12)* Nâng camera: nhóm giữ nguyên độ cao hiện tại.
- [x] **B2** Nhận chiều chữ rồi xoay 90/180/270° (`code/orient.py`, `orient.enabled` trong `config.yaml`).
- [x] **B3** Trang đúng chiều không mất thêm thời gian đáng kể.
- [x] **B4** OSD không chắc chắn thì đọc một dải chữ ở hai chiều và chọn chiều đọc rõ hơn; vẫn không chắc thì giữ nguyên trang.
- [ ] **B5** Trang bị cắt góc phải báo lỗi 2, không đọc ra chữ rác. Trang bị cắt nhiều đã báo lỗi 2; trang chỉ mất một góc nhỏ vẫn có thể bị đọc thiếu chữ. Đã thử (28/12) hai cách và bỏ: "góc trang chạm mép ảnh" loại nhầm khoảng 30 ảnh đọc tốt, "chữ chạm mép ảnh" báo nhầm trên nền chiếu tre.
- [x] **B6** Test tự động `tests/test_orient.py`: 16 góc, trang 1 cột, 2 cột và có bảng.
- [ ] **B7** Đo trên Pi.

**Tiêu chí hoàn thành**
- [ ] 3 trang (Anh 1 cột, Việt 2 cột, có bảng) × xuôi, ngược × thẳng, hơi chéo hai bên, chụp thật trên Pi: 18/18 lần đúng chiều. *(Trước 29/12: 12 góc mỗi 30°.)*
- [ ] CER trung bình của 18 lần ≤ 1%.
- [ ] Trang thiếu góc: 5/5 lần báo lỗi 2.
- [ ] Độ trễ tăng thêm trên Pi: trang đúng chiều ≤ 0,2 s, trang sai chiều ≤ 1,5 s.

---

## C. Cắm nguồn là chạy, hoàn toàn offline (đã bỏ khỏi yêu cầu)

> **28/12:** nhóm quyết định không cần phần này nữa. Quay lại cách chạy cũ: mở chương trình bằng tay. Nhiệm vụ và tiêu chí dưới đây chỉ để tham khảo, không tính vào tiến độ.
>
> Kết quả thử trên Pi trước khi dừng: sau khi khởi động lại, không SSH, chương trình tự chạy, sẵn sàng sau 13 s, nút CHỤP và nhận chữ hoạt động. Chưa nghe được tiếng vì lúc đó Pi chưa thấy loa USB (loa chỉ được nhận ở giây 263). Code vẫn giữ trong repo, tắt bằng `bash deploy/autostart.sh off`.

**Yêu cầu:** cắm điện, không cần laptop, SSH, màn hình hay mạng; chờ máy sẵn sàng rồi bấm CHỤP là đọc. Mọi bước (chụp, xử lý ảnh, OCR, giọng đọc) chạy trên Pi.

**Hiện tại**
- Phần xử lý đã chạy offline trên Pi, đã đo 50 lần chụp ngày 23/12.
- Đã viết `deploy/reader.service` và `deploy/autostart.sh` (28/12); kiểm tra bằng nút, loa giả lập, **chưa chạy trên Pi**. Trước đó phải mở SSH và gõ `bash deploy/run_pi.sh`.

**Nhiệm vụ**
- [ ] **C1** Commit, push bản mới; Pi `git pull`; mọi file trong `tests/` ALL PASS trên Pi.
- [ ] **C2** `deploy/reader.service` + `deploy/autostart.sh on`: chạy `run_pi.sh` khi có điện, tự chạy lại khi chương trình chết, **không chờ mạng**. Dùng service của user (có "linger") để chạy trong cùng môi trường như khi mở qua SSH. *(Đã viết 28/12, chờ thử trên Pi.)*
- [ ] **C3** Loa USB phải kêu được khi chạy từ service. Loa hiện ra muộn sau khi cắm điện thì chương trình tự dò lại mỗi 2 s. Nếu vẫn không kêu thì đặt `audio.device`. *(Đã viết 28/12, chờ thử trên Pi.)*
- [ ] **C4** Píp 1 tiếng khi máy khởi động xong và sẵn sàng nhận nút (đã chốt 28/12). *(Đã viết 28/12, chờ thử trên Pi.)*
- [ ] **C5** Chế độ sản phẩm: tắt lưu ảnh (`debug.photo_dir`, `debug.processed_dir`) để không đầy ổ và không giữ nội dung người dùng đọc. *(Đã viết 28/12, chờ thử trên Pi.)*
- [ ] **C6** `docs/huong-dan-chay.md` ghi cách bật, tắt, xem log và cách dừng trước khi chạy tay (camera chỉ cho một chương trình dùng). Bật bằng lệnh riêng `autostart.sh on`; `install.sh` chỉ nhắc lệnh này. *(Đã viết 28/12, chờ thử trên Pi.)*
- [ ] **C7** Đo thời gian từ lúc cắm điện đến lúc sẵn sàng: chương trình tự ghi `ready_uptime_s` vào `eval/results/timings.csv` (tính từ lúc Linux khởi động, thêm vài giây so với lúc cắm điện).

**Tiêu chí hoàn thành**
- [ ] Tắt Wi-Fi, rút cáp mạng, không SSH: 5/5 lần cắm điện rồi bấm CHỤP bằng nút thật đều nghe đọc.
- [ ] Từ lúc cắm điện đến lúc sẵn sàng ≤ 60 s.
- [ ] Tắt đột ngột chương trình (`kill`): máy tự chạy lại trong ≤ 15 s.
- [ ] Đủ 5 nút, đọc được trang Anh, trang Việt và trang có bảng trong chế độ này.

---

## D. Giảm độ trễ

**Yêu cầu:** giảm thời gian từ lúc bấm CHỤP đến khi nghe câu đầu (TTFA) mà không làm sai chữ nhiều hơn.

**Hiện tại** (Pi, 23/12, 50 lần chụp trang thẳng)

| Bước | Trung bình |
|---|---|
| Chụp ảnh (gồm 2 s chờ đèn) | 3,12 s |
| Làm sạch ảnh | 0,39 s |
| OCR | 3,43 s |
| Giọng câu đầu | 0,33 s |
| **TTFA** | **7,31 s** (chậm nhất 8,28 s) |

**Sau D2–D4** (Pi, 29/12, 5 lần chụp, run `20261229-150447`, chưa phải lần đo chính thức): TTFA trung bình **5,17 s**, chậm nhất 6,44 s; chụp 1,90 s (lần đầu 3,44 s), OCR đầu trang 2,05 s, OCR cả trang 5,15 s. Chưa trang nào được nghe đến hết nên chưa có `t_gap`.

**Sau khi tránh tranh CPU** (Pi, 29/12, 5 lần chụp, run `20261229-155920`, chưa chính thức): TTFA trung bình **3,85 s**, chậm nhất 5,57 s (lệch chuẩn 0,97); chụp 1,90 s, làm sạch 0,38 s, OCR đầu trang 1,23 s, giọng câu đầu 0,30 s, OCR cả trang 4,50 s. 2 trang đọc đến hết, loa không phải chờ giữa trang.

**Đo chính thức** (Pi, 29/12, 60 lần chụp, 10 trang): TTFA trung bình **4,04 s**, chậm nhất **5,85 s**; CER Anh 0,07%, Việt 0,14%. Chi tiết: `docs/nhan-xet-ket-qua.md` mục 8.

**Nhiệm vụ**
- [x] **D1** Đo cùng cách đo, 10 trang (`vi_p01` thay bằng `vi_p03`).
- [x] **D2** Đọc trước phần đầu trang (`pipeline.read_head()`, `layout.read_top()`, mục `early:` trong `config.yaml`): OCR 35% đầu trang, đọc ra loa ngay; OCR cả trang trong lúc loa đang đọc. Máy thử, 47 ảnh điện thoại (29/12): OCR trước câu đầu 1,83 → 0,75 s; 46/47 trang đọc sớm được, phần đầu đủ nói ít nhất 16 s; CER 0,278 → 0,291%. Mức 18–27% kém hơn vì hay phải đọc lại từ đầu. Trang ngược đầu, trang có bảng ở đầu, trang ít chữ: đọc theo cách cũ.
- [x] **D3** Nối hai phần (`textproc.rest_after()`): không lặp, không bỏ câu; 5 nút chạy đúng trong lúc đó. Nếu phần đầu đọc sai hẳn thì đọc lại cả trang. `tests/test_early.py`.
- [x] **D4** Bỏ 2 s chờ đèn từ trang thứ hai (`capture.py`, `picamera.fast_photo`): dùng lại độ phơi sáng của trang đọc tốt gần nhất, chỉ chờ 2 khung hình có đèn rồi lấy nét. Ảnh sáng khác hẳn lần trước, hoặc trang trước bị lỗi 1–4: tự chụp lại theo cách cũ. Đã chạy trên Pi 29/12: trang đầu sau khi mở máy mất trung bình 5,45 s (12 lần), các trang sau 3,69 s (48 lần).
- ➖ **D5** *(không cần nữa, thay bằng D4)* Giảm `led.settle_s`; trang đầu tiên sau khi mở máy vẫn chờ 2 s.
- [x] **D7** So 9 cách OCR đầu trang trên Pi (`tools/bench_head.py`, 29/12, 5 ảnh): đang dùng `vie+eng` 1,25 s; chạy song song hai thứ tiếng 1,18 s; ảnh nhỏ 0,8: 1,21 s; chỉ tiếng Anh 1,02 s nhưng phải đoán trước ngôn ngữ. Lợi không đáng kể, giữ cách đang dùng.
- [x] **D6** Đo chính thức trên Pi và cập nhật mô hình SystemC (29/12): `mode=early` trong `modeling/systemc/pipeline.cpp`, so với 60 lần chụp bằng `modeling/systemc/compare_early.py`. Dự đoán trang chưa biết lệch trung bình 0,15 s (3,9 %).

**Tiêu chí hoàn thành** (cùng 10 trang × 5 lần như ngày 23/12)
- [x] TTFA trung bình ≤ 5,5 s, chậm nhất ≤ 6,5 s. Loa không phải chờ giữa trang (`t_gap`). *(4,04 s và 5,85 s; trong cả 60 lần, khi đọc xong cả trang loa vẫn còn ít nhất 8 s để nói)*
- [x] CER không tăng quá 0,1 điểm phần trăm (mốc: Anh 0,10%, Việt 0,29%). *(0,07% và 0,14%)*
- [x] 60/60 lần không lặp câu và không mất câu ở chỗ nối *(CER tính trên chữ thật sự nói ra, cao nhất 0,48%; lặp hoặc mất một câu sẽ làm CER cao hơn hẳn)*.
- [x] `tests/test_controller.py` và `tests/test_early.py` (chỗ nối) ALL PASS.

---

## E. Đọc đúng nhiều kiểu trình bày trang (thêm 28/12)

Khảo sát 20 kiểu trang phổ biến bằng `eval/eval_layouts.py` (trang vẽ và "chụp" bằng phần mềm, máy thử, **chưa phải ảnh thật**).

| Kiểu trang | Kết quả trên trang vẽ |
|---|---|
| Sách 1 cột (đầu trang, số trang, chú thích chân trang) | Đúng |
| Bài báo 2 cột, báo 3 cột, xen kẽ 1 cột / 2 cột | Đúng |
| Sách giáo khoa có khung bên cạnh; hình có chú thích; sách mở 2 trang | Đúng |
| Bảng có kẻ dòng | Đúng (mục A) |
| Danh sách, gạch đầu dòng; đáp án A B C D; mục lục; biểu mẫu "Tên: ..." | Đúng sau khi sửa 28/12 |
| Bảng không kẻ dòng, thời khoá biểu, hoá đơn, thực đơn "món - giá" | Đúng sau khi sửa 28/12 |
| Hai khối ngắn cạnh nhau (đầu công văn, chỗ ký tên) | Đúng sau khi sửa 28/12 |
| Khổ khác A4: hoá đơn hẹp, danh thiếp, A5, thiệp vuông, tờ hướng dẫn thuốc | Đúng sau khi sửa 28/12 (trước đó hầu hết báo "Không thấy trang") |
| Tờ rơi có mảng nền đen ở mép trang | **Chưa đúng:** đọc được phần còn lại, mất chữ trong mảng đen mà không báo |

- [x] **E1** Khảo sát và script đo `eval/eval_layouts.py`.
- [x] **E2** Danh sách, đáp án, biểu mẫu đọc từng mục (`layout.split_items()`, `layout.lists`).
- [x] **E3** Mục lục, thực đơn: xoá hàng chấm, đọc "tên mục, số" (`layout.close_leaders()`).
- [x] **E4** Bảng không kẻ dòng, hoá đơn, thực đơn: tìm vùng trên ảnh, đọc riêng, nói "tên cột: nội dung" (`code/layout.py` phần 3, `layout.aligned`).
- [x] **E5** Hai khối ngắn cạnh nhau (công văn): đọc hết khối trái rồi đến khối phải.
- [ ] **E6** Mảng nền đen, chữ trắng. Hiện mất chữ trong mảng đen sát mép giấy.
- [ ] **E7** Thử bằng giấy thật chụp trên Pi, mỗi kiểu ít nhất 1 tờ. *Đã thử: sách mở 2 trang. Chưa thử: hoá đơn, tờ thuốc, công văn, thực đơn, danh thiếp, trắc nghiệm, mục lục.*
- [ ] **E8** Đo lại thời gian trên Pi.
- [x] **E9** Giấy khổ khác A4 (`preprocess.find_other_paper()`, `preprocess.page_other_sizes`): chỉ tìm khi không thấy trang A4; phải thấy đủ 4 góc và giấy sáng hơn nền rõ ở cả 4 cạnh.
- [x] **E10** A5 (dọc, ngang) và A4 in ngang: đọc đúng và nói sớm như trang A4 dọc, đặt hướng nào cũng được (`orient.lines_across()` nhận dòng chữ chạy ngang hay dọc trong 0,02 s, đúng 81/81 ảnh và cả khi xoay chúng 90°). Mô phỏng ở độ cao camera hiện tại, máy thử (29/12): 13/15 lần đọc đúng (CER ≤ 0,13%), 2 lần còn lại là trường hợp dưới đây. **Giới hạn:** A4 in ngang đặt xuôi chữ rộng 29,7 cm, khung hình chỉ rộng khoảng 28,7 cm nên bị cắt mép; phải đặt tờ giấy **dọc như trang A4 thường** (chữ nằm ngang sang một bên), máy tự xoay.
- [x] **E11** Chụp thử A5 và A4 in ngang trên Pi: nhóm báo ổn (29/12).
- [x] **E12** Sách mở 2 trang, mỗi trang nhiều cột, giấy cong (`layout.unroll()`, `layout.unroll: true`): cắt cột ngay trên ảnh theo khe trắng uốn theo giấy, nắn thẳng từng cột, xếp thành một cột dài rồi mới OCR. Chỉ dùng cho trang nằm ngang; trang dọc giữ như cũ. Hàng tiêu đề chữ trắng nền đậm: `layout.invert_dark()`. Bảng trên giấy cong: đường kẻ dò riêng theo từng cột. Kết quả (máy thử, 29/12): ảnh thật `2026-12-29_18-52-07` đúng thứ tự 4 cột rồi đến bảng; sách mô phỏng 1–3 cột mỗi trang, 24 lần: CER cao nhất 2,05 % (cách cũ: 4/24 lần sai 12–61 %); 47 ảnh trang dọc không đổi (CER 0,386 %). Nhóm thử trên Pi: ổn (29/12). Còn sai một số chữ ở tiêu đề in nghiêng, chỗ giấy cong nhiều và chỗ đèn làm chữ nhạt; câu bị ngắt khi sang cột mới.

Kiểm tra không làm hỏng trang cũ: 71 ảnh thật (máy thử), CER 0,318 % trước và sau; bước đọc bảng không kẻ chỉ đổi chữ ở 4 ảnh vốn đã đọc ra chữ rác. Phần tìm bảng không kẻ thêm khoảng 0,03 s mỗi trang; trang có bảng loại này phải OCR thêm một lượt nhỏ. `tests/test_layout.py`, `tests/test_aligned.py`.

## Quyết định của nhóm (28–29/12)
1. **Báo sẵn sàng:** có, máy píp 1 tiếng khi khởi động xong; vẫn dùng khi mở bằng tay.
2. **Tắt máy:** tắt từ laptop (`sudo shutdown now` qua SSH), không làm thêm cách tắt trên thiết bị. Lúc chạy không có mạng thì laptop không SSH được vào Pi.
3. **Các mức số trong phần "Tiêu chí":** đồng ý.
4. **Cắm nguồn là chạy, offline (mục C):** bỏ khỏi yêu cầu.
5. **Cách chạy chính thức (28/12):** Pi làm hết, laptop chỉ dùng để thử nhanh.
6. **Camera (29/12):** giữ nguyên độ cao hiện tại; chỉ cần đọc trang xuôi, ngược và hơi chéo.
7. **Nhiều loại giấy (28/12):** ưu tiên đa dạng loại giấy và kiểu trình bày hơn là tối ưu cho một loại.

## Để sau
- **Ký hiệu toán học:** Tesseract đọc sai công thức, cần mô hình riêng. Chỉ làm sau khi xong A–D.
