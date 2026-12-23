# Quy trình test nhanh: Pi chụp → laptop đọc ảnh đã xử lý ra loa

Dùng khi muốn kiểm tra **từng bước sau khi ảnh đã làm sạch**: OCR → thứ tự đọc → tách câu → giọng đọc, mà không cần loa của Pi.
Đây là công cụ phát triển, không phải một phần của sản phẩm (sản phẩm vẫn đọc ra loa của Pi).

## Quy trình một nhìn

```
 Pi                                                    Laptop
 ───────────────────────────────────────────           ─────────────────────────────────────────────
 bấm CHỤP (phím c)                                     python tools/read_processed.py
   ├─ chụp ảnh   → captures/<giờ>.jpg                    1. rsync kéo processed_out/ từ Pi về
   ├─ tìm trang  → processed_out/<giờ>_page.png          2. OCR Tesseract (ảnh *_clean.png mới nhất)
   └─ làm sạch   → processed_out/<giờ>_clean.png         3. thứ tự đọc + tách câu
                                                         4. giọng Piper → LOA LAPTOP
                                                         5. lưu chữ: processed_out/<giờ>_clean.txt
```

Hai ảnh PNG do Pi lưu:
- `*_page.png`: trang đã cắt khỏi nền và làm phẳng, **chưa** chỉnh nghiêng. Dùng để xem bước tìm trang có đúng không.
- `*_clean.png`: ảnh cuối cùng đưa cho Tesseract (đã chỉnh nghiêng, cân ánh sáng, CLAHE). **Đây là ảnh được đọc.**

## Chuẩn bị (làm một lần)

1. **Pi:** `cd ~/prj18-reader && git pull`. (Code mới: `controller.py`, `config.yaml`.)
2. **Laptop:** có `models/en_US-lessac-medium.onnx` (giọng Piper), đã `pip install -r requirements.txt` trong `.venv`, và cài `rsync` (`sudo apt install rsync`).
3. **Laptop → Pi không hỏi mật khẩu** (quan trọng cho chế độ `--watch`, vì nó kéo file mỗi vài giây):
   `ssh-copy-id nam@100.106.20.126`
4. Kiểm tra địa chỉ Pi trong `config.yaml` mục `dev:` (`pi_host`, `pi_dir`). Mặc định là `nam@100.106.20.126` và `~/prj18-reader/processed_out`.

## Mỗi lần test

**Bước 1. Trên Pi** (qua SSH), chạy sản phẩm như bình thường. Chưa có loa riêng nên tắt âm thanh của Pi:

```
cd ~/prj18-reader && source .venv/bin/activate
python code/main.py --set camera_source=picamera --set audio.fake=true
```

Bấm `c` để chụp. Khi thấy dòng `photo: ...` rồi `N sentences ...` là Pi đã xử lý xong, ảnh PNG đã nằm trong `processed_out/`.
(`debug.processed_dir: processed_out` đã bật sẵn trong `config.yaml`.)

**Bước 2. Trên laptop**, từ thư mục gốc `~/prj18-reader`:

```
python tools/read_processed.py
```

Script kéo ảnh về `processed_out/` của laptop, đọc ảnh `*_clean.png` mới nhất, in chữ nhận được, rồi đọc ra **loa laptop**. Dừng bằng Ctrl+C.

## Cách 2: test từng bước, tiền xử lý trên laptop (4 lệnh)

Dùng khi muốn xem và làm lại từng bước riêng. Pi chỉ chụp ảnh, còn mọi bước sau chạy trên laptop. Tất cả lệnh chạy trên **laptop**, từ `~/prj18-reader` với `.venv` đã bật:

| Bước | Lệnh |
|---|---|
| 1. Chụp 1 ảnh trên Pi (lưu vào `captures/` của Pi) | `ssh nam@100.106.20.126 'cd ~/prj18-reader && source .venv/bin/activate && python code/capture.py --set camera_source=picamera --set capture.rotate=-90'` |
| 2. Kéo **ảnh mới nhất** về `captures/` và mở lên | `bash tools/pull_latest.sh --open` |
| 3. Tiền xử lý (chung cho Anh và Việt) → `processed_out/<tên>_page.png`, `<tên>_clean.png` | `python tools/preprocess_photo.py --open` |
| 4. Đọc ảnh `clean` mới nhất ra loa laptop, **tự chọn ngôn ngữ** | `python tools/read_processed.py --no-pull` |

Bước 3 dùng đúng các bước tiền xử lý trong `config.yaml` (`preprocess.steps`), giống bước 2-3 trên thiết bị. Bước 4 mặc định chạy `--lang auto`: OCR bằng `vie+eng`, đoán ngôn ngữ của trang (`code/langid.py`), rồi đọc bằng giọng Anh hoặc giọng Việt tương ứng. Muốn cố định ngôn ngữ thì thêm `--lang en` hoặc `--lang vi`.

## Các cách chạy hay dùng

| Muốn | Lệnh |
|---|---|
| Đọc ảnh mới nhất (kéo từ Pi trước) | `python tools/read_processed.py` |
| **Tự động**: Pi chụp xong là laptop đọc | `python tools/read_processed.py --watch` |
| Không kéo từ Pi, dùng file đã có | `python tools/read_processed.py --no-pull` |
| Chỉ xem chữ OCR, không phát tiếng | `python tools/read_processed.py --no-audio` |
| Đọc tất cả ảnh, cũ trước | `python tools/read_processed.py --all` |
| Đọc một ảnh cụ thể | `python tools/read_processed.py processed_out/<tên>_clean.png` |
| Kiểm tra bước tìm trang | `python tools/read_processed.py --kind page` |
| Tính CER so với đáp án | `python tools/read_processed.py --truth dataset/ground_truth/en_p03.txt` |
| Đổi tốc độ đọc | `python tools/read_processed.py --speed 1.25` |
| Cố định ngôn ngữ (mặc định là `auto`: tự chọn giọng Anh/Việt theo từng trang) | `python tools/read_processed.py --lang vi` |
| Thử cấu hình OCR khác | `python tools/read_processed.py --set ocr.psm=6 --set layout.method=xycut` |

Trong `--watch`, các ảnh đã có lúc khởi động bị bỏ qua (thêm `--all` nếu muốn đọc cả chúng). Cấu hình OCR (`--set ocr...`) áp dụng cho cả lần chạy script; muốn thử cấu hình khác thì chạy lại lệnh. Phần làm sạch ảnh thì không đổi được ở laptop, vì ảnh `clean` đã xử lý xong ở Pi.

## Mỗi lần chạy script in ra gì

- Số đo ảnh (ví dụ `2268x3200`), toàn bộ chữ OCR, số câu, số cột, thời gian OCR.
- `sound starts after ... s`: thời gian từ lúc đưa câu cho giọng đến lúc có tiếng (chỉ phần giọng Piper trên laptop, **không phải TTFA của Pi**).
- Nếu có `--truth`: CER (%).
- File `<tên>_clean.txt` cạnh ảnh để so sánh sau.
- Nếu không có câu nào: đây chính là lỗi 4 trên thiết bị ("Không tìm thấy chữ trên trang.").

## Khi có lỗi

| Thấy | Nguyên nhân hay gặp | Cách xử lý |
|---|---|---|
| `rsync not found` | Laptop chưa cài rsync | `sudo apt install rsync`, hoặc dùng `--no-pull` |
| `pull ... failed (rsync code 255)` | Pi tắt, sai địa chỉ, hoặc SSH chưa dùng khoá | `ssh nam@100.106.20.126` thử tay; làm lại bước `ssh-copy-id`; sửa `dev.pi_host` |
| `No *_clean.png in processed_out` | Pi chưa chụp, hoặc chưa `git pull` bản mới | Bấm `c` trên Pi; kiểm tra `ls ~/prj18-reader/processed_out` |
| `No laptop speaker found` | Laptop không có thiết bị âm thanh ra | Kiểm tra loa/tai nghe của laptop; script vẫn in chữ OCR |
| `Voice not found: models/...onnx` | Laptop chưa có giọng Piper | `cd models && python -m piper.download_voices en_US-lessac-medium` |
| Chữ OCR rác hoặc rỗng | Ảnh sai chiều, trang bị cắt, hoặc ảnh mờ | Mở `*_page.png` và `*_clean.png` xem trước; đây là dấu hiệu cần chỉnh giá đỡ hoặc `capture.rotate` |

## Lưu ý quan trọng khi đo TTFA

Việc lưu ảnh (`debug.photo_dir` và `debug.processed_dir`) chạy ngầm nhưng **vẫn dùng một nhân CPU** của Pi, nên có thể làm OCR chậm đi một chút.
- Khi chỉ test nhanh bằng quy trình này: để nguyên.
- Khi **đo chính thức** (Việc 6 và Việc 9 trong `docs/cong-viec-con-lai.md`): tắt cả hai bằng `--set debug.processed_dir= --set debug.photo_dir=`. Với phép đo "trước/sau" của Việc 6, giữ **cùng một cách bật/tắt** cho mọi lần đo để so sánh công bằng.

## Đã kiểm tra những gì

- **Đã chạy được (sandbox, không có Pi, giọng và loa giả):** `python tests/test_read_processed.py` → ALL PASS: Controller ghi `_page.png` và `_clean.png`, không để lại file ghi dở; không ghi gì khi `processed_dir` rỗng; script đọc PNG, OCR, tính CER, lưu `.txt`, đưa câu vào Player; `pull` khi không có Pi không làm chương trình văng. `python tests/test_controller.py` vẫn ALL PASS sau khi sửa `controller.py`.
- **Chưa kiểm tra (cần máy thật của bạn):** kéo file thật từ Pi bằng rsync/ssh; giọng Piper thật; loa thật của laptop. Hãy chạy `python tools/read_processed.py` lần đầu và báo kết quả.
