# Máy đọc trang in cho người khiếm thị
Dataset: https://drive.google.com/drive/folders/1Ge-tdzY-5dEiDF-HlsOI_ywmMeAgZ6An?usp=drive_link

*Camera-Based Reader for the Visually Impaired*, đề #18, môn Hệ thống nhúng đa phương tiện, HUST, học kỳ 20261.
Nhóm: Nguyễn Thị Thu Hà (20233848), Bùi Thanh Thảo (20233876).

Đặt trang giấy dưới camera, bấm một nút, thiết bị đọc to nội dung trang. Đọc được tiếng Anh và tiếng Việt, tự nhận ngôn ngữ. Mọi xử lý chạy trên Raspberry Pi 5, không cần internet.

**Tính năng chính**

- Bắt đầu nói sau khoảng 4 giây: đọc phần đầu trang trong lúc còn nhận dạng phần sau.
- Trang đặt xuôi, ngược đầu hay nằm ngang đều được, máy tự xoay.
- Đúng thứ tự đọc: 1–3 cột, sách mở 2 trang nhiều cột, danh sách, đáp án A B C D, mục lục, biểu mẫu.
- Bảng đọc theo ô, kèm tên cột ("Monday: 08:00"), cả bảng có kẻ và không kẻ dòng.
- A4, A5 và các khổ giấy khác như hoá đơn, danh thiếp.
- 5 nút bấm, tiếng píp phản hồi, báo lỗi bằng tiếng nói, không cần màn hình.

![Các bước xử lý](docs/pipeline.svg)

## Kết quả đo trên thiết bị (29/12/2026)

10 trang A4 in, đặt thẳng, 60 lần chụp trên Raspberry Pi 5:

| | Tiếng Anh | Tiếng Việt |
|---|---|---|
| Đọc được, nhận đúng ngôn ngữ | 35/35 | 25/25 |
| Ký tự đọc sai (CER) | 0,07 % | 0,14 % |
| Từ lúc bấm đến khi nghe câu đầu, trung bình | 4,10 s | 3,96 s |

Lần đo trước (23/12, dùng trong báo cáo cuối kỳ): CER 0,10 % và 0,29 %; 7,49 s và 7,13 s. Chi tiết và giới hạn: [docs/nhan-xet-ket-qua.md](docs/nhan-xet-ket-qua.md).

Các loại giấy khác (bảng, hoá đơn, sách mở...) chưa có số đo chính thức trên thiết bị; mức kiểm tra của từng loại: [docs/tien-do.md](docs/tien-do.md).

**Giới hạn:** cần nền tối và thấy đủ 4 góc giấy; chưa đọc được chữ viết tay, công thức toán và chữ trắng trong mảng nền đen sát mép giấy.

## Phần cứng

Raspberry Pi 5, Camera Module 3 Wide, loa USB, đèn LED qua module MOSFET (GPIO25), 5 nút nối từ GPIO xuống GND:

| Nút | GPIO | Phím trên laptop | Tác dụng |
|---|---|---|---|
| CHỤP | 17 | `c` | Chụp trang mới và đọc |
| TẠM DỪNG | 27 | `p` | Dừng, bấm lần nữa để đọc tiếp |
| LÙI 10 S | 22 | `b` | Nghe lại đoạn vừa đọc |
| TỐC ĐỘ | 23 | `s` | 1.0 → 1.5 → 0.5 → 1.0 |
| ĐỌC LẠI | 24 | `r` | Đọc lại từ đầu trang |

## Cài và chạy trên Raspberry Pi 5

```bash
git clone https://github.com/hanguyne/prj18-reader
cd prj18-reader
bash deploy/install.sh
bash deploy/run_pi.sh
```

Tắt bằng `Ctrl+C`. Cách đặt giấy và các lệnh khác: [docs/huong-dan-chay.md](docs/huong-dan-chay.md).

## Cài và chạy trên laptop (Ubuntu, không cần phần cứng)

```bash
sudo apt install tesseract-ocr tesseract-ocr-eng tesseract-ocr-vie libportaudio2 python3-venv
git clone https://github.com/hanguyne/prj18-reader
cd prj18-reader
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
mkdir -p models && cd models
../.venv/bin/python -m piper.download_voices en_US-lessac-medium vi_VN-vais1000-medium
cd ..
```

Chương trình dùng một ảnh có sẵn thay cho camera. Tải bộ ảnh theo mục dưới, hoặc chỉ định ảnh của bạn:

```bash
.venv/bin/python code/main.py --set language=auto --set image_path=duong/dan/anh.jpg
```

Kiểm tra: chạy từng file trong `tests/`, ví dụ `.venv/bin/python tests/test_controller.py`, phải in `ALL PASS`.

## Dataset photos

The photos are not in Git (about 500 MB). Download them from the release:

```bash
wget https://github.com/hanguyne/prj18-reader/releases/download/dataset-v1/prj18_dataset_photos.zip
unzip prj18_dataset_photos.zip -d dataset/
```

## Cấu trúc thư mục

| Thư mục | Nội dung |
|---|---|
| `code/` | Chương trình chạy trên thiết bị; bắt đầu từ `main.py`, điều khiển ở `controller.py`, thứ tự đọc ở `layout.py` |
| `config.yaml` | Mọi cài đặt |
| `deploy/` | Cài đặt, chạy và tính kết quả đo trên Pi |
| `tests/` | Kiểm tra tự động, không cần phần cứng |
| `eval/` | Chương trình đo độ chính xác và độ trễ; kết quả ở `eval/results/` |
| `modeling/` | UML và mô hình SystemC |
| `dataset/` | Văn bản gốc, đáp án, danh sách ảnh |
| `tools/` | Công cụ phụ: tạo trang in, thử nút, lấy ảnh từ Pi, ghép ảnh |
| `docs/` | Yêu cầu, roadmap, tiến độ, nhật ký lỗi, nhận xét kết quả, [các lệnh thường dùng](docs/huong-dan-chay.md) |
