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

#Đồng bộ với github
cd ~/prj18-reader && git add -A && git commit -m "mo ta thay doi" && git push

#Từ giờ trở đi, mỗi lần mở Terminal để làm tuần 2, bạn chạy dòng này trước:
bash
cd ~/prj18-reader && source .venv/bin/activate && cd week2

#Một lưu ý cho sau này: 
trên Pi, đừng chạy lại pip install -r requirements.txt. Nếu chạy lại, pip sẽ cài lại numpy 2 và bạn lại phải sửa như vừa rồi. Khi cần cài thêm gói, hãy cài riêng từng gói.

#Test cam trên Pi
rpicam-hello --list-cameras

#Terminal 1 (laptop): bật camera trên Pi qua SSH

bash
ssh -t nam@100.106.20.126 'rpicam-vid -t 0 -n --mode 2304:1296:10:P --width 1280 --height 720 --framerate 15 --autofocus-mode continuous --codec libav --libav-format h264 --low-latency --inline -o "tcp://0.0.0.0:8888?listen=1"'

Lệnh in vài dòng rồi đứng chờ. Như vậy là bình thường.

#Terminal 2 (laptop): xem video

bash
ffplay -hide_banner -loglevel error -probesize 32 -analyzeduration 0 -fflags nobuffer -flags low_delay -framedrop -f h264 tcp://100.106.20.126:8888

Cửa sổ video sẽ hiện ra sau 2–3 giây.

#Test từng bước (4 lệnh, chạy trên LAPTOP từ ~/prj18-reader, đã source .venv)
1. Chụp 1 ảnh trên Pi:
ssh nam@100.106.20.126 'cd ~/prj18-reader && source .venv/bin/activate && python code/capture.py --set camera_source=picamera --set capture.rotate=-90'
2. Kéo ảnh mới nhất về và mở lên:
bash tools/pull_latest.sh --open
3. Tiền xử lý (chung cho tiếng Anh và tiếng Việt) -> processed_out/<tên>_page.png, <tên>_clean.png:
python tools/preprocess_photo.py --open
4. Đọc ảnh đã xử lý ra loa laptop, tự chọn ngôn ngữ (Anh -> giọng Anh, Việt -> giọng Việt):
python tools/read_processed.py --no-pull

#Thực hiện trên Pi toàn bộ quy trình (dùng để test bằng cách kiểm tra trên SW)
Vào chế độ sản phẩm: C chụp S tốc độ P dừng (trên PI)
python code/main.py --set camera_source=picamera --set audio.fake=true --set capture.rotate=-90 --set language=auto

Chụp xong thì lôi về máy tính (chỉ ảnh mới nhất):
bash tools/pull_latest.sh          # thêm số để lấy N ảnh mới nhất, vd: bash tools/pull_latest.sh 3
Kéo TẤT CẢ ảnh laptop chưa có (lệnh cũ):
rsync -av nam@100.106.20.126:~/prj18-reader/captures/ captures/

ls ~/prj18-reader/processed_out

python tools/read_processed.py

cd ~/prj18-reader && source .venv/bin/activate
python tools/read_processed.py                 # kéo ảnh về, OCR, đọc ra loa laptop


