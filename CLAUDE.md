# CLAUDE.md – prj18-reader

Hướng dẫn cho Claude khi làm việc trong thư mục này. Đọc file này trước khi sửa bất cứ thứ gì.

## 1. Mục tiêu và phương hướng

### 1.1 Sản phẩm
**Đề #18 – Camera-Based Reader for the Visually Impaired**, môn Multimedia Embedded Systems (Hệ thống nhúng đa phương tiện), HUST, học kỳ 20261.
Nhóm: **Nguyễn Thị Thu Hà (20233848)**, **Bùi Thanh Thảo (20233876)**.

Máy đọc trang in cho người khiếm thị: đặt trang dưới camera, bấm nút, nghe đọc to. Mọi xử lý chạy ngay trên thiết bị (Raspberry Pi 5 của nhóm). Thiết bị có **đèn LED chiếu sáng**. Camera: **Raspberry Pi Camera Module 3 Wide, bản thường (có lọc hồng ngoại, không phải NoIR)** (12 MP, tự lấy nét, góc nhìn 120° chéo, 102° × 67°); đã cắm vào Pi và chụp thử được. **Camera đã cố định ở độ cao hiện tại** (chốt 29/12, không đổi nữa): khung hình rộng khoảng 28,7 cm, nên tờ A4 phải đặt dọc.

Pipeline:

**Bấm nút → chụp ảnh trang → tìm trang, xoay đúng chiều, làm sạch ảnh (WP1) → nhận dạng chữ (WP2) → sắp thứ tự đọc, tách câu (WP2) → đọc to từng câu (WP3) → loa**

Từ 29/12 máy **nói sớm**: nhận chữ 35% đầu trang rồi nói ngay, nhận chữ cả trang trong lúc loa đang nói.

Mỗi bước là một module riêng trong `code/`.

**Điều khiển: 5 nút** (4 nút đến 21/12; từ 22/12 tách LÙI 10 S và ĐỌC LẠI thành hai nút)
- **CHỤP:** chụp ảnh và bắt đầu một phiên mới theo pipeline. Nếu đang có phiên cũ (đang chạy hay đã đọc xong) thì phiên cũ bị huỷ và xoá dữ liệu trước. Đây là cách duy nhất để dừng hẳn một phiên.
- **TẠM DỪNG:** bấm một lần để tạm dừng, bấm lần nữa để tiếp tục. Không có thao tác giữ lâu.
  - **Đang đọc ra loa:** ngừng đọc ngay; bấm lần nữa thì đọc tiếp từ chỗ đã dừng. Đây là yêu cầu bắt buộc.
  - **Đang ở bước khác** (chụp, xử lý ảnh, OCR...): làm xong bước hiện tại rồi mới tạm dừng; bấm lần nữa thì chạy tiếp bước sau.
- **LÙI 10 S:** mỗi lần bấm lùi lại khoảng 10 s phần đã nghe rồi đọc tiếp. Chỉ chạy lại phần đọc, không chụp hay xử lý lại ảnh.
  - Lùi về **đầu câu** chứa thời điểm 10 s trước đó (không bắt đầu giữa một từ), nên mỗi lần lùi khoảng 10 s đến 10 s + một câu. 10 s tính theo tốc độ đọc hiện tại; đặt bằng `tts.rewind_s` trong `config.yaml`.
  - Bấm liên tiếp: mỗi lần lùi thêm 10 s. Chưa tới 10 s tính từ đầu trang: về đầu trang.
  - Đang đọc dở, đang tạm dừng hay đã đọc xong đều xử lý như nhau: lùi 10 s rồi đọc tiếp ngay (đã đọc xong thì lùi từ cuối trang). Nếu đang tạm dừng thì bỏ tạm dừng.
  - Đang xử lý ảnh (chưa có chữ): nút không có tác dụng.
  - Không có trang nào để đọc: báo Lỗi 5 (mục 1.4).
- **ĐỌC LẠI:** đọc lại toàn bộ văn bản của trang từ đầu. Chỉ chạy lại phần đọc, không chụp hay xử lý lại ảnh.
  - Đang đọc dở, đang tạm dừng hay đã đọc xong đều xử lý như nhau: đọc lại ngay từ đầu trang. Nếu đang tạm dừng thì bỏ tạm dừng.
  - Đang xử lý ảnh (chưa có chữ): nút không có tác dụng.
  - Không có trang nào để đọc: báo Lỗi 5 (mục 1.4).
- **TỐC ĐỘ:** đổi tốc độ đọc, 3 nấc xoay vòng: 1.0× (mặc định) → 1.5× → 0.5× → 1.0×… (đổi từ 4 nấc 0.8/1.0/1.25/1.5 ngày 20/12). Đổi tốc độ có tác dụng từ câu tiếp theo.

Trên laptop, 5 phím `c` (CHỤP), `p` (TẠM DỪNG), `b` (LÙI 10 S), `r` (ĐỌC LẠI), `s` (TỐC ĐỘ) thay cho 5 nút.

**Mỗi ảnh là một phiên riêng.** Dữ liệu của phiên (ảnh chụp, ảnh đã xử lý, chữ, âm thanh) chỉ lưu tạm. Đọc xong trang thì dữ liệu vẫn được giữ để có thể ĐỌC LẠI hoặc LÙI 10 S. Dữ liệu chỉ bị xoá khi người dùng bấm CHỤP để bắt đầu phiên mới. Quy tắc này chỉ áp dụng khi chạy như sản phẩm. Log thời gian đo và kết quả của các script đánh giá vẫn được giữ lại làm bằng chứng cho báo cáo. Trong lúc phát triển, mọi ảnh chụp từ camera thật được giữ thêm một bản trong `captures/`, tên theo ngày giờ chụp (ví dụ `2026-12-17_14-30-05.jpg`), để kéo về laptop làm dataset; bật/tắt bằng `debug.photo_dir` trong `config.yaml` (`""` = tắt, dùng khi chạy như sản phẩm).

### 1.2 Đề bắt buộc (theo bảng đề #18)
- **Goal:** chụp trang in và đọc to ngay trên thiết bị (on-device).
- **Min Tech Specs:** Pi + camera, nút bấm vật lý, loa/tai nghe, OpenCV, Tesseract OCR, Piper (hoặc neural TTS tương đương).
- **Work packages:**
  - WP1: chụp trang + deskew / hiệu chỉnh ánh sáng;
  - WP2: OCR on-device + sắp thứ tự đọc (layout ordering);
  - WP3: neural TTS + điều khiển phát (pause, speed, repeat).
- **Minimum Outcomes:** HW: thiết bị đọc có nút bấm. SW: imaging pipeline, OCR module, TTS player, báo cáo độ chính xác & độ trễ.

Báo cáo cuối kỳ phải ghi **% yêu cầu kỹ thuật của đề đã đạt**, nên danh sách trên là checklist chính để chấm tiến độ.

### 1.3 Yêu cầu của môn học (ngoài bảng đề)
**Báo cáo tuần** theo template bắt buộc *Progress Report*: thông tin chung (project #, title, trang Figma, trang Jira, thành viên, kỳ báo cáo) → 1. Latest progress (tóm tắt 200–300 từ; System design; **System modeling, ít nhất 2 ngôn ngữ**; HW/SW development; Testing) → 2. Review of technical activities → 3. Personal contribution → 4. TODO (vấn đề còn lại, việc kỳ tới, milestone). Nhóm chọn UML (PlantUML) + SystemC.

**Báo cáo cuối kỳ** (sửa từ template báo cáo tuần):
- 20–30 trang, không tính mã nguồn. Nộp đúng hạn, không gia hạn; mọi thành viên đều phải nộp (turn-in).
- Trong 3 trang đầu phải có: (1) mã/số đề; (2) tên đề; (3) trang web dự án; (4) họ tên + MSSV các thành viên (đúng như lúc nhận đề); (5) bảng phân công và mức hoàn thành của từng người; (6) số báo cáo tiến độ đã nộp; (7) % yêu cầu kỹ thuật của đề đã đạt; (8) link GitHub công khai chứa mã nguồn chạy được.
- Nội dung bám theo tiêu chí chấm, kèm bằng chứng đã làm, viết, biên dịch và chạy chương trình.
- **Hạn nộp:** bản mềm báo cáo cuối kỳ **22/12/2026**; bản in (1 bản/nhóm) nộp cho thầy **24/12/2026**.
- **Bảo vệ:** mỗi sinh viên phải chạy được mã nguồn **trên máy tính của mình**.
- Rubric (sơ bộ): Innovation 15%, Technical Depth 20%, Multimedia Integration 20%, HW–SW Co-Design 15%, Functionality & Performance 15%, Usability & UX 10%, Documentation 5%, Reusability 5%.

### 1.4 Nhóm tự đặt

**a. Ràng buộc thiết kế (áp dụng ngay từ đầu)**
- Offline hoàn toàn; không cần màn hình.
- **Tiếng píp:** 1 tiếng píp rõ ràng khi bấm nút, **chỉ khi chức năng của nút thực sự được thực hiện**. Bấm mà nút không có tác dụng thì không píp. Đọc xong trang cũng píp 1 tiếng giống vậy. **Khi máy khởi động xong và sẵn sàng nhận nút cũng píp 1 tiếng** (chốt 28/12; `Controller.ready()`).
- **Câu nói thành tiếng chỉ dùng để báo lỗi.** Không có câu nhắc kiểu "Đang xử lý", "Hết trang".

**Bảng lỗi** (sơ đồ: `docs/pipeline.svg`). Kiểm tra theo thứ tự pipeline, gặp lỗi đầu tiên thì báo và dừng, nên mỗi phiên báo nhiều nhất 1 lỗi. Mỗi lỗi chỉ được kiểm tra khi các bước trước nó đã qua. Lỗi 1–4 huỷ phiên và chờ bấm CHỤP.

| # | Lỗi | Ở bước | Chỉ kiểm tra khi | Điều kiện báo lỗi | Máy nói |
|---|---|---|---|---|---|
| 1 | Lỗi camera | Chụp ảnh | vừa bấm CHỤP | camera báo lỗi hoặc không trả về ảnh | "Lỗi camera. Hãy bấm chụp lại." |
| 2 | Không thấy trang | Làm sạch ảnh | đã có ảnh | không tìm được khung trang, hoặc khung tìm được không giống trang A4 (tỉ lệ cạnh lệch quá ±15% so với 0,707, hoặc có góc lệch quá 15° so với 90°; bộ tìm trang v2), **và** cũng không thấy tờ giấy khổ khác (từ 28/12: đủ 4 góc trong ảnh, giấy sáng hơn nền rõ ở cả 4 cạnh; `preprocess.page_other_sizes`) | "Không thấy trang. Hãy đặt lại trang rồi bấm chụp." |
| 3 | Ảnh bị mờ | Làm sạch ảnh | đã thấy trang | độ nét của trang thấp hơn ngưỡng (ngưỡng chọn bằng số đo trên dataset) | "Ảnh bị mờ. Hãy giữ yên trang rồi bấm chụp lại." |
| 4 | Không có chữ | Tách câu | trang đủ nét | lọc rác xong không còn câu nào | "Không tìm thấy chữ trên trang." |
| 5 | Chưa có trang | ngoài pipeline | bấm ĐỌC LẠI hoặc LÙI 10 S | không có danh sách câu: chưa chụp trang nào, hoặc phiên gần nhất bị huỷ vì lỗi 1–4 | "Chưa có trang nào. Hãy bấm chụp." |

- **Lỗi hệ thống** (thiếu Tesseract, thiếu giọng đọc, loa không nhận...): kiểm tra lúc khởi động, chỉ ghi log, không báo bằng tiếng.
- Câu báo lỗi **luôn nói tiếng Việt**, kể cả khi đang đọc trang tiếng Anh.
- Không có lỗi "Ảnh quá tối", vì thiết bị có đèn LED chiếu sáng.

**b. Đánh giá sản phẩm**

Sản phẩm phải được đánh giá theo hai cách: **khách quan** (máy đo, ra chỉ số) và **chủ quan** (người dùng thử và chấm).

**b1. Đánh giá khách quan** (thước đo cho báo cáo độ chính xác và độ trễ mà đề yêu cầu)

Điều kiện đo chuẩn: Pi 5 + camera của thiết bị, LED bật, **mọi ảnh (thẳng và nghiêng) chụp ở cùng khoảng cách cố định của giá đỡ** (mục 1.1).

Không đặt mức phải đạt (quyết định 23/12/2026): đo khi chạy thật, báo cáo số đo rồi nhận xét.

| Chỉ số | Đo thế nào |
|---|---|
| CER tiếng Anh, trang đặt thẳng | dataset en, góc 0° |
| CER tiếng Anh, trang nghiêng đến 20° | dataset en, góc 10° và 20° |
| Trang nhiều cột đọc đúng thứ tự | % số đoạn đúng thứ tự, so thứ tự đoạn với ground truth |
| TTFA (bấm CHỤP → nghe câu đầu) | ≥ 10 lần; báo cáo trung bình ± độ lệch chuẩn và lần chậm nhất |
| Phản hồi nút (bấm → píp) | log thời gian |
| TẠM DỪNG khi đang đọc (bấm → tắt tiếng) | log thời gian |
| CER tiếng Việt, trang đặt thẳng (nếu làm tiếng Việt) | dataset vi, góc 0° |
| Nhận đúng ngôn ngữ của trang (nếu làm tiếng Việt) | % số trang nhận đúng, dataset en + vi |

Đo và báo cáo thêm: thời gian từng bước (chụp, làm sạch ảnh, OCR, tạo giọng câu đầu), RTF của TTS, WER, nhiệt độ CPU và có bị giảm xung (throttling) không. Có thể thêm: so sánh LED bật / tắt; so sánh laptop / Pi.

**b2. Đánh giá chủ quan** (người dùng thử và chấm; làm khi thiết bị đã chạy ổn)
- **Test người dùng:** 5 người bịt mắt, mỗi người làm 5 tác vụ, thử đủ 5 nút: đọc một trang, tạm dừng rồi tiếp tục, đổi tốc độ, lùi lại nghe đoạn vừa đọc, nghe lại cả trang. Chấm bằng bảng hỏi **SUS** (thang 0–100), báo cáo điểm trung bình. Ghi kèm thời gian hoàn thành và số lần bấm sai.
- **Chấm giọng đọc (MOS):** người nghe chấm độ dễ hiểu và độ tự nhiên của giọng đọc theo thang 1–5; báo cáo điểm trung bình.

**c. Tính năng thêm** (chỉ làm khi phần 1.2 đã chạy trên Pi; làm theo thứ tự ưu tiên dưới đây)

**Giai đoạn 2 (từ 28/12):** yêu cầu, nhiệm vụ, tiêu chí và tiến độ của mục 3 (mọi góc), mục 4 (đọc bảng) và phần giảm độ trễ nằm ở `docs/giai-doan-2.md`. Khi khác với phần dưới đây thì `docs/giai-doan-2.md` là bản đúng.

1. ~~Tự khởi động khi cấp nguồn~~: **bỏ khỏi yêu cầu ngày 28/12**. Code còn trong `deploy/autostart.sh`, mặc định không bật (`docs/giai-doan-2.md` mục C).
2. **Tiếng Việt, tự nhận diện ngôn ngữ theo từng trang** (không cần nút đổi ngôn ngữ): trang tiếng nào đọc bằng giọng tiếng đó. OCR với `vie+eng`, đoán ngôn ngữ theo tỉ lệ từ có chữ/dấu riêng của tiếng Việt (ngưỡng chọn bằng số đo trên dataset), nạp sẵn cả hai giọng Piper. Mỗi trang một ngôn ngữ. Cần đo so sánh: OCR 1 lần bằng `vie+eng` với OCR 2 lần (đoán ngôn ngữ rồi OCR lại bằng đúng ngôn ngữ) về CER và TTFA. Câu báo lỗi vẫn luôn bằng tiếng Việt.
   - **Thiết kế (18/12):** `language: auto` trong `config.yaml` (`en` hoặc `vi` = cố định, không đoán, như trước). `lang_detect.mode: one_pass` (OCR một lần bằng `vie+eng`, đoán ngôn ngữ từ chính văn bản đó) hoặc `two_pass` (đoán xong OCR lại bằng đúng ngôn ngữ). Đoán bằng `code/langid.py`: **tỉ lệ từ có chữ/dấu riêng của tiếng Việt** (ă â ê ô ơ ư đ và năm dấu thanh) trên tổng số từ; từ `vi_threshold` trở lên là tiếng Việt. Ít hơn `min_words` từ thì không chắc chắn và dùng `lang_detect.default`. Không chắc chắn không phải lỗi mới. Controller nạp sẵn cả hai giọng Piper, mỗi phiên chọn giọng theo ngôn ngữ đoán được (`Player.load(..., tts=)`). Đo bằng `eval/eval_langid.py` (độ đúng của việc đoán, CER và thời gian OCR của từng chế độ, ngưỡng); `tests/test_langid.py` kiểm tra logic. `vi_threshold: 0.15`, chọn bằng số đo trên 103 ảnh (18/12). Từ 29/12, khi nói sớm được, ngôn ngữ đoán từ phần đầu trang và phần còn lại OCR bằng đúng ngôn ngữ đó.
3. **Đọc được trang đặt xuôi, ngược, nằm ngang, hơi chéo** (trước 29/12: mọi góc 0–360°). Đã có và nhóm đã thử trên Pi: `code/orient.py`, `pipeline.read_upright()`. Không chắc chắn thì giữ nguyên chiều và chạy tiếp (không có lỗi mới). Chi tiết: `docs/giai-doan-2.md` mục B.

4. **Đọc bảng có đường kẻ theo từng ô** (thêm 22/12; mở rộng của WP2). Trước đây bảng bị đọc theo dòng ảnh, chữ hai ô cạnh nhau trộn vào nhau và đường kẻ bị đọc thành `|` (`docs/nhat-ky-loi.md` E15).
   - **Thiết kế (22/12):** `code/layout.py` phần 4, bật/tắt bằng `table.enabled` trong `config.yaml`. Tìm đường kẻ ngang/dọc bằng phép mở hình thái (đường kẻ dài và mảnh, chữ thì ngắn); một nhóm đường kẻ là bảng khi có ≥ 2 hàng, số ô mỗi hàng đều đặn (≥ 2) và trong ô là giấy sáng; hàng = giữa hai đường kẻ ngang, ô = giữa các đường kẻ dọc cắt qua hàng đó (ô gộp trong một hàng vẫn đúng). Xoá đường kẻ, OCR riêng vùng bảng (`table.psm: 6`, từ 28/12), gán từng từ vào ô theo tâm của từ; chữ ngoài bảng giữ thứ tự cũ (Tesseract hoặc `layout.py`), xếp trước/giữa/sau các bảng theo chiều dọc.
   - **Cách đọc** (`table.style`): `header` (mặc định) đọc hàng tiêu đề một lần, rồi mỗi hàng đọc ô đầu, sau đó "tên cột: nội dung ô" ("Network type. IPTV: Managed network. OTT: Public Internet."); hàng gộp nằm trên hàng tiêu đề được đọc trước. `cells` chỉ đọc lần lượt các ô.
   - **Trang không có bảng đọc y hệt trước** (không có lỗi mới). Bảng không kẻ dòng, hoá đơn, thực đơn: `layout.py` phần 3 (từ 28/12).
   - **Đo:** `tools/make_table_pages.py` tạo 7 trang bảng có đáp án (bản sạch và bản giả ảnh chụp) trong `dataset/tables/`; `eval/eval_tables.py` so bật/tắt (tỉ lệ ô đọc nguyên vẹn, thứ tự, số `|`, thời gian); `tests/test_table.py` kiểm tra logic.

5. **Nhiều loại giấy và kiểu trình bày** (từ 28/12): danh sách, đáp án, mục lục, biểu mẫu, bảng không kẻ, công văn, khổ khác A4, A5, A4 in ngang, sách mở 2 trang nhiều cột. Nhóm ưu tiên **đa dạng loại giấy** hơn là tối ưu cho một loại. Danh sách và mức kiểm tra: `docs/giai-doan-2.md` mục E.

Không có mục innovation riêng: trong báo cáo, trình bày mục 2 (tự nhận diện ngôn ngữ), mục 3 (đọc mọi góc) và/hoặc mục 4 (đọc bảng theo ô) làm tính năng innovation.

### 1.5 Phương hướng: thứ tự công việc

| # | Việc | Mục liên quan | Xong khi | Loại |
|---|---|---|---|---|
| 1 | Tạo repo Git, đẩy lên GitHub công khai | 1.3 | Có link GitHub; mọi thay đổi sau đó đều được commit | Bắt buộc |
| 2 | Code theo thiết kế, chạy trên laptop: controller, 5 nút, phiên, tiếng píp, bảng lỗi 1–5, ĐỌC LẠI cả trang, LÙI 10 S, TẠM DỪNG ở mọi bước | 1.1, 1.4a | Dùng bàn phím thử đủ mọi hành vi ở mục 1.1 và 1.4a | Bắt buộc |
| 3 | Sắp thứ tự đọc cho trang nhiều cột | 1.2 (WP2) | Trang nhiều cột đọc đúng thứ tự | Bắt buộc |
| 4 | Lên Pi: camera, 5 nút GPIO, loa, LED, giá đỡ ở khoảng cách cố định | 1.1, 1.2 | Bấm nút trên thiết bị là nghe đọc, không cần laptop | Bắt buộc |
| 5 | Chụp dataset bằng camera thiết bị (mọi góc cùng một khoảng cách); chọn ngưỡng ảnh mờ | 1.4a, 1.4b1 | Đủ ảnh để đo; có ngưỡng độ nét | Bắt buộc |
| 6 | Đánh giá khách quan trên Pi | 1.4b1 | Có đủ số cho bảng chỉ số | Bắt buộc |
| 7 | Mô hình hoá: UML (use case, component, sequence, state machine) + SystemC, so sánh với số đo thật | 1.3 | Có sơ đồ và kết quả mô phỏng | Bắt buộc |
| 8 | Đánh giá chủ quan: SUS, MOS | 1.4b2 | Có điểm SUS và MOS | Nhóm tự đặt |
| 9 | Tính năng thêm: tự khởi động → tiếng Việt → đọc mọi góc | 1.4c | Từng tính năng chạy và được đo lại | Nhóm tự đặt |
| 10 | Báo cáo cuối kỳ, trang web dự án, README | 1.3 | **Nộp bản mềm 22/12** | Bắt buộc |
| 11 | Slide, tập demo, mỗi người chạy thử code trên máy mình | 1.3 | Sẵn sàng bảo vệ | Bắt buộc |
| 12 | In báo cáo, nộp bản cứng | 1.3 | **Nộp 24/12** | Bắt buộc |

- Việc 7 có thể làm song song với việc 2–6; riêng phần so sánh SystemC với số đo thật phải chờ việc 6.
- Việc 8 và 9 chỉ làm khi còn thời gian; nếu khoảng 20/12 chưa xong thì bỏ qua để viết báo cáo, vì hạn 22/12 không gia hạn.

Tài liệu gốc: `docs/roadmap.md` (6 tuần phát triển + 1 tuần nộp) và `docs/spec.md` (yêu cầu chức năng FR/NFR).

## 2. Cấu trúc thư mục

Thư mục gốc là **bản hoàn chỉnh**, đưa lên GitHub: https://github.com/hanguyne/prj18-reader. Code chỉ có một bản, ở thư mục gốc. `weeks/` giữ báo cáo và phần làm của từng tuần, chỉ nằm trên laptop, không lên GitHub.

### 2.1 Cây thư mục

```
prj18-reader/                  ← repo GitHub, cũng là thư mục duy nhất trên Pi (~/prj18-reader)
├── README.md                  # giới thiệu, cách cài, cách chạy
├── CLAUDE.md
├── config.yaml                # mọi cài đặt
├── requirements.txt, .gitignore
├── code/                      # chương trình chạy trên thiết bị: main.py, controller.py (5 nút, phiên, lỗi),
│                              # capture, led, pipeline, preprocess, orient, ocr, layout, langid, textproc,
│                              # tts, player, audio_out, feedback, prompts, config, metrics,
│                              # input_keyboard, input_gpio, gpio_chip
├── deploy/                    # install.sh (cài), run_pi.sh (chạy, đo), autostart.sh + reader.service (cắm điện là chạy), eval_pi.sh (tính kết quả đo)
├── tests/                     # test_*.py: kiểm tra tự động, không cần phần cứng
├── eval/                      # eval_device.py (CER + độ trễ trên thiết bị), latency_report.py, eval_accuracy.py,
│   │                          # eval_langid, eval_tables, eval_layouts (20 kiểu trang), reading_order, summarize, compare_*.py (so trước/sau)
│   └── results/               # README.md; pi_20261223/, pi_20261229/ (chính thức, trên Pi); laptop/ (thử nghiệm trên laptop)
├── modeling/                  # uml/ (PlantUML), systemc/ (pipeline.cpp; compare.py: 23/12, dùng trong báo cáo, không đổi; compare_early.py: 29/12, nói sớm)
├── tools/                     # make_*_pages.py (trang in), build_metadata, rename_photos, hw_test (nút, đèn),
│                              # show_latest.sh, show_steps.py (ghép 3 ảnh), pull_latest.sh, preprocess_photo,
│                              # read_processed, bench_head (đo OCR đầu trang), tts_bench, tts_check, tts_text_check, progress
├── docs/                      # spec, roadmap, giai-doan-2, tien-do, cong-viec-con-lai, nhat-ky-loi, nhan-xet-ket-qua,
│                              # huong-dan-chay (các lệnh thường dùng), quy-trinh-test-text, *.svg
├── dataset/                   # source_*.txt, ground_truth/, *.csv, tables/*.json (ảnh, PDF không lên GitHub)
│
│   Không lên GitHub:
├── .venv/, models/            # thư viện, giọng Piper
└── captures/, processed_out/, show/   # ảnh chụp, ảnh đã xử lý, ảnh ghép
```

### 2.2 Vai trò của từng phần

| Phần | Vai trò | Lên GitHub? |
|---|---|---|
| `CLAUDE.md` | Ngữ cảnh dự án cho Claude: mục tiêu, thiết kế, luật, hiện trạng | Có |
| `README.md` | Hướng dẫn cài và chạy cho người khác (người chấm) | Có |
| `requirements.txt` | Danh sách thư viện Python cần cài vào `.venv` (`pip install -r requirements.txt`) | Có |
| `config.yaml` | Mọi tham số chương trình đọc khi chạy: nguồn ảnh, kiểu nút, giọng, tốc độ, các bước tiền xử lý, chân GPIO | Có |
| `captures/` | Bản lưu mọi ảnh chụp từ camera thật (tên `YYYY-MM-DD_HH-MM-SS.jpg`), để kéo về laptop: chỉ ảnh mới nhất `bash tools/pull_latest.sh` (N ảnh: `bash tools/pull_latest.sh N`); tất cả ảnh chưa có: `rsync -av nam@100.106.20.126:~/prj18-reader/captures/ captures/` | Không |
| `processed_out/` | Ảnh đã qua xử lý (`*_page.png` trang đã cắt, `*_clean.png` ảnh đưa cho OCR, `*_spoken.txt` chữ đã nói) do Pi lưu khi `debug.processed_dir` bật; laptop kéo về và đọc ra loa bằng `python tools/read_processed.py` (xem `docs/quy-trinh-test-text.md`) | Không |
| `show/` | Ảnh ghép 3 bước (ảnh gốc, `_page`, `_clean`) để trình bày, tạo trên laptop bằng `python tools/show_steps.py` | Không |
| `code/` | Code sản phẩm: chụp, làm sạch ảnh, OCR, tách câu, đọc to, xử lý nút. Chạy cả laptop lẫn Pi | Có |
| `deploy/` | Cài sản phẩm lên Pi: script cài đặt, service tự khởi động | Có |
| `eval/` | Script đánh giá: CER/WER, thời gian từng bước, TTFA, SUS | Có |
| `eval/results/` | Kết quả đo, bằng chứng cho các con số trong báo cáo: `pi_<ngày>/` (chính thức, trên Pi), `laptop/`. File nằm ngay trong `eval/results/` là lần đo đang làm dở | Có (trừ file đang đo dở và `ocr_text/`) |
| `tests/` | Kiểm tra tự động `test_*.py`; sau mỗi thay đổi code phải ALL PASS | Có |
| `tools/` | Công cụ chuẩn bị dữ liệu: tạo trang in, đổi tên ảnh, chụp dataset. Không chạy trong sản phẩm | Có |
| `modeling/uml/`, `modeling/systemc/` | Mô hình hoá cho báo cáo: sơ đồ UML (PlantUML) và mô hình SystemC | Có |
| `docs/nhan-xet-ket-qua.md` | Kết quả đo chính thức trên Pi (độ trễ, CER) kèm nhận xét, SystemC so với thực tế | Có |
| `docs/huong-dan-chay.md` | Các lệnh thường dùng: chép code sang Pi, chạy, ghép 3 ảnh, dọn ảnh cũ, đo độ trễ và độ chính xác | Có |
| `docs/` | Tài liệu: yêu cầu chức năng (`spec.md`), roadmap, sơ đồ pipeline, hình và báo cáo cuối kỳ | Có |
| `dataset/source_*.txt`, `ground_truth/`, các file `.csv` | Văn bản gốc, đáp án đúng để tính CER, bảng mô tả trang và ảnh | Có |
| `dataset/pages/`, `en/`, `vi/`, `Raw Image/` | PDF trang in và ảnh chụp | Không (quá nặng) |
| `dataset/unused_zip_source/` | Văn bản nguồn cũ, không dùng | Không |
| `models/` | Giọng Piper đã tải về; tải lại được bằng `python -m piper.download_voices <tên giọng>` | Không (quá nặng, không phải sản phẩm của nhóm) |
| `.venv/` | Môi trường Python | Không |
| `weeks/guides/` | Hướng dẫn và code mẫu từng tuần, viết theo thiết kế nút cũ, chưa chạy thử trên phần cứng | Không |
| `weeks/week1/`, `weeks/week2/` | Bản lưu của tuần 1, 2 (chỉ đọc) | Không |
| `weeks/weekN/` (tuần hiện tại) | Báo cáo tuần, ghi chú, kết quả thử nghiệm nháp | Không |

Quy ước:
- **Tên ảnh dataset điện thoại:** `<lang>_p<trang>_L<ánh sáng>_A<góc>.jpg`, với `L0` = sáng đều, `L1` = sáng lệch một bên, `L2` = tối; góc 0, 10, 20. Ảnh camera thiết bị dùng `LED1` / `LED0` thay cho `L`.
- **`weeks/guides/code/week6_code.zip`** có sẵn code cho nhiều việc còn lại (controller, nút GPIO, sắp thứ tự nhiều cột, tự khởi động, SystemC, script đánh giá). Lấy từng phần vào bản ngoài khi cần và sửa theo thiết kế mới; khi khác nhau, **thiết kế ở mục 1.1 và 1.4 là bản đúng**.

## 3. Luật cơ bản

**Nguyên tắc làm việc**
- **Thiết kế trước, code sau.** Hành vi sản phẩm (nút, phiên, píp, bảng lỗi) lấy theo mục 1.1 và 1.4. Muốn đổi hành vi thì sửa `CLAUDE.md`, `docs/roadmap.md`, `docs/spec.md` trước, rồi mới sửa code.
- **Một code chạy cả laptop lẫn Pi.** Chỉ `camera_source` và `input` trong config khác nhau. Chế độ laptop (ảnh file / webcam + bàn phím) phải luôn chạy được, vì lúc bảo vệ mỗi người chạy code trên máy mình.
- **Đo trước khi sửa.** Mọi thay đổi tiền xử lý, OCR, TTS phải có số trước/sau. Độ trễ của sản phẩm phải đo trên Pi.
- **Mọi việc đều để lại bằng chứng cho báo cáo:** file kết quả, log, ảnh, sơ đồ, lịch sử commit.
- **Xong một việc thì cập nhật `docs/tien-do.md`** (trạng thái, kết quả, việc tiếp theo).

**Chạy code**
- Luôn chạy từ **thư mục gốc** (`cd ~/prj18-reader`): sản phẩm `python code/main.py`; kiểm tra hành vi nút `python tests/test_controller.py`; đo CER `python eval/eval_accuracy.py`. Đường dẫn trong `config.yaml` tính từ thư mục gốc: `models/`, `dataset/`.
- Dùng `.venv` ở thư mục gốc. Gói mới thì thêm vào `requirements.txt`, không cài lẻ.
- Laptop dùng Ubuntu, Python 3.14. Trên Pi, OpenCV, numpy và Picamera2 lấy từ `apt`, và venv được tạo với `--system-site-packages`.

**Sửa code**
- **Code chỉ sửa ở bản ngoài** (`code/`, `tests/`, `eval/`, `tools/`, `modeling/`, `deploy/`, `config.yaml`). Không chép code vào `weeks/`.
- **Không sửa `weeks/week1`, `weeks/week2`, `weeks/guides`** (bản lưu). Thư mục của tuần hiện tại trong `weeks/` chỉ chứa báo cáo tuần, ghi chú và kết quả thử nghiệm nháp.
- **Git:** commit thường xuyên; cuối mỗi tuần đánh tag `weekN`; bản nộp cuối kỳ tag `v1.0`.
- Mỗi bước pipeline là **một hàm riêng** (`code/pipeline.py`): `find_page()` → `sharpness()` → `clean_page()` (trang nằm ngang: xếp các cột thành một cột dài) → `read_head()` (nói sớm; không được thì `read_upright()`) → `read_text()` (OCR + thứ tự đọc) → `to_sentences()`. `controller.py` chạy từng bước, xoay trang 90° trước khi làm sạch nếu chữ chạy dọc, kiểm tra lỗi theo bảng ở mục 1.4a và dừng/tạm dừng giữa hai bước. Nút được xử lý ở `Controller.handle()`.
- **Thứ tự đọc nằm hết trong `code/layout.py`** (6 phần, bảng tóm tắt ở đầu file).
- **Không để tổng số luồng nhiều hơn số lõi CPU** khi chạy Tesseract cạnh việc khác (`ocr.spare_cores()`, E23). Không gửi ảnh cho Tesseract bằng `communicate(input=...)` có timeout (E22). Thử code bằng cả **Python 3.11** (bản trên Pi).
- **Bộ tìm trang** (`preprocess.py`) chọn bằng `preprocess.page_finder` trong `config.yaml`: `v3` (= `v2` + sửa góc trang tìm lệch, đang thử từ 23/12/2026, E16), `v2` (đang thử từ 18/12/2026) hoặc `v1` (bản cũ, giữ nguyên để quay lại). Sau mỗi thay đổi ở `preprocess.py`: chạy `python tests/test_page_finder.py` (phải ra ALL PASS); đo trước/sau trên ảnh thật bằng `python eval/compare_page_finder.py`.
- **Bước `shear`** (`preprocess.py`, sau `deskew`; đang thử từ 18/12/2026): kéo thẳng chữ nghiêng không đều (góc đổi theo chiều cao trang). Tự đo góc 8 dải ngang, không dùng Tesseract; chỉ sửa khi đo đáng tin và góc đổi ≥ 0,3°, nếu không thì giữ ảnh nguyên (không có lỗi mới). Bật/tắt bằng cách thêm/bỏ `shear` trong `preprocess.steps`. Sau mỗi thay đổi ở đây: chạy `python tests/test_shear.py` (ALL PASS) và đo bằng `python eval/compare_shear.py`. Lý do, số đo, tiêu chí giữ/bỏ: `docs/nhat-ky-loi.md` (E9, mục 8).
- **Đọc bảng** (`code/layout.py` phần 4, gọi từ `ocr.page_text()` khi `table.enabled: true`; từ 22/12/2026): trang không có bảng phải cho đúng chữ như khi tắt. Sau mỗi thay đổi ở `layout.py` hoặc `ocr.py`: chạy `python tests/test_table.py` (ALL PASS) và đo bằng `python eval/eval_tables.py`. Thiết kế: mục 1.4c, việc 4; lý do và số đo: `docs/nhat-ky-loi.md` (E15, mục 14).
- **Đọc sớm** (từ 29/12/2026; `early:` trong `config.yaml`): `read_head()` đọc 35% đầu trang và phát ngay, `read_text()` đọc cả trang trong lúc loa đang nói, `textproc.rest_after()` nối hai phần, `Player.extend()` thêm câu. Khi không chắc chắn (có bảng ở đầu, ít chữ, chữ kém rõ) thì đọc cả trang rồi mới nói như cũ. Sau mỗi thay đổi: chạy `python tests/test_early.py` (ALL PASS).
- **Chụp nhanh** (`picamera.fast_photo`): từ trang thứ hai dùng lại độ phơi sáng của trang đọc tốt gần nhất thay cho 2 s chờ đèn; kiểm tra bằng `tests/test_led.py`.
- **Camera giữ cố định ở độ cao hiện tại** (chốt 29/12/2026): chỉ yêu cầu đọc trang đặt xuôi, ngược và hơi chéo.
- **A5, A4 in ngang** (từ 29/12/2026): đọc được ở 4 hướng; `orient.on_its_side()` xoay trang 90° trước khi làm sạch, xuôi hay ngược thì biết từ độ tin cậy của phần đầu trang. A4 in ngang phải đặt tờ giấy dọc (khung hình rộng khoảng 28,7 cm). Sau mỗi thay đổi: `tests/test_orient.py`, `tests/test_early.py`.
- **Sách mở, trang nằm ngang nhiều cột** (`layout.unroll()`, bật/tắt bằng `layout.unroll`; từ 29/12/2026): `clean_page()` trả về ảnh đã xếp thành một cột dài, nên `_clean.png` của trang ngang là dải dài. Trang dọc không đi qua bước này và phải cho đúng chữ như khi tắt. Sau mỗi thay đổi: `tests/test_layout.py`, `tests/test_table.py`, `eval/eval_layouts.py`.
- **Danh sách, đáp án, mục lục, biểu mẫu** (`layout.split_items()`, `layout.close_leaders()`, bật/tắt bằng `layout.lists`; từ 28/12/2026): đoạn văn thường phải cho đúng chữ như khi tắt. Sau mỗi thay đổi: chạy `python tests/test_layout.py` (ALL PASS) và `python eval/eval_layouts.py`. Danh sách kiểu trang và việc còn lại: `docs/giai-doan-2.md` mục E.
- **Bảng không kẻ dòng, hoá đơn, công văn** (`code/layout.py` phần 3, bật/tắt bằng `layout.aligned`) và **giấy khổ khác A4** (`preprocess.find_other_paper()`): sau mỗi thay đổi chạy `python tests/test_aligned.py` (ALL PASS) và `python eval/eval_layouts.py`; trang A4 chữ thường phải cho đúng chữ như khi tắt.
- Sau mỗi thay đổi ở `controller.py`, `player.py`, `pipeline.py`: chạy `python tests/test_controller.py`, phải ra ALL PASS.
- Tham số theo ngôn ngữ (gói OCR, giọng Piper), camera và kiểu nút **khai báo trong `config.yaml`**, không viết cứng trong code: `camera_source: file | webcam | picamera`, `input: keyboard | gpio`.
- Pi 5 **không dùng `RPi.GPIO`**. Phải dùng `gpiozero` (backend `lgpio`).
- Mọi code tạo nút/LED/đèn bằng gpiozero phải lấy pin factory từ `code/gpio_chip.py` (`gpio_chip.pin_factory(cfg)`), không dùng factory mặc định: trên Pi của nhóm, chip của header là `/dev/gpiochip15` (`pinctrl-rp1`) và bản gpiozero của Raspberry Pi chỉ mở chip 4 hoặc 0 (`docs/nhat-ky-loi.md` E13). Chân GPIO (5 nút, `light`) và `gpio.chip` khai báo trong mục `gpio:` của `config.yaml`. Sau mỗi thay đổi ở `input_gpio.py`, `gpio_chip.py`: chạy `python tests/test_gpio.py` (ALL PASS).
- **Đèn chiếu sáng** (`code/led.py`, gọi trong `Camera.grab()`): bật trước khi lấy nét, tắt ngay sau khi chụp, kể cả khi camera lỗi. Cấu hình ở mục `led:` của `config.yaml`; `led.enabled: auto` = chỉ dùng với `picamera`. Đèn hỏng thì chỉ ghi lỗi hệ thống, vẫn chụp. Sau mỗi thay đổi ở `led.py`, `capture.py`: chạy `python tests/test_led.py` (ALL PASS).
- Camera Module 3 chỉ chạy với thư viện **Picamera2** bản mới. Chụp ở độ phân giải đầy đủ 4608 × 2592; **không bật chế độ HDR** khi chụp trang, vì HDR chỉ cho ảnh tối đa 3 MP.
- Toàn bộ xử lý phải **offline**: không gọi API hay dịch vụ cloud nào.
- Với tiếng Việt, chuẩn hoá Unicode **NFC** trước khi so sánh hoặc đọc.

**Dữ liệu và kết quả**
- **Không sửa `dataset/ground_truth/` và `dataset/pages/`.** Đây là chuẩn để tính CER.
- **Không bịa số liệu.** Mọi con số trong báo cáo (CER, WER, TTFA, RTF, nhiệt độ) phải lấy từ file kết quả đo thật trong `eval/results/`. Các con số trong `weeks/guides/` chỉ là ví dụ.
- Không đưa lên Git: `.venv/`, `models/`, `captures/`, `processed_out/`, ảnh `*.jpg`, `*.wav`, `eval/results/ocr_text/` (xem `.gitignore`).
- Không xoá file khi chưa hỏi người dùng.

**Raspberry Pi**
- SSH: `ssh nam@100.106.20.126`. Pi: Python 3.11, Tesseract 5.3.0.
- Trên Pi, `~/prj18-reader` là **bản clone từ GitHub**: chỉ cập nhật bằng `git pull`, không sửa code trên Pi (sửa trên laptop, push, rồi pull). Bản cũ trước 16/12 để ở `~/prj18-reader-old` (của người dùng, không xoá).
- Cài đặt / cài lại trên Pi: `bash deploy/install.sh`. Chạy: `bash deploy/run_pi.sh` (mọi lệnh thường dùng: `docs/huong-dan-chay.md`); khi chưa có loa thêm `--set audio.fake=true` (vẫn chạy và đo thời gian, chỉ không phát tiếng). `run_pi.sh` dùng 5 nút thật; muốn dùng phím thì thêm `--set input=keyboard`.
- Các thư mục khác trong home của Pi (`dataset`, `docs`, `models`, `week1`...) là của người dùng, không động vào.
- Phần cứng (camera, nút GPIO, loa, LED) chỉ kiểm tra được trên Pi thật. Nói rõ phần nào mới chạy trên laptop, phần nào đã chạy trên Pi.

**Giao tiếp**
- Trả lời bằng tiếng Việt. Giải thích từ cơ bản, ngôn ngữ đơn giản, mỗi lần một ý. Với phần xử lý tín hiệu, giải thích trực giác toán trước rồi mới đến code.
- Khi gặp lỗi, chép nguyên thông báo lỗi rồi mới đề xuất cách sửa.

## 4. Hiện trạng

**Bảng tiến độ 12 việc, danh sách thiết bị và việc tiếp theo: `docs/tien-do.md`** (nguồn chính; cập nhật ở đó mỗi khi xong một việc, có thêm thiết bị hoặc đổi kế hoạch, và ghi vào mục "Lịch sử cập nhật" của file đó).

Tóm tắt (29/12/2026):
- Sản phẩm theo đề đã chạy trọn vẹn trên Pi. Cách chạy chính thức: **Pi làm hết**; laptop chỉ để sửa code và thử nhanh.
- **Đang làm giai đoạn 2** (từ 28/12/2026): `docs/giai-doan-2.md`. Việc tiếp theo: chụp giấy thật nhiều loại, đo trên Pi.
- **Số đo chính thức mới nhất** (Pi, 29/12, 60 lần chụp A4 đặt thẳng): CER Anh 0,07%, Việt 0,14%; bấm đến khi nghe trung bình 4,04 s, chậm nhất 5,85 s. Chi tiết: `docs/nhan-xet-ket-qua.md`.
- **Báo cáo cuối kỳ đã chốt bản cuối (24/12), không sửa.**

Ghi chú:
- **Laptop là bản mới nhất** (code sửa trên laptop, Pi chỉ `git pull`).
- **Bộ tìm trang:** đang dùng `v3`; đặt `preprocess.page_finder: v1` hoặc `v2` để quay lại bản cũ. Lý do, số đo: `docs/nhat-ky-loi.md` (E2, E5, E16, mục 7).
- **Lỗi 3 "Ảnh bị mờ" đang tắt** (`capture.blur_threshold: 0`), chưa chọn ngưỡng.
- **Trang bị cắt mất một góc nhỏ** vẫn có thể đọc thiếu chữ mà không báo lỗi. Đã thử hai cách phát hiện và bỏ vì loại nhầm ảnh tốt (`docs/giai-doan-2.md` B5).
- **Dataset điện thoại:** trang thẳng chụp ở 20–25 cm, trang nghiêng ở 30–35 cm, nên ảnh hưởng của góc nghiêng và của khoảng cách bị trộn.
