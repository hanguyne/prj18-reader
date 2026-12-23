# Công việc còn lại – Đề #18 Camera-Based Reader

**Lập:** 18/12/2026 · **Hạn cứng:** bản mềm báo cáo **22/12**, bản in **24/12** (không gia hạn)
**Đã có:** đủ linh kiện (giá đỡ, loa, LED, 4 nút) · **Nguồn thiết kế:** `CLAUDE.md` mục 1.1, 1.4, 1.5

## Cách dùng file này

1. Mỗi việc (Việc 1 … Việc 20) được chia thành các **ô nhỏ có số**, ví dụ `3.1`, `3.2`. Xong ô nào thì đổi `- [ ]` thành `- [x]`.
2. **Một việc chỉ tính là XONG khi mọi ô của nó đã tick.** Còn một ô trống thì việc đó vẫn là "đang làm".
3. Chạy `python tools/progress.py` (từ thư mục gốc) để cập nhật bảng ngay dưới đây và in ra **vị trí hiện tại**. Không sửa tay bảng này.
4. Việc nào xong hẳn thì ghi một dòng vào **Nhật ký** ở cuối file và cập nhật `docs/tien-do.md` (luật của `CLAUDE.md` mục 3).
5. File này là danh sách việc. `README.md` (Việc 17) là hướng dẫn cài và chạy cho người chấm, hai file khác nhau.

## Bảng tiến độ (tự cập nhật)

<!-- PROGRESS:START -->
| Việc | Tên | Ô đã tick | Trạng thái |
|---|---|---|---|
| 1 | Lắp giá đỡ, cố định khoảng cách camera → trang | 0/7 | ⬜ Chưa |
| 2 | Lắp loa riêng | 2/7 | 🔶 Đang làm |
| 3 | Lắp 4 nút bấm và viết `code/input_gpio.py` | 6/11 | 🔶 Đang làm |
| 4 | Lắp đèn LED và viết `code/led.py` | 6/8 | 🔶 Đang làm |
| 5 | Kiểm tra toàn bộ hành vi trên thiết bị thật | 0/15 | ⬜ Chưa |
| 6 | Giảm độ trễ (TTFA) và đo trước/sau | 9/10 | 🔶 Đang làm |
| 7 | Chụp dataset bằng camera thiết bị | 0/9 | ⬜ Chưa |
| 8 | Chọn ngưỡng ảnh mờ, bật lỗi 3, quyết định lỗi 2 | 0/8 | ⬜ Chưa |
| 9 | Đo khách quan chính thức trên Pi | 5/10 | 🔶 Đang làm |
| 10 | Tự khởi động khi cấp nguồn | 0/6 | ⬜ Chưa |
| 11 | Mô hình hoá: UML (PlantUML) + SystemC | 5/10 | 🔶 Đang làm |
| 12 | Bù số còn thiếu và thu hình cho báo cáo | 0/5 | ⬜ Chưa |
| 13 | Đánh giá chủ quan: SUS và MOS (tuỳ chọn) | 0/6 | ⬜ Chưa |
| 14 | Tính năng thêm: tiếng Việt hoặc đọc mọi góc (tuỳ chọn) | 0/6 | ⬜ Chưa |
| 15 | Viết báo cáo cuối kỳ | 0/13 | ⬜ Chưa |
| 16 | Trang web dự án | 0/4 | ⬜ Chưa |
| 17 | README.md và dọn repo | 2/5 | 🔶 Đang làm |
| 18 | Nộp bản mềm báo cáo (22/12) | 0/3 | ⬜ Chưa |
| 19 | Slide, demo, chạy thử trên máy mỗi người | 0/5 | ⬜ Chưa |
| 20 | In và nộp bản cứng (24/12) | 0/3 | ⬜ Chưa |

**Tổng (không tính việc tuỳ chọn): 35/139 ô = 25%**

**Vị trí hiện tại:**
- Việc 2 (Lắp loa riêng): ô tiếp theo là **2.2** – Trên Pi chạy aplay -l, ghi lại tên thiết bị loa.
- Việc 3 (Lắp 4 nút bấm và viết code/input_gpio.py): ô tiếp theo là **3.4** – Tắt nguồn Pi (sudo shutdown now, rút điện). Cắm 4 nút lên breadboard: mỗi nút một chân...
- Việc 4 (Lắp đèn LED và viết code/led.py): ô tiếp theo là **4.3** – *Chỉ với (a):* chụp ảnh mạch gửi Claude kiểm tra trước khi cấp điện.
- Việc 6 (Giảm độ trễ (TTFA) và đo trước/sau): ô tiếp theo là **6.5** – Thử D: --set ocr.tessdata=fast (mô hình nhẹ hơn; cần tải gói tessdata_fast, xem code/oc...
- Việc 9 (Đo khách quan chính thức trên Pi): ô tiếp theo là **9.2** – CER ở góc 10° và 20° (tách riêng từng góc).
- Việc 11 (Mô hình hoá: UML (PlantUML) + SystemC): ô tiếp theo là **11.1** – modeling/uml/usecase.puml: tác nhân là người dùng, ca sử dụng là 4 nút.
- Việc 17 (README.md và dọn repo): ô tiếp theo là **17.3** – Trên thư mục sạch: git clone, cài theo README, chạy python tests/test_controller.py → A...
- Việc chưa bắt đầu đầu tiên: **Việc 1** (Lắp giá đỡ, cố định khoảng cách camera → trang)
<!-- PROGRESS:END -->

## Luật làm việc cần nhớ

- Code chỉ sửa trên laptop, rồi `git push`; trên Pi chỉ `git pull`. Không sửa code trên Pi.
- Luôn chạy từ thư mục gốc `~/prj18-reader`.
- Mọi con số trong báo cáo phải lấy từ file kết quả thật trong `eval/results/`. Không bịa số.
- Sau mỗi thay đổi ở `controller.py`, `player.py`, `pipeline.py`: chạy `python tests/test_controller.py`, phải ra ALL PASS.
- Muốn đổi hành vi sản phẩm thì sửa `CLAUDE.md`, `docs/roadmap.md`, `docs/spec.md` **trước**, rồi mới sửa code.
- Hoàn thành `Bằng chứng` của mỗi việc: file, ảnh, commit, để dùng trong báo cáo.
- **Test nhanh phần chữ/giọng đọc:** Pi chụp xong, chạy `python tools/read_processed.py` trên laptop để kéo ảnh đã xử lý (`processed_out/*.png`) về và đọc ra loa laptop. Hướng dẫn: `docs/quy-trinh-test-text.md`.
- Khi **đo chính thức** (Việc 6, 9): tắt việc lưu ảnh bằng `--set debug.processed_dir= --set debug.photo_dir=` (lưu ảnh dùng một nhân CPU). Với đo trước/sau ở Việc 6, giữ cùng một cách bật/tắt cho mọi lần đo.

## Lịch

| Ngày | Việc | Mục tiêu trong ngày |
|---|---|---|
| **18/12 (hôm nay)** | 1 → 6 | Thiết bị chạy bằng nút bấm, không cần laptop |
| **19/12** | 7 → 10 | Có dataset camera thiết bị, ngưỡng ảnh mờ, số đo chính thức |
| **20/12** | 11, 12, bắt đầu 15 | Có UML + SystemC; **mốc dừng** các việc thêm (13, 14) |
| **21/12** | 15, 16, 17 | Hoàn thiện báo cáo, README, trang web dự án |
| **22/12** | 18 | **Nộp bản mềm** |
| **23/12** | 19 | Slide, demo, mỗi người chạy thử code trên máy mình |
| **24/12** | 20 | **Nộp bản in** |

Độ trễ (Việc 6): lần đo đầu 13.2 s; ngày 23/12 trung bình 7,4–7,8 s. Báo cáo số đo thật bằng bảng trước/sau và nhận xét.

---

# PHẦN A – Phần cứng và chạy trên thiết bị (18/12)

## Việc 1. Lắp giá đỡ, cố định khoảng cách camera → trang

**Ý nghĩa:** mọi ảnh trong dataset phải chụp cùng một khoảng cách. Nếu khoảng cách thay đổi thì không tách được ảnh hưởng của góc nghiêng với ảnh hưởng của khoảng cách (dataset điện thoại đang bị lỗi này). Khoảng cách cố định cũng làm số DPI cố định, nên số đo CER có ý nghĩa.

- [ ] **1.1** Gắn camera lên giá đỡ, kính camera nhìn thẳng xuống mặt bàn. Giữ `capture.rotate: 90` trong `config.yaml` (camera gắn xoay 90°, xem `docs/camera_setup.svg`).
- [ ] **1.2** Chỉnh độ cao sao cho từ kính camera đến mặt giấy khoảng **25 cm**. Đo bằng thước, ghi số thật vào nhật ký.
- [ ] **1.3** Đánh dấu chỗ đặt giấy trên bàn (băng dính màu ở 4 góc tờ A4) để lần nào đặt cũng đúng chỗ.
- [ ] **1.4** Đặt A4 thẳng, chụp thử: `python code/main.py --set camera_source=picamera --set audio.fake=true`, bấm `c`. Mở ảnh trong `captures/`: **thấy trọn 4 góc, không chạm mép ảnh**.
- [ ] **1.5** Xoay A4 nghiêng 20°, chụp lại, vẫn thấy trọn trang. Nếu bị cắt thì nâng camera thêm vài cm (thiết kế nói cần ít nhất khoảng 23 cm), rồi làm lại từ ô 1.4.
- [ ] **1.6** Khoá chặt giá đỡ. Từ lúc này **không chạm vào giá đỡ** cho đến khi chụp xong dataset (Việc 7).
- [ ] **1.7** Lưu bằng chứng: khoảng cách đo được (cm) và ảnh chụp thử ở ô 1.4, 1.5.

**Bằng chứng:** ____

---

## Việc 2. Lắp loa riêng

**Ý nghĩa:** Pi 5 không có jack 3.5 mm. Đề yêu cầu có loa. Tai nghe Bluetooth chỉ là tạm thời, và có độ trễ riêng làm sai số đo "tạm dừng → tắt tiếng".

- [x] **2.1** Cắm loa USB (hoặc USB sound card) vào Pi. Ngắt tai nghe Bluetooth để Pi không chọn nhầm.
- [ ] **2.2** Trên Pi chạy `aplay -l`, ghi lại tên thiết bị loa.
- [ ] **2.3** Chạy `speaker-test -t wav -c 2` (dừng bằng Ctrl+C): nghe thấy tiếng.
- [ ] **2.4** Chạy `python -m sounddevice`, ghi lại số thứ tự hoặc tên của loa.
- [ ] **2.5** Nếu Pi không tự chọn đúng loa: đặt `audio.device` trong `config.yaml` (sửa trên laptop, push, `git pull` trên Pi). `null` là thiết bị mặc định. Nếu tự chọn đúng thì tick ô này và ghi "không cần".
- [x] **2.6** Chạy `python code/main.py --set camera_source=picamera` (không có `audio.fake`), bấm `c`: nghe rõ tiếng píp và tiếng đọc qua loa riêng.
- [ ] **2.7** Ghi lại tên loa và giá trị `audio.device` vào nhật ký.

**Bằng chứng:** ____

---

## Việc 3. Lắp 4 nút bấm và viết `code/input_gpio.py`

**Ý nghĩa:** đề bắt buộc "thiết bị đọc có nút bấm". Đây là phần Hardware của HW–SW Co-Design.
**Chân nối (theo `config.yaml`, số BCM):** CHỤP = GPIO 17, TẠM DỪNG = GPIO 27, ĐỌC LẠI = GPIO 22, TỐC ĐỘ = GPIO 23. Mỗi nút nối giữa chân GPIO và GND, không cần điện trở ngoài (pull-up nội).

*Phần code (làm trên laptop):*
- [x] **3.1** Viết `code/input_gpio.py` với `gpio_events(cfg)`: dùng `gpiozero` (không dùng `RPi.GPIO`), đọc chân từ `config.yaml`, mỗi lần bấm một sự kiện, không có thao tác giữ lâu. *(xong 18/12)*
- [x] **3.2** Bỏ khoá `hold_s` khỏi `config.yaml`, viết lại `code/buttons_test.py`, thêm `gpiozero` vào `requirements.txt` và `python3-gpiozero python3-lgpio` vào `deploy/install.sh`. *(xong 18/12)*
- [x] **3.3** Viết `tests/test_gpio.py` bằng chân giả lập: `python tests/test_gpio.py` → ALL PASS trên laptop. *(xong 18/12, 9 kiểm tra)*

*Phần lắp dây (làm trên thiết bị):*
- [ ] **3.4** **Tắt nguồn Pi** (`sudo shutdown now`, rút điện). Cắm 4 nút lên breadboard: mỗi nút một chân tới đúng chân GPIO ở trên, chân kia nối chung về một chân GND.
- [ ] **3.5** Chụp ảnh mạch đã nối (bằng chứng cho báo cáo) **trước** khi cấp điện.

*Phần thử trên Pi:*
- [x] **3.6** Trên laptop `git add`, `commit`, `push`; trên Pi `git pull`.
- [ ] **3.7** Trên Pi chạy `bash deploy/install.sh` (cài thêm gói GPIO); bước cuối của script phải in ALL PASS.
- [x] **3.8** Chạy `python tools/hw_test.py`, bấm từng nút một lần: mỗi lần in **đúng một dòng, đúng tên**. Nếu một lần bấm in hai dòng là nảy nút: tăng `gpio.bounce_s` trong `config.yaml`.
- [ ] **3.9** Chạy `python tests/test_gpio.py` trên Pi → ALL PASS.
- [x] **3.10** Chạy `python code/main.py --set camera_source=picamera --set input=gpio`, bấm lần lượt 4 nút và nghe phản hồi (chi tiết kiểm tra đầy đủ nằm ở Việc 5).
- [ ] **3.11** Lưu bằng chứng: ảnh mạch (ô 3.5), ảnh chụp màn hình ô 3.8 và 3.9, commit của `input_gpio.py`.

**Bằng chứng:** ____

---

## Việc 4. Lắp đèn LED và viết `code/led.py`

**Ý nghĩa:** thiết kế có đèn LED nên **không có lỗi "Ảnh quá tối"**. LED làm ánh sáng đều và cố định, nên kết quả đo lặp lại được. Có thể so sánh LED bật/tắt trong báo cáo.

- [x] **4.1** Xác định loại LED bạn có: **(a)** LED trắng + MOSFET (điều khiển bằng code), hoặc **(b)** đèn LED USB (cắm nguồn). Ghi vào nhật ký.
- [x] **4.2** *Chỉ với (a):* **tắt nguồn Pi**, nối: chân GPIO còn trống (ví dụ GPIO 24) → điện trở khoảng 100–220 Ω → Gate; điện trở khoảng 10 kΩ từ Gate xuống GND (để LED không tự sáng lúc khởi động); Source → GND; Drain → cực âm LED; cực dương LED → 5 V qua điện trở hạn dòng (chọn theo LED của bạn). Dùng MOSFET loại **logic-level** (mở được ở 3.3 V). Với (b): tick ô này và ghi "đèn USB luôn bật".
- [ ] **4.3** *Chỉ với (a):* chụp ảnh mạch gửi Claude kiểm tra **trước khi cấp điện**.
- [x] **4.4** *Chỉ với (a):* thêm vào `config.yaml` mục `led: {enabled: true, pin: 24}`. Trên laptop đặt `enabled: false` để code vẫn chạy được không cần LED.
- [x] **4.5** *Chỉ với (a):* viết `code/led.py` (`gpiozero.LED`, có `on()`, `off()`; khi `enabled: false` thì không làm gì) và test giả lập như `tests/test_gpio.py`.
- [x] **4.6** *Chỉ với (a):* gọi `led.on()` ngay trước khi chụp, `led.off()` sau khi chụp xong (hoặc để sáng suốt phiên; chọn một cách, ghi vào nhật ký). Sau khi sửa `controller.py` hoặc `capture.py`: `python tests/test_controller.py` → ALL PASS.
- [x] **4.7** Thử trên Pi: bấm CHỤP, đèn sáng đúng lúc, ảnh chụp trong `captures/` sáng đều.
- [ ] **4.8** Chụp một ảnh LED bật và một ảnh LED tắt cùng một trang, lưu lại (bằng chứng so sánh).

**Bằng chứng:** ____

---

## Việc 5. Kiểm tra toàn bộ hành vi trên thiết bị thật

**Ý nghĩa:** `test_controller.py` mới chạy trên laptop. Đề yêu cầu thiết bị thật, và `CLAUDE.md` yêu cầu nói rõ phần nào đã chạy trên Pi. Việc này là bằng chứng chức năng cho báo cáo. Dùng nút thật và loa thật. (Lỗi 3 chỉ kiểm tra sau Việc 8.)

- [ ] **5.1** CHỤP → nghe đọc câu đầu.
- [ ] **5.2** Bấm nút **có tác dụng** thì có đúng **1 tiếng píp**; bấm nút **không có tác dụng** thì **không píp**.
- [ ] **5.3** Đọc xong cả trang có 1 tiếng píp (giống tiếng píp của nút).
- [ ] **5.4** TẠM DỪNG khi đang đọc: tắt tiếng ngay; bấm lần nữa: đọc tiếp đúng chỗ đã dừng.
- [ ] **5.5** TẠM DỪNG khi đang xử lý (chụp, làm sạch ảnh, OCR): làm xong bước hiện tại rồi mới dừng; bấm lần nữa thì chạy tiếp.
- [ ] **5.6** ĐỌC LẠI khi đang đọc dở, đang tạm dừng, đã đọc xong: đều đọc lại từ đầu trang (đang tạm dừng thì bỏ tạm dừng).
- [ ] **5.7** ĐỌC LẠI khi đang xử lý ảnh (chưa có chữ): không có tác dụng, không píp.
- [ ] **5.8** TỐC ĐỘ đổi lần lượt 0.8 → 1.0 → 1.25 → 1.5 và nghe được sự khác biệt.
- [ ] **5.9** CHỤP khi đang có phiên cũ: huỷ phiên cũ, bắt đầu phiên mới.
- [ ] **5.10** Lỗi 1: che hoặc rút camera → "Lỗi camera. Hãy bấm chụp lại."
- [ ] **5.11** Lỗi 2: chụp mặt bàn trống → "Không thấy trang. Hãy đặt lại trang rồi bấm chụp."
- [ ] **5.12** Lỗi 4: chụp trang trắng → "Không tìm thấy chữ trên trang."
- [ ] **5.13** Lỗi 5: vừa bật máy bấm ĐỌC LẠI → "Chưa có trang nào. Hãy bấm chụp."
- [ ] **5.14** Câu báo lỗi luôn nói **tiếng Việt**, kể cả khi trang là tiếng Anh.
- [ ] **5.15** Lưu bảng kết quả (đạt/không đạt từng ô 5.1–5.14, lỗi nào chưa đạt thì ghi rõ) vào `eval/results/kiem_tra_thiet_bi.md`. Ô nào không đạt thì tạo việc sửa.

**Bằng chứng:** ____

---

## Việc 6. Giảm độ trễ (TTFA) và đo trước/sau

**Ý nghĩa:** TTFA là thời gian từ lúc bấm CHỤP đến lúc nghe câu đầu. Lần đo đầu là 13.2 s, trong đó OCR chiếm 9.0 s.
**Nguyên tắc:** đổi **một thứ mỗi lần**, đo lại, ghi số. Mỗi lần đo chạy `python code/main.py --set camera_source=picamera --bench 10` (10 lần chụp tự động; kết quả ghi vào `eval/results/timings.csv` và tự in bảng bằng `latency_report.py`). Chỉ làm sau khi xong Việc 1 (giá đỡ cố định).

- [x] **6.1** Đo nền với cấu hình hiện tại (10 lần). Đây là dòng **"trước"**.
- [x] **6.2** Thử **A:** `--set preprocess.long_side=2200` (ảnh nhỏ hơn thì OCR nhanh hơn). Đo 10 lần.
- [x] **6.3** Thử **B:** `--set textproc.first_chunk=80` (cắt câu đầu ngắn lại để nghe sớm hơn). Đo 10 lần.
- [x] **6.4** Thử **C:** `--set ocr.threads=N` với N = 1, 2, 4 (số luồng Tesseract). Đo mỗi giá trị 10 lần.
- [ ] **6.5** Thử **D:** `--set ocr.tessdata=fast` (mô hình nhẹ hơn; cần tải gói `tessdata_fast`, xem `code/ocr.py`). Đo 10 lần.
- [x] **6.6** Thử **E:** xem thời gian chụp (cột `t_cap`) có lớn do lấy nét không; nếu có thì xử lý riêng.
- [x] **6.7** Với mỗi thử nghiệm ở 6.2–6.5, kiểm tra **CER** bằng `python eval/eval_accuracy.py`. Chỉ giữ thay đổi không làm CER tăng đáng kể.
- [x] **6.8** Chốt cấu hình tốt nhất vào `config.yaml` (trên laptop), commit, push, pull trên Pi.
- [x] **6.9** Lập bảng **trước/sau**: mỗi dòng gồm cấu hình, TTFA trung bình ± độ lệch chuẩn, lần chậm nhất, CER. Lưu vào `eval/results/`.
- [x] **6.10** Nhận xét số đo: bước nào chiếm nhiều thời gian nhất, vì sao (ví dụ Tesseract chạy trên CPU Pi).

**Bằng chứng:** `eval/results/timings.csv` và bảng so sánh ở ô 6.9.

---

# PHẦN B – Dữ liệu và đo chính thức (19/12)

## Việc 7. Chụp dataset bằng camera thiết bị

**Ý nghĩa:** đây là dữ liệu cho mọi con số trong báo cáo (CER, ngưỡng mờ, thứ tự đọc). Phải chụp bằng thiết bị thật, ở khoảng cách cố định, nên chỉ làm sau Việc 1 và Việc 4.
**Chuẩn bị:** trang in có sẵn `dataset/pages/en_p01–p11.pdf`; đáp án ở `dataset/ground_truth/` (không sửa các file này); danh sách cần chụp ở `dataset/shotlist_en.csv`.

- [ ] **7.1** In các trang cần chụp. Chuẩn bị vạch đánh dấu góc 0°, 10°, 20° trên bàn (hoặc thước đo góc).
- [ ] **7.2** Mở `dataset/shotlist_en.csv`, đối chiếu danh sách ảnh cần chụp.
- [ ] **7.3** Chụp **LED bật** (`LED1`): mọi trang, ở góc 0°, 10°, 20°. (`debug.photo_dir: captures` đang bật nên mỗi ảnh tự lưu kèm ngày giờ.)
- [ ] **7.4** Chụp thêm bộ **LED tắt** (`LED0`) cho các trang ở góc 0° để so sánh. (Với đèn USB thì bật/tắt bằng tay.)
- [ ] **7.5** Chụp **5 trang khó nhiều cột** (tạo bằng `tools/make_hard_pages.py`) để đo thứ tự đọc.
- [ ] **7.6** Chụp vài ảnh **cố ý hỏng** để chọn ngưỡng mờ ở Việc 8: ảnh nhoè (rung tay), trang bị cắt mép, mặt bàn trống.
- [ ] **7.7** Kéo ảnh về laptop: `rsync -av nam@100.106.20.126:~/prj18-reader/captures/ captures/`.
- [ ] **7.8** Đổi tên theo quy ước `en_p03_LED1_A10.jpg` (trang, LED, góc) và cập nhật `dataset/metadata.csv`. Xem `tools/rename_photos.py`; có thể phải sửa cho hợp ảnh camera thiết bị.
- [ ] **7.9** Kiểm tra đủ ảnh theo shotlist ở mọi góc, ghi số ảnh vào nhật ký. Chỉ commit file `.csv`, **không** commit ảnh `*.jpg` (xem `.gitignore`).

**Bằng chứng:** ____

---

## Việc 8. Chọn ngưỡng ảnh mờ, bật lỗi 3, quyết định lỗi 2

**Ý nghĩa:** lỗi 3 báo "Ảnh bị mờ" khi độ nét thấp hơn ngưỡng. Ngưỡng phải **chọn bằng số đo**, không đoán: quá cao thì ảnh tốt cũng bị báo mờ; quá thấp thì ảnh mờ lọt qua và đọc ra chữ rác. Lỗi 2 mở rộng là quyết định còn treo từ `CLAUDE.md` mục 4.

- [ ] **8.1** Chạy `sharpness()` (trong `code/pipeline.py`) trên **mọi ảnh tốt** và **mọi ảnh cố ý mờ** của dataset thiết bị; ghi vào một file CSV (tên ảnh, độ nét, CER của ảnh) trong `eval/results/`.
- [ ] **8.2** So sánh hai nhóm: độ nét của ảnh tốt nằm ở khoảng nào, của ảnh mờ nằm ở khoảng nào. Hai nhóm nên tách nhau.
- [ ] **8.3** Chọn ngưỡng nằm giữa hai nhóm, nghiêng về phía an toàn (ít báo nhầm ảnh tốt). Ghi vào `capture.blur_threshold` trong `config.yaml`.
- [ ] **8.4** Chạy `python tests/test_controller.py` → ALL PASS (đã có sẵn test lỗi 3).
- [ ] **8.5** Thử trên thiết bị: rung trang rồi bấm CHỤP, nghe "Ảnh bị mờ. Hãy giữ yên trang rồi bấm chụp lại."
- [ ] **8.6** **Quyết định nhóm:** có mở rộng lỗi 2 thành "không thấy trang hoặc khung trang chạm mép ảnh (trang bị cắt)" không? Ghi quyết định (có/không) vào `CLAUDE.md` mục 4.
- [ ] **8.7** Nếu **có**: sửa `CLAUDE.md` mục 1.4a, `docs/spec.md`, `docs/roadmap.md` **trước**, rồi sửa code, thêm test, `test_controller.py` → ALL PASS. Nếu **không**: tick ô này và ghi "không mở rộng".
- [ ] **8.8** Lưu file số đo ngưỡng và 2–3 câu giải thích vì sao chọn ngưỡng đó.

**Bằng chứng:** ____

---

## Việc 9. Đo khách quan chính thức trên Pi

**Ý nghĩa:** đề yêu cầu "báo cáo độ chính xác và độ trễ". Bảng này là phần quan trọng nhất của báo cáo kỹ thuật. Điều kiện đo chuẩn: Pi 5 + camera của thiết bị, LED bật, mọi ảnh ở cùng khoảng cách. Chỉ điền số có file đo thật.

| Chỉ số | Kết quả | File bằng chứng |
|---|---|---|
| CER tiếng Anh, góc 0° | | |
| CER tiếng Anh, góc 10° và 20° | | |
| Thứ tự đọc nhiều cột (% số đoạn đúng) | | |
| TTFA | vi_p07: 7,37 ± 0,25 s, chậm nhất 7,96 s; en_p01: 7,79 ± 0,24 s, chậm nhất 8,22 s (Pi, 10 lần mỗi trang, 23/12) | `eval/results/timings.csv` trên Pi, run `20261223-085905`, `20261223-091130` |
| Bấm → píp | vi_p07: 49 ms, chậm nhất 119 ms; en_p01: 42 ms, chậm nhất 84 ms (lệnh chụp từ `--bench`, không phải nút thật) | như trên |
| TẠM DỪNG → tắt tiếng | | |

- [x] **9.1** CER ở góc 0°: `python eval/eval_accuracy.py` trên dataset thiết bị (xem tham số của script để trỏ đến thư mục ảnh mới).
- [ ] **9.2** CER ở góc 10° và 20° (tách riêng từng góc).
- [ ] **9.3** Thứ tự đọc: `python eval/compare_layout.py` trên ảnh chụp 5 trang khó.
- [x] **9.4** TTFA: chạy `--bench 10` (hoặc nhiều hơn) với cấu hình đã chốt ở Việc 6. Báo cáo trung bình ± độ lệch chuẩn và lần chậm nhất.
- [x] **9.5** Phản hồi nút (bấm → píp): lấy `t_beep_ms` từ log, với loa thật và nút thật.
- [ ] **9.6** TẠM DỪNG → tắt tiếng: lấy `t_pause_ms` từ log.
- [x] **9.7** Đo: thời gian từng bước (chụp, làm sạch ảnh, OCR, tạo giọng câu đầu), RTF của TTS, WER.
- [ ] **9.8** Nhiệt độ và giảm xung: trong lúc đo, mở một cửa sổ SSH thứ hai chạy `vcgencmd measure_temp` và `vcgencmd get_throttled` (`throttled=0x0` nghĩa là không bị giảm xung).
- [x] **9.9** Lưu mọi file kết quả vào `eval/results/` (đây là bằng chứng chính thức).
- [ ] **9.10** Điền bảng chỉ số ở trên. Ô nào chưa đo thì ghi "chưa đo".

**Bằng chứng:** các file trong `eval/results/`.

---

## Việc 10. Tự khởi động khi cấp nguồn

**Ý nghĩa:** tính năng thêm ưu tiên số 1 (`CLAUDE.md` 1.4c) và làm nhanh. Sản phẩm dành cho người khiếm thị nên phải cắm điện là chạy, không cần gõ lệnh.

- [ ] **10.1** Tạo `deploy/reader.service` (systemd): chạy `python code/main.py --set camera_source=picamera --set input=gpio` bằng Python của `.venv`, thư mục làm việc `~/prj18-reader`, `Restart=on-failure`, người dùng `nam`.
- [ ] **10.2** Trên Pi: chép vào `/etc/systemd/system/`, rồi `sudo systemctl daemon-reload` và `sudo systemctl enable --now reader`.
- [ ] **10.3** Kiểm tra `systemctl status reader` và `journalctl -u reader -f` không báo lỗi.
- [ ] **10.4** `sudo reboot`, **không** đăng nhập SSH, bấm CHỤP bằng nút thật: nghe đọc.
- [ ] **10.5** Lỗi hệ thống (thiếu Tesseract, thiếu giọng, loa không nhận) chỉ ghi log, không nói thành tiếng: xác nhận bằng `journalctl`.
- [ ] **10.6** Commit `deploy/reader.service`, ghi cách bật/tắt dịch vụ vào nhật ký (để đưa vào README sau).

**Bằng chứng:** ____

---

# PHẦN C – Mô hình hoá và báo cáo (20/12 → 22/12)

## Việc 11. Mô hình hoá: UML (PlantUML) + SystemC

**Ý nghĩa:** báo cáo template **bắt buộc có ít nhất 2 ngôn ngữ mô hình hoá** (nhóm chọn UML + SystemC). Rubric chấm Technical Depth và HW–SW Co-Design. SystemC đã xong (`modeling/systemc/compare_summary.md`); UML mới có `modeling/uml/sequence.puml`.

- [ ] **11.1** `modeling/uml/usecase.puml`: tác nhân là người dùng, ca sử dụng là 4 nút.
- [ ] **11.2** `modeling/uml/component.puml`: các module trong `code/` và quan hệ giữa chúng.
- [ ] **11.3** `modeling/uml/state.puml`: máy trạng thái controller (IDLE, CAPTURING, PROCESSING, READING, DONE, tạm dừng, lỗi) với 4 nút làm sự kiện, theo mục 1.1 và 1.4a.
- [ ] **11.4** `modeling/uml/deployment.puml`: Pi 5, camera, loa, LED, nút.
- [ ] **11.5** Xuất ảnh các sơ đồ (`plantuml -tsvg modeling/uml/*.puml`) và chép vào `docs/`.
- [x] **11.6** Lấy khung SystemC từ `weeks/guides/code/week6_code.zip` (chỉ đọc, không sửa trong `weeks/`), chép vào `modeling/systemc/`.
- [x] **11.7** Sửa mô hình SystemC theo pipeline hiện tại: chụp → làm sạch → OCR → tách câu → TTS → phát, mỗi bước là một module có độ trễ.
- [x] **11.8** Đưa **độ trễ thật** từ Việc 9 (thời gian từng bước) vào mô hình. *(Phải chờ Việc 9.)*
- [x] **11.9** Biên dịch và chạy (`libsystemc-dev`, `g++`), lưu kết quả chạy.
- [x] **11.10** Lập bảng so sánh TTFA mô phỏng với TTFA đo thật và nhận xét chênh lệch.

**Bằng chứng:** ____

---

## Việc 12. Bù số còn thiếu và thu hình cho báo cáo

**Ý nghĩa:** khoảng đệm trước khi viết báo cáo. Khi đã viết thì không còn thời gian đo lại.

- [ ] **12.1** Rà bảng chỉ số ở Việc 9: ô nào còn trống?
- [ ] **12.2** Rà bảng kiểm tra thiết bị ở Việc 5: mục nào chưa đạt?
- [ ] **12.3** Đo lại các ô trống, hoặc ghi lý do rõ ràng vì sao không đo được.
- [ ] **12.4** Thu ảnh cho báo cáo: ảnh thiết bị hoàn chỉnh, ảnh mạch, ảnh trang chụp thật, ảnh trang đã làm sạch.
- [ ] **12.5** Quay video ngắn thiết bị hoạt động (dùng cho slide và trang web).

**Bằng chứng:** ____

---

## Việc 13. Đánh giá chủ quan: SUS và MOS (tuỳ chọn)

**Điều kiện:** chỉ làm khi thiết bị chạy ổn và **còn thời gian đến 20/12**. Nếu chưa xong vào khoảng 20/12 thì bỏ để viết báo cáo, vì hạn 22/12 không gia hạn.
**Ý nghĩa:** tiêu chí Usability & UX (10%). Khách quan đo máy, chủ quan đo người dùng thật.

- [ ] **13.1** Tìm 5 người thử.
- [ ] **13.2** Chuẩn bị 4 tác vụ (đọc một trang, tạm dừng rồi tiếp tục, đổi tốc độ, nghe lại cả trang) và bảng ghi thời gian, số lần bấm sai.
- [ ] **13.3** Cho từng người **bịt mắt** làm 4 tác vụ, ghi thời gian hoàn thành và số lần bấm sai.
- [ ] **13.4** Phát bảng hỏi SUS (10 câu, thang 1–5) và tính điểm 0–100.
- [ ] **13.5** MOS: người nghe chấm độ dễ hiểu và độ tự nhiên của giọng đọc theo thang 1–5, tính điểm trung bình.
- [ ] **13.6** Lưu bảng điểm thô (ẩn danh người thử) vào `eval/results/`.

**Bằng chứng:** ____

---

## Việc 14. Tính năng thêm: tiếng Việt hoặc đọc mọi góc (tuỳ chọn)

**Điều kiện:** cùng điều kiện với Việc 13, **mốc dừng 20/12**. Chọn **một** trong hai, đừng làm cả hai.
**Ý nghĩa:** rubric Innovation (15%). Rủi ro cao vì làm xong phải đo lại TTFA và CER. Tiếng Việt gần với những gì đã có (`config.yaml` đã có giọng `vi_VN-vais1000-medium` và gói OCR `vie`; còn thiếu bước đoán ngôn ngữ, chuẩn hoá Unicode NFC, dataset `dataset/vi/` đang trống). Đọc mọi góc cần thêm Tesseract OSD và mở rộng deskew nên tốn công hơn.

- [ ] **14.1** Chọn **một** tính năng (tiếng Việt hoặc đọc mọi góc), ghi quyết định vào nhật ký.
- [ ] **14.2** Cập nhật thiết kế trong `CLAUDE.md` / `docs/spec.md` trước.
- [ ] **14.3** Viết code, tham số khai báo trong `config.yaml`.
- [ ] **14.4** `python tests/test_controller.py` → ALL PASS, thêm test cho tính năng mới.
- [ ] **14.5** Chạy trên Pi và đo lại CER, TTFA.
- [ ] **14.6** Nếu không kịp trước 20/12: bỏ, ghi vào báo cáo là "hướng phát triển", và tick ô này với ghi chú "bỏ".

**Bằng chứng:** ____

---

## Việc 15. Viết báo cáo cuối kỳ

**Ý nghĩa:** báo cáo là bằng chứng chính để chấm. 20–30 trang, không tính mã nguồn. Sửa từ template *Progress Report*. Mọi thành viên đều phải nộp. Hoàn thành bản nháp 21/12, nộp 22/12.

**3 trang đầu bắt buộc có đủ 8 mục:** (1) mã/số đề #18; (2) tên đề; (3) trang web dự án; (4) họ tên + MSSV (Nguyễn Thị Thu Hà 20233848, Bùi Thanh Thảo 20233876, đúng như lúc nhận đề); (5) bảng phân công và mức hoàn thành từng người; (6) số báo cáo tiến độ đã nộp; (7) **% yêu cầu kỹ thuật của đề đã đạt** (tính từ checklist mục 1.2: Goal, Min Tech Specs, WP1–WP3, Minimum Outcomes); (8) link GitHub công khai https://github.com/hanguyne/prj18-reader

- [ ] **15.1** Lập dàn ý 9 mục (giới thiệu; thiết kế hệ thống; mô hình hoá; phần cứng; phần mềm WP1–WP3; kiểm thử và đánh giá; tính năng thêm; kết luận và hạn chế; phân công) và giao mục cho từng người.
- [ ] **15.2** Viết 3 trang đầu, đủ 8 mục ở trên. (Cần số liệu cho mục 6 và 7.)
- [ ] **15.3** Viết mục giới thiệu và yêu cầu đề; mục thiết kế hệ thống (pipeline `docs/pipeline.svg`, `docs/camera_setup.svg`, bảng lỗi 1–5).
- [ ] **15.4** Viết mục mô hình hoá (UML + SystemC, so sánh với số đo thật). *(Cần Việc 11.)*
- [ ] **15.5** Viết mục phần cứng (ảnh mạch, sơ đồ nối nút, LED, loa, giá đỡ). *(Cần Việc 1–4.)*
- [ ] **15.6** Viết mục phần mềm theo WP1 (làm sạch ảnh), WP2 (OCR + thứ tự đọc), WP3 (TTS + điều khiển).
- [ ] **15.7** Viết mục kiểm thử và đánh giá: bảng chỉ số Việc 9, bảng trước/sau Việc 6, bảng kiểm tra thiết bị Việc 5, SUS/MOS nếu có. *(Cần Việc 5, 6, 9.)*
- [ ] **15.8** Viết mục tính năng thêm (nếu làm; tự khởi động là bắt buộc nếu Việc 10 xong).
- [ ] **15.9** Viết mục kết luận, hạn chế (nhận xét từ số đo thật), hướng phát triển.
- [ ] **15.10** Viết mục phân công và đóng góp cá nhân.
- [ ] **15.11** Đối chiếu **mọi con số** trong báo cáo với file trong `eval/results/`. Số nào không có file thì xoá hoặc đo lại.
- [ ] **15.12** Kiểm tra cuối: 20–30 trang, đủ 8 mục ở 3 trang đầu, link GitHub mở được bằng cửa sổ ẩn danh.
- [ ] **15.13** Xuất file PDF và lưu bản dự phòng.

**Bằng chứng:** ____

---

## Việc 16. Trang web dự án

**Ý nghĩa:** mục (3) của 3 trang đầu yêu cầu link trang web dự án.

- [ ] **16.1** Làm trang giới thiệu đơn giản (GitHub Pages).
- [ ] **16.2** Nội dung: tên đề, ảnh thiết bị, video demo (nếu có), sơ đồ pipeline, kết quả chính, link GitHub, link báo cáo.
- [ ] **16.3** Mở được link bằng cửa sổ ẩn danh.
- [ ] **16.4** Ghi link vào báo cáo (ô 15.2).

**Bằng chứng:** ____

---

## Việc 17. README.md và dọn repo

**Ý nghĩa:** đề yêu cầu "link GitHub công khai chứa mã nguồn **chạy được**", và lúc bảo vệ **mỗi sinh viên phải chạy được code trên máy mình**. README là cách để người chấm tự chạy.

- [x] **17.1** Viết `README.md` gồm: giới thiệu + sơ đồ pipeline; cài đặt trên laptop (Ubuntu, Python 3.14, Tesseract, giọng Piper); chạy trên laptop (`python code/main.py`, phím `c/p/r/s`); chạy trên Pi (`bash deploy/install.sh`, `camera_source=picamera`, `input=gpio`, tự khởi động); chạy test (`tests/test_controller.py`, `tests/test_gpio.py`) và đo (`eval/eval_accuracy.py`, `--bench`); cách tải dataset (ảnh không có trong Git); cấu trúc thư mục + link báo cáo.
- [x] **17.2** Kiểm tra `.gitignore` không để lọt `.venv/`, `models/`, `captures/`, `*.jpg`, `*.wav`, `eval/results/ocr_text/`.
- [ ] **17.3** Trên thư mục sạch: `git clone`, cài theo README, chạy `python tests/test_controller.py` → ALL PASS.
- [ ] **17.4** Nếu ô 17.3 không chạy được: sửa README (hoặc code) rồi làm lại ô 17.3.
- [ ] **17.5** Commit, `git tag v1.0`, `git push --tags`.

**Bằng chứng:** ____

---

## Việc 18. Nộp bản mềm báo cáo (22/12)

- [ ] **18.1** Kiểm tra lại: link GitHub, link trang web, tên file, số báo cáo tiến độ.
- [ ] **18.2** Nguyễn Thị Thu Hà tự nộp (turn-in).
- [ ] **18.3** Bùi Thanh Thảo tự nộp (turn-in). Nộp **trước hạn**, không đợi phút chót.

**Bằng chứng:** ____

---

# PHẦN D – Bảo vệ và nộp bản in (23–24/12)

## Việc 19. Slide, demo, chạy thử trên máy mỗi người

**Ý nghĩa:** khi bảo vệ, **mỗi sinh viên phải chạy được mã nguồn trên máy tính của mình**. Đây là điểm dễ mất điểm nhất nếu không tập trước.

- [ ] **19.1** Làm slide: vấn đề, thiết kế, mô hình hoá, kết quả đo (kèm bảng chỉ số), hạn chế, demo.
- [ ] **19.2** Quay **video demo** thiết bị chạy thật (dự phòng nếu demo trực tiếp lỗi): CHỤP, nghe đọc, tạm dừng, tiếp tục, đọc lại, đổi tốc độ, một lần báo lỗi.
- [ ] **19.3** Nguyễn Thị Thu Hà: clone repo vào máy mình, cài theo README, chạy `python code/main.py` bằng ảnh file và bàn phím.
- [ ] **19.4** Bùi Thanh Thảo: như ô 19.3 trên máy của mình.
- [ ] **19.5** Tập thuyết trình, phân chia ai nói phần nào.

**Bằng chứng:** ____

---

## Việc 20. In và nộp bản cứng (24/12)

- [ ] **20.1** In 1 bản/nhóm.
- [ ] **20.2** Kiểm tra đủ trang, hình rõ.
- [ ] **20.3** Nộp cho thầy đúng ngày 24/12.

**Bằng chứng:** ____

---

# Nhật ký tiến độ

Mỗi lần xong một việc (hoặc một mốc quan trọng), thêm một dòng.

| Ngày | Việc / ô | Kết quả ngắn | Bằng chứng (file, commit) |
|---|---|---|---|
| 18/12 | Lập danh sách này | 20 việc, thứ tự theo lịch 18–24/12 | `docs/cong-viec-con-lai.md` |
| 18/12 | Công cụ test nhanh | `tools/read_processed.py` + `debug.processed_dir`: Pi lưu `*_page.png`, `*_clean.png`; laptop kéo về, OCR, đọc ra loa laptop. `tests/test_read_processed.py` ALL PASS (sandbox); **chưa thử với Pi thật và loa laptop thật** | `docs/quy-trinh-test-text.md`, `tools/read_processed.py`, `tests/test_read_processed.py` |
| 18/12 | Việc 3, ô 3.1–3.3 | `input_gpio.py` + `test_gpio.py` ALL PASS trên laptop; bỏ khoá `hold_s`; thêm gpiozero vào `requirements.txt` và `install.sh`. **Chưa thử trên Pi, chưa lắp dây** | `code/input_gpio.py`, `tests/test_gpio.py` |
| | | | |
