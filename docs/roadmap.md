# Roadmap – Project #18: Camera-Based Reader for the Visually Impaired

**Môn:** Hệ thống nhúng đa phương tiện (Embedded Multimedia Systems) – HUST, học kỳ 20261
**Nhóm:** Bùi Thanh Thảo (20233876) · Nguyễn Thị Thu Hà (20233848)
**Thời gian:** 06/11/2026 → **22/12/2026 (hạn nộp bản mềm báo cáo cuối kỳ)** · **24/12/2026 (nộp bản in cho thầy)**
**Phần cứng hiện có:** Raspberry Pi 5 + SSD, laptop cá nhân
**Công cụ quản lý:** Figma (design thinking) · Jira (task) · Git (code)

> **Cập nhật 10/11/2026**
> - Chiến lược **tiếng Anh trước, tiếng Việt sau**.
> - **Phát triển trên laptop trước** khi chưa đủ phần cứng.
> - Cho phép dùng **webcam USB** thay Camera Module 3.
> - Thêm phần mô tả pipeline chi tiết và kịch bản sử dụng của sản phẩm hoàn chỉnh.
>
> **Cập nhật 24/11/2026:** code mỗi tuần nằm trong thư mục riêng `weekN/`, phần dùng chung (`models/`, `dataset/`, `.venv/`) ở thư mục gốc. *(Đã thay bằng cách tổ chức ngày 16/12/2026, xem mục 3.5.)*
>
> **Cập nhật 16/12/2026:** hạn nộp bản mềm báo cáo cuối kỳ là **22/12**, nộp bản in ngày **24/12** (trước đây ghi 23/12). Lịch tuần nộp đã sửa theo.
>
> **Cập nhật 16/12/2026:** chốt thiết kế 4 nút, không có thao tác giữ lâu; ĐỌC LẠI đọc lại cả trang; TẠM DỪNG có tác dụng ở mọi bước; mỗi ảnh là một phiên riêng (mục 3.3, 3.4).
>
> **Cập nhật 28/12/2026:** bắt đầu **giai đoạn 2**: đọc bảng đủ ô, đọc trang ở mọi góc 0–360°, giảm độ trễ (phần cắm nguồn là chạy offline đã bỏ cùng ngày). Yêu cầu, nhiệm vụ, tiêu chí, tiến độ: `docs/giai-doan-2.md`.

---

## 0. Tóm tắt đề bài

| Mục | Nội dung trong đề |
|---|---|
| Goal | Chụp ảnh trang in và **đọc to ngay trên thiết bị** (on-device, offline) |
| Min Tech Specs | Pi + camera, nút bấm vật lý, loa/tai nghe, OpenCV, Tesseract OCR, Piper (hoặc neural TTS tương đương) |
| WP1 | Chụp trang + **deskew / hiệu chỉnh ánh sáng** |
| WP2 | **OCR on-device** + **sắp xếp thứ tự đọc (layout ordering)** |
| WP3 | **Neural TTS** + điều khiển phát: **pause, speed, repeat** |
| Minimum Outcomes | **HW:** thiết bị đọc có nút bấm. **SW:** imaging pipeline, OCR module, TTS player, **báo cáo độ chính xác & độ trễ** |

**Rubric (sơ bộ):** Innovation 15% · Technical Depth 20% · Multimedia Integration 20% · HW–SW Co-Design 15% · Functionality & Performance 15% · Usability & UX 10% · Documentation 5% · Reusability 5%.

**Yêu cầu của weekly report:** phần *System modeling* phải dùng **ít nhất 2 ngôn ngữ mô hình hóa**. Lộ trình này dùng **UML (PlantUML)** và **SystemC**.

### Các chỉ số cần đo để báo cáo

Không đặt mức phải đạt: đo khi chạy thật, báo cáo số đo rồi nhận xét (quyết định 23/12/2026).

- CER tiếng **Anh** và tiếng **Việt**, trang in sạch, ánh sáng tốt
- CER khi trang nghiêng và ánh sáng không đều (sau tiền xử lý)
- Thời gian từ lúc bấm nút đến khi nghe câu đầu tiên (Time-To-First-Audio, TTFA): trung bình, lệch chuẩn, chậm nhất
- Thời gian phản hồi nút bấm (beep)
- Tỉ lệ đoạn đọc đúng thứ tự trên trang 2 cột

Yêu cầu chức năng: hoạt động offline hoàn toàn, tự khởi động khi cấp nguồn.

---

## 1. Ba chiến lược chính

### 1.1. Tiếng Anh trước, tiếng Việt sau
- **Tại sao:** tiếng Anh không có dấu nên Tesseract đọc chính xác hơn và ít đòi hỏi ảnh nét. Khi kết quả sai, dễ biết lỗi do ảnh hay do code. Piper cũng có nhiều giọng tiếng Anh tốt (`en_US-lessac-medium`).
- Phần khó nhất (chụp, làm sạch ảnh, sắp thứ tự đọc, player) **giống nhau cho cả hai ngôn ngữ**. Làm xong với tiếng Anh là đã xong phần lớn.
- **Nguyên tắc code:** đổi ngôn ngữ **chỉ bằng file cấu hình**, không phải sửa code:
  ```yaml
  language: eng                     # sau này: vie  (văn bản lẫn tiếng Anh: vie+eng)
  tts_voice: en_US-lessac-medium    # sau này: vi_VN-vais1000-medium
  ```
- **Khi chuyển sang tiếng Việt, cần thêm:**
  - cài gói `tesseract-ocr-vie`;
  - chuẩn hoá Unicode **NFC** trước khi so sánh hoặc đọc, vì một chữ có dấu có thể được lưu theo hai cách khác nhau;
  - chụp ảnh nét hơn, vì dấu thanh là chi tiết rất nhỏ;
  - dùng `vie+eng` cho văn bản lẫn hai thứ tiếng.
- **Lịch:**
  - tuần 1–3: tiếng Anh;
  - cuối tuần 3: chuyển cấu hình sang tiếng Việt và thử;
  - tuần 4: hỗ trợ đầy đủ tiếng Việt, đổi được ngôn ngữ (cách đổi trên thiết bị chưa chốt, xem mục 3.4);
  - tuần 5: đánh giá **cả hai ngôn ngữ** và lập bảng so sánh trong báo cáo.

### 1.2. Laptop trước, Pi sau
Toàn bộ phần mềm (tiền xử lý, OCR, sắp thứ tự, TTS, player) **chạy được trên laptop**. Không cần chờ đủ phần cứng mới bắt đầu.

| Trên Pi (sản phẩm cuối) | Trên laptop (giai đoạn đầu) |
|---|---|
| Camera | **Ảnh chụp bằng điện thoại**, hoặc webcam laptop (`cv2.VideoCapture(0)`) |
| Nút bấm GPIO | **Phím bàn phím**: `c` = chụp, `p` = tạm dừng/tiếp tục, `r` = đọc lại, `s` = tốc độ |
| Loa qua USB sound card / I2S | Loa laptop |
| Raspberry Pi OS | **Ubuntu** (lệnh `apt` gần như giống hệt trên Pi) |

**Quy tắc để chuyển sang Pi dễ dàng:** mỗi bước là **một hàm riêng**: `capture()`, `preprocess()`, `ocr()`, `order_layout()`, `split_sentences()`, `speak()`, `on_button()`. Khi lên Pi chỉ phải thay 2 chỗ:
- `capture()`: đổi "đọc file ảnh" thành "chụp từ camera";
- `on_button()`: đổi "phím bàn phím" thành "nút GPIO".

### 1.3. Camera: Camera Module 3 *hoặc* webcam USB
Đề chỉ ghi "Pi + camera", không bắt buộc loại camera nào.

| | Camera Module 3 | Webcam USB |
|---|---|---|
| Độ phân giải | 12 MP (4608 px) → khoảng 500 DPI khi chụp cả trang A4 | 1080p (1920 px) → khoảng 170–190 DPI; 4K → khoảng 400 DPI |
| Lấy nét | Tự động | Nhiều loại lấy nét cố định, chụp gần dễ mờ |
| Kết nối | Cần **cáp 22-pin riêng cho Pi 5**, dùng Picamera2 | Cắm USB là chạy (UVC), dùng OpenCV |

- **Nếu dùng webcam, chọn loại:** có **autofocus**, độ phân giải 2K/4K nếu được (tối thiểu 1080p), chuẩn UVC.
- 1080p đọc được chữ cỡ 12 trở lên, chữ nhỏ cỡ 10 dễ mất dấu tiếng Việt.
- **Cách kiểm tra:** in một trang có chữ cỡ 10, 12 và 14, chụp ở khoảng cách dự định rồi chạy Tesseract.

---

## 2. Thiết bị cần bổ sung

Trong lúc chờ hàng, nhóm phát triển trên laptop (mục 1.2), nên không bị chặn tiến độ.

| # | Thiết bị | Mục đích | Lưu ý | Ưu tiên |
|---|---|---|---|---|
| 1 | Nguồn USB-C 27W (5V/5A) chính hãng | Cấp đủ dòng cho Pi 5 + SSD + camera + audio | Nguồn yếu → báo under-voltage, SSD/USB chập chờn | Cao |
| 2 | Active Cooler cho Pi 5 | OCR + TTS chạy nặng CPU → tránh throttling | Ghi lại nhiệt độ khi đo latency | Cao |
| 3 | **Camera Module 3** + **cáp Pi 5 22-pin → 15-pin** | Chụp trang nét, autofocus | Cáp kèm camera thường là 15-pin, không cắm được vào Pi 5 | Cao |
| 3b | *(hoặc)* **Webcam USB** autofocus, ≥1080p (tốt nhất 2K/4K) | Thay Camera Module 3 | Xem mục 1.3; nếu đã có sẵn thì làm WP1 được ngay | Cao |
| 4 | **Đầu ra âm thanh** | Pi 5 **không có jack 3.5 mm** | Chọn 1 trong 3: (a) USB sound card + tai nghe/loa (dễ nhất); (b) loa USB; (c) **mạch I2S MAX98357A + loa 3W** (điểm cộng HW co-design) | Cao |
| 5 | 4–5 nút nhấn lớn (12 mm), mỗi nút có ký hiệu nổi khác nhau | Điều khiển cho người khiếm thị | Dây dupont, breadboard; dùng pull-up nội của Pi | Cao |
| 6 | Đèn LED trắng (dải/vòng) + MOSFET (hoặc LED USB) | Chiếu sáng đều khi chụp, bật bằng GPIO | Giảm bóng đổ | Trung bình |
| 7 | Giá đỡ camera, cao khoảng 25 cm (Camera Module 3 Wide thấy trọn A4 nghiêng 20°; cần chụp thử để chốt) | Cố định khoảng cách → ảnh ổn định | Có thể tự làm bằng mica/gỗ | Trung bình |
| 8 | Vỏ hộp (mica, in 3D hoặc hộp nhựa) | Hoàn thiện "reader device" | Làm vào tuần 4–6 | Thấp |
| 9 | *(Tuỳ chọn)* Motor rung / buzzer | Phản hồi xúc giác/âm thanh khi bấm nút | Tăng điểm Usability | Thấp |

---

## 3. Hệ thống hoạt động thế nào

### 3.1. Thư viện làm gì, nhóm phải tự viết gì
Thư viện chỉ cung cấp các khối có sẵn. **Nhóm phải tự viết code nối chúng lại và xử lý logic**, và phần này là chỗ được chấm "Technical Depth".

| Thành phần | Loại | Tự làm được | Nhóm phải viết thêm |
|---|---|---|---|
| **OpenCV** | Thư viện xử lý ảnh | Cung cấp hàm: tìm cạnh, tìm khung, nắn phối cảnh, xoay, cân sáng, chuyển đen trắng | Chọn hàm nào, thứ tự nào, tham số bao nhiêu. OpenCV không tự biết cách "làm sạch trang sách" |
| **Tesseract** | Phần mềm OCR | Nhìn ảnh và trả về chữ, vị trí từng từ, độ tin cậy | Sắp thứ tự đọc (trang 2 cột), lọc chữ rác, nối từ bị ngắt dòng, tách câu |
| **Piper** | Phần mềm đọc to (neural TTS, mạng nơ-ron chạy trên CPU) | Nhận một câu chữ và tạo âm thanh giọng người | Chia câu, phát câu 1 trong lúc tạo câu 2, đổi tốc độ |
| **sounddevice / ALSA** | Phát âm thanh | Đưa âm thanh ra loa | Tạm dừng, đọc lại, hàng đợi câu |
| **Picamera2 / OpenCV** | Điều khiển camera | Chụp ảnh | Lấy nét, phơi sáng, bật LED đúng lúc |
| **gpiozero** | Đọc nút bấm | Báo khi nút được bấm | Gán nút nào làm việc gì |
| **Controller** | **Code nhóm tự viết** | — | "Bộ não" điều phối theo trạng thái: IDLE → CAPTURING → PROCESSING → PLAYING ⇄ PAUSED, và ERROR |

### 3.2. Pipeline chi tiết: ai xử lý việc gì

| # | Người dùng | Phần cứng | Phần mềm | Đầu ra |
|---|---|---|---|---|
| 0 | Cắm điện | Pi 5 khởi động từ SSD | `systemd` tự chạy chương trình, Piper và Tesseract được nạp sẵn vào RAM | Máy nói "Sẵn sàng" |
| 1 | Đặt sách, **bấm nút ①** | Nút nối vào GPIO | `gpiozero` báo có nút bấm, Controller chuyển sang trạng thái chụp và phát tiếng bíp | Tiếng bíp |
| 2 | Chờ | **Camera** + **đèn LED** (bật qua GPIO) | Picamera2 / OpenCV lấy nét rồi chụp | Ảnh màu |
| 3 | Chờ | CPU của Pi | **OpenCV** + code nhóm: tìm khung trang → nắn phẳng → xoay thẳng → cân sáng → chuyển đen trắng | Ảnh trang sạch, thẳng |
| 4 | Chờ | CPU | **Tesseract** (`eng`, sau này `vie`) | Danh sách từ kèm vị trí và độ tin cậy |
| 5 | Chờ | CPU | **Code nhóm**: sắp thứ tự đọc, lọc từ rác, chuẩn hoá NFC, tách câu | Danh sách câu theo đúng thứ tự |
| 6 | Bắt đầu nghe | CPU | **Piper** tạo âm thanh câu 1, rồi câu 2, câu 3... **song song với việc phát** | Âm thanh từng câu |
| 7 | Nghe | **USB sound card / I2S + loa** | Player (sounddevice/ALSA) phát lần lượt từng câu | Giọng đọc |
| 8 | Bấm ② ③ ④ ⑤ | Nút | Controller: tạm dừng/tiếp tục, đọc lại cả trang, đổi tốc độ, lùi 10 s (Piper tạo lại các câu còn lại ở tốc độ mới qua `length_scale`) | Thay đổi theo lệnh |
| — | — | — | Module đo: ghi thời gian từng bước và nhiệt độ CPU vào CSV | Số liệu cho báo cáo |

### 3.3. Kịch bản sử dụng sản phẩm hoàn chỉnh
**Thiết bị:** một hộp nhỏ chứa Raspberry Pi, mặt trên có 5 nút lớn, mỗi nút có ký hiệu nổi riêng. Một cần đỡ đưa camera lên cao khoảng 25 cm, chĩa xuống mặt bàn, bên cạnh có đèn LED. Có loa hoặc tai nghe. Không cần mạng, không cần màn hình.

1. **Cắm điện:** sau khoảng 30 giây, máy nói "Máy đọc đã sẵn sàng".
2. **Đặt sách** dưới camera. Hơi lệch hay nghiêng cũng không sao.
3. **Bấm ①:** máy kêu píp ngay, đèn bật, camera chụp.
   - Nếu không thấy trang, máy nói: "Không thấy trang. Hãy đặt lại trang rồi bấm chụp".
4. **Xử lý vài giây:** làm sạch ảnh, OCR, sắp thứ tự đọc.
   - Nếu ảnh quá mờ, máy nói: "Ảnh bị mờ. Hãy giữ yên trang rồi bấm chụp lại".
5. **Khoảng 3 giây sau khi bấm (chậm nhất 6 giây)**, người dùng nghe câu đầu tiên. Trong lúc đọc câu 1, máy đã chuẩn bị câu 2, câu 3.
6. **Trong lúc nghe:**
   - nút ② tạm dừng ngay, bấm lần nữa thì đọc tiếp từ chỗ đã dừng;
   - nút ③ đọc lại cả trang từ đầu;
   - nút ⑤ lùi lại khoảng 10 s (bấm nhiều lần để lùi xa hơn);
   - nút ④ đổi tốc độ (máy píp 1 tiếng).
7. **Hết trang:** máy píp 1 tiếng. Trang vừa đọc vẫn được giữ: bấm ③ để nghe lại cả trang, hoặc ⑤ để lùi lại nghe đoạn cuối. Lật trang và bấm ① thì dữ liệu trang cũ bị xoá và máy đọc trang mới.

### 3.4. Gán chức năng cho nút (đã chốt 16/12/2026)

Thiết bị có 5 nút (4 nút đến 21/12), mỗi nút chỉ có thao tác bấm, **không có giữ lâu**.

| Nút | Phím (khi thử trên laptop) | Chức năng |
|---|---|---|
| ① CAPTURE | `c` | Chụp ảnh và bắt đầu phiên mới. Nếu đang có phiên cũ (đang chạy hay đã đọc xong) thì huỷ và xoá phiên cũ trước. Đây là cách duy nhất để dừng hẳn một phiên. |
| ② PAUSE | `p` | Bấm để tạm dừng, bấm lần nữa để tiếp tục. **Đang đọc ra loa:** ngừng ngay, tiếp tục từ chỗ đã dừng. **Đang ở bước khác** (chụp, xử lý ảnh, OCR...): làm xong bước hiện tại rồi mới dừng, tiếp tục thì chạy bước sau. |
| ③ REPEAT | `r` | Đọc lại cả trang từ đầu, chỉ chạy lại phần đọc (không xử lý lại ảnh). Đang đọc dở, đang tạm dừng (bỏ tạm dừng) hay đã đọc xong đều đọc lại ngay từ đầu. Đang xử lý ảnh thì không có tác dụng. Chưa có trang nào thì báo lỗi "Chưa có trang nào. Hãy bấm chụp." |
| ④ SPEED | `s` | Đổi tốc độ, 3 nấc xoay vòng: 1.0× → 1.5× → 0.5× → 1.0× (trước 20/12: 0.8/1.0/1.25/1.5) |
| ⑤ BACK | `b` | **Lùi 10 s** (nút riêng từ 22/12): về đầu câu chứa thời điểm 10 s trước, rồi đọc tiếp; bấm liên tiếp thì lùi thêm 10 s mỗi lần. Đang đọc dở, đang tạm dừng (bỏ tạm dừng) hay đã đọc xong (lùi từ cuối trang) đều xử lý như nhau. Đang xử lý ảnh thì không có tác dụng. Chưa có trang nào thì báo lỗi "Chưa có trang nào. Hãy bấm chụp." |

**Mỗi ảnh là một phiên riêng.** Ảnh chụp, ảnh đã xử lý, chữ và âm thanh của phiên chỉ lưu tạm. Chúng được giữ sau khi đọc xong (để bấm ③), và chỉ bị xoá khi bấm ① bắt đầu phiên mới. Log đo thời gian và kết quả đánh giá không thuộc dữ liệu phiên, vẫn được giữ cho báo cáo.

**Âm thanh phản hồi:** 1 tiếng píp khi bấm nút, chỉ khi chức năng của nút thực sự được thực hiện; đọc xong trang cũng píp 1 tiếng. Câu nói thành tiếng chỉ dùng để báo lỗi (bảng lỗi và sơ đồ: `CLAUDE.md` mục 1.4, `docs/pipeline.svg`).

**Chưa chốt:** cách đổi ngôn ngữ vi ↔ en và cách tắt máy an toàn trên thiết bị.

**Lưu ý trên Pi 5:** thư viện `RPi.GPIO` không chạy trên Pi 5 (chip RP1), nên phải **dùng `gpiozero` (backend `lgpio`)**.

### 3.5. Cấu trúc repo
> **Cập nhật 16/12/2026:** bỏ cách "mỗi tuần một bản code". Code chỉ có **một bản ở thư mục gốc** (bản hoàn chỉnh, đưa lên GitHub). Bản lưu của từng tuần đánh dấu bằng `git tag weekN`. Thư mục `weeks/` giữ báo cáo tuần, ghi chú, kết quả thử nghiệm nháp và các bản lưu cũ; chỉ nằm trên laptop, không lên GitHub. Chi tiết và vai trò từng phần: `CLAUDE.md` phần 2.

```
prj18-reader/
├── CLAUDE.md, README.md, .gitignore
├── requirements.txt   # thư viện Python cho .venv
├── config.yaml        # mọi tham số; đường dẫn tính từ thư mục gốc
├── code/              # code sản phẩm (chạy cả laptop lẫn Pi)
├── deploy/            # reader.service, install.sh
├── eval/              # script đánh giá; results/ = kết quả đo chính thức
├── tools/             # make_pages.py, build_metadata.py, rename_photos.py, capture_dataset.py
├── modeling/          # uml/, systemc/
├── docs/              # spec.md, roadmap.md, pipeline.svg, hình và báo cáo cuối kỳ
├── dataset/           # source_*.txt, pages/, ground_truth/, en/, vi/, metadata.csv (ảnh không lên Git)
├── models/            # giọng Piper (không lên Git)
├── .venv/
└── weeks/             # không lên Git: guides/, week1/, week2/, báo cáo và ghi chú từng tuần
```
Mọi lệnh chạy từ **thư mục gốc** (`cd ~/prj18-reader`), ví dụ `python code/main.py`.
Hai tham số `camera_source` và `input` trong `config.yaml` cho phép **cùng một code** chạy được trên laptop (ảnh file / bàn phím) và trên Pi (camera / GPIO). Bản nộp cuối kỳ là thư mục gốc, tag `v1.0`.

---

## 4. Mô hình hoá hệ thống (≥ 2 ngôn ngữ)

| Ngôn ngữ | Mô hình | Dùng để làm gì | Tuần |
|---|---|---|---|
| **UML** (PlantUML) | Use case diagram | Tác nhân: người khiếm thị, người hỗ trợ cài đặt | 1 |
| | Component / deployment diagram | Phân rã module, ánh xạ lên Pi 5 + ngoại vi | 1–2 |
| | Sequence diagram | Luồng "bấm CAPTURE → nghe câu đầu" | 2 |
| | **State machine diagram** | Controller + Player (IDLE, CAPTURING, PROCESSING, PLAYING, PAUSED, ERROR) | 3 |
| **SystemC** (C++) | Mô hình pipeline: các `SC_MODULE` Capture/Preprocess/OCR/TTS/Audio nối bằng `sc_fifo`, thời gian xử lý lấy từ số đo thật trên Pi | So sánh **tuần tự** với **pipeline theo câu**, dự đoán TTFA và kích thước bộ đệm; sau đó **đối chiếu với đo thực tế** | 3–5 |

SystemC cài trên laptop Ubuntu hoặc build thẳng trên Pi 5. Ý chính cần thể hiện trong báo cáo: *mô hình SystemC dự đoán → triển khai thật → đo → so sánh sai lệch*.

---

## 5. Ánh xạ rubric → hoạt động

| Tiêu chí | Trọng số | Làm gì để ăn điểm |
|---|---|---|
| Innovation & Creativity | 15% | Hướng dẫn căn trang bằng giọng nói ("dịch trang sang trái"); hỗ trợ cả tiếng Anh và tiếng Việt, tự nhận diện ngôn ngữ; cảnh báo ảnh mờ dựa trên confidence |
| Technical Depth | 20% | Pipeline tiền xử lý có so sánh định lượng (ablation); layout ordering; mô hình SystemC; tối ưu latency |
| Multimedia Integration | 20% | Ảnh (camera) → văn bản → giọng nói; streaming audio theo câu; điều khiển phát |
| HW–SW Co-Design | 15% | GPIO nút + LED điều khiển bằng phần mềm; chọn audio I2S/USB; quản lý nhiệt và hiệu năng trên Pi 5; mô hình SystemC |
| Functionality & Performance | 15% | Báo cáo CER/WER (Anh vs Việt), TTFA, latency từng tầng, RTF của TTS |
| Usability & UX | 10% | Nút có ký hiệu nổi, phản hồi píp/rung, câu báo lỗi bằng giọng nói, test với người bịt mắt + bảng hỏi SUS |
| Documentation & Presentation | 5% | Weekly report đều đặn, README, slide, video demo |
| Reusability & Future Potential | 5% | Code module hoá, `config.yaml`, `install.sh`, chạy được trên cả laptop và Pi, dễ thêm ngôn ngữ/giọng |

---

## 6. Lộ trình chi tiết theo tuần

> Chu kỳ báo cáo: **thứ Năm → thứ Tư** (tuần 1 bắt đầu thứ Sáu 06/11, ngắn hơn). Có 6 tuần phát triển, tuần cuối 17–24/12 dành để đóng gói và nộp (bản mềm 22/12, bản in 24/12).
> Phân công dưới đây là **đề xuất**: **Thảo** phụ trách *ảnh & phần cứng* (WP1, GPIO, SystemC), **Hà** phụ trách *âm thanh & tương tác* (WP3, player, UML, tích hợp). WP2 làm chung.

### Tuần 1 (06/11 – 11/11): Khởi động, demo đầu tiên trên laptop (tiếng Anh)
**Mục tiêu:** hiểu rõ đề, chốt kiến trúc, đặt mua linh kiện, và có **demo "ảnh → chữ → giọng nói" bằng tiếng Anh trên laptop**.

| Công việc | Người | Đầu ra |
|---|---|---|
| Phân tích đề, viết yêu cầu chức năng / phi chức năng, chỉ số cần đo (mục 0) | Cả hai | `docs/spec.md` |
| Design thinking trên Figma: persona người khiếm thị, empathy map, user journey "đọc một trang sách", phác layout nút | Hà | Trang Figma |
| Lập BOM, chốt **Camera Module 3 hay webcam USB** (mục 1.3), **đặt mua** linh kiện | Thảo | BOM + đơn hàng |
| **Cài trên laptop:** Python 3, Tesseract (`eng`), `pip install opencv-python pytesseract piper-tts`, tải giọng `en_US-lessac-medium` | Cả hai | Môi trường chạy được |
| **Demo nhỏ nhất (phụ lục 9.1):** ảnh trang sách tiếng Anh chụp bằng điện thoại → Tesseract → Piper → file `.wav` | Thảo (OCR) + Hà (TTS) | `demo_v0.py` + file `.wav` |
| Cài Raspberry Pi OS 64-bit lên SSD, boot từ SSD, bật SSH | Thảo | Pi boot từ SSD |
| Tạo Jira backlog (Epic: WP1, WP2, WP3, HW, Modeling, Evaluation), Git repo theo cấu trúc mục 3.5 | Hà | Jira + repo |
| UML: use case + component diagram bản nháp | Hà | `uml/usecase.puml`, `uml/component.puml` |

**Tiêu chí hoàn thành:** ☐ đã đặt hàng ☐ demo laptop đọc to được một trang tiếng Anh ☐ Pi boot từ SSD ☐ có sơ đồ kiến trúc + use case.

### Tuần 2 (12/11 – 18/11): WP1 tiền xử lý + dataset, chạy trên laptop rồi lên Pi
**Mục tiêu:** có pipeline tiền xử lý v1, bộ dữ liệu test kèm ground truth và **baseline CER tiếng Anh**. Khi camera về thì chụp được từ camera trên Pi.

| Công việc | Người | Đầu ra |
|---|---|---|
| **Dataset:** in trang từ file Word/PDF có sẵn (vậy là có ground truth chính xác). **Tiếng Anh:** 10 trang (1 cột, 2 cột, cỡ chữ 10/12/14). **Tiếng Việt:** in sẵn 5–8 trang để dùng từ tuần 3. Chụp mỗi trang ở 3 điều kiện ánh sáng × 3 góc nghiêng (0°, ~10°, ~20°), tạm bằng điện thoại | Cả hai | `dataset/en/` ≥ 30 ảnh + `metadata.csv` |
| Tiền xử lý v1 (chạy trên laptop): grayscale → tìm viền trang (Canny + contour 4 đỉnh) → **nắn phối cảnh** → **deskew** → **hiệu chỉnh ánh sáng** → CLAHE → nhị phân hoá thích nghi | Thảo | `preprocess.py` |
| Script đánh giá CER/WER bằng `jiwer`, so sánh **ảnh gốc với ảnh đã tiền xử lý** | Hà | `eval_accuracy.py`, bảng baseline (en) |
| TTS theo **từng câu** + phát trực tiếp ra loa laptop (sounddevice), đo RTF và độ trễ câu đầu | Hà | `tts.py`, `player.py` v0 |
| Giả lập nút bằng bàn phím (`c`/`p`/`r`/`s`) | Hà | `input_keyboard.py` |
| **Khi linh kiện về:** lắp camera và audio vào Pi, cài stack trên Pi (phụ lục 9.2), viết `capture()` cho camera thật, đấu nối nút + test `gpiozero` | Thảo | `capture.py`, `buttons_test.py` |
| UML sequence diagram "bấm CAPTURE → nghe câu đầu" | Hà | `uml/sequence.puml` |

**Tiêu chí hoàn thành:** ☐ dataset tiếng Anh ≥ 30 ảnh có ground truth ☐ bảng CER raw vs preprocessed ☐ TTS đọc từng câu ra loa ☐ (nếu có hàng) Pi chụp được ảnh bằng nút.
**Nếu linh kiện về muộn:** vẫn làm toàn bộ trên laptop, phần lắp lên Pi dời sang đầu tuần 3.

### Tuần 3 (19/11 – 25/11): WP2 OCR + layout ordering, WP3 player, **thử tiếng Việt**
**Mục tiêu:** OCR tiếng Anh đọc đúng thứ tự trên trang nhiều cột; player đủ pause/speed/repeat; **cuối tuần chuyển cấu hình sang tiếng Việt và có kết quả đầu tiên**.

| Công việc | Người | Đầu ra |
|---|---|---|
| Thử cấu hình Tesseract (tiếng Anh): `--oem 1`, `--psm 3/4/6`, tessdata_fast vs tessdata_best → bảng so sánh | Thảo | Bảng thí nghiệm |
| **Layout ordering:** `image_to_data` → nhóm block/par/line → phát hiện cột (histogram chiếu dọc hoặc XY-cut) → sắp thứ tự trên-dưới, trái-phải; bỏ số trang/header; nối từ bị gạch nối cuối dòng | Thảo + Hà | `layout.py` |
| **Bảng có đường kẻ (thêm 22/12):** tìm đường kẻ bằng phép mở hình thái → tách hàng/ô → xoá đường kẻ, OCR một lần → gán từ vào ô → đọc theo hàng "tên cột: ô" (`CLAUDE.md` 1.4c mục 4) | Hà | `table.py`, `eval_tables.py` |
| Hậu xử lý: lọc dòng confidence thấp, tách câu; cảnh báo khi conf trung bình thấp | Hà | `textproc.py` |
| Player: hàng đợi câu, pause/resume, đọc lại cả trang, đổi tốc độ (`length_scale`), beep phản hồi (theo mục 3.4) | Hà | `player.py` v1 |
| UML **state machine** cho controller + player | Hà | `uml/state.puml` |
| **Chuyển sang tiếng Việt (cuối tuần):** cài `vie`, đổi `config.yaml`, thêm chuẩn hoá NFC, tải giọng `vi_VN-vais1000-medium`, chụp dataset tiếng Việt, chạy CER lần đầu | Cả hai | Bảng CER tiếng Việt đầu tiên + danh sách lỗi điển hình |
| Bắt đầu **SystemC**: khung các `SC_MODULE` + `sc_fifo`, gán thời gian xử lý đo được | Thảo | `systemc/pipeline.cpp` v0 |

**Tiêu chí hoàn thành:** ☐ trang 2 cột đọc đúng thứ tự ☐ đủ 4 thao tác player ☐ đọc được trang tiếng Việt chỉ bằng cách đổi cấu hình ☐ SystemC compile và chạy được.

### Tuần 4 (26/11 – 02/12): Tích hợp end-to-end trên Pi, **MVP**, hoàn thiện tiếng Việt
**Mục tiêu (milestone giữa kỳ):** bấm 1 nút → thiết bị **trên Pi** tự chụp, xử lý và đọc to; hỗ trợ cả tiếng Anh và tiếng Việt; chạy độc lập không cần laptop.

| Công việc | Người | Đầu ra |
|---|---|---|
| `controller.py`: máy trạng thái, map nút theo mục 3.4, tiếng píp và câu báo lỗi bằng giọng nói | Hà | App chạy end-to-end |
| **Pipeline streaming:** OCR xong → câu 1 vào TTS và phát ngay, các câu sau tổng hợp song song (producer–consumer) → giảm TTFA | Hà + Thảo | Số đo TTFA trước/sau |
| Chuyển code từ laptop sang Pi: `camera_source: picamera/webcam`, `input: gpio` | Thảo | Chạy trên Pi |
| Hoàn thiện tiếng Việt: sửa các lỗi điển hình từ tuần 3 (độ phân giải chụp, ánh sáng, `vie+eng`), **đổi ngôn ngữ** (cách đổi chưa chốt) | Thảo + Hà | CER tiếng Việt cải thiện |
| LED bật khi chụp (GPIO + MOSFET), chọn độ phân giải chụp | Thảo | `capture.py` v2 |
| `systemd` service tự khởi động khi cấp nguồn; ghi log | Thảo | `deploy/reader.service` |
| Lắp lên giá đỡ, vỏ hộp v1, gắn nút có ký hiệu nổi | Thảo | Ảnh thiết bị |
| SystemC: chạy mô hình **tuần tự vs pipeline**, dự đoán TTFA | Thảo | Kết quả mô phỏng |
| Quay video MVP ngắn cho báo cáo tuần | Cả hai | Video |

**Tiêu chí hoàn thành:** ☐ demo end-to-end trên Pi chạy độc lập ☐ đọc được cả trang tiếng Anh và tiếng Việt ☐ tự khởi động ☐ có số TTFA thật để so với SystemC.

### Tuần 5 (03/12 – 09/12): Tối ưu, đánh giá hai ngôn ngữ, tính năng sáng tạo
**Mục tiêu:** có đầy đủ **báo cáo độ chính xác & độ trễ cho cả tiếng Anh và tiếng Việt**, test usability và một tính năng innovation.

| Công việc | Người | Đầu ra |
|---|---|---|
| Profiling latency từng tầng; tối ưu: resize ảnh trước OCR (~300 DPI), crop ROI, `OMP_THREAD_LIMIT`, tessdata_fast/best, giọng Piper `low` vs `medium`, giữ model trong RAM | Thảo | Bảng latency trước/sau |
| Chạy **toàn bộ ma trận đánh giá** (mục 7) cho **cả `en` và `vi`** | Hà | `eval/results/*.csv` + bảng so sánh Anh vs Việt |
| **Ablation:** bật/tắt từng bước tiền xử lý → ảnh hưởng lên CER (ảnh hưởng lên tiếng Việt thường rõ hơn) | Thảo | Bảng ablation |
| Đối chiếu **SystemC vs đo thực tế** (sai lệch %) | Thảo | Bảng so sánh |
| **Tính năng innovation** (chọn 1–2): hướng dẫn căn trang bằng giọng nói; tự nhận diện vi/en; motor rung | Hà | Demo tính năng |
| **Usability test:** 5 người bịt mắt × 3 tác vụ (đọc trang, pause/tiếp tục, đổi tốc độ), đo thời gian + bảng hỏi **SUS** | Hà | Bảng kết quả UX |

**Tiêu chí hoàn thành:** ☐ đủ số liệu cho accuracy & latency report (2 ngôn ngữ) ☐ có điểm SUS ☐ tính năng innovation chạy được.

### Tuần 6 (10/12 – 16/12): Hoàn thiện, kiểm thử độ bền, tài liệu
**Mục tiêu:** sản phẩm ổn định, **code freeze 16/12**, có bản nháp báo cáo cuối kỳ.

| Công việc | Người | Đầu ra |
|---|---|---|
| Stress test: 30 lần chụp-đọc liên tiếp, theo dõi nhiệt độ CPU/throttling, rò rỉ bộ nhớ, rút/cắm nguồn | Thảo | Log stress test |
| Sửa lỗi, xử lý ngoại lệ (không thấy trang, camera lỗi, trang trắng) | Cả hai | Bản ổn định |
| Vỏ hộp hoàn thiện, đi dây gọn | Thảo | Ảnh thiết bị cuối |
| `README.md`, `install.sh`, `config.yaml` có chú thích | Hà | Repo tái sử dụng được |
| Viết bản nháp **final report** + **accuracy & latency report** | Cả hai | Bản nháp |
| Kịch bản demo (1 trang tiếng Anh + 1 trang tiếng Việt) + quay video demo | Cả hai | Video |

### Tuần nộp (17/12 – 24/12): Đóng gói & nộp
| Công việc | Hạn |
|---|---|
| Hoàn thiện final report, accuracy & latency report | 20/12 |
| Kiểm tra lại repo GitHub công khai, tag `v1.0`, nén mã nguồn + tài liệu | 21/12 |
| **Nộp bản mềm báo cáo cuối kỳ** (mọi thành viên đều turn-in) | **22/12/2026** |
| Slide thuyết trình + tập demo trực tiếp (có video dự phòng); mỗi người chạy thử code trên máy mình | 23/12 |
| **In và nộp bản cứng báo cáo cho thầy** | **24/12/2026** |

---

## 7. Kế hoạch đánh giá (Accuracy & Latency Report)

**Dataset:**
- In 20 trang một lần (11 tiếng Anh, 9 tiếng Việt; 1/2/3 cột; cỡ chữ 10/12/14), ground truth lấy từ chính văn bản dùng để in. Chi tiết: `dataset_guide.md`.
- **Ảnh điện thoại** (tuần 2): 33 ảnh `en` + 27 ảnh `vi` (mỗi trang 3 góc nghiêng, ánh sáng xoay vòng).
- **Ảnh camera thiết bị** (tuần 4–5, trên cùng các tờ giấy): 33 + 27 ảnh, mỗi trang: LED bật/đặt thẳng, LED bật/lệch ~10°, LED tắt → chứng minh tác dụng của LED và độ chịu lệch.
- Biến khảo sát: ánh sáng (đều / lệch một bên / yếu), góc nghiêng (0°, ~10°, ~20°), cỡ chữ, bố cục (1 cột / 2 cột), **ngôn ngữ (en / vi)**.

**Độ chính xác:**
- CER, WER (jiwer, chuẩn hoá NFC, gộp khoảng trắng) theo từng điều kiện và từng ngôn ngữ
- So sánh: ảnh gốc / sau tiền xử lý / từng bước tiền xử lý (ablation)
- **Bảng so sánh Anh vs Việt**, kèm phân tích lỗi điển hình của tiếng Việt (mất dấu, nhầm ư/u, ơ/o...)
- Độ đúng thứ tự đọc trên trang 2 cột

**Độ trễ** (`time.perf_counter`, mỗi điều kiện ≥ 10 lần, báo cáo trung bình ± độ lệch chuẩn):

| Tầng | Ký hiệu |
|---|---|
| Chụp ảnh (gồm autofocus) | t_cap |
| Tiền xử lý | t_pre |
| OCR + layout | t_ocr |
| TTS câu đầu | t_tts1 |
| **Time-To-First-Audio** | TTFA = từ lúc bấm nút đến khi có âm thanh đầu tiên |
| Real-Time Factor của TTS | RTF = thời gian tổng hợp / thời lượng audio |
| Nhiệt độ CPU, có throttling hay không | `vcgencmd measure_temp`, `get_throttled` |

Có thể thêm bảng **laptop vs Pi 5** cho cùng pipeline: số liệu này minh hoạ rõ giới hạn của thiết bị nhúng.

**UX:** thời gian hoàn thành tác vụ, số lần bấm sai, điểm SUS (0–100).

---

## 8. Rủi ro & phương án dự phòng

| Rủi ro | Ảnh hưởng | Phương án |
|---|---|---|
| Linh kiện về muộn | Trễ WP1/HW | Phát triển toàn bộ phần mềm trên laptop (mục 1.2); dùng ảnh điện thoại / webcam |
| CER tiếng Việt cao (mất dấu) | Giảm Functionality | Pipeline đã ổn định với tiếng Anh nên tập trung vào chất lượng ảnh: độ phân giải, LED, tessdata_best |
| Webcam 1080p không đủ nét cho chữ nhỏ | Giảm độ chính xác | Thử trước bằng trang in cỡ chữ 10/12/14; nếu không đạt thì chuyển sang Camera Module 3 hoặc webcam 4K |
| OCR + TTS chậm trên Pi | TTFA lớn | Pipeline theo câu, tessdata_fast, giọng `low`, crop ROI, cooler |
| Code chạy trên laptop nhưng lỗi trên Pi | Mất thời gian | Mỗi bước một hàm, cấu hình bằng `config.yaml`; thử trên Pi sớm (tuần 2–3), không đợi đến tuần 4 |
| Lỗi thư viện trên Pi 5 (GPIO, camera) | Mất thời gian | Dùng `gpiozero`/`lgpio`, Picamera2 qua apt; venv tạo với `--system-site-packages` |
| Quá tải công việc khi chỉ có 2 người | Trễ tiến độ | Code freeze 16/12; tính năng innovation chỉ làm 1 cái chắc chắn |

---

## 9. Phụ lục

### 9.1. Demo nhỏ nhất trên laptop (tuần 1)
```python
import cv2, pytesseract, wave
from piper import PiperVoice

img  = cv2.imread("page.jpg")                         # "camera": ảnh chụp bằng điện thoại
gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)          # tiền xử lý (rất sơ khai)
text = pytesseract.image_to_string(gray, lang="eng")  # OCR
print(text)

voice = PiperVoice.load("en_US-lessac-medium.onnx")   # TTS
with wave.open("out.wav", "wb") as f:
    voice.synthesize_wav(text, f)                     # mở out.wav để nghe
```
- **Cài trên laptop Ubuntu:** `sudo apt install tesseract-ocr tesseract-ocr-eng tesseract-ocr-vie python3-venv libportaudio2`, rồi trong venv: `pip install opencv-python pytesseract piper-tts sounddevice`. Hướng dẫn từng bước ở `week1_guide.md`.
- Bản đầy đủ của demo (có đo thời gian từng bước, phát loa) là file `demo_v0.py`.
- Nếu cú pháp Piper khác với ở trên, xem README của repo `OHF-Voice/piper1-gpl`.

### 9.2. Lệnh cài đặt trên Raspberry Pi 5
```bash
# Cập nhật hệ thống
sudo apt update && sudo apt full-upgrade -y

# Camera + OpenCV + Tesseract (tiếng Anh trước, tiếng Việt từ tuần 3)
sudo apt install -y python3-picamera2 python3-opencv tesseract-ocr tesseract-ocr-eng tesseract-ocr-vie
tesseract --list-langs          # phải thấy 'eng' và 'vie'

# Môi trường Python (giữ quyền truy cập picamera2 cài bằng apt)
python3 -m venv --system-site-packages ~/reader-venv
source ~/reader-venv/bin/activate
pip install pytesseract jiwer gpiozero sounddevice piper-tts pyyaml

# Tải giọng và thử tổng hợp
python3 -m piper.download_voices en_US-lessac-medium
python3 -m piper.download_voices vi_VN-vais1000-medium
python3 -m piper -m en_US-lessac-medium -f test_en.wav -- "Hello, this is a reader for the visually impaired."
python3 -m piper -m vi_VN-vais1000-medium -f test_vi.wav -- "Xin chào, đây là máy đọc sách cho người khiếm thị."

# Webcam USB (nếu dùng): kiểm tra thiết bị
v4l2-ctl --list-devices

# OCR thử một ảnh
tesseract page.jpg out -l eng --oem 1 --psm 3

# Theo dõi nhiệt độ / throttling
vcgencmd measure_temp; vcgencmd get_throttled
```

> Piper hiện được phát triển tiếp ở repo `OHF-Voice/piper1-gpl` (gói pip `piper-tts`). Danh sách giọng nằm ở Hugging Face `rhasspy/piper-voices`.
