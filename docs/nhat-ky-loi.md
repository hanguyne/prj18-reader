# Nhật ký lỗi và phân tích (cập nhật 29/12/2026)

File này gom **mọi lỗi đã gặp** từ lúc dựng quy trình "Pi chụp → ảnh processed → laptop đọc ra loa" đến nay. Mỗi lỗi có: hiện tượng, nguyên nhân, trạng thái, cách xử lý. Khi xử lý xong một lỗi thì đổi trạng thái và ghi ngày; khi gặp lỗi mới thì thêm một dòng vào bảng mục 1 và một mục chi tiết.

Quy ước trạng thái: **MỞ** = chưa xử lý; **ĐÃ SỬA** = đã xử lý và có bằng chứng; **KHÔNG PHẢI LỖI** = hành vi đúng thiết kế.

Lưu ý trung thực: các số đo trong file này là **đo nhanh trên một ảnh**, dùng để chẩn đoán. Chúng **không** phải số liệu cho báo cáo. Số cho báo cáo phải lấy từ `eval/results/` sau khi chạy `eval/eval_accuracy.py` trên dataset (CLAUDE.md mục 3).

## 1. Bảng tóm tắt

| # | Ngày | Hiện tượng | Nguyên nhân chính | Trạng thái |
|---|---|---|---|---|
| E1 | 17/12 | Ảnh processed là cả khung hình, nền gỗ thành nhiễu; OCR ra rác, mất 4 đoạn | Không tìm được trang; ảnh tạo bằng `preprocess.py` chạy tay (bật nhị phân hoá) | MỞ (gốc rễ là E2; v2 không cứu được ảnh này, xem mục 7) |
| E2 | 18/12 12:31 | Lỗi 2 "Không thấy trang" dù trang nằm gọn trong ảnh | Trang chỉ chiếm ~22% khung (< ngưỡng 25%); Otsu gộp ghế xám với giấy | ĐANG THỬ (v2, 18/12; mục 7) |
| E3 | 18/12 | `Failed to acquire camera: Device or resource busy` | Có tiến trình khác đang giữ camera | ĐÃ SỬA (cách xử lý ở mục 2) |
| E4 | 18/12 | Pi chạy xong mà không nghe tiếng | Chạy với `audio.fake=true` (loa giả) | KHÔNG PHẢI LỖI |
| E5 | 18/12 12:47 | Tìm được trang nhưng cắt lẹm mép trái, thừa nền ở trên/dưới/phải; OCR mất đoạn, CER ~36% | Khung 4 góc lệch do bóng đổ trên trang; bóng đậm bám vào chữ | MỞ (lỗi chính hiện tại; v2 chưa chữa phần bóng đổ) |
| E6 | 18/12 | Kéo file từ Pi phải gõ mật khẩu | Chưa cài khoá SSH | MỞ (làm một lần) |
| E7 | 18/12 | `KeyboardInterrupt` traceback khi bấm Ctrl+C trong `main.py` | `main.py` không bắt Ctrl+C | MỞ (mức thấp) |
| E8 | 18/12 | Dòng rác `5 : ? ;` ở cuối OCR vẫn bị tính là một câu | Bước lọc rác chưa loại câu thiếu chữ cái | MỞ |
| E9 | 18/12 13:00 | Ba dòng đầu đoạn mở đầu bị đọc vỡ và sai thứ tự (`im maps ona phone` đứng đầu), phần còn lại đúng; CER cả trang 2,34%, bỏ đoạn đầu còn 0,39% | Chữ nghiêng **không đều**: −1,1° ở đầu trang, +1,3° ở cuối trang; `deskew` chỉ xoay một góc chung nên không sửa được; Tesseract ghép nhầm đầu dòng 1 với dòng 2 | ĐANG THỬ (bước `shear`, mục 8) |
| E10 | 18/12 14:20 | `tools/read_processed.py` không đọc ảnh mới nhất (`2026-12-18_14-18-47_clean.png`) mà đọc `20261218-141412-007_clean.png` (ảnh trang trống của `test_controller.py`), báo "0 câu" | Danh sách ảnh sắp theo **tên file**: `20261218-...` đứng sau `2026-12-18_...` vì ký tự `1` lớn hơn `-` | ĐÃ SỬA 18/12 (sắp theo thời gian tạo file; chưa chạy lại trên laptop) |
| E11 | 18/12 | Đầu câu nghe bị cụt (`Recycling` nghe thành `ecycling`, `Streaming` thành `treaming`), nghe ngay khi chạy `python -m piper` riêng, chưa qua `Player` | Chưa rõ: mô hình giọng cắt âm đầu, hay thiết bị phát cắt, hay là âm đầu bị đọc nhẹ. Đã loại: `textproc` (426 từ vào, 426 ra), phiên âm của espeak (đủ âm, kể cả câu thứ hai) | ĐÃ SỬA (18/12): loa USB trên Pi tắt khi im lặng tuyệt đối; thêm nhiễu rất nhỏ `audio.dither_lsb: 32` thì hết cụt (xem mục 10) |
| E12 | 18/12 | Tiếng Việt: 8 ảnh điện thoại có CER 23–75% (7 ảnh ánh sáng L0 đèn trần, 1 ảnh L1), kéo CER vi trung bình lên 6,85% | Ảnh đọc kém thật (đã đối chiếu, không phải gán nhầm trang); chữ có dấu nhạy với ánh sáng hơn tiếng Anh (L0 tiếng Anh vẫn 0,07%). Chưa tìm ra nguyên nhân chi tiết (bóng, lóa hay dấu bị mờ) | ĐÃ LOẠI KHỎI BỘ ĐO (xem mục 11); chưa sửa gốc |
| E13 | 20/12 | Trên Pi, mọi code dùng nút/LED (`gpiozero`) báo `PinFactoryFallback: Falling back from lgpio: 'can not open gpiochip'` rồi `RuntimeError: Cannot determine SOC peripheral base address` | Kernel 6.12.115 đánh số chip GPIO từ 11: chip của 40 chân header (`pinctrl-rp1`) là `/dev/gpiochip15`, không có `gpiochip0`/`gpiochip4`. gpiozero (bản `2.0.1-0+rpt1`) chỉ mở chip 4 hoặc 0, bỏ qua tham số `chip` | ĐÃ SỬA 20/12: `code/gpio_chip.py`, `gpio.chip: auto`; chạy đạt trên Pi bằng `tools/hw_test.py` (mục 12) |
| E14 | 21/12 | Chân GPIO18 không dùng làm nút được: `pinctrl get 18` báo `GPIO18 = output` | Cấu hình cũ trên Pi `dtoverlay=sc16is752-spi1,int_pin=24` (chip mở rộng UART qua SPI1) giữ GPIO18 làm chân chọn chip SPI1 và GPIO24 làm chân ngắt; Pi không cắm board này | ĐÃ SỬA 21/12: tắt dòng đó trong `/boot/firmware/config.txt` (mục 13) |

| E15 | 21/12 | Trang có bảng (`captures/test.jpeg`): chữ hai ô cạnh nhau trộn vào nhau ("Network Managed / Private IP network Public Internet. type controlled by a provider."), hàng tiêu đề mất, đường kẻ đọc thành `\|`; trang in hai mặt còn sinh chữ rác | Tesseract và `layout.py` đọc theo **dòng ảnh**, một dòng ảnh cắt ngang nhiều ô; `layout.py` chỉ xử lý cột, không xử lý bảng. Chữ rác: CLAHE làm đậm chữ mặt sau | ĐÃ SỬA 22/12 phần bảng: `code/table.py`, `table.enabled: true` (mục 14). Phần CLAHE: chờ quyết định |
| E16 | 23/12 08:17–08:21 | Trên Pi, giấy để yên nhưng vài lần chụp có `skew` 3,4–5,6° thay vì 0,3°; đọc lại trên laptop, 2 trong 20 ảnh có CER 4–5% | Bộ tìm trang v2 lấy nhầm góc dưới bên trái ra mặt bàn gỗ (vệt sáng sát mép giấy), nên trang bị kéo méo | ĐANG THỬ: `preprocess.page_finder: v3` = v2 + kiểm tra bốn cạnh, chỉ thay khung khi có khung khác khớp mép giấy rõ hơn. Hai ảnh lỗi: CER 5,20% → 0,06% và 5,23% → 0,15% (`long_side=2400`); 32 ảnh điện thoại: 0,16% → 0,17%; thêm khoảng 0,02 s trên laptop. Quay lại: `page_finder: v2` |
| E17 | 28/12 | Ở cỡ trang 2400 (dùng từ 23/12), nhiều ảnh chụp có bảng không được nhận là bảng, hoặc bảng bị tách đôi | `line_masks()` làm dày đường kẻ thêm 2 px ở mọi cỡ trang, nhưng giới hạn độ dày co theo trang (7 px ở 3200, 5 px ở 2400), nên đường kẻ bình thường bị xoá | ĐÃ SỬA 28/12 (chưa chạy trên Pi): giới hạn không nhỏ hơn 7 px (`code/table.py`). 8 ảnh chụp ở 2400: ô nguyên vẹn 86,1% → 97,1%, đúng thứ tự 81,9% → 96,7%. 0/75 trang không bảng bị nhận nhầm (đo trong môi trường của Claude) |
| E18 | 28/12 | Hàng của bảng gồm phần lớn là số (giờ mở cửa, số liệu) và dòng như `x = 5` không được đọc ra loa | `is_junk()` trong `textproc.py` chỉ đếm chữ cái, dòng có dưới 50% chữ cái bị coi là rác. `eval_tables.py` không thấy vì chấm trước bước tách câu | ĐÃ SỬA 28/12 (chưa chạy trên Pi): đếm cả chữ số; `eval_tables.py` thêm cột `spoken` (ô thật sự tới giọng đọc). 8 ảnh chụp ở 2400, cả E17 và E18: `spoken` 79,0% → 97,1% (đo trong môi trường của Claude) |
| E19 | 28/12 | Trang in thật có bảng 45 ô, chụp bằng Pi: ảnh `19-46-02` đọc đủ, ảnh `19-28-03` của cùng trang mất 18/45 ô trên laptop (số thứ tự, "Yes", "casual"...), máy không báo gì | Khung 45 ô tìm đúng ở cả hai ảnh; Tesseract đọc cả trang một lần (`psm 3`) nên bỏ qua chữ ngắn nằm lẻ trong ô | ĐÃ SỬA 28/12 (đã chạy trên laptop, chưa chạy trên Pi): mỗi bảng được cắt ra và OCR riêng (`table.psm: 6`; `0` = cách cũ). Đo trong môi trường của Claude: 24 biến thể nhỏ của hai ảnh này (xoay, co giãn, làm mờ, đổi sáng) mất 104/1080 ô → 2/1080 ô; 8 ảnh chụp trong `dataset/tables/` 97,1% → 99,2%, OCR 0,49 → 0,65 s. Còn lại: đôi khi "4" thành "A", "Student" thành "Stuđent" |
| E20 | 28/12 | Trang đặt chéo đúng 45°, 135°, 225°, 315° bị nắn sai | `order_corners()` chọn góc theo tổng và hiệu x, y; ở 45° hai góc bằng nhau nên một góc bị chọn hai lần | ĐÃ SỬA 28/12: sắp 4 góc theo chiều kim đồng hồ quanh tâm (`tests/test_orient.py` O1, 720 góc) |
| E21 | 28/12 | Ảnh điện thoại `vi_p06_L1_A10` (nền chiếu tre): khung trang lấy cả một phần chiếu, thêm chữ rác khi ảnh bị nhỏ hoặc mờ đi | Nền sáng có vân dính vào giấy khi tìm trang | MỞ. Trên thiết bị: dùng nền tối, trơn |
| E22 | 28/12 | **Trên Pi, máy treo ở `[CAPTURING -> PROCESSING]`**, `test_orient.py` cũng treo; trên máy thử thì không | Gửi ảnh cho Tesseract bằng `communicate(input=..., timeout=0.02)`. Python 3.11 (Pi) ngừng gửi phần ảnh còn lại sau lần hết giờ đầu tiên, hai chương trình chờ nhau mãi. Máy thử dùng Python 3.13 nên không gặp | ĐÃ SỬA 28/12: đưa ảnh qua file tạm (`ocr.run_tesseract()`); đã tái hiện và kiểm tra bằng Python 3.11; test mới trong `tests/test_orient.py` O5. Đã chạy lại trên Pi, hết treo |
| E23 | 29/12 | Trên Pi, OCR cả trang chậm hơn ngày 23/12 (5,15 s so với 3,43 s, khác trang) khi chạy cùng lúc với việc khác | Trên máy thử (2 lõi): tổng số luồng nhiều hơn số lõi thì một lần OCR 0,8 s thành 2,7 s, hai Tesseract 2 luồng chạy cùng lúc thì quá 25 s, vì luồng đang chờ vẫn chiếm CPU. Trên Pi mới là giả thuyết | Đã sửa trong code 29/12: `ocr.spare_cores()` chừa 1 lõi khi chạy cạnh việc khác, nhận chiều trang dùng 1 luồng và chỉ chạy khi cần. Pi đo lại 29/12: OCR đầu trang 2,05 → 1,23 s, OCR cả trang 5,15 → 4,50 s (hai buổi chụp khác nhau, mỗi buổi 5 lần) |
| E24 | 29/12 | Sách mở 2 trang, mỗi trang 2 cột: đọc nửa cột rồi nhảy sang cột bên, sang cả trang bên phải; bảng lặp lại nội dung hàng 1 ở mọi hàng | Khe cột hẹp và giấy cong nên Tesseract nối dòng ngang qua khe; hàng tiêu đề chữ trắng nền đậm không đọc được nên hàng 1 bị coi là tên cột | ĐÃ SỬA 29/12: `layout.unroll()`, `layout.invert_dark()`, `_follow_lines()`, `_faint_borders()`. Lần thử đầu cắt nhầm cả trang 1 cột (CER 16 %) vì đốm nhiễu và khoảng cách giữa các từ; đã sửa và giới hạn cho trang nằm ngang. Nhóm thử trên Pi: ổn |

Lỗi phát hiện lúc viết code (đã sửa): xem mục 4.

## 2. Chi tiết từng lỗi

### E1. Ảnh processed là cả khung hình, OCR ra rác (17/12 22:54:39)
- **Hiện tượng:** `processed_out/2026-12-17_22-54-39_out.png` kích thước 1800×3200, thấy cả nền gỗ, tờ giấy thứ hai ở bên trái và các chấm đen li ti. OCR báo 44 "câu" gồm các mảnh như `ly navigators`, `The user does no` và hai dòng ký tự rác dài. Mất hẳn 4 đoạn: *Neural speech*, *When two columns*, *Latency matters*, *Streaming*.
- **Nguyên nhân 1, trang không được cắt:** 1800×3200 chính là ảnh gốc 2592×4608 thu nhỏ theo hệ số 0,694. Khi `find_page_quad()` trả `None`, `preprocess()` chỉ thu nhỏ ảnh rồi đi tiếp. Cảnh chụp lúc đó có một tờ giấy cong, chữ ngược, đè lên mép trái trang; một bóng đổ hình chữ nhật trên góc trang; vân gỗ nhiều cạnh.
- **Nguyên nhân 2, nhị phân hoá:** file tên `_out.png` do lệnh `python code/preprocess.py ảnh.jpg out.png` tạo ra. Lệnh này mặc định chạy cả 5 bước, gồm `binarize`. `config.yaml` của sản phẩm chỉ có `page, deskew, light, clahe`. Nhị phân hoá biến vân gỗ thành chấm đen và Tesseract đọc chúng như chữ. CLAUDE.md cũng đã ghi: nhị phân hoá làm CER tăng khoảng 30%.
- **Ghi chú:** chạy bằng sản phẩm (`main.py`) thì `find_page()` trả `None` sẽ báo lỗi 2 và dừng, không đọc rác ra loa.
- **Việc cần làm:** xử lý E2. Nên cho `preprocess.py` đọc danh sách bước từ `config.yaml` để không lệch với sản phẩm.

### E2. Lỗi 2 dù trang nằm gọn trong ảnh (18/12 12:31:06)
- **Cảnh chụp:** trang A4 trên ghế vải xám, sàn đen chiếm gần nửa khung, nhiều dây điện và củ sạc.
- **Số đo (chạy `find_page_quad()` trên ảnh này):**
  - Vùng sáng chứa trang chiếm 22,1% khung, thấp hơn ngưỡng `min_area_ratio = 0,25`, nên bị bỏ qua.
  - Ngưỡng Otsu = 116 vì sàn đen kéo ngưỡng xuống. Ghế xám (~120) và giấy trắng cùng bị tính là "sáng" và dính vào nhau. Vùng sáng thành hình 9 cạnh, không phải 4 cạnh.
  - Đường viền từ phần tìm cạnh (Canny) là hình 14 cạnh, vì dây điện và bóng đổ nối thành một khối.
  - Hạ ngưỡng diện tích xuống 15% thì tìm ra khung 4 điểm nhưng **sai**: cạnh trên nghiêng khoảng 23° vì khung chứa cả mảng ghế.
  - Thử Otsu 2 tầng (lần hai chỉ trên các điểm sáng, ngưỡng thứ hai = 168): ra khung 4 điểm đúng hướng, nhưng chật bên trái do bóng. Lề chữ bên trái chỉ còn khoảng 17 px trên ảnh rộng 2592 px.
  - Cũng với Otsu 2 tầng, ảnh 17/12 22:54 (tờ giấy cong đè lên) vẫn không ra hình 4 cạnh.
- **Ước tính khoảng cách:** theo góc nhìn của camera, giá đỡ lúc đó khoảng 28 cm, hơi xa so với 25 cm trong thiết kế (đây là ước tính, chưa đo bằng thước).
- **Việc cần làm:** xem mục 5 (P1 và P2).

### E3. Camera bị chiếm (18/12)
- **Thông báo:** `Pipeline handler in use by another process` và `RuntimeError: Failed to acquire camera: Device or resource busy`.
- **Nguyên nhân:** một tiến trình khác đang giữ camera, thường là bản `main.py` chạy trước chưa tắt (cửa sổ SSH khác, hoặc bị `Ctrl+Z` làm treo nền) hoặc `rpicam-*` còn chạy.
- **Cách xử lý:** trên Pi chạy `jobs`, rồi `ps aux | grep -E "main.py|rpicam|libcamera|picamera" | grep -v grep` để lấy PID, rồi `kill <PID>`. Kiểm tra camera đã rảnh bằng `sudo fuser -v /dev/media* /dev/video*`. Nếu bất lực thì `sudo reboot`.
- **Phòng tránh:** luôn thoát bằng phím `q`, đừng dùng `Ctrl+Z`.

### E4. Pi không phát tiếng (18/12) — không phải lỗi
Lệnh chạy có `--set audio.fake=true`, nghĩa là Pi chạy toàn bộ pipeline và đo thời gian nhưng **không phát âm thanh**. Âm thanh ra từ laptop qua `tools/read_processed.py`.

### E5. Trang tìm được nhưng cắt sai, OCR mất chữ (18/12 12:47:07) — lỗi chính hiện tại
Pi báo `16 sentences, skew 0.8 deg`, tức là tìm được trang và tách được câu. Nhưng kết quả sai nhiều.

**Quan sát từ `_page.png` và `_clean.png` (1815×3200):**
1. **Mép trái bị cắt lẹm.** Chữ sát mép ảnh và mất chữ cái đầu dòng (`treaming`, `ime`, `lready`, `he Moon`, `urface`, `ways`). Lề trái của trang không còn.
2. **Tỉ lệ ảnh sai.** 1815/3200 = 0,567, trong khi A4 dọc là 210/297 = 0,707, lệch khoảng 20%. Đây là dấu hiệu khung 4 góc không khớp tờ giấy.
3. **Thừa nền ở trên, dưới và bên phải.** Có dải gỗ cao khoảng 8% ở đầu ảnh, một dải ở cuối ảnh và một dải ở mép phải. Sau bước `light` và `clahe`, vân gỗ hiện thành nhiễu.
4. **Bóng đổ đậm trên phần trái trang** (hình vòng cáp và củ sạc). Bóng bám vào chữ, bước `light` + `clahe` không xoá hết (`_clean.png` vẫn còn các dải tối).

**Đo nhanh trên ảnh (đối chiếu `dataset/ground_truth/en_p03.txt`, đúng trang này):**
- CER khoảng **36,0%** (906 / 2520 ký tự).
- **16 "câu"** so với **25 câu** theo đáp án.
- 9 trong 12 đoạn có xuất hiện; 3 đoạn gần như mất: *The final chapter…*, *The history of printing…*, *A reading device…* (đúng các đoạn nằm dưới bóng đậm nhất).
- Đoạn *Recycling…* mất 2 dòng đầu; đoạn *Optical…* mất khoảng 3 dòng đầu.
- Chữ đầu dòng bị cắt sinh ký tự lạ: `4 tactile`, `"he Moon`, `girface`, `Eways`.

**Nguyên nhân (suy luận, cần kiểm chứng):**
- Cạnh trái của trang nằm trong vùng bóng nên bị coi là "tối", khung 4 góc bị đẩy vào trong. Giả thuyết này khớp với số đo trên ảnh 12:31 ở mục E2 (khung chật bên trái do bóng).
- Phần thừa nền ở trên/dưới/phải có thể do khung nhận nhầm một phần nền sáng (dải gỗ sáng) làm trang.
- **Chưa kiểm chứng:** ảnh gốc `captures/2026-12-18_12-47-07.jpg` còn nằm trên Pi, chưa kéo về laptop, nên chưa chạy lại `find_page_quad()` trên đúng ảnh này.
- **Cách kiểm chứng:** kéo `captures/` về (lệnh ở mục 6), rồi chạy lại đoạn kiểm tra trong mục 6.

### E6. Kéo file từ Pi phải gõ mật khẩu
`nam@100.106.20.126's password:` hiện ra mỗi lần chạy `read_processed.py`. Chế độ `--watch` kéo file mỗi vài giây nên sẽ không dùng được. **Cách xử lý:** chạy một lần `ssh-copy-id nam@100.106.20.126` trên laptop.
Đã xác nhận: lệnh kéo file thật (rsync qua SSH) chạy được, ảnh về đúng thư mục `processed_out/`.

### E7. Traceback khi bấm Ctrl+C trong `main.py`
`KeyboardInterrupt` hiện ra ở `input_keyboard.py` dòng 23 (`sys.stdin.read(1)`). Không ảnh hưởng chức năng, nhưng nên bắt ngoại lệ ở `main.py` để đóng camera và loa sạch sẽ, nhất là để tránh E3 lần sau.

### E8. Dòng rác `5 : ? ;` vẫn bị đọc
Dòng cuối cùng của OCR là các ký hiệu rời rạc, nhưng vẫn được tính là một câu và đưa vào TTS. Bước lọc rác trong `textproc` nên bỏ câu có ít hơn 3 chữ cái hoặc có ít hơn một nửa ký tự là chữ. Lỗi 4 chỉ báo khi lọc xong không còn câu nào.

## 3. Luồng đã chạy thông (để ghi vào báo cáo)
Pi chụp (Picamera2, `capture.rotate=90`) → xử lý ảnh → lưu `_page.png`, `_clean.png` vào `processed_out/` → laptop kéo file qua rsync/SSH → OCR → tách câu → TTS Piper → phát ra loa laptop. Log laptop ghi `sound starts after 0.09 s` (chỉ tính giọng đọc, không tính OCR). Thời gian OCR của ảnh 12:47: 1,41 s trên laptop.
Việc này mới chạy được trên laptop với ảnh từ camera Pi; số đo trên Pi chính thức (TTFA) vẫn phải đo riêng với `debug.processed_dir` và `debug.photo_dir` tắt.

## 4. Lỗi phát hiện khi viết code (đã sửa)
| # | Lỗi | Cách sửa |
|---|---|---|
| D1 | Hàm gọi lại của gpiozero có tham số (kể cả tham số mặc định) sẽ nhận thiết bị làm tham số đầu tiên, nên tên nút bị ghi đè | Dùng hàm nhà máy `make_callback(name)` tạo hàm không tham số (`input_gpio.py`, `buttons_test.py`) |
| D2 | Chép hàng loạt file bản cũ đè lên `config.yaml` và `buttons_test.py` bản mới, làm `hold_s` xuất hiện lại | Khôi phục bản mới; kiểm tra bằng `grep`, không còn `hold_s` |
| D3 | Hướng dẫn Việc 6 ghi `--bench` không có số | Sửa thành `--bench 10` (`main.py` nhận một số nguyên) |
| D4 | Lệnh kéo file rsync/SSH chưa từng chạy thật | Đã chạy thật ở lần test 18/12 (xem E6) |

## 5. Thứ tự xử lý đề xuất
| Ưu tiên | Việc | Đóng lỗi |
|---|---|---|
| P1 (vật lý, làm ngay) | Lót **nền tối, phẳng, nhám** phủ kín vùng camera nhìn thấy; bỏ dây điện, củ sạc, hộp ra khỏi khung; không để vật tạo bóng đổ lên giấy (LED chiếu đều); hạ camera để trang chiếm ≥ 30% khung | E1, E2, E5 |
| P2 (code, cần quyết định) — **ĐÃ LÀM, đang thử từ 18/12 (mục 7)** | Sửa `find_page_quad()`: Otsu 2 tầng, hạ `min_area_ratio` từ 0,25 xuống 0,10, kiểm tra tỉ lệ khung so với A4 (lệch quá ±15% thì coi là không chắc chắn). Ghi quyết định vào `CLAUDE.md`, `docs/roadmap.md`, `docs/spec.md` trước khi sửa code | E2, E5 |
| P3 (code) | Lọc câu rác trong `textproc` | E8 |
| P4 (code) | Bắt `KeyboardInterrupt` trong `main.py` | E7 |
| P5 (một lần) | `ssh-copy-id nam@100.106.20.126` | E6 |
| P6 (đo) | Sau P1–P3: đo lại tỉ lệ tìm được trang và CER trên 32 ảnh `dataset/en/` và các ảnh camera Pi; lưu kết quả vào `eval/results/` | E2, E5 |

Quyết định thiết kế còn treo (CLAUDE.md, mục 4): mở rộng lỗi 2 thành "không thấy trang **hoặc** khung trang chạm mép ảnh hoặc khung lệch tỉ lệ A4". Lần chụp E5 cho thấy kiểm tra tỉ lệ (0,567 so với 0,707) sẽ bắt được trường hợp này.

## 6. Lệnh kiểm chứng
Kéo ảnh gốc từ Pi về laptop:
```bash
cd ~/prj18-reader
rsync -av nam@100.106.20.126:~/prj18-reader/captures/ captures/
```
Kiểm tra bước tìm trang trên đúng ảnh E5:
```bash
source .venv/bin/activate
python - <<'EOF'
import sys; sys.path.insert(0, "code")
import cv2, preprocess as p
g = cv2.imread("captures/2026-12-18_12-47-07.jpg", 0)
print(g.shape, p.find_page_quad(g))
EOF
```
Tính CER nhanh của một ảnh processed:
```bash
python tools/read_processed.py processed_out/2026-12-18_12-47-07_clean.png \
    --no-pull --no-audio --truth dataset/ground_truth/en_p03.txt
```

## 7. Thử bộ tìm trang v2 (18/12/2026)
**Cách làm để dễ quay lại:** hàm cũ `find_page_quad()` (v1) giữ nguyên từng chữ trong `code/preprocess.py`; hàm mới `find_page_quad_v2()` nằm cạnh nó. Chọn bằng `preprocess.page_finder` trong `config.yaml` (hiện là `v2`). **Quay lại bản cũ:** đổi thành `page_finder: v1`, hoặc chạy tạm với `--set preprocess.page_finder=v1`. Nếu đã `git commit`, `git checkout <mã commit trước> -- code/preprocess.py code/pipeline.py config.yaml eval/eval_accuracy.py` cũng đưa mọi thứ về như cũ.

**v2 khác v1 ở:**
1. Khung phải giống trang A4: tỉ lệ cạnh ngắn/dài = 0,707 ±15% (`page_ratio_tol`) và mỗi góc 90° ±15° (`page_angle_tol`).
2. Trang được chiếm từ 10% khung (`page_min_area`, v1: 25%).
3. Nếu đường của v1 không ra khung hợp lệ: Otsu 2 tầng (ngưỡng thứ hai chỉ tính trên các điểm sáng), thử thêm bao lồi.
Cần cả điều kiện góc: chỉ kiểm tra tỉ lệ thì khung sai của ảnh 12:31 (cạnh trên nghiêng 23°, tỉ lệ 0,617) vẫn lọt qua.

**Kết quả đo (sandbox, laptop; chưa đo trên Pi):**
| Phép thử | v1 | v2 |
|---|---|---|
| 13 kiểm tra trên cảnh vẽ (`tests/test_page_finder.py`): cảnh thường, trang nhỏ trên ghế xám + sàn đen, dải hẹp, hình bình hành, chỉ có bàn, quay về v1 | — | ALL PASS |
| Ảnh 18/12 12:31 (E2) | `None` (lỗi 2) | tìm được, tỉ lệ 0,691; chạy cả pipeline: CER ~13,8% (so với `en_p03`), 29 câu (có nhiễu ở đầu), OCR dừng ở đoạn *Streaming*, mất 2 đoạn cuối |
| 4 ảnh dataset (`en_p01_L0_A20`, `en_p01_L1_A0`, `en_p01_L2_A10`, `en_p02_L1_A20`) | tỉ lệ 0,698 / 0,702 / 0,655 / 0,701 | cùng khung, cùng CER (0,8% / 0,1% / 13,2% / 0,1%) |
| Ảnh 17/12 22:54 (tờ giấy cong đè lên, E1) | `None` | `None` (vẫn báo lỗi 2, đúng thiết kế) |
| Thời gian tìm trang (6 ảnh, laptop) | tối đa 34 ms | tối đa 26 ms |
| `tests/test_controller.py` với v2 | — | ALL PASS |

Nhận xét trung thực:
- v2 biến "báo lỗi 2" thành "đọc được trang" ở ảnh 12:31, nhưng CER ~13,8% vẫn cao: cảnh còn bóng đổ và chói, nên vẫn cần P1 (nền tối, bóng không đổ lên giấy).
- Ảnh `en_p01_L2_A10` có CER 13,2% ở cả v1 lẫn v2 (ảnh tối, L2); không phải do thay đổi này.
- **Chưa kiểm chứng:** 28 trong 32 ảnh dataset (tải lên sandbox quá chậm) và ảnh E5 12:47:07 (còn trên Pi).

**Việc cần bạn chạy trên laptop để quyết định giữ hay bỏ v2:**
```bash
cd ~/prj18-reader && source .venv/bin/activate
python tests/test_page_finder.py                 # phải ra ALL PASS
python eval/compare_page_finder.py              # 32 ảnh dataset + captures: v1 so với v2, có CER
```
Kết quả ghi vào `eval/results/laptop/page_finder_compare.csv`. **Tiêu chí giữ v2 (đề xuất):** không ảnh dataset nào mà v1 tìm được trang còn v2 thì không; CER trung bình của v2 không cao hơn v1 quá 0,1 điểm phần trăm. Nếu vi phạm: đổi về `v1` rồi gửi mình dòng ảnh bị ảnh hưởng.

## 8. Chỉnh độ nghiêng theo chiều cao: bước `shear` (hướng A, 18/12/2026)
**Lỗi E9, chẩn đoán (đo nhanh trên ảnh `13-00-09`, không phải số cho báo cáo):** OCR không sai (CER 2,34%, bỏ đoạn đầu còn 0,39%). Góc của các dòng chữ đổi theo chiều cao trang: −1,1° ở đầu, 0° ở giữa, +1,3° ở cuối (khoảng 1,26° mỗi 1000 px). `deskew` chỉ xoay cả trang một góc chung (−1,6°). Thí nghiệm chỉ kéo thẳng độ nghiêng thay đổi này (góc đo bằng Tesseract) cho CER 0,28% và ba dòng đầu đọc đúng. Nguyên nhân gốc (bốn góc trang tìm lệch, hay ống kính góc rộng méo) **chưa phân biệt được**; bước `shear` chữa triệu chứng nên không cần biết nguyên nhân.

**Thiết kế:**
1. Bước mới `shear` nằm sau `deskew`, trước `light`. Bật/tắt bằng cách thêm/bỏ `shear` trong `preprocess.steps` của `config.yaml`. Hàm `estimate_skew()` và `rotate()` giữ nguyên.
2. Đo: thu nhỏ trang (cạnh dài 1200 px), nhị phân hoá, chia thành 8 dải ngang. Mỗi dải tìm góc (−3° đến +3°) làm tổng điểm đen theo hàng "nhọn" nhất (cùng ý với `estimate_skew()`, không cần Tesseract).
3. Chỉ giữ dải **đáng tin**: đủ mực (0,5% đến 40% điểm đen) và đỉnh góc rõ so với mức nền. Cần ít nhất 4 dải đáng tin, trải trên ít nhất 50% chiều cao trang.
4. Khớp đường thẳng góc(y) = a + b·y bằng Theil–Sen (trung vị các độ dốc, chống ngoại lai).
5. **Chỉ sửa khi chắc:** nếu không đủ dải, hoặc độ chênh góc giữa đầu và cuối trang nhỏ hơn 0,3°, hoặc vượt giới hạn (góc > 4°) thì **bỏ qua**, giữ ảnh như cũ (ghi `shear_skip` trong `info`). Không thêm lỗi mới.
6. Sửa: `remap` ảnh sao cho mọi dòng thành ngang (dịch hàng theo `tan(góc(y))·(x − giữa)`), nội suy tuyến tính, ảnh xám uint8.

**Tiêu chí giữ bước `shear` (đề xuất):**
- Ảnh `13-00-09`: ba dòng đầu đọc đúng, CER thấp hơn lúc không có `shear`.
- Trên mọi ảnh dataset: CER trung bình không cao hơn lúc không `shear` quá 0,1 điểm phần trăm, và không ảnh nào tăng quá 1 điểm.
- Thời gian bước `shear` đo trên Pi (cần đo).

**Quay lại bản cũ:** bỏ `shear` khỏi `preprocess.steps`.

**Còn tồn tại sau bước này (không chữa được bằng `shear`):** tờ giấy cong và nếp gấp (E1), bóng đổ (E5), câu rác (E8), trang bị cắt mép hoặc sai chiều. Hướng B (hiệu chỉnh ống kính) chỉ làm nếu có bằng chứng ống kính méo.

**Kết quả đo ban đầu (sandbox, laptop; chưa đo trên Pi; số chẩn đoán, không phải số cho báo cáo):**
| Phép thử | Không `shear` | Có `shear` |
|---|---|---|
| `tests/test_shear.py` (trang vẽ sẵn: nghiêng quạt hai chiều, trang thẳng, trang trống, chữ chỉ ở đầu trang, trang gần như toàn hình) | — | ALL PASS (15 kiểm tra) |
| Ảnh `13-00-09` (E9), CER so với `en_p03` | 2,34%, ba dòng đầu vỡ | 0,28%, ba dòng đầu đúng. Góc đo được −2,43° ở đầu, +1,22° mỗi 1000 px |
| Ảnh 18/12 12:31 (E2), CER so với `en_p03` | 13,8% | 6,2% (góc +2,15° → −2,30°) |
| 4 ảnh dataset (`en_p01_L0_A20`, `en_p01_L1_A0`, `en_p01_L2_A10`, `en_p02_L1_A20`) | 0,8% / 0,1% / 13,2% / 0,1% | 0,1% / 0,1% / 0,1% / 0,1% |
| Thời gian bước `shear` | — | khoảng 80 đến 140 ms mỗi ảnh (sandbox 2 nhân, không phải Pi) |
| `tests/test_controller.py`, `tests/test_page_finder.py` với `shear` bật | — | ALL PASS |

Nhận xét trung thực:
- Ảnh `en_p01_L2_A10` trước đây ghi là "ảnh tối, không do v2" (mục 7). Thực ra phần lớn lỗi là nghiêng quạt: góc đổi từ +2,8° ở đầu sang −4,0° ở cuối trang. Điều này gợi ý nguyên nhân là phép nắn bằng 4 góc trang lệch (không phải méo ống kính), nhưng **chưa chứng minh**.
- Bước đo góc dùng chính hàm kiểm tra của `shear`, nên test trên trang vẽ sẵn có phần vòng tròn. Bằng chứng độc lập là CER do Tesseract chấm so với `ground_truth`.
- **Chưa kiểm chứng:** 28 trong 32 ảnh dataset (đặc biệt trang nhiều cột và trang có hình), ảnh E5 12:47:07, thời gian trên Pi và TTFA sau khi thêm bước này.

**Việc cần bạn chạy trên laptop để quyết định giữ hay bỏ `shear`:**
```bash
cd ~/prj18-reader && source .venv/bin/activate
python tests/test_shear.py                      # phải ra ALL PASS
python eval/compare_shear.py                   # 32 ảnh dataset + captures: không shear so với có shear
python eval/compare_shear.py --truth dataset/ground_truth/en_p03.txt captures/2026-12-18_13-00-09.jpg
python tests/test_controller.py                 # phải ra ALL PASS
```
Kết quả ghi vào `eval/results/laptop/shear_compare.csv`. Tiêu chí giữ nằm ở đầu mục 8. Nếu vi phạm: bỏ `shear` khỏi `preprocess.steps` rồi gửi mình các dòng ảnh bị ảnh hưởng. Sau đó chạy `python code/main.py --set camera_source=picamera` trên Pi (sau `git pull`) và đo TTFA.

## 9. E10: `read_processed.py` chọn nhầm ảnh "mới nhất" (18/12/2026)
- **Hiện tượng:** `processed_out/` có `2026-12-18_14-18-47_clean.png` (ảnh camera mới nhất) nhưng lệnh `python tools/read_processed.py` đọc `20261218-141412-007_clean.png` rồi báo "(no text), 0 câu".
- **Nguyên nhân:** hàm `find_images()` sắp danh sách theo tên file. Hai kiểu tên cùng nằm trong thư mục: tên ảnh camera `2026-12-18_14-18-47` và mã phiên `20261218-141412-007` (ảnh không có tên ảnh camera, ví dụ các phiên của `test_controller.py` chạy trên Pi cũng ghi vào `processed_out/` khi `debug.processed_dir` bật). Ở ký tự thứ 5 là `-` (mã 45) so với `1` (mã 49), nên kiểu `20261218-...` luôn đứng sau và bị coi là mới nhất.
- **Cách sửa:** sắp theo thời gian tạo file (`st_mtime`, `rsync -a` giữ nguyên thời gian của file trên Pi), phụ theo tên. Không đổi cách đặt tên file.
- **Ghi chú:** ảnh `*-007_clean.png` là ảnh trang trống của test (không có chữ), nên "0 câu" ở đó là đúng, chỉ là chọn nhầm file. Trước khi đo trên Pi, nên chạy test xong rồi xoá các file mã phiên cũ trong `processed_out/` (hoặc chạy test với `--set debug.processed_dir=`) để thư mục không lẫn.

## 10. E11: đầu câu nghe bị cụt (18/12/2026)
- **Hiện tượng:** chạy `python -m piper -m models/en_US-lessac-medium.onnx -f /tmp/t.wav -- "..."` rồi nghe, thấy đầu câu thứ hai hụt âm. Piper 1.9.2 trên Pi.
- **Đã loại bằng số:**
  - `textproc.split_sentences()` trên văn bản OCR ảnh 14-18-47: 426 từ vào, 426 từ ra, 26 câu.
  - Log `--debug` của Piper: phiên âm của cả hai câu đầy đủ (câu hai bắt đầu bằng `ˈɜːli` = *Early*).
- **Không phải lỗi:** *Early* đọc là `ˈɜːli` ("ơ-li"), nên nghe như "arly" là đúng. Cần thử với từ có phụ âm đầu rõ (*Recycling*, *Streaming*).
- **Chưa rõ:** nếu *Recycling* và *Streaming* vẫn cụt thì có ba khả năng: (1) mô hình giọng cắt âm đầu, (2) thiết bị phát âm cắt khi vừa bật (file wav phát bằng `ffplay`; sản phẩm giữ luồng âm thanh luôn mở nên ít bị), (3) âm đầu rất nhẹ (*A*, *It*).
- **Cách đo:** `python tools/tts_check.py` tạo mỗi câu 3 kiểu (`plain`, `sp1`, `sp3`: thêm 1 hoặc 3 âm "khoảng trắng" trước âm đầu), mỗi kiểu có file thường và file `_pad` (thêm 0,5 s im lặng hai đầu); in `lead_ms` và `start_%`. Cách đọc kết quả nằm đầu file công cụ.
- **Chưa sửa gì trong `tts.py`.** Chỉ sửa khi biết rõ khả năng nào và kiểu `sp1`/`sp3` có hết cụt thật không (đo trước khi sửa). Thêm chữ như `, ` hay `...` vào đầu câu **không** có tác dụng: espeak bỏ qua chúng (đã thử, phiên âm không đổi).
- **Kết quả đo (18/12):** `tools/tts_check.py` trên laptop cho `start_%` gần 0 ở cả 9 file (0,0 đến 1,0%) và không file nào bị đánh dấu "bắt đầu giữa chừng": mô hình không cắt đầu sóng âm. Lệnh `python tools/read_processed.py processed_out/2026-12-18_14-18-47_clean.png --no-pull` (cùng `Player` và `AudioOut` như sản phẩm) **không** còn nghe cụt.
- **Kết luận tạm:** cụt khi nghe bằng `python -m piper ... -f file.wav` rồi `ffplay` là do cách phát file riêng lẻ (thiết bị âm thanh mở lại cho từng file), không phải do `textproc`, Piper hay `Player`. Chưa có thay đổi nào trong code.
- **Còn mở:** lúc đầu lỗi được thấy ở bước PROCESSING → READING; chưa rõ lúc đó nghe ở laptop hay trên loa gắn Pi. Nếu còn thấy cụt khi chạy `main.py` trên Pi với loa thật, ghi lại loại loa (Bluetooth, USB, giắc 3,5 mm) rồi đo lại tại đó.
- **Loa USB (18/12):** người dùng cho biết loa gắn vào Pi là loa USB. Loa USB hay tắt bộ khuếch đại khi nhận im lặng tuyệt đối (toàn số 0) một lúc, rồi bật lại chậm và nuốt phần đầu âm kế tiếp. Đây là giả thuyết, chưa đo trên Pi.
- **Cách thử (thêm công tắc, mặc định không đổi hành vi):** `audio.dither_lsb` trong `config.yaml`. `0` = im lặng tuyệt đối như trước. `8` = thay im lặng bằng nhiễu rất nhỏ (±8 trên 32767, khoảng −76 dBFS, không nghe được), cả giữa các câu (`Player.gap`) lẫn lúc chờ (`AudioOut`). Thử trên Pi: `python code/main.py --set camera_source=picamera --set audio.dither_lsb=8` (nếu vẫn cụt thì thử 32). So sánh nghe với `0`.
- **Đã kiểm tra:** `tests/test_controller.py` ALL PASS (sandbox, không có loa thật). Hiệu quả trên loa USB **chưa kiểm tra**; chỉ ghi ĐÃ SỬA khi nghe trên Pi thấy hết cụt.
- **Kết quả trên Pi (18/12):** `audio.dither_lsb=8` chưa đủ hoặc chưa đủ chắc, người dùng đổi sang `32` và nghe ổn, hết cụt trên loa USB. Giả thuyết "loa USB tắt khi im lặng tuyệt đối" được xác nhận bằng cách nghe, chưa đo bằng số. **Trạng thái: ĐÃ SỬA.**
- **Nguyên nhân gốc:** không phải `textproc`, Piper hay `Player`, mà là thiết bị phát (loa USB ngủ giữa các câu).
- **Thay đổi:** mặc định `audio.dither_lsb` trong `config.yaml` đặt thành `32` (nhiễu ±32 trên 32767, khoảng −64 dBFS, không nghe thấy). Đặt về `0` để quay lại im lặng tuyệt đối. Loa khác (3,5 mm, Bluetooth) có thể cần giá trị khác.
- **Việc còn lại:** trong báo cáo ghi đây là lỗi phần cứng/âm thanh phát hiện khi thử trên thiết bị thật, không tái hiện trên laptop.

## 11. E12: ảnh tiếng Việt đọc kém và kết quả đo ngôn ngữ (18/12/2026)

Số đo trên laptop, ảnh iPhone (`dataset/vi/`, `dataset/en/`), `python eval/eval_langid.py --source phone`; kết quả ở `eval/results/laptop/langid_phone.csv`. Chưa đo trên Pi.

- **Nhận đúng ngôn ngữ:** 111/111 ảnh trước khi loại, 103/103 sau khi loại. Ảnh tiếng Anh có `vi_ratio` cao nhất 0,006; ảnh tiếng Việt thấp nhất 0,736. Hai nhóm không chồng nhau nên `vi_threshold: 0.15` có khoảng đệm cả hai phía.
- **CER và thời gian OCR (trung bình):**

| Bộ ảnh | Ngôn ngữ | CER fixed | CER one_pass | CER two_pass | OCR fixed | OCR one_pass | OCR two_pass |
|---|---|---|---|---|---|---|---|
| 111 ảnh (chưa loại) | en | 0,18% | 0,16% | 0,18% | 2,22 s | 2,31 s | 4,50 s |
| 111 ảnh (chưa loại) | vi | 6,85% | 7,24% | 6,85% | 2,34 s | 2,72 s | 5,06 s |
| 103 ảnh (đã loại 8) | en | 0,18% | 0,16% | 0,18% | 2,30 s | 2,42 s | 4,70 s |
| 103 ảnh (đã loại 8) | vi | 1,72% | 2,10% | 1,72% | 2,51 s | 2,90 s | 5,42 s |

- **Chọn `one_pass`:** CER hơn `fixed` dưới 0,4 điểm, thời gian OCR chỉ hơn khoảng 0,1–0,4 s. `two_pass` có CER bằng `fixed` nhưng thời gian OCR gấp đôi, làm TTFA tăng nhiều.
- **8 ảnh bị loại:** `vi_p01_L0_A10`, `vi_p01_L0_A20`, `vi_p02_L0_A0`, `vi_p03_L0_A0`, `vi_p06_L0_A0`, `vi_p08_L0_A0`, `vi_p09_L0_A10`, `vi_p09_L1_A10` (CER 23–75%). Người dùng đã đối chiếu và xác nhận ảnh đọc kém thật; ảnh được chuyển vào `dataset/vi/extra/`, không xóa. **Báo cáo phải ghi cả hai số (6,85% trước khi loại, 1,72% sau khi loại) và lý do loại**, không chỉ ghi số sau.
- **Tiếng Việt, chỉ ảnh thẳng (A0), sau khi loại:** mình chưa tính lại bằng file kết quả mới, cần tính từ `langid_phone.csv` mới.
- **Giới hạn:** nhãn A0/A10/A20 của bộ tiếng Việt là xếp hạng tương đối, góc thật xem `dataset/vi_measured.csv`. Ảnh chụp bằng iPhone, không phải camera thiết bị; số chính thức phải đo lại trên ảnh camera thiết bị (việc B4, B5).
- **Việc còn lại:** tìm nguyên nhân ảnh L0 tiếng Việt đọc kém (thử `light`, `clahe` mạnh hơn); đo TTFA `language: auto` trên Pi (nạp hai giọng nên tốn thêm bộ nhớ và thời gian khởi động).

## 12. E13: gpiozero không mở được chip GPIO trên Pi (20/12/2026)

**Hiện tượng.** Chạy `python tools/hw_test.py` trên Pi (4 nút, LED trạng thái, đèn qua MOSFET):

```
PinFactoryFallback: Falling back from lgpio: 'can not open gpiochip'
...
RuntimeError: Cannot determine SOC peripheral base address
```

Lỗi thứ hai chỉ là hệ quả: lgpio thất bại nên gpiozero chuyển sang `RPi.GPIO`, mà `RPi.GPIO` không chạy trên Pi 5. Lỗi gốc là lỗi thứ nhất. Mọi code tạo `Button`/`LED` bằng factory mặc định đều gặp lỗi này, kể cả `code/input_gpio.py` (sản phẩm với `input: gpio`) và `code/buttons_test.py`.

**Các bước chẩn đoán (đã loại dần):**

| Giả thuyết | Kiểm tra | Kết quả |
|---|---|---|
| User không có quyền mở `/dev/gpiochip*` | `groups`, `ls -l /dev/gpiochip*` | Loại: `nam` thuộc nhóm `gpio`, file cho nhóm `gpio` đọc ghi |
| File tạm `.lgd-nfy*` của root (từng chạy bằng `sudo`) | `ls -la .lgd-nfy*` | Loại: file thuộc `nam` |
| Chip đánh số lạ | mở thử từng chip, đọc nhãn (`lgpio.gpio_get_chip_info`) | **Đúng:** chỉ có `gpiochip11`–`gpiochip16`; header là `gpiochip15` (`pinctrl-rp1`, 54 chân) |
| Mở rồi đóng chip bằng lgpio làm lần mở sau hỏng | mở–đóng–mở lại chip 15 trong cùng chương trình | Loại: mở lại được (handle 983041 cả hai lần) |
| `LGPIOFactory(chip=15)` vẫn mở chip khác | đọc mã nguồn `gpiozero/pins/lgpio.py`, chặn lời gọi `gpiochip_open` | **Đúng:** `__init__` ghi đè `chip = 4 nếu Pi 5 và có /dev/gpiochip4, không thì 0`, nên luôn mở chip 0 |

Thông tin máy: Raspberry Pi 5 Model B Rev 1.1, kernel `6.12.115+rpt-rpi-2712`, `python3-gpiozero 2.0.1-0+rpt1`, `python3-lgpio 0.2.2-1~rpt1`.

**Cách sửa.** Thêm `code/gpio_chip.py`:
- tìm chip theo **nhãn** `pinctrl-rp1` bằng ioctl `GPIO_GET_CHIPINFO` của Linux (như lệnh `gpiodetect`), không viết cứng số 15, vì số chip có thể đổi khi cập nhật kernel;
- mở chip đó bằng một lớp con của `LGPIOFactory`, giống bản gốc nhưng dùng đúng số chip được truyền vào;
- chọn bằng `gpio.chip` trong `config.yaml`: `auto` (mặc định) / một số / `default` (để gpiozero tự chọn như cũ).

`code/input_gpio.py`, `code/buttons_test.py`, `tools/hw_test.py` đều dùng module này. Không sửa thư viện hệ thống và không cần `sudo`. Cách khác (không chọn): tạo quy tắc udev cho đường dẫn tắt `/dev/gpiochip4` trỏ tới chip `pinctrl-rp1`; cách này phải sửa cấu hình hệ thống và thêm bước vào `deploy/install.sh`.

**Bằng chứng.**
- Trên Pi (20/12): `tools/hw_test.py` (bản sửa tạm cùng cách sửa) in `Dùng /dev/gpiochip15 (pinctrl-rp1)`; 4 nút, LED trạng thái và đèn (3 mức độ sáng) chạy đúng theo người dùng kiểm tra.
- Trên laptop: `python tests/test_gpio.py` có thêm 6 kiểm tra cho việc chọn chip (danh sách chip giả chép từ Pi), ALL PASS.
- **Chưa chạy trên Pi:** bản `code/gpio_chip.py` dùng chung, `code/input_gpio.py` (sản phẩm với `--set input=gpio`), `code/buttons_test.py`.

**Ý nghĩa cho báo cáo (HW–SW co-design):** cùng một thư viện, cùng một mẫu Pi, nhưng số chip GPIO phụ thuộc phiên bản kernel; code phần cứng nên tìm thiết bị theo tên/nhãn thay vì số cố định.

## 13. E14: GPIO18 và GPIO24 bị cấu hình SC16IS752 giữ (21/12/2026)

**Hiện tượng.** Định chuyển nút ĐỌC LẠI sang GPIO18; `pinctrl get 18` báo `18: op dl pd | hi // GPIO18 = output`, tức là chân đang do driver khác điều khiển.

**Nguyên nhân.** `/boot/firmware/config.txt` có dòng 58 `dtoverlay=sc16is752-spi1,int_pin=24`: cấu hình cho chip SC16IS752 (mở rộng UART, nối qua SPI1; board RS485 hai kênh dùng đúng dòng này). SPI1 dùng **GPIO18** làm chân chọn chip (CE0), chip dùng **GPIO24** làm chân ngắt. Chip này cũng tạo ra `/dev/gpiochip16` nhãn `spi1.0` (8 chân) thấy ở E13. Pi không cắm board này (người dùng xác nhận). (`dtparam=spi=on` ở dòng 8 bật SPI0, dùng GPIO7–11, không đụng chân của dự án.)

**Cách sửa (21/12).** Trên Pi:
```bash
sudo cp /boot/firmware/config.txt /boot/firmware/config.txt.bak
sudo sed -i 's/^dtoverlay=sc16is752-spi1,int_pin=24/#&/' /boot/firmware/config.txt
sudo reboot
```
Sau khi khởi động lại: `pinctrl get 18` báo `GPIO18 = none` (chân rảnh); `/dev/gpiochip16` biến mất, header vẫn là `/dev/gpiochip15`. Muốn bật lại: xoá dấu `#` ở dòng đó hoặc chép `config.txt.bak` đè lên.

**Sau đó (22/12).** Thiết kế đổi thành 5 nút; nút ĐỌC LẠI dùng **GPIO24** (không dùng GPIO18). GPIO24 rảnh cũng nhờ đã tắt dòng cấu hình này, nên **không được bật lại** dòng `sc16is752-spi1` nếu còn dùng nút ở GPIO24.

**Ý nghĩa cho báo cáo (HW–SW co-design):** trước khi chọn chân GPIO phải kiểm tra cấu hình hệ thống (`pinctrl get <chân>`, các dòng `dtoverlay` trong `config.txt`); một overlay cũ có thể giữ chân mà không báo lỗi gì.

## 14. E15: bảng bị đọc lẫn giữa các ô, thêm đọc bảng theo ô (22/12/2026)

**Hiện tượng (21/12).** Ảnh `captures/test.jpeg` (trang in hai mặt, có bảng 3 cột × 6 hàng có đường kẻ). Chữ đọc ra:
`Network Managed / Private IP network Public Internet. type controlled by a provider.`, tức là dòng 1 của ba ô rồi mới đến dòng 2. Hàng tiêu đề `Feature | IPTV | OTT` mất; đường kẻ đọc thành `|`; ô `High QoS…` bị đẩy xuống cuối.

**Nguyên nhân.** Tesseract (và `layout.py`) ghép chữ theo **dòng ảnh**. Trong bảng, một dòng ảnh cắt ngang mọi ô của hàng, nên chữ các ô trộn vào nhau. `layout.py` chỉ tách **cột văn bản** (khe trắng rộng), còn bảng có đường kẻ thay cho khe trắng. Dataset cũ không có trang nào có bảng, nên chưa từng đo trường hợp này.

**Cách sửa (22/12): `code/table.py`.** Ý tưởng, mỗi bước một việc:
1. Tìm đường kẻ: nhị phân hoá thích nghi, rồi **phép mở** với nhân dài và dẹt (ngang) hoặc cao và hẹp (dọc). Chữ ngắn nên biến mất, chỉ đường kẻ còn lại. Bỏ vùng **dày** (ô tô màu đậm, nền tối cạnh mép trang) vì đường kẻ thì mảnh.
2. Một nhóm đường kẻ là **bảng** khi có ≥ 2 hàng, số ô mỗi hàng đều đặn (≥ 2, ít nhất nửa số hàng giống nhau) và ≥ 70% ô có nền giấy sáng. Ba điều kiện này loại được mép trang, khung quanh một đoạn văn, ảnh chụp, biểu mẫu chỉ có đường kẻ ngang.
3. Hàng = giữa hai đường kẻ ngang; ô = giữa các đường kẻ dọc **cắt qua hàng đó**, nên hàng tiêu đề gộp (một ô dài) vẫn đúng.
4. Xoá các đường kẻ (chỉ những điểm gần biên hàng/ô, để không xoá nhầm chữ "I"), rồi OCR **một lần** cả trang bằng `image_to_data`.
5. Gán từ vào ô theo tâm của từ; chữ ngoài bảng giữ thứ tự cũ, xếp trước/giữa/sau các bảng.
6. Đọc: hàng tiêu đề một lần, rồi mỗi hàng "ô đầu. tên cột: nội dung." (`table.style: header`).

Trang không có bảng đọc **y hệt** trước (kiểm tra trong `tests/test_table.py`, T8). Bảng không kẻ dòng chưa hỗ trợ.

**Dữ liệu đo.** `tools/make_table_pages.py` tạo 7 trang bảng có đáp án (6 tiếng Anh, 1 tiếng Việt: bảng 2–4 cột, hai bảng một trang, hàng tiêu đề gộp, hàng tiêu đề tô xám + viền dày, bảng hẹp, ô 3 dòng), mỗi trang một bản sạch (`.png`) và một bản giả ảnh chụp (`_photo.jpg`: nền tối, phối cảnh, xoay ±6°, sáng lệch một bên, hơi mờ). Thêm ảnh thật `real_t01.jpg` (= `captures/test.jpeg`) với đáp án gõ tay. Đo bằng `eval/eval_tables.py`:
- **cells**: tỉ lệ ô tìm thấy **nguyên vẹn** trong chữ đọc ra (các từ của ô liền nhau, giống ≥ 80%);
- **order**: đoạn văn + ô theo đúng thứ tự (chuỗi tăng dài nhất / tổng, như `reading_order.py`);
- số ký tự `|`, thời gian OCR.

**Số đo trên laptop (22/12)**, file `eval/results/laptop/tables_compare_clahe.csv` (cấu hình hiện tại, có `clahe`) và `eval/results/laptop/tables_compare_noclahe.csv` (`preprocess.steps=[page, deskew, shear, light]`):

| Ảnh | Cấu hình | Đọc bảng | cells | order | `\|`/trang | OCR |
|---|---|---|---|---|---|---|
| 7 trang sạch | có `clahe` | tắt | 75,4% | 75,2% | 0,4 | 0,62 s |
| 7 trang sạch | có `clahe` | **bật** | **99,0%** | **99,1%** | 0,0 | 0,63 s |
| 8 ảnh chụp (7 giả + 1 thật) | có `clahe` | tắt | 33,1% | 37,5% | 1,1 | 0,68 s |
| 8 ảnh chụp | có `clahe` | **bật** | **97,1%** | **96,7%** | 0,2 | 0,74 s |
| 7 trang sạch | bỏ `clahe` | tắt | 75,4% | 75,2% | 0,4 | 0,59 s |
| 7 trang sạch | bỏ `clahe` | **bật** | **99,0%** | **99,1%** | 0,0 | 0,60 s |
| 8 ảnh chụp | bỏ `clahe` | tắt | 46,9% | 45,7% | 0,4 | 0,67 s |
| 8 ảnh chụp | bỏ `clahe` | **bật** | **98,4%** | **98,0%** | 0,0 | 0,70 s |

Ảnh thật `real_t01.jpg`, bật đọc bảng: có `clahe` cells 83,3%, order 80%; bỏ `clahe` **cells 100%, order 95%** (tắt đọc bảng: 11–17%). Phần còn sai khi có `clahe` là chữ mặt sau bị làm đậm, không phải lỗi tách ô; thêm một lý do để bỏ `clahe`. Đọc bảng làm OCR chậm thêm 0,01–0,06 s/trang trên laptop. (Lần đo thử trước đó trong môi trường của Claude, Tesseract 5.3.4, ra cùng số cho cấu hình bỏ `clahe`.)

**Không báo nhầm bảng:** chạy bộ tìm bảng trên 62 ảnh không có bảng (32 ảnh en + 10 ảnh vi điện thoại, 5 trang khó `en_h*`, 15 ảnh chụp từ Pi trong `captures/`, gồm cả ảnh cắt trang sai của E5): **0 ảnh bị báo có bảng**. Thời gian tìm bảng trung bình 0,054 s/trang (đo trong môi trường của Claude, chưa có file kết quả trên laptop); **chưa đo trên Pi**.

**Kiểm tra:** `tests/test_table.py` 33/33 đạt; `test_controller`, `test_langid`, `test_page_finder`, `test_shear`, `test_read_processed` vẫn ALL PASS (môi trường thử).

**Lệnh chạy lại:**
```bash
python tools/make_table_pages.py
python tests/test_table.py
python eval/eval_tables.py --tag clahe
python eval/eval_tables.py --set "preprocess.steps=[page, deskew, shear, light]" --tag noclahe
```

**Giới hạn (ghi vào báo cáo):** bảng không kẻ dòng (chỉ dùng khoảng trắng) vẫn đọc theo dòng; ô gộp **theo chiều dọc** (một ô cao hai hàng) bị tách làm hai ô; bảng bị cắt ở mép ảnh (`captures/test_layout.jpg`) không được nhận là bảng; hàng tiêu đề được coi là hàng đầu tiên có số ô phổ biến nhất.

