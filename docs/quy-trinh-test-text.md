# Quy trình test nhanh: Pi chụp → laptop đọc ảnh đã xử lý ra loa

Dùng khi muốn kiểm tra **từng bước sau khi ảnh đã làm sạch**: OCR → thứ tự đọc → tách câu → giọng đọc, mà không cần loa của Pi.
Đây là công cụ phát triển, không phải một phần của sản phẩm (sản phẩm vẫn đọc ra loa của Pi).

Từ 29/12 Pi còn lưu `processed_out/<giờ>_spoken.txt`: chữ máy đã nói ra, theo đúng thứ tự. Với trang nằm ngang, `_clean.png` là một dải dài vì các cột đã được xếp nối tiếp.

## Quy trình một nhìn

```
 Pi                                                    Laptop
 ───────────────────────────────────────────           ─────────────────────────────────────────────
 bấm nút CHỤP                                          .venv/bin/python tools/read_processed.py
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

1. **Pi:** `cd ~/prj18-reader && git pull origin main`.
2. **Laptop:** có `models/en_US-lessac-medium.onnx` (giọng Piper), đã `pip install -r requirements.txt` trong `.venv`, và cài `rsync` (`sudo apt install rsync`).
3. **Laptop → Pi không hỏi mật khẩu** (quan trọng cho chế độ `--watch`, vì nó kéo file mỗi vài giây):
   `ssh-copy-id nam@100.106.20.126`
4. Kiểm tra địa chỉ Pi trong `config.yaml` mục `dev:` (`pi_host`, `pi_dir`). Mặc định là `nam@100.106.20.126` và `~/prj18-reader/processed_out`.

## Mỗi lần test

**Bước 1. Trên Pi** (qua SSH), chạy sản phẩm như bình thường. Muốn Pi im lặng để nghe loa laptop thì thêm `--set audio.fake=true`:

```
cd ~/prj18-reader
bash deploy/run_pi.sh --set audio.fake=true
```

Bấm nút CHỤP. Khi thấy dòng `photo: ...` rồi `N sentences ...` là Pi đã xử lý xong. Ảnh PNG được ghi vào `processed_out/` sau khi câu đầu bắt đầu phát, nên chờ thêm vài giây.

**Bước 2. Trên laptop**, từ thư mục code `~/Documents/prj18/prj18-reader`:

```
.venv/bin/python tools/read_processed.py
```

Script kéo ảnh về `processed_out/` của laptop, đọc ảnh `*_clean.png` mới nhất, in chữ nhận được, rồi đọc ra **loa laptop**. Dừng bằng Ctrl+C.

## Cách 2: test từng bước, tiền xử lý trên laptop (4 lệnh)

Dùng khi muốn xem và làm lại từng bước riêng. Pi chỉ chụp ảnh, còn mọi bước sau chạy trên laptop. Tất cả lệnh chạy trên **laptop**, từ `~/Documents/prj18/prj18-reader`:

| Bước | Lệnh |
|---|---|
| 1. Chụp 1 ảnh trên Pi (lưu vào `captures/` của Pi) | `ssh nam@100.106.20.126 'cd ~/prj18-reader && .venv/bin/python code/capture.py --set camera_source=picamera --set capture.rotate=270'` |
| 2. Kéo **ảnh mới nhất** về `captures/` và mở lên | `bash tools/pull_latest.sh --open` |
| 3. Tiền xử lý (chung cho Anh và Việt) → `processed_out/<tên>_page.png`, `<tên>_clean.png` | `.venv/bin/python tools/preprocess_photo.py --open` |
| 4. Đọc ảnh `clean` mới nhất ra loa laptop, **tự chọn ngôn ngữ** | `.venv/bin/python tools/read_processed.py --no-pull` |

Bước 3 dùng đúng các bước tiền xử lý trong `config.yaml` (`preprocess.steps`), giống bước 2-3 trên thiết bị. Bước 4 mặc định chạy `--lang auto`: OCR bằng `vie+eng`, đoán ngôn ngữ của trang (`code/langid.py`), rồi đọc bằng giọng Anh hoặc giọng Việt tương ứng. Muốn cố định ngôn ngữ thì thêm `--lang en` hoặc `--lang vi`.

## Các cách chạy hay dùng

| Muốn | Lệnh |
|---|---|
| Đọc ảnh mới nhất (kéo từ Pi trước) | `.venv/bin/python tools/read_processed.py` |
| **Tự động**: Pi chụp xong là laptop đọc | `.venv/bin/python tools/read_processed.py --watch` |
| Không kéo từ Pi, dùng file đã có | `.venv/bin/python tools/read_processed.py --no-pull` |
| Chỉ xem chữ OCR, không phát tiếng | `.venv/bin/python tools/read_processed.py --no-audio` |
| Đọc tất cả ảnh, cũ trước | `.venv/bin/python tools/read_processed.py --all` |
| Đọc một ảnh cụ thể | `.venv/bin/python tools/read_processed.py processed_out/<tên>_clean.png` |
| Kiểm tra bước tìm trang | `.venv/bin/python tools/read_processed.py --kind page` |
| Tính CER so với đáp án | `.venv/bin/python tools/read_processed.py --truth dataset/ground_truth/en_p03.txt` |
| Đổi tốc độ đọc | `.venv/bin/python tools/read_processed.py --speed 1.5` |
| Cố định ngôn ngữ (mặc định là `auto`: tự chọn giọng Anh/Việt theo từng trang) | `.venv/bin/python tools/read_processed.py --lang vi` |
| Thử cấu hình OCR khác | `.venv/bin/python tools/read_processed.py --set ocr.psm=6 --set layout.method=xycut` |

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
| `No *_clean.png in processed_out` | Pi chưa chụp, hoặc chưa `git pull` bản mới | Bấm CHỤP trên Pi; kiểm tra `ls ~/prj18-reader/processed_out` |
| `No laptop speaker found` | Laptop không có thiết bị âm thanh ra | Kiểm tra loa/tai nghe của laptop; script vẫn in chữ OCR |
| `Voice not found: models/...onnx` | Laptop chưa có giọng Piper | `cd models && ../.venv/bin/python -m piper.download_voices en_US-lessac-medium` |
| Chữ OCR rác hoặc rỗng | Ảnh sai chiều, trang bị cắt, hoặc ảnh mờ | Mở `*_page.png` và `*_clean.png` xem trước; đây là dấu hiệu cần chỉnh giá đỡ hoặc `capture.rotate` |

## Khi đo chính thức

Không dùng quy trình này. Đo độ trễ và độ chính xác theo mục 6 của [huong-dan-chay.md](huong-dan-chay.md). Để nguyên việc lưu ảnh khi đo: ảnh `_page`, `_clean` chỉ được ghi sau khi câu đầu đã phát nên không làm tăng thời gian chờ, và `deploy/eval_pi.sh` cần ảnh `_clean` để tính độ chính xác.
