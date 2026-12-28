# Máy đọc trang in cho người khiếm thị
Dataset: https://drive.google.com/drive/folders/1Ge-tdzY-5dEiDF-HlsOI_ywmMeAgZ6An?usp=drive_link

*Camera-Based Reader for the Visually Impaired*, đề #18, môn Hệ thống nhúng đa phương tiện, HUST, học kỳ 20261.
Nhóm: Nguyễn Thị Thu Hà (20233848), Bùi Thanh Thảo (20233876).

Đặt trang giấy dưới camera, bấm một nút, thiết bị đọc to nội dung trang. Đọc được tiếng Anh và tiếng Việt, tự nhận ngôn ngữ. Mọi xử lý chạy trên Raspberry Pi 5, không cần internet.

![Các bước xử lý](docs/pipeline.svg)

## Kết quả đo trên thiết bị (23/12/2026)

10 trang in đặt thẳng, 50 lần chụp trên Raspberry Pi 5:

| | Tiếng Anh | Tiếng Việt |
|---|---|---|
| Đọc được, nhận đúng ngôn ngữ | 25/25 | 25/25 |
| Ký tự đọc sai (CER) | 0,10 % | 0,29 % |
| Từ lúc bấm đến khi nghe câu đầu, trung bình | 7,49 s | 7,13 s |

Chi tiết và giới hạn của lần đo: [docs/nhan-xet-ket-qua.md](docs/nhan-xet-ket-qua.md).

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

Tự chạy mỗi khi cắm điện, không cần mạng: `bash deploy/autostart.sh on` (chờ 1 tiếng píp là dùng được).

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
| `code/` | Chương trình chạy trên thiết bị; bắt đầu từ `main.py`, điều khiển ở `controller.py` |
| `config.yaml` | Mọi cài đặt |
| `deploy/` | Cài đặt, chạy và tính kết quả đo trên Pi |
| `tests/` | Kiểm tra tự động, không cần phần cứng |
| `eval/` | Chương trình đo độ chính xác và độ trễ; kết quả ở `eval/results/` |
| `modeling/` | UML và mô hình SystemC |
| `dataset/` | Văn bản gốc, đáp án, danh sách ảnh |
| `tools/` | Công cụ phụ: tạo trang in, thử nút, lấy ảnh từ Pi, ghép ảnh |
| `docs/` | Yêu cầu, roadmap, tiến độ, nhật ký lỗi, nhận xét kết quả, [các lệnh thường dùng](docs/huong-dan-chay.md) |
