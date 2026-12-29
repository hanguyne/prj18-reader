# Kết quả đo

| Thư mục | Nội dung |
|---|---|
| `pi_20261223/` | **Kết quả chính thức trên Raspberry Pi 5**: 10 trang, 50 lần chụp bằng camera thiết bị. Nhận xét: `docs/nhan-xet-ket-qua.md` |
| `pi_20261229/` | Đo lại trên Pi sau khi giảm độ trễ: 10 trang, 60 lần chụp. Nhận xét: `docs/nhan-xet-ket-qua.md` mục 8 |
| `laptop/` | Thử nghiệm trên laptop với ảnh điện thoại và trang tạo sẵn: so sánh các bước làm sạch ảnh, thứ tự đọc, đọc bảng, nhận ngôn ngữ |

Trong `pi_20261223/`:

- `device_summary.md`: bảng độ trễ và độ chính xác theo ngôn ngữ, theo trang.
- `device_captures.csv`: từng lần chụp.
- `timings.csv`: thời gian từng bước, chương trình tự ghi khi đo.
- `timings_chon_cau_hinh.csv`: 4 cấu hình thử trước khi chốt, 5 lần chụp mỗi cấu hình, cùng một trang tiếng Anh, chưa lưu ảnh trung gian:

| run_id | Cấu hình | OCR (s) | Bấm đến khi nghe (s) |
|---|---|---|---|
| 20261223-081723 | ảnh 3200, `ocr.threads=0` | 4,37 | 8,54 |
| 20261223-081831 | ảnh 3200, `ocr.threads=1` | 5,76 | 10,00 |
| 20261223-082007 | ảnh 3200, `ocr.threads=1`, `led.wait=auto` | 5,69 | 10,22 |
| 20261223-082752 | ảnh 2400, `first_chunk=80`, `ocr.threads=0` (**đã chọn**) | 3,62 | 7,60 |

File nằm ngay trong `eval/results/` là lần đo đang làm dở, không đưa lên GitHub. Đo xong một đợt thì chép vào thư mục mới tên `pi_<ngày>`.
