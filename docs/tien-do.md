# Tiến độ dự án #18 – Camera-Based Reader

**Cập nhật:** 29/12/2026 · Repo: https://github.com/hanguyne/prj18-reader

Ký hiệu: ✅ xong · 🔶 đang làm · ⬜ chưa làm · ➖ bỏ

## 1. Tóm tắt hiện trạng

Sản phẩm theo đề #18 đã chạy trọn vẹn trên Raspberry Pi 5: bấm nút, chụp, đọc ra loa, không cần mạng. Từ 28/12 nhóm làm **giai đoạn 2 (nâng cấp)**: yêu cầu và tiến độ từng mục ở `docs/giai-doan-2.md`.

**Số đo chính thức trên Pi**, 10 trang A4 in, đặt thẳng (chi tiết: `docs/nhan-xet-ket-qua.md`):

| | 23/12 (50 lần chụp) | 29/12 (60 lần chụp) |
|---|---|---|
| Đọc được, nhận đúng ngôn ngữ | 50/50 | 60/60 |
| Ký tự sai (CER), tiếng Anh / tiếng Việt | 0,10 % / 0,29 % | 0,07 % / 0,14 % |
| Bấm đến khi nghe, trung bình | 7,31 s | **4,04 s** |
| Bấm đến khi nghe, chậm nhất | 8,28 s | 5,85 s |

**Máy đọc được những gì**

| Loại trang | Đã kiểm tra ở đâu |
|---|---|
| A4 dọc: 1, 2, 3 cột, tiếng Anh và tiếng Việt | Đo chính thức trên Pi |
| Trang đặt ngược đầu, nằm ngang | Nhóm thử trên Pi, đọc được; chưa có số đo |
| A5, A4 in ngang | Nhóm thử trên Pi, đọc được; chưa có số đo |
| Sách mở 2 trang, mỗi trang nhiều cột | Nhóm thử trên Pi, đọc đúng thứ tự; chưa có số đo |
| Bảng có kẻ dòng | 8 ảnh chụp (7 giả lập, 1 thật), đo trên laptop và máy thử; chưa có số đo chính thức trên Pi |
| Danh sách, đáp án A B C D, mục lục, biểu mẫu, bảng không kẻ, hoá đơn, thực đơn, công văn, danh thiếp | Mới thử bằng trang vẽ trên máy thử |

"Máy thử" là môi trường thử của Claude, không phải laptop của nhóm hay Pi.

## 2. Tiến độ 12 việc (kế hoạch gốc, `CLAUDE.md` mục 1.5)

| # | Việc | Loại | Trạng thái | Kết quả / bằng chứng | Còn thiếu |
|---|---|---|---|---|---|
| 1 | Repo Git + GitHub công khai | Bắt buộc | ✅ | github.com/hanguyne/prj18-reader | – |
| 2 | Code theo thiết kế: 5 nút, phiên, píp, bảng lỗi | Bắt buộc | ✅ | `code/controller.py`, `tests/test_controller.py` | Lỗi 3 "Ảnh bị mờ" đang tắt (`capture.blur_threshold: 0`) vì chưa chọn ngưỡng |
| 3 | Sắp thứ tự đọc nhiều cột | Bắt buộc | ✅ | `code/layout.py`; trang 2 và 3 cột đã đo trên Pi | – |
| 4 | Lên Pi: camera, nút, đèn, loa | Bắt buộc | ✅ | Chạy bằng `bash deploy/run_pi.sh`; camera cố định ở độ cao hiện tại (chốt 29/12) | – |
| 5 | Ảnh chụp bằng camera thiết bị; ngưỡng ảnh mờ | Bắt buộc | 🔶 | 110 lần chụp có đáp án trong hai lần đo chính thức | Ngưỡng ảnh mờ; trang nghiêng; đèn bật / tắt |
| 6 | Đánh giá khách quan trên Pi | Bắt buộc | ✅ | `eval/results/pi_20261223/`, `eval/results/pi_20261229/` | – |
| 7 | Mô hình hoá UML + SystemC | Bắt buộc | 🔶 | SystemC khớp cả hai lần đo: 23/12 lệch trung bình 0,19 s, 29/12 (có nói sớm) 0,15 s; `modeling/uml/sequence.puml`, `sequence_early.puml` | Trong repo chưa có file nguồn các sơ đồ UML khác (use case, component, state machine) |
| 8 | Đánh giá chủ quan (SUS, MOS) | Nhóm tự đặt | ⬜ | – | Chưa có số liệu trong repo |
| 9 | Tính năng thêm | Nhóm tự đặt | 🔶 | Tiếng Việt và tự nhận ngôn ngữ: xong. Đọc bảng, mọi hướng đặt trang, nhiều loại giấy, giảm độ trễ: `docs/giai-doan-2.md` | ➖ Tự khởi động: bỏ 28/12 |
| 10 | Báo cáo cuối kỳ, README | Bắt buộc | ✅ | Báo cáo chốt bản cuối 24/12, **không sửa nữa**; README cập nhật 29/12 | – |
| 11 | Bảo vệ: demo, chạy code trên máy mỗi người | Bắt buộc | – | Nhóm tự cập nhật | – |
| 12 | In và nộp bản cứng | Bắt buộc | – | Nhóm tự cập nhật | – |

## 3. Thiết bị

| Thiết bị | Ghi chú |
|---|---|
| Raspberry Pi 5 + SSD | `ssh nam@100.106.20.126`, Python 3.11, Tesseract 5.3.0 |
| Camera Module 3 Wide (bản thường) | Cố định; khung hình rộng khoảng 28,7 cm ở mặt bàn (ước tính từ ảnh 24/12) |
| 5 nút | GPIO 17 CHỤP, 27 TẠM DỪNG, 22 LÙI 10 S, 23 TỐC ĐỘ, 24 ĐỌC LẠI |
| Đèn LED + MOSFET MKE-M06 | GPIO25, chỉ sáng lúc chụp |
| Loa USB | Kiểm tra: `docs/huong-dan-chay.md` mục 10 |

## 4. Việc còn lại, theo thứ tự đề xuất

| # | Việc | Ai làm | Xong khi |
|---|---|---|---|
| 1 | Chụp giấy thật mỗi loại ít nhất 1 tờ (bảng, hoá đơn, tờ thuốc, công văn, thực đơn...) | Nhóm chụp, Claude xem và sửa | `giai-doan-2.md` A5, A8, E7 |
| 2 | Đo CER và độ trễ cho trang ngược đầu, A5, A4 in ngang, sách mở | Nhóm | `giai-doan-2.md` B7, E8 |
| 3 | Chọn ngưỡng ảnh mờ, bật lỗi 3 | Nhóm chụp ảnh mờ, Claude chọn ngưỡng | Có số đo độ nét của ảnh nét và ảnh mờ |
| 4 | Chữ trắng trong mảng nền đen sát mép giấy | Claude | `giai-doan-2.md` E6 |
| 5 | SUS, MOS với người dùng thử | Nhóm | Có điểm SUS, MOS |

---

## 5. Lịch sử cập nhật

| Ngày | Thay đổi |
|---|---|
| 16/12 | Tạo file. Xong việc 1, 2, 3; việc 4 chạy được phần mềm trên Pi; lần đo TTFA đầu tiên |
| 17/12 | Thêm `captures/`: Pi giữ mọi ảnh chụp từ camera, tên theo ngày giờ, ghi tên ảnh vào cột `image` của log đo (chuẩn bị cho B4) |
| 18/12 | Lỗi E9 (chữ nghiêng không đều làm vỡ ba dòng đầu): thêm bước `shear` (bật bằng `preprocess.steps`), `tests/test_shear.py`, `eval/compare_shear.py`; đang thử, chờ đo 32 ảnh dataset và thời gian trên Pi (`docs/nhat-ky-loi.md` mục 8) |
| 18/12 | Bắt đầu tiếng Việt (việc 9, tính năng 2): `code/langid.py`, `language: auto`, `lang_detect` trong `config.yaml`, hai giọng Piper nạp sẵn; `eval/eval_langid.py`, `tests/test_langid.py`. Chờ dataset tiếng Việt để đo và chọn ngưỡng |
| 18/12 | Dataset tiếng Việt: 71 ảnh iPhone trong `dataset/vi/` (8 ảnh đọc kém chuyển vào `extra/`). Đo `eval_langid.py`: nhận ngôn ngữ 103/103, chọn `vi_threshold 0.15`, `lang_detect.mode: one_pass`, đặt `language: auto`. Ghi E12 trong `docs/nhat-ky-loi.md` mục 11. Còn: đo TTFA trên Pi, thử sửa ảnh L0 tiếng Việt |
| 20/12 | Lắp và chạy trên Pi: 4 nút, LED trạng thái (GPIO24), đèn qua MOSFET MKE-M06 (GPIO25, PWM), bằng `tools/hw_test.py`. Lỗi E13 (gpiozero không mở được chip GPIO: header là `/dev/gpiochip15`): thêm `code/gpio_chip.py`, `gpio.chip: auto`; `input_gpio.py`, `buttons_test.py`, `hw_test.py` dùng chung; thêm `gpio.status_led`, `gpio.light` vào `config.yaml`; `tests/test_gpio.py` 16/16 đạt (laptop). Chưa chạy `main.py` với `input: gpio` trên Pi |
| 20/12 | Nút TỐC ĐỘ đổi thành 3 nấc 0.5× / 1.0× / 1.5× (trước: 0.8/1.0/1.25/1.5): `CLAUDE.md` 1.1, `docs/spec.md` FR5, `docs/roadmap.md`, `config.yaml` `tts.speeds` |
| 20/12 | Nút ĐỌC LẠI đổi thành **lùi 10 s** (về đầu câu chứa thời điểm 10 s trước; bấm liên tiếp lùi thêm): `CLAUDE.md` 1.1, `docs/spec.md` FR5, `docs/roadmap.md`, `config.yaml` `tts.rewind_s`; `Player.rewind()`, Player giữ âm thanh các câu đã đọc trong trang; `tests/test_controller.py` thêm kiểm tra phép lùi |
| 21/12 | Nút ĐỌC LẠI chuyển từ GPIO22 sang **GPIO18** (chân vật lý 12): `config.yaml` `gpio.repeat: 18`. Code đọc chân từ config nên không phải sửa logic |
| 21/12 | Tắt cấu hình `dtoverlay=sc16is752-spi1,int_pin=24` trong `/boot/firmware/config.txt` của Pi (giữ GPIO18 và GPIO24), bản sao `config.txt.bak` (`docs/nhat-ky-loi.md` E14) |
| 22/12 | **Đọc bảng theo ô** (E15, tính năng thêm 4): `code/table.py`, `ocr.page_text()` gọi khi `table.enabled: true`; `tools/make_table_pages.py` (7 trang bảng có đáp án + bản giả ảnh chụp, `dataset/tables/`), `eval/eval_tables.py`, `tests/test_table.py`. Sửa `CLAUDE.md` 1.4c/3, `docs/spec.md` FR4, `docs/roadmap.md`, `config.yaml`, `.gitignore`. Đo trên laptop (`eval/results/laptop/tables_compare_clahe.csv`, `tables_compare_noclahe.csv`): 8 ảnh chụp, ô đọc nguyên vẹn 33,1% → 97,1% (có `clahe`), 46,9% → 98,4% (bỏ `clahe`); OCR chậm thêm ≤ 0,06 s/trang. 0/62 ảnh không bảng bị báo nhầm (đo trong môi trường của Claude). Còn: đo thời gian trên Pi (`docs/nhat-ky-loi.md` mục 14) |
| 22/12 | **5 nút**: tách LÙI 10 S (GPIO22, phím `b`) và ĐỌC LẠI cả trang (GPIO24, phím `r`); bỏ LED trạng thái và `gpio.status_led`; nút ĐỌC LẠI không dùng GPIO18 nữa. Sửa `CLAUDE.md` 1.1/1.4/1.5, `docs/spec.md` FR5, `docs/roadmap.md`, `config.yaml`, `controller.py`, `player.py` (`restart()` bỏ âm thanh tốc độ cũ), `input_gpio.py`, `input_keyboard.py`, `main.py`, `buttons_test.py`, `tools/hw_test.py` (lấy lại `gpio_chip`, chân từ config). Laptop: `test_controller` 28/28, `test_gpio` 17/17. Chưa chạy trên Pi |
| 22/12 | **Đèn bật khi chụp** (B2): `code/led.py`, gọi trong `Camera.grab()`, mục `led:` trong `config.yaml`, `tests/test_led.py` (chân GPIO giả lập, laptop) |
| 22/12 | **Thử trên Pi: nút + camera + đèn + loa** với `code/main.py` (`deploy/run_pi.sh`). Góc camera đúng là `capture.rotate=270` (90 làm trang ngược đầu, đọc ra chữ rác). Thời gian chờ sau khi bật đèn: 0,3 s cháy sáng nặng; 1 s vẫn cháy (2 ảnh, CER 1,5% trang `en_p10` và 37,8% trang `en_p01`); 2 s rõ (1 ảnh, CER 0,05% trang `en_p10`) → `led.settle_s: 2`. CER tính lại trên laptop từ ảnh chụp bằng Pi; ít ảnh, chỉ để chọn tham số, không phải số đo chính thức. Chờ 2 s làm TTFA tăng; cần đo lại và tìm cách rút ngắn |
| 23/12 | **Dọn code, thử tăng tốc** (laptop, chạy trên 4 nhân): `ocr.threads=1` → OCR nhanh hơn 2–3 lần trên laptop, CER không đổi (11 ảnh en `long_side=2400`: 5,07 → 1,94 s, CER 0,08%; 9 trang vi xuất từ PDF: 4,73 → 1,71 s, CER 0,07%). Thêm `led.wait: auto` (chụp ngay khi camera đã chỉnh sáng xong, tối đa `led.settle_s`), mặc định vẫn `fixed`. `preprocess.long_side=2400` giảm thêm khoảng 0,3–0,7 s nhưng chưa đổi mặc định. Bỏ import, biến, hàm không dùng và chú thích cũ. `long_side` chưa đo trên Pi |
| 23/12 | **Đo trên Pi** (`deploy/run_pi.sh --bench 5`, một trang tiếng Anh, `language=auto`, không lưu ảnh processed). A `ocr.threads=0`: OCR 4,37 s, TTFA 8,54 ± 0,30 s, chậm nhất 8,97 s. B `ocr.threads=1`: OCR 5,76 s, TTFA 10,00 ± 0,21 s → chậm hơn, trả mặc định về `0`. C `ocr.threads=1`, `led.wait=auto`: chụp ảnh 3,34 s, độ phơi sáng chưa đứng yên sau 2 s (khoảng 1 050 000 → 63 780) → không có lợi, giữ `led.wait: fixed`. |
| 23/12 | **Chọn cấu hình cho sản phẩm** (giữ đèn chỉ sáng lúc chụp, chờ cố định 2 s): `preprocess.long_side=2400`, `textproc.first_chunk=80`, `ocr.threads=0`; `deploy/run_pi.sh` tắt lưu ảnh `processed_out`. Đo trên Pi (5 lần, một trang tiếng Anh): TTFA 7,60 ± 0,17 s, chậm nhất 7,81 s (cấu hình cũ 8,54 s); OCR 3,62 s. Thêm `page_finder: v3` (E16), **chưa đo trên Pi**. Đọc lại 20 ảnh Pi trên laptop, vẫn dùng v2: CER trung bình 3200: 0,66%, 2400: 0,69%. Ảnh Pi đầu tiên của trang tiếng Việt (`vi_p07`): Pi nhận đúng `vi`, CER đọc lại trên laptop 0,29% (cùng cách tính với `eval_accuracy.py`) |
| 23/12 | **Bỏ các mức mục tiêu tự đặt** (CER, TTFA, píp, SUS...) khỏi tài liệu và chương trình: chỉ báo cáo số đo thật và nhận xét |
| 23/12 | **Đo trên Pi, cấu hình cuối, có `page_finder: v3`** (`deploy/run_pi.sh --bench 10`, đọc được 10/10 mỗi trang, nhận đúng ngôn ngữ). `vi_p07`: chụp 3,12 s, làm sạch 0,40 s, OCR 3,56 s, giọng câu đầu 0,25 s, TTFA 7,37 ± 0,25 s, chậm nhất 7,96 s. `en_p01`: 3,12 / 0,40 / 3,78 / 0,45 s, TTFA 7,79 ± 0,24 s, chậm nhất 8,22 s. Góc nghiêng ổn định 0,3–0,4° cả 20 lần. CPU cao nhất 52,9 °C. Lần chạy `vi_p07` in `terminate called without an active exception / Aborted` lúc thoát, sau khi đã ghi đủ số; chưa rõ nguyên nhân |
| 23/12 | **Lưu đủ 3 ảnh mỗi lần chụp** khi chạy `deploy/run_pi.sh` (ảnh gốc, `_page`, `_clean`); hai ảnh sau chỉ ghi khi câu đầu đã phát, để không làm tăng TTFA (chưa đo lại trên Pi). `tools/show_steps.py` (laptop) ghép 3 ảnh thành `show/<tên>_3anh.jpg` để trình bày. Test không còn ghi ảnh vào `processed_out/`. Các số đo TTFA ngày 23/12 được đo khi tắt lưu `_page`, `_clean` |
| 23/12 | **Chuẩn bị đo chính thức:** `main.py --bench N --page <trang> [--angle <độ>]` ghi tên trang vào `timings.csv`; `eval/eval_device.py` (Pi: `bash deploy/eval_pi.sh`) tính CER, WER, tỉ lệ nhận đúng ngôn ngữ và độ trễ theo trang. Đã chạy thử trên laptop với ảnh Pi, **chưa chạy trên Pi**. `Player.close()` chờ Piper dừng trước khi thoát (nghi là nguyên nhân dòng `Aborted`, chưa xác nhận trên Pi). Lệnh thường dùng: `docs/huong-dan-chay.md` |
| 23/12 | **Đo chính thức trên Pi:** 10 trang (5 en, 5 vi), 50 lần chụp, đọc được 50/50, đúng ngôn ngữ 50/50. CER en 0,10%, vi 0,29%; TTFA trung bình 7,31 s, chậm nhất 8,28 s. **SystemC** dự đoán trang chưa biết lệch trung bình 0,19 s (2,5%). Nhận xét: `docs/nhan-xet-ket-qua.md` |
| 23/12 | **Dọn repo:** test chuyển sang `tests/`; kết quả chia thành `eval/results/pi_20261223/` (chính thức) và `eval/results/laptop/`; bỏ `code/run_v0.py`, `code/buttons_test.py` (thay bằng `tools/hw_test.py`), log đo laptop 16/12 và `docs/note.md` (nội dung còn dùng đã chuyển vào `docs/huong-dan-chay.md`); viết `README.md`. Trên Pi chỉ còn một thư mục `~/prj18-reader` |
| 28/12 | **Sửa đọc bảng** (E17, E18): `code/table.py` (giới hạn độ dày đường kẻ), `code/textproc.py` (không bỏ hàng toàn số), `eval/eval_tables.py` (thêm cột `spoken`), `tests/test_table.py` (thêm T9, T10). 8 ảnh chụp ở cỡ 2400: ô được đọc ra 79,0% → 97,1%, đo trong môi trường của Claude. Trên laptop: 96,4%. Chưa chạy trên Pi |
| 28/12 | **Lập yêu cầu giai đoạn 2** (`docs/giai-doan-2.md`): 4 mục A–D, có nhiệm vụ, tiêu chí hoàn thành và tiến độ. Sửa `CLAUDE.md` 1.4c và 4, `docs/spec.md` (FR2, FR4, FR8, NFR2), `docs/roadmap.md`, thêm E19 vào `docs/nhat-ky-loi.md`. Chưa sửa code |
| 28/12 | **OCR riêng vùng bảng** (giai đoạn 2, A4; E19): `code/table.py`, `code/ocr.py`, `table.psm: 6` trong `config.yaml`, `tests/test_table.py` (T11). Nhóm chốt: píp khi máy sẵn sàng, tắt máy từ laptop, các mức tiêu chí của giai đoạn 2. đã chạy trên laptop, chưa chạy trên Pi |
| 28/12 | **Cắm điện là chạy** (giai đoạn 2, C): `deploy/reader.service`, `deploy/autostart.sh`, píp khi sẵn sàng (`Controller.ready()`), nút mở trước khi píp (`input_gpio.py`), loa hiện muộn thì dò lại (`audio_out.py`), `run_pi.sh` báo khi camera đang bận. Bỏ dòng rác chỉ có 1 chữ hoặc số (`textproc.py`). Test ALL PASS với phần cứng giả lập; **chưa chạy trên Pi** |
| 28/12 | **Bỏ yêu cầu "cắm nguồn là chạy, offline"** (giai đoạn 2, C), quay lại mở chương trình bằng tay. Trước khi dừng: tự chạy được trên Pi, sẵn sàng sau 13 s; chưa nghe được tiếng vì Pi chưa thấy loa USB lúc khởi động. Code giữ lại, không bật |
| 28/12 | **Đọc trang ở mọi góc** (giai đoạn 2, B2–B4, B6): `code/orient.py`, `pipeline.read_upright()`, `ocr.run_tesseract()` (dừng được giữa chừng, chữ đọc ra giống hệt trước), `order_corners()` (E20), `tests/test_orient.py`. Log thêm `t_read`, `turn_deg`. Chốt: Pi làm hết là cách chạy chính thức. Chưa chạy trên Pi |
| 28/12 | **Sửa lỗi treo trên Pi** của phần đọc mọi góc (E22): `code/ocr.py`, `tests/test_orient.py`. Chờ chạy lại trên Pi |
| 28/12 | **Nhiều kiểu trình bày trang** (giai đoạn 2, mục E mới): khảo sát 13 kiểu (`eval/eval_layouts.py`); danh sách, đáp án A B C D, biểu mẫu, mục lục đọc từng mục (`code/layout.py`, `ocr.py`, `table.py`, `textproc.py`, `layout.lists`), `tests/test_layout.py`. Chưa chạy trên Pi |
| 28/12 | **Nhiều loại giấy** (giai đoạn 2, E4, E5, E9): bảng không kẻ dòng, hoá đơn, thực đơn, công văn (`code/aligned.py`); giấy khổ khác A4 (`find_other_paper()`); `tests/test_aligned.py`; `eval/eval_layouts.py` thêm thành 20 kiểu. Lỗi 2 đổi điều kiện (CLAUDE.md 1.4a). Chưa chạy trên Pi |
| 29/12 | **Gộp phần layout về một file:** `code/table.py` và `code/aligned.py` chuyển vào `code/layout.py` (4 phần: cột, mục, chữ thẳng cột, bảng có kẻ). Chỉ sắp lại code, chữ đọc ra không đổi. Các dòng cũ trong nhật ký vẫn ghi tên file cũ |
| 29/12 | **Giảm độ trễ** (giai đoạn 2, D2–D4): nói phần đầu trang trong lúc còn đọc phần sau; chụp nhanh từ trang thứ hai. `code/pipeline.py`, `layout.py`, `ocr.py`, `textproc.py`, `player.py`, `controller.py`, `capture.py`; `tests/test_early.py`; log thêm `t_head`, `t_gap`. Chốt: camera giữ nguyên độ cao, chỉ cần đọc trang xuôi, ngược, hơi chéo. Chưa chạy trên Pi |
| 29/12 | **Đo thử độ trễ trên Pi:** TTFA trung bình 5,17 s (trước: 7,31 s), 5 lần chụp. Sửa tiếp: phần còn lại của trang chỉ đọc bằng đúng thứ tiếng của trang (máy thử, 47 ảnh: CER 0,291 → 0,236%), trang ngược đầu nhận ra bằng độ tin cậy, không để quá nhiều luồng tranh CPU (E23), `tools/bench_head.py` |
| 29/12 | **Đo thử lần 2 trên Pi:** TTFA trung bình 3,85 s, chậm nhất 5,57 s (23/12: 7,31 / 8,28 s). Sửa cách đo: `--bench` chờ đọc xong cả trang, CER tính trên chữ thật sự nói ra (`processed_out/<tên>_spoken.txt`), log thêm `t_spare` |
| 29/12 | **Đo chính thức sau khi giảm độ trễ** (Pi, 60 lần chụp): bấm đến khi nghe trung bình 4,04 s, chậm nhất 5,85 s; CER Anh 0,07 %, Việt 0,14 %. Trên 9 trang chung với lần 23/12: 7,21 → 4,06 s. Bộ trang đo đổi `vi_p01` thành `vi_p03` |
| 29/12 | **A5 và A4 in ngang** (giai đoạn 2, E10): nói sớm cả với trang ngang và trang nằm nghiêng 90°; `orient.lines_across()`; phần đầu trang không còn bị loại nhầm khi đường cắt đi qua giữa một dòng. A4 in ngang phải đặt tờ giấy dọc vì khung hình không đủ rộng. Chưa chạy trên Pi |
| 29/12 | **Sách mở 2 trang nhiều cột** (giai đoạn 2, E12; lỗi E24): cắt cột trên ảnh trước khi OCR (`layout.unroll()`), bảng có tiêu đề nền đậm và bảng trên giấy cong. Thêm test trong `tests/test_layout.py`. Chưa chạy trên Pi |
| 29/12 | **Tổng hợp tài liệu:** viết lại mục 1–4 của file này theo hiện trạng; cập nhật `giai-doan-2.md`, `spec.md`, `nhan-xet-ket-qua.md`, `huong-dan-chay.md`, `nhat-ky-loi.md`, `roadmap.md`, `README.md`, `CLAUDE.md`. Nhóm thử trên Pi: A5, A4 in ngang và sách mở 2 trang đều đọc ổn |
| 29/12 | **Mô hình SystemC có nói sớm** (giai đoạn 2, D6): `mode=early` trong `pipeline.cpp`, `compare_early.py`, `sentence_lengths_early.py`, `modeling/uml/sequence_early.puml`. So với 60 lần đo trên Pi: trang chưa biết lệch trung bình 0,15 s (3,9 %). Kết quả và file của lần 23/12 (dùng trong báo cáo) không đổi |
