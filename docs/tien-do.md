# Tiến độ dự án #18 – Camera-Based Reader

**Cập nhật:** 20/12/2026 · **Hạn:** bản mềm báo cáo **22/12/2026**, bản in **24/12/2026**
Kế hoạch gốc: `CLAUDE.md` mục 1.5 · Repo: https://github.com/hanguyne/prj18-reader

Ký hiệu: ✅ xong · 🔶 đang làm · ⬜ chưa làm · ⛔ đang chờ thiết bị

---

## 1. Tiến độ 12 việc

| # | Việc | Loại | Trạng thái | Kết quả / bằng chứng | Còn thiếu |
|---|---|---|---|---|---|
| 1 | Repo Git + GitHub công khai | Bắt buộc | ✅ Xong 16/12 | github.com/hanguyne/prj18-reader | – |
| 2 | Code theo thiết kế (laptop) | Bắt buộc | ✅ Xong 16/12 | `code/main.py`, `controller.py`: 4 nút, phiên, píp, lỗi 1–5. `eval/test_controller.py` 19/19 đạt; đã nghe thử bằng loa laptop | Lỗi 3 tắt cho tới khi có ngưỡng (việc 5) |
| 3 | Sắp thứ tự đọc nhiều cột | Bắt buộc | ✅ Xong 16/12 | Tesseract mặc định: đúng thứ tự 100%, CER 0.70% (32 ảnh điện thoại, laptop). 5 trang khó (`tools/make_hard_pages.py`): 100% trên ảnh xuất thẳng | Chưa đo trên ảnh chụp 5 trang khó |
| 4 | Lên Pi | Bắt buộc | 🔶 Đang làm | Phần mềm chạy trên Pi (`deploy/install.sh`, test 19/19 đạt, chụp và đọc bằng camera thật). Camera xoay 90° (`capture.rotate=90`, `docs/camera_setup.svg`). **20/12:** 4 nút (GPIO 17/27/22/23), LED trạng thái (GPIO24), đèn chiếu sáng qua MOSFET MKE-M06 (GPIO25, PWM) đã lắp và chạy trên Pi bằng `tools/hw_test.py`; sửa lỗi mở chip GPIO (`docs/nhat-ky-loi.md` E13, `code/gpio_chip.py`). **22/12:** đổi thành 5 nút, bỏ LED trạng thái (xem bảng thiết bị) | Chạy `main.py --set input=gpio` trên Pi; đèn chưa bật trong bước chụp; ⛔ loa riêng, giá đỡ |
| 5 | Dataset camera thiết bị, ngưỡng ảnh mờ | Bắt buộc | ⬜ Chưa | – | ⛔ giá đỡ (cùng khoảng cách), LED |
| 6 | Đánh giá khách quan trên Pi | Bắt buộc | 🔶 Đang làm | `eval/latency_report.py` (tự in sau `--bench`). Lần đo đầu (camera kê tạm, trang bị cắt mép): TTFA 13.2 s, OCR 9.0 s, bấm → píp 82 ms | TTFA **chưa đạt** (≤ 3 s / ≤ 6 s); đo chính thức chờ việc 5 |
| 7 | Mô hình hoá UML + SystemC | Bắt buộc | 🔶 Mới bắt đầu | `modeling/uml/sequence.puml` | Use case, component, state machine, deployment, SystemC |
| 8 | Đánh giá chủ quan (SUS, MOS) | Nhóm tự đặt | ⬜ Chưa | – | ⛔ thiết bị hoàn chỉnh |
| 9 | Tính năng thêm (tự khởi động → tiếng Việt → đọc mọi góc) | Nhóm tự đặt | 🟡 Đang làm | Tiếng Việt: nhận ngôn ngữ đúng 103/103 ảnh, CER vi 1,72% (đã loại 8 ảnh đọc kém, xem nhật ký E12); chưa đo trên Pi | 18/12 |
| 10 | Báo cáo cuối kỳ, trang web dự án, README | Bắt buộc | ⬜ Chưa | – | – |
| 11 | Slide, tập demo, chạy thử trên máy mỗi người | Bắt buộc | ⬜ Chưa đến lượt | – | ⛔ thiết bị hoàn chỉnh (video demo) |
| 12 | In và nộp bản cứng | Bắt buộc | ⬜ Chưa đến lượt | – | Hạn 24/12 |

---

## 2. Thiết bị

| Thiết bị | Tình trạng | Ghi chú |
|---|---|---|
| Raspberry Pi 5 + SSD, SSH | ✅ Có | `ssh nam@<IP>`, Python 3.11, Tesseract 5.3.0 |
| Camera Module 3 Wide (bản thường) | ✅ Có | Gắn xoay 90°, chụp được |
| Tai nghe Bluetooth | ✅ Có (tạm) | Dùng tạm để nghe; sẽ thay bằng loa riêng |
| Loa riêng | ⛔ Chưa có | Pi 5 không có jack 3.5 mm: loa USB / USB sound card / I2S |
| 5 nút nhấn + dây dupont + breadboard | ✅ Đã lắp (22/12: thêm nút thứ 5) | GPIO 17 (CHỤP), 27 (TẠM DỪNG), 22 (LÙI 10 S), 23 (TỐC ĐỘ), 24 (ĐỌC LẠI) + GND (dùng pull-up nội). 4 nút đầu chạy đúng trên Pi ngày 20/12; bộ 5 nút chưa chạy lại trên Pi |
| LED trạng thái (xanh) | ➖ Bỏ (22/12) | Từng ở GPIO24 (chạy đúng 20/12); GPIO24 giờ là nút ĐỌC LẠI |
| LED trắng + MOSFET (hoặc đèn LED USB) | ✅ Đã lắp (20/12) | Module MOSFET MKE-M06, chân S = GPIO25 (`gpio.light`), chỉnh độ sáng bằng PWM (thử 3 mức 0.25/0.5/1.0 đạt). Thiết kế có LED nên không có lỗi "Ảnh quá tối"; chưa nối vào bước chụp |
| Giá đỡ camera khoảng 25 cm | ⛔ Chưa có | Đang kê tạm bằng chồng sách |

---

## 3. Việc tiếp theo

**Hiện thiếu thiết bị:** giá đỡ, loa riêng (5 nút và đèn đã lắp). Bảng 3A là những việc **làm được ngay** với thiết bị đang có; bảng 3B là những việc **phải chờ thiết bị**. Khi có thêm thiết bị thì cập nhật hai bảng này.

### 3A. Làm được ngay (không cần thiết bị mới)

| # | Việc | Thuộc việc | Làm ở đâu | Xong khi | Hạn đề xuất | Trạng thái |
|---|---|---|---|---|---|---|
| A1 | Đo lại TTFA với camera xoay 90°, so sánh 2 cấu hình: hiện tại và `preprocess.long_side=2200` + `textproc.first_chunk=80` | 6 | Pi | Có 2 bảng đánh giá để so sánh | 17/12 | ⬜ |
| A2 | Tối ưu độ trễ theo số đo (kích thước ảnh, câu đầu ngắn, số luồng Tesseract, tessdata fast, lấy nét) | 6 | Laptop + Pi | TTFA đạt chỉ tiêu, hoặc có bảng trước/sau giải thích giới hạn | 17–18/12 | ⬜ |
| A3 | Nghe thật trên Pi bằng tai nghe Bluetooth: kiểm tra píp, đọc, tạm dừng; đo bấm → píp và tạm dừng → tắt tiếng | 4, 6 | Pi | Có số `t_beep_ms`, `t_pause_ms` với âm thanh thật | 17/12 | ⬜ |
| A4 | Quyết định và code: mở rộng lỗi 2 cho trường hợp trang bị cắt mép | 2 (1.4a) | Laptop | Thiết kế chốt trong `CLAUDE.md`; test đạt | 17/12 | ⬜ chờ quyết định |
| A5 | Mô hình hoá: UML use case, component, state machine (4 nút), deployment; SystemC (sửa từ code mẫu tuần 6) | 7 | Laptop | Có sơ đồ và mô phỏng chạy được | 17–18/12 | ⬜ |
| A6 | Viết sẵn code nút GPIO (`input_gpio.py`) và LED (`led.py`) theo thiết kế 4 nút, test bằng chân GPIO giả lập | 4 | Laptop | Test đạt; chỉ chờ lắp phần cứng | 18/12 | 🔶 `input_gpio.py` + `gpio_chip.py`: `eval/test_gpio.py` 16/16 đạt (laptop, 20/12); chưa có code đèn trong sản phẩm |
| A7 | Tự khởi động khi cấp nguồn (`deploy/reader.service`) | 9 | Pi | Cắm điện là chương trình tự chạy | 18/12 | ⬜ |
| A8 | Chụp tạm 5 trang khó bằng camera Pi (kê tạm), đo thứ tự đọc bằng `eval/compare_layout.py` | 3 | Pi | Có số trên ảnh chụp thật | 18/12 | ⬜ |
| A9 | README, khung báo cáo cuối kỳ (3 trang đầu theo yêu cầu), trang web dự án | 10 | Laptop | Có bản nháp | 18–20/12 | ⬜ |

### 3B. Chờ thiết bị

| # | Việc | Thuộc việc | Cần thiết bị | Xong khi | Trạng thái |
|---|---|---|---|---|---|
| B1 | Lắp 5 nút, chạy với `input: gpio` | 4 | 5 nút + dây + breadboard | Bấm nút trên thiết bị là nghe đọc | 🔶 Nút đã lắp, chạy đúng (`tools/hw_test.py`, 20/12); còn chạy `python code/main.py --set camera_source=picamera --set input=gpio` trên Pi |
| B2 | Lắp LED, bật khi chụp | 4 | LED + MOSFET (hoặc đèn USB) | Ảnh chụp đều sáng | 🔶 Đèn đã lắp, chỉnh được độ sáng (20/12); còn code bật đèn trong bước chụp |
| B3 | Giá đỡ cố định khoảng 25 cm, đánh dấu chỗ đặt giấy | 4 | Giá đỡ | Mọi ảnh chụp cùng khoảng cách, thấy trọn trang | ⛔ |
| B4 | Chụp dataset camera thiết bị (mọi góc cùng khoảng cách, LED bật/tắt); chọn ngưỡng ảnh mờ, bật lỗi 3 | 5 | Giá đỡ + LED | Đủ ảnh; có ngưỡng độ nét | ⛔ |
| B5 | Đánh giá khách quan chính thức (CER, TTFA, thứ tự đọc) trên dataset thiết bị | 6 | Như B4 | Đủ số cho bảng chỉ tiêu (`CLAUDE.md` 1.4b1) | ⛔ |
| B6 | Thay tai nghe Bluetooth bằng loa riêng | 4 | Loa | Nghe rõ, đo lại bấm → píp | ⛔ |
| B7 | Đánh giá chủ quan: SUS (5 người bịt mắt), MOS | 8 | Thiết bị hoàn chỉnh | Có điểm SUS, MOS | ⛔ |
| B8 | Quay video demo | 11 | Thiết bị hoàn chỉnh | Có video | ⛔ |

**Mốc cần giữ:** linh kiện có muộn nhất **18/12** để kịp chụp dataset và đo chính thức trước **20/12**, còn 21–22/12 để hoàn thiện báo cáo.

---

## 4. Lịch sử cập nhật

| Ngày | Thay đổi |
|---|---|
| 16/12 | Tạo file. Xong việc 1, 2, 3; việc 4 chạy được phần mềm trên Pi; lần đo TTFA đầu tiên |
| 17/12 | Thêm `captures/`: Pi giữ mọi ảnh chụp từ camera, tên theo ngày giờ, ghi tên ảnh vào cột `image` của log đo (chuẩn bị cho B4) |
| 18/12 | Lỗi E9 (chữ nghiêng không đều làm vỡ ba dòng đầu): thêm bước `shear` (bật bằng `preprocess.steps`), `eval/test_shear.py`, `eval/compare_shear.py`; đang thử, chờ đo 32 ảnh dataset và thời gian trên Pi (`docs/nhat-ky-loi.md` mục 8) |
| 18/12 | Bắt đầu tiếng Việt (việc 9, tính năng 2): `code/langid.py`, `language: auto`, `lang_detect` trong `config.yaml`, hai giọng Piper nạp sẵn; `eval/eval_langid.py`, `eval/test_langid.py`. Chờ dataset tiếng Việt để đo và chọn ngưỡng |
| 18/12 | Dataset tiếng Việt: 71 ảnh iPhone trong `dataset/vi/` (8 ảnh đọc kém chuyển vào `extra/`). Đo `eval_langid.py`: nhận ngôn ngữ 103/103, chọn `vi_threshold 0.15`, `lang_detect.mode: one_pass`, đặt `language: auto`. Ghi E12 trong `docs/nhat-ky-loi.md` mục 11. Còn: đo TTFA trên Pi, thử sửa ảnh L0 tiếng Việt |
| 20/12 | Lắp và chạy trên Pi: 4 nút, LED trạng thái (GPIO24), đèn qua MOSFET MKE-M06 (GPIO25, PWM), bằng `tools/hw_test.py`. Lỗi E13 (gpiozero không mở được chip GPIO: header là `/dev/gpiochip15`): thêm `code/gpio_chip.py`, `gpio.chip: auto`; `input_gpio.py`, `buttons_test.py`, `hw_test.py` dùng chung; thêm `gpio.status_led`, `gpio.light` vào `config.yaml`; `eval/test_gpio.py` 16/16 đạt (laptop). Chưa chạy `main.py` với `input: gpio` trên Pi |
| 20/12 | Nút TỐC ĐỘ đổi thành 3 nấc 0.5× / 1.0× / 1.5× (trước: 0.8/1.0/1.25/1.5): `CLAUDE.md` 1.1, `docs/spec.md` FR5, `docs/roadmap.md`, `config.yaml` `tts.speeds` |
| 20/12 | Nút ĐỌC LẠI đổi thành **lùi 10 s** (về đầu câu chứa thời điểm 10 s trước; bấm liên tiếp lùi thêm): `CLAUDE.md` 1.1, `docs/spec.md` FR5, `docs/roadmap.md`, `config.yaml` `tts.rewind_s`; `Player.rewind()`, Player giữ âm thanh các câu đã đọc trong trang; `eval/test_controller.py` thêm kiểm tra phép lùi |
| 21/12 | Nút ĐỌC LẠI chuyển từ GPIO22 sang **GPIO18** (chân vật lý 12): `config.yaml` `gpio.repeat: 18`. Code đọc chân từ config nên không phải sửa logic |
| 21/12 | Tắt cấu hình `dtoverlay=sc16is752-spi1,int_pin=24` trong `/boot/firmware/config.txt` của Pi (giữ GPIO18 và GPIO24), bản sao `config.txt.bak` (`docs/nhat-ky-loi.md` E14) |
| 22/12 | **Đọc bảng theo ô** (E15, tính năng thêm 4): `code/table.py`, `ocr.page_text()` gọi khi `table.enabled: true`; `tools/make_table_pages.py` (7 trang bảng có đáp án + bản giả ảnh chụp, `dataset/tables/`), `eval/eval_tables.py`, `eval/test_table.py`. Sửa `CLAUDE.md` 1.4c/3, `docs/spec.md` FR4, `docs/roadmap.md`, `config.yaml`, `.gitignore`. Đo trên laptop (`eval/results/tables_compare_clahe.csv`, `tables_compare_noclahe.csv`): 8 ảnh chụp, ô đọc nguyên vẹn 33,1% → 97,1% (có `clahe`), 46,9% → 98,4% (bỏ `clahe`); OCR chậm thêm ≤ 0,06 s/trang. 0/62 ảnh không bảng bị báo nhầm (đo trong môi trường của Claude). Còn: đo thời gian trên Pi (`docs/nhat-ky-loi.md` mục 14) |
| 22/12 | **5 nút**: tách LÙI 10 S (GPIO22, phím `b`) và ĐỌC LẠI cả trang (GPIO24, phím `r`); bỏ LED trạng thái và `gpio.status_led`; nút ĐỌC LẠI không dùng GPIO18 nữa. Sửa `CLAUDE.md` 1.1/1.4/1.5, `docs/spec.md` FR5, `docs/roadmap.md`, `config.yaml`, `controller.py`, `player.py` (`restart()` bỏ âm thanh tốc độ cũ), `input_gpio.py`, `input_keyboard.py`, `main.py`, `buttons_test.py`, `tools/hw_test.py` (lấy lại `gpio_chip`, chân từ config). Laptop: `test_controller` 28/28, `test_gpio` 17/17. Chưa chạy trên Pi |
