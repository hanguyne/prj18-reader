#!/usr/bin/env bash
# show_latest.sh - chạy trên LAPTOP: lấy đúng 3 ảnh của lần chụp MỚI NHẤT từ Pi về, rồi ghép thành 1 ảnh.
#
#   bash tools/show_latest.sh              # lấy về, ghép, mở ảnh lên
#   bash tools/show_latest.sh --no-open    # không mở ảnh
#
# Chỉ kết nối tới Pi một lần (hỏi mật khẩu một lần). Ghép ảnh: tools/show_steps.py.
# Đổi Pi hoặc thư mục:  PI_HOST=nam@<địa chỉ> PI_DIR=prj18-reader bash tools/show_latest.sh
set -euo pipefail

PI_HOST="${PI_HOST:-nam@100.106.20.126}"
PI_DIR="${PI_DIR:-prj18-reader}"            # tính từ thư mục home trên Pi
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

# Trên Pi: tìm tên lần chụp mới nhất (tên = ngày giờ), gửi 3 ảnh về trong một gói tar
if ! files=$(ssh -o ConnectTimeout=10 "$PI_HOST" "cd '$PI_DIR' && "'
    f=$(ls processed_out 2>/dev/null | grep "^20[0-9][0-9]-.*_clean\.png$" | sort | tail -n 1)
    [ -n "$f" ] || { echo "Trên Pi chưa có ảnh _clean nào." >&2; exit 1; }
    n=${f%_clean.png}
    tar -cf - "captures/$n.jpg" "processed_out/${n}_page.png" "processed_out/${n}_clean.png"' \
    | tar -xvf - -C "$ROOT"); then
    echo "Không lấy được ảnh từ $PI_HOST:~/$PI_DIR"
    exit 1
fi
printf 'Đã lấy về:\n%s\n' "$files"
name="$(printf '%s\n' "$files" | sed -n 's#^captures/\(.*\)\.jpg$#\1#p')"
"$ROOT/.venv/bin/python" "$ROOT/tools/show_steps.py" "$name" "$@"
