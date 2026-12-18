## Buoc 1: tai va giao tiep buoc dau
sudo apt install picocom
sudo usermod -aG dialout $USER     # cho phép dùng cổng serial không cần sudo
# đăng xuất rồi đăng nhập lại để quyền có hiệu lực
picocom -b 115200 /dev/ttyUSB0     # Debug Probe thì thường là /dev/ttyACM0

khi gapwj permission denied:
newgrp dialout
picocom -b 115200 /dev/ttyUSB0


## Ket noi mang
sudo nmtui - co giao dien

## giao dien thao tac voi pi thong qua ssh
tailscale: tao mang LAN ao cho phep ket noi voi pi ma khong can ket noi vao 1 mang chung
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up

ssh nam@100.106.20.126
password: 1

### TMUX: quan ly phien lam viec terminal
• Bắt đầu session mới (mặc định): Gõ tmux
• Bắt đầu session có tên riêng: tmux new -s ten_session
• Danh sách các session đang chạy: tmux ls
• Vào lại (attach) một session có sẵn: tmux a -t ten_session
• Tắt/Xóa một session: tmux kill-session -t ten_session


# su dung chuot trong tmux vinh vien
nano ~/.tmux.conf
set -g mouse on

#Từ giờ trở đi, mỗi lần mở Terminal để làm tuần 2, bạn chạy dòng này trước:
bash
cd ~/prj18-reader && source .venv/bin/activate && cd week2

---
# TỔNG HỢP LỆNH QUAN TRỌNG (cập nhật 18/12/2026)
Code giờ nằm ở thư mục gốc (code/, tools/, eval/), không còn trong week2.
Ký hiệu: [LAPTOP] = chạy trong Terminal của laptop. [PI] = chạy trong phiên SSH vào Pi.

## 0. Mở phiên làm việc
[LAPTOP]
```bash
cd ~/prj18-reader && source .venv/bin/activate
```
[LAPTOP] vào Pi, rồi [PI] bật môi trường:
```bash
ssh nam@100.106.20.126
cd ~/prj18-reader && source .venv/bin/activate
```
Chỉ làm 1 lần để SSH/rsync không hỏi mật khẩu nữa [LAPTOP]:
```bash
ssh-copy-id nam@100.106.20.126
```

## 1. Đồng bộ code: laptop -> GitHub -> Pi
Bản trên laptop là bản mới nhất. Sửa code trên laptop, KHÔNG sửa trên Pi.
[LAPTOP]
```bash
cd ~/prj18-reader && git add -A && git commit -m "mo ta thay doi" && git push
```
[PI]
```bash
cd ~/prj18-reader && git pull
```
Lưu ý: trên Pi KHÔNG chạy lại `pip install -r requirements.txt` (sẽ cài lại numpy 2). Cần gói nào thì cài riêng gói đó.

## 2. Kiểm tra camera và xem video trực tiếp để căn góc
[PI] Pi có nhận camera không (phải thấy imx708):
```bash
rpicam-hello --list-cameras
```
Xem video trực tiếp trên laptop. Cách 1, một lệnh duy nhất [LAPTOP]:
```bash
ssh nam@100.106.20.126 "rpicam-vid -t 0 -n --mode 2304:1296:10:P --width 1280 --height 720 --framerate 15 --autofocus-mode continuous --codec libav --libav-format h264 --inline -o -" | ffplay -fflags nobuffer -flags low_delay -framedrop -f h264 -
```
Cách 2, hai terminal (đã ghi ở trên): Terminal 1 chạy `rpicam-vid ... -o "tcp://0.0.0.0:8888?listen=1"`, Terminal 2 chạy `ffplay ... tcp://100.106.20.126:8888`.
Căn xong: đóng cửa sổ ffplay (phím q) để trả camera, rồi mới chụp.

## 3. Chụp ảnh (camera gắn xoay 90 độ -> luôn thêm `--set capture.rotate=90`)
`config.yaml` đang để `capture.rotate: 0`, nên phải thêm cờ này mỗi lần chụp trên Pi.
Ảnh được lưu SAU KHI xoay vào `~/prj18-reader/captures/<ngày>_<giờ>.jpg`.

a) Chỉ chụp 1 tấm (không OCR) [PI]:
```bash
python code/capture.py --set camera_source=picamera --set capture.rotate=90
```
Màn hình in `picamera: 4608x2592 in ... s` và `kept: .../captures/...jpg`.

b) Chạy cả sản phẩm: chụp -> xử lý -> đọc [PI]:
```bash
python code/main.py --set camera_source=picamera --set audio.fake=true --set capture.rotate=90
```
Phím: c = CHỤP, p = TẠM DỪNG, r = ĐỌC LẠI, s = TỐC ĐỘ, q = thoát.
- `audio.fake=true`: Pi không phát tiếng (chưa có loa). Có loa rồi thì bỏ cờ này.
- Chụp xong thấy `photo: ...` rồi `N sentences ...` là Pi đã xử lý xong.
- Mỗi lần chụp, Pi lưu thêm 2 ảnh trong `processed_out/`: `<giờ>_page.png` (trang đã cắt) và `<giờ>_clean.png` (ảnh đưa vào Tesseract).
- Khi đã nối nút thật: thêm `--set input=gpio`.

[PI] Xem các file vừa tạo:
```bash
ls ~/prj18-reader/captures ~/prj18-reader/processed_out
```

## 4. Kéo ảnh từ Pi về laptop
[LAPTOP], đứng ở thư mục gốc, KHÔNG chạy trong phiên SSH:
```bash
cd ~/prj18-reader
rsync -av nam@100.106.20.126:~/prj18-reader/captures/ captures/
rsync -av nam@100.106.20.126:~/prj18-reader/processed_out/ processed_out/
```
rsync chỉ chép ảnh mới, chạy lại bao nhiêu lần cũng được. Không có rsync thì: `sudo apt install rsync`, hoặc
```bash
scp -r nam@100.106.20.126:~/prj18-reader/captures .
```
Mở xem ảnh: `xdg-open captures/<tên ảnh>.jpg`

## 5. Đọc ảnh đã xử lý ra loa laptop
[LAPTOP] (lệnh này tự kéo `processed_out/` từ Pi về, OCR ảnh `_clean.png` mới nhất, in chữ, đọc ra loa laptop, lưu `<tên>_clean.txt`):
```bash
python tools/read_processed.py
```
| Muốn | Lệnh |
|---|---|
| Tự động: Pi chụp xong là laptop đọc | `python tools/read_processed.py --watch` |
| Không kéo từ Pi, dùng file đã có | `python tools/read_processed.py --no-pull` |
| Chỉ xem chữ OCR, không phát tiếng | `python tools/read_processed.py --no-audio` |
| Đọc một ảnh cụ thể | `python tools/read_processed.py processed_out/<tên>_clean.png` |
| Xem bước tìm trang | `python tools/read_processed.py --kind page` |
| Tính CER so với đáp án | `python tools/read_processed.py --truth dataset/ground_truth/en_p03.txt` |
| Đổi tốc độ đọc | `python tools/read_processed.py --speed 1.25` |
| Thử cấu hình OCR khác | `python tools/read_processed.py --set ocr.psm=6` |
Chi tiết: `docs/quy-trinh-test-text.md`.

## 6. Đo TTFA trên Pi (tắt lưu ảnh để đo cho đúng)
[PI]
```bash
python code/main.py --set camera_source=picamera --set capture.rotate=90 --set audio.fake=true --set debug.processed_dir= --set debug.photo_dir= --bench 10
vcgencmd measure_temp; vcgencmd get_throttled
```
`get_throttled` = `0x0` là nguồn và nhiệt ổn. Kết quả ghi vào `eval/results/`.

## 7. Sửa lỗi "camera bận" (Device or resource busy / Pipeline handler in use by another process)
Có chương trình khác đang giữ camera (main.py lần trước, rpicam-vid, ffplay...). [PI]
```bash
jobs                                                              # có [1]+ Stopped thì: kill %1
ps aux | grep -E "main.py|rpicam|libcamera|picamera" | grep -v grep
kill <PID>                                                        # vẫn còn thì kill -9 <PID>
pkill rpicam-vid                                                  # tắt video căn góc còn sót
sudo fuser -v /dev/media* /dev/video* 2>&1 | head                 # không in gì = camera đã rảnh
```
Vẫn bị thì `sudo reboot`. Thoát main.py bằng phím q hoặc Ctrl+C, KHÔNG dùng Ctrl+Z (làm treo nền, giữ camera).

## 8. Lệnh khác hay dùng
[PI] Giờ của Pi (tên ảnh lấy theo giờ này):
```bash
timedatectl
sudo timedatectl set-timezone Asia/Ho_Chi_Minh   # nếu Time zone chưa đúng
```
[PI] Dung lượng ảnh, xoá bớt sau khi đã kéo về laptop:
```bash
du -sh ~/prj18-reader/captures
```
[LAPTOP] Xem tiến độ công việc còn lại (`docs/cong-viec-con-lai.md`):
```bash
python tools/progress.py
```
Kiểm thử sau khi sửa code (phải ra ALL PASS):
```bash
python eval/test_controller.py
python eval/test_page_finder.py
python eval/test_gpio.py
python eval/test_read_processed.py
```
[PI] Thử nút bấm, thử loa:
```bash
python code/buttons_test.py
aplay -l
speaker-test -t wav -c 2          # dừng bằng Ctrl+C
python -m sounddevice
```
[PI] Tắt Pi an toàn (trước khi rút điện hoặc đấu dây):
```bash
sudo shutdown now
```
