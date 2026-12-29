# Hướng dẫn chạy: các lệnh thường dùng

Cập nhật 29/12/2026. Mỗi lệnh đều ghi rõ chạy ở **LAPTOP** hay **PI**.

- Code trên laptop: `~/Documents/prj18/prj18-reader` (máy của Hà: `~/prj18-reader`, đổi lại đường dẫn trong các lệnh `cd` và `rsync` bên dưới)
- Trên Pi chỉ có một thư mục: `~/prj18-reader`
- GitHub: https://github.com/hanguyne/prj18-reader

Mọi lệnh đều chạy từ thư mục gốc của code (`cd` ở đầu mỗi mục). Hai máy có cùng cấu trúc thư mục:

| Thư mục | Dùng khi |
|---|---|
| `code/`, `config.yaml` | Chương trình và cài đặt |
| `deploy/` | Chạy và đo trên Pi: `run_pi.sh`, `eval_pi.sh`, `install.sh` |
| `tools/` | Lấy ảnh về, ghép 3 ảnh, thử nút và đèn |
| `tests/` | Kiểm tra tự động sau khi sửa code |
| `eval/results/` | Kết quả: `pi_20261223/` và `pi_20261229/` là hai lần đo chính thức, `laptop/` là thử nghiệm trên laptop |
| `captures/`, `processed_out/`, `show/` | Ảnh (không lên GitHub) |

Mục lục: [1. Vào Pi](#1-vào-pi) · [2. Đưa code lên GitHub và về Pi](#2-đưa-code-lên-github-và-về-pi) · [3. Chạy máy đọc](#3-chạy-máy-đọc) · [4. Ghép 3 ảnh cho giảng viên](#4-lấy-ảnh-về-và-ghép-3-ảnh-cho-giảng-viên-xem) · [5. Xóa ảnh cũ](#5-xóa-ảnh-cũ-để-đo-lại-từ-đầu) · [6. Đo chính thức](#6-đo-độ-trễ-và-độ-chính-xác) · [7. Khi gặp lỗi](#7-khi-gặp-lỗi) · [8. Lệnh khác trên Pi](#8-lệnh-khác-trên-pi) · [9. Lệnh khác trên laptop](#9-lệnh-khác-trên-laptop) · [10. Kiểm tra loa USB](#10-kiểm-tra-loa-usb)

---

## 1. Vào Pi

**LAPTOP**

```bash
ssh nam@100.106.20.126
```

## 2. Đưa code lên GitHub và về Pi

Chỉ sửa code trên laptop. Pi lấy code từ GitHub về, không sửa trực tiếp trên Pi.

**LAPTOP**, sau khi sửa code:

```bash
cd ~/Documents/prj18/prj18-reader
```

```bash
git add -A
```

```bash
git commit -m "Mô tả thay đổi"
```

```bash
git push origin HEAD:main
```

Nếu push báo `rejected` là Hà đã đưa code mới lên. Lấy về rồi push lại:

```bash
git pull --rebase origin main
```

**PI**, lấy bản mới về:

```bash
cd ~/prj18-reader && git pull origin main
```

Muốn thử code trên Pi mà chưa đưa lên GitHub thì chép thẳng từ **LAPTOP** (sau đó Pi sẽ báo có thay đổi khi `git pull`; gõ `git stash -u` trên Pi rồi pull lại):

```bash
rsync -av --exclude .venv --exclude models --exclude .git --exclude __pycache__ --exclude captures --exclude processed_out --exclude show --exclude eval/results ~/Documents/prj18/prj18-reader/ nam@100.106.20.126:prj18-reader/
```
## Lệnh test cam
ssh nam@100.106.20.126 "rpicam-vid -t 0 -n --mode 2304:1296:10:P --width 1280 --height 720 --framerate 15 --autofocus-mode continuous --codec libav --libav-format h264 --inline -o -" | ffplay -fflags nobuffer -flags low_delay -framedrop -f h264 tcp://100.106.20.126:8888
## 3. Chạy máy đọc

**PI**

```bash
cd ~/prj18-reader
```

```bash
bash deploy/run_pi.sh
```

Chờ dòng `Ready. Buttons: ...` rồi mới bấm nút. Tắt bằng `Ctrl+C` (không dùng `Ctrl+Z`).

| Nút | Chân GPIO | Tác dụng |
|---|---|---|
| CHỤP | 17 | Chụp trang mới và đọc |
| TẠM DỪNG | 27 | Dừng, bấm lần nữa để đọc tiếp |
| LÙI 10 S | 22 | Nghe lại đoạn vừa đọc |
| TỐC ĐỘ | 23 | Đổi tốc độ: 1.0 → 1.5 → 0.5 → 1.0 |
| ĐỌC LẠI | 24 | Đọc lại từ đầu trang |

**Đặt giấy thế nào**

- Nền tối, trơn; cả 4 góc giấy nằm trong khung hình; giấy càng phẳng càng tốt.
- A4, A5, sách mở: đặt xuôi, ngược hay nằm ngang đều được, máy tự xoay.
- **A4 in ngang và sách khổ lớn:** đặt tờ giấy **dọc như A4 thường**, chữ nằm ngang sang một bên. Đặt cho chữ xuôi thì giấy rộng hơn khung hình và máy báo "Không thấy trang".
- Trang đầu tiên sau khi mở máy lâu hơn khoảng 2 giây so với các trang sau.

Mỗi lần chụp, Pi lưu 4 file cùng tên (theo ngày giờ):

| Ảnh | Là gì |
|---|---|
| `captures/<tên>.jpg` | Ảnh gốc từ camera |
| `processed_out/<tên>_page.png` | Đã cắt lấy trang giấy và kéo thẳng |
| `processed_out/<tên>_clean.png` | Đã làm sạch, là ảnh đưa cho chương trình nhận dạng chữ. Với trang nằm ngang, đây là một dải dài vì các cột đã được xếp nối tiếp |
| `processed_out/<tên>_spoken.txt` | Chữ máy đã nói ra, theo đúng thứ tự (ghi sau khi đọc xong cả trang) |

Đổi một cài đặt cho riêng lần chạy đó: thêm `--set`, ví dụ `bash deploy/run_pi.sh --set tts.speed=1.5`. Tốc độ phải là một trong các mức 0.5, 1.0, 1.5.

### Tắt bớt một tính năng để thử

Thêm vào sau `bash deploy/run_pi.sh`:

| Muốn | Thêm |
|---|---|
| Đọc xong cả trang rồi mới nói | `--set early.enabled=false` |
| Lần chụp nào cũng chờ đèn 2 giây | `--set picamera.fast_photo=false` |
| Không tách cột của trang nằm ngang, sách mở | `--set layout.unroll=false` |
| Chỉ nhận giấy tỉ lệ A4 | `--set preprocess.page_other_sizes=false` |

### Tự chạy khi cắm điện (không dùng từ 28/12)

Nhóm đã bỏ yêu cầu này và mở chương trình bằng tay. Phần dưới chỉ để tham khảo; tắt hẳn bằng `bash deploy/autostart.sh off`.

**PI**, bật một lần (hỏi mật khẩu `sudo`):

```bash
bash deploy/autostart.sh on
```

Từ đó mỗi lần cắm điện, chờ **1 tiếng píp** là bấm nút được. Không cần laptop hay mạng. Chế độ này không lưu ảnh.

| Việc | Lệnh (chạy trên Pi, trong `~/prj18-reader`) |
|---|---|
| Tạm dừng để chạy tay hoặc chụp ảnh từ laptop | `bash deploy/autostart.sh stop` |
| Chạy lại | `bash deploy/autostart.sh start` |
| Xem có đang chạy không | `bash deploy/autostart.sh status` |
| Xem chương trình in ra gì | `bash deploy/autostart.sh log` |
| Không tự chạy nữa | `bash deploy/autostart.sh off` |

Sau khi `git pull`: chạy `bash deploy/autostart.sh on` lại để dùng code mới. Camera chỉ cho một chương trình dùng, nên phải `stop` trước khi chạy `run_pi.sh` hay `code/capture.py`.

## 4. Lấy ảnh về và ghép 3 ảnh cho giảng viên xem

Mọi lệnh ở mục này chạy trên **LAPTOP**. Vào thư mục code trước:

```bash
cd ~/Documents/prj18/prj18-reader
```

### 4.1. Chỉ lấy 3 ảnh mới nhất rồi ghép (dùng thường xuyên)

```bash
bash tools/show_latest.sh
```

Một lệnh này lấy đúng ảnh gốc, `_page` và `_clean` của **lần chụp mới nhất** trên Pi, ghép thành 1 ảnh, mở lên và lưu ở `show/<tên>_3anh.jpg`. Chụp xong, chờ nghe câu đầu thêm vài giây rồi mới chạy, để Pi lưu xong ảnh.

### 4.2. Lấy tất cả ảnh trên Pi về

```bash
rsync -av nam@100.106.20.126:prj18-reader/captures nam@100.106.20.126:prj18-reader/processed_out ~/Documents/prj18/prj18-reader/
```

Ảnh nào laptop đã có rồi thì không chép lại.

### 4.3. Ghép ảnh của một lần chụp khác

Dùng khi ảnh đã có trên laptop. Xem danh sách, rồi chọn theo tên:

```bash
.venv/bin/python tools/show_steps.py --list
```

```bash
.venv/bin/python tools/show_steps.py 2026-12-23_07-08-25
```

Không ghi tên thì chương trình ghép lần chụp mới nhất đang có trên laptop.

### 4.4. Lấy trang vừa đọc sai về để xem lỗi

**LAPTOP.** Lấy đủ ảnh gốc, `_page`, `_clean` và chữ đã nói của lần chụp mới nhất, rồi in chữ ra màn hình. Chờ máy đọc xong cả trang (khoảng 10 giây sau câu đầu) rồi mới chạy:

```bash
PI=nam@100.106.20.126
n=$(ssh $PI 'ls prj18-reader/processed_out | grep _clean.png | sort | tail -n 1 | sed s/_clean.png//')
rsync -av "$PI:prj18-reader/captures/$n.jpg" captures/
rsync -av "$PI:prj18-reader/processed_out/${n}_*" processed_out/
cat "processed_out/${n}_spoken.txt"
```

Thử đọc lại một ảnh bất kỳ bằng code trên laptop (in ra chữ, không phát loa):

```bash
.venv/bin/python code/layout.py captures/<tên>.jpg
```

## 5. Xóa ảnh cũ để đo lại từ đầu

Chương trình không cần ảnh cũ để chạy. Lần chụp sau nó tự tạo lại hai thư mục ảnh.

**PI:** xóa ảnh cũ (xóa hẳn, không lấy lại được):

```bash
rm -r ~/prj18-reader/captures ~/prj18-reader/processed_out
```

**PI:** cất số đo cũ sang tên khác, để lần đo mới bắt đầu từ file trống. Nếu báo `No such file` là chưa có số đo nào, bỏ qua:

```bash
mv ~/prj18-reader/eval/results/timings.csv ~/prj18-reader/eval/results/timings_cu.csv
```

**LAPTOP:** đưa ảnh cũ vào thùng rác (còn lấy lại được cho đến khi dọn thùng rác):

```bash
gio trash ~/Documents/prj18/prj18-reader/captures ~/Documents/prj18/prj18-reader/processed_out
```

**Không xóa:** `dataset/` (đáp án), `models/` (giọng đọc), `.venv/` (thư viện).

## 6. Đo độ trễ và độ chính xác

Một lần đo cho ra cả hai loại số:

- **Độ trễ:** thời gian từng bước, và thời gian từ lúc bấm đến khi nghe câu đầu.
- **Độ chính xác:** CER là tỉ lệ ký tự đọc sai so với đáp án, WER là tỉ lệ từ đọc sai. Càng thấp càng tốt.

### 6.1. Chuẩn bị

- In các trang cần đo trong `dataset/pages/` (tạo lại bằng `.venv/bin/python tools/make_pages.py`; laptop này có sẵn ở `~/prj18-reader/dataset/pages/`). In đúng cỡ 100%, giấy A4.
- Giữ nguyên vị trí camera, đèn và ánh sáng phòng trong suốt buổi đo.
- Pi đã có code mới nhất (mục 2) và dọn ảnh cũ (mục 5).

Bộ trang đề xuất, mỗi trang chụp 5 lần, tổng cộng 50 lần chụp:

| Tiếng Anh | Tiếng Việt |
|---|---|
| `en_p01` (1 cột, chữ 10) | `vi_p03` (1 cột, chữ 12) |
| `en_p05` (1 cột, chữ 14) | `vi_p04` (1 cột, chữ 14) |
| `en_p07` (2 cột, chữ 10) | `vi_p06` (2 cột, chữ 12) |
| `en_p10` (2 cột, chữ 14) | `vi_p07` (2 cột, chữ 12) |
| `en_p11` (3 cột, chữ 10) | `vi_p08` (2 cột, chữ 14) |

### 6.2. Đo từng trang

**PI.** Đặt trang lên bàn, chạy lệnh, chờ hiện bảng kết quả rồi đổi trang. Không cần bấm nút.

```bash
cd ~/prj18-reader
```

```bash
bash deploy/run_pi.sh --bench 5 --page en_p01
```

Với trang khác, chỉ đổi tên sau `--page`. **Tên phải đúng với trang đang đặt trên bàn**, vì chương trình dùng tên này để lấy đáp án.

Muốn đo thêm khi trang đặt nghiêng (ví dụ khoảng 10 độ):

```bash
bash deploy/run_pi.sh --bench 5 --page en_p01 --angle 10
```

Trong lúc đo không tắt ngang và không xóa `processed_out/`.

### 6.3. Tính kết quả

**PI**, sau khi đo xong mọi trang:

```bash
bash deploy/eval_pi.sh
```

Lệnh này in bảng theo ngôn ngữ và theo từng trang, rồi lưu vào `eval/results/device_summary.md` (bảng) và `eval/results/device_captures.csv` (từng ảnh).

CER, WER tính trên chữ máy **thật sự nói ra** (`_spoken.txt`). Cột "loa còn nói được" là số giây loa còn để nói lúc đọc xong cả trang; càng gần 0 thì càng dễ bị im lặng giữa trang.

Nếu lỡ gõ sai tên trang, đo lại trang đó, rồi chỉ tính từ một giờ nhất định trở đi:

```bash
bash deploy/eval_pi.sh --since 2026-12-23T14:00
```

Kiểm tra Pi có bị giảm tốc vì nóng hoặc thiếu điện không (`throttled=0x0` là không):

```bash
vcgencmd get_throttled
```

### 6.4. Lấy kết quả về laptop

**LAPTOP.** Lệnh này tạo thư mục mới theo ngày giờ lúc chạy, ví dụ `eval/results/pi_20261224_1530/`, nên không ghi đè kết quả cũ:

```bash
rsync -av nam@100.106.20.126:prj18-reader/eval/results/{device_summary.md,device_captures.csv,timings.csv} ~/Documents/prj18/prj18-reader/eval/results/pi_$(date +%Y%m%d_%H%M)/
```

Thư mục này được đưa lên GitHub khi commit (mục 2). Các file nằm ngay trong `eval/results/` trên Pi là bản đang đo dở, không lên GitHub.

Lấy ảnh của buổi đo: dùng lệnh ở mục 4.2.

## 7. Khi gặp lỗi

| Hiện tượng | Cách xử lý |
|---|---|
| `GPIO busy` hoặc camera báo đang bận | Một lần chạy trước chưa tắt hẳn. **PI:** chạy `pgrep -af main.py`, xem số ở đầu dòng, rồi `kill <số đó>` |
| Lỡ bấm `Ctrl+Z` | Gõ `fg` rồi bấm `Ctrl+C` |
| Đọc ra chữ lạ | Ghép 3 ảnh (mục 4): `_page` bị méo hoặc dính mặt bàn là do tìm góc trang, `_clean` mờ chữ là do làm sạch ảnh |
| `No such file or directory` khi chạy `rsync` | Xem có đang gõ lệnh của laptop trên Pi không: đầu dòng là `nam@raspberrypi` nghĩa là đang ở Pi |
| `Missing image` khi chạy `eval_pi.sh` | Ảnh trong `processed_out/` của lần đo đó đã bị xóa. Đo lại, rồi dùng `--since` |
| Máy nói "Không thấy trang" | Giấy bị cắt mép, nền quá sáng hoặc có vân, hoặc A4 in ngang đặt xuôi chữ: xem "Đặt giấy thế nào" ở mục 3 |
| Đọc sai thứ tự | Lấy trang đó về (mục 4.4), xem `_clean.png` và `_spoken.txt` |
| `Failed to connect to github.com` khi `git pull` trên Pi | Pi mất mạng, code vẫn là bản cũ. Thử lại, hoặc gửi thẳng từ **LAPTOP**: `git push nam@100.106.20.126:prj18-reader +HEAD:refs/heads/tu-laptop`, rồi trên **PI**: `git merge --ff-only tu-laptop` |
| Test chạy lâu, màn hình đứng im | `tests/test_orient.py` mất vài phút trên Pi. Chạy với `python -u` và không thêm `tail` để thấy từng dòng |

## 8. Lệnh khác trên Pi

| Việc | Lệnh |
|---|---|
| Cài đặt lần đầu | `bash deploy/install.sh` |
| Kiểm tra 5 nút và đèn | `.venv/bin/python tools/hw_test.py` |
| Xem bảng thời gian của lần chạy gần nhất | `.venv/bin/python eval/latency_report.py --last` |
| So các cách nhận chữ phần đầu trang (tắt máy đọc trước) | `.venv/bin/python tools/bench_head.py` |
| Kiểm tra Pi có thấy camera | `rpicam-hello --list-cameras` |
| Chọn Wi-Fi | `sudo nmtui` |
| Giữ chương trình chạy khi mất kết nối SSH | `tmux new -s doc`, vào lại bằng `tmux a -t doc` |
| Tắt Pi an toàn | `sudo shutdown now` |

Không có Wi-Fi chung với Pi: cài Tailscale trên cả hai máy (`curl -fsSL https://tailscale.com/install.sh | sh`, rồi `sudo tailscale up`). Không có mạng nào: nối cáp Debug Probe, **LAPTOP** chạy `picocom -b 115200 /dev/ttyACM0` (hoặc `/dev/ttyUSB0`).



**Xem trực tiếp camera** để chỉnh vị trí. LAPTOP, cửa sổ thứ nhất:

```bash
ssh -t nam@100.106.20.126 'rpicam-vid -t 0 -n --mode 2304:1296:10:P --width 1280 --height 720 --framerate 15 --autofocus-mode continuous --codec libav --libav-format h264 --low-latency --inline -o "tcp://0.0.0.0:8888?listen=1"'
```

LAPTOP, cửa sổ thứ hai:

```bash
ffplay -hide_banner -loglevel error -probesize 32 -analyzeduration 0 -fflags nobuffer -flags low_delay -framedrop -f h264 tcp://100.106.20.126:8888
```

## 9. Lệnh khác trên laptop

Chạy từ thư mục code:

```bash
cd ~/Documents/prj18/prj18-reader
```

**Chạy thử chương trình bằng ảnh có sẵn và bàn phím** (`c` chụp, `p` dừng, `b` lùi, `r` đọc lại, `s` tốc độ, `q` thoát). Thay tên ảnh bằng một ảnh trong `captures/`:

```bash
.venv/bin/python code/main.py --set language=auto --set image_path=captures/2026-12-23_10-39-34.jpg
```

**Kiểm tra sau khi sửa code**, mọi dòng phải là `ALL PASS`:

```bash
for t in tests/test_*.py; do echo "$t"; .venv/bin/python "$t" | tail -1; done
```

**Mô hình SystemC so với số đo trên Pi** (kết quả ở `modeling/systemc/compare_summary.md`):

```bash
make -C modeling/systemc compare
```

Bản có "nói sớm", so với 60 lần đo ngày 29/12 (kết quả ở `modeling/systemc/compare_early_summary.md`):

```bash
make -C modeling/systemc pipeline
.venv/bin/python modeling/systemc/compare_early.py
```

**Nghe ảnh Pi đã xử lý bằng loa laptop:** xem [quy-trinh-test-text.md](quy-trinh-test-text.md).

## 10. Kiểm tra loa USB

Chạy trên **PI**, lần lượt từ trên xuống. Bước nào sai thì sửa bước đó trước rồi mới đi tiếp.

**1. Pi có thấy loa cắm vào cổng USB không.** Phải có một dòng nhắc đến loa (loa của nhóm hiện chữ `USB AUDIO`):

```bash
lsusb
```


**3. Loa USB có đang là loa mặc định không.** Tìm mục `Sinks`: dòng có dấu `*` là loa đang dùng, số ở đầu dòng là số của loa. Nếu chỉ thấy `Dummy Output` thì quay lại bước 2:

```bash
wpctl status
```

Nếu dấu `*` nằm ở dòng khác, chọn loa USB (thay `57` bằng số của loa USB trên màn hình):

```bash
wpctl set-default 57
```
**5. Phát thử.** Phải nghe giọng nói tiếng Anh từ loa ("Front Left", "Front Right"):

```bash
speaker-test -t wav -c 2 -l 1
```

Nghe được ở bước 5 mà máy đọc vẫn im: tắt máy đọc bằng `Ctrl+C` rồi chạy lại `bash deploy/run_pi.sh`, để chương trình nhận loa mới cắm.

Loa đã cắm nhưng bước 3 vẫn không thấy: khởi động lại phần âm thanh của Pi, rồi làm lại từ bước 3:

```bash
systemctl --user restart wireplumber pipewire pipewire-pulse
```

**Rút loa cắm lại rồi test** 
```
aplay -l                          # loa USB phải có trong danh sách card
wpctl status                      # xem ID của loa trong mục Sinks
wpctl set-default <ID>            # đặt lại loa USB làm mặc định, nếu dấu * không nằm ở loa
speaker-test -t wav -c 2 -l 1     # phải nghe "Front Left, Front Right"
```


