#!/usr/bin/env bash
# pull_latest.sh - kéo ẢNH CHỤP MỚI NHẤT từ Pi về captures/ của laptop.
#
# Khác với "rsync -av nam@...:~/prj18-reader/captures/ captures/" (kéo mọi ảnh laptop chưa có),
# script này chỉ hỏi Pi tên ảnh mới nhất (theo thời gian tạo file) rồi kéo đúng ảnh đó.
#
# Chạy từ bất kỳ đâu (thường là thư mục gốc ~/prj18-reader):
#   bash tools/pull_latest.sh            # 1 ảnh mới nhất
#   bash tools/pull_latest.sh --open     # kéo về rồi mở ảnh lên luôn
#   bash tools/pull_latest.sh 3          # 3 ảnh mới nhất (--open chỉ mở ảnh mới nhất)
#
# Đổi Pi hoặc thư mục:  PI_HOST=nam@<địa chỉ> PI_DIR=prj18-reader/captures bash tools/pull_latest.sh
set -euo pipefail

PI_HOST="${PI_HOST:-nam@100.106.20.126}"
PI_DIR="${PI_DIR:-prj18-reader/captures}"     # tính từ thư mục home trên Pi (= ~/prj18-reader/captures)
SSH="ssh -o ConnectTimeout=5"

N=1
OPEN=0
for a in "$@"; do
    case "$a" in
        -o|--open) OPEN=1 ;;
        *) N="$a" ;;
    esac
done

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
LOCAL="$ROOT/captures"

if ! [[ "$N" =~ ^[1-9][0-9]*$ ]]; then
    echo "Số ảnh phải là số nguyên dương, nhận được: $N"
    exit 1
fi
mkdir -p "$LOCAL"

# 1. Hỏi Pi: N ảnh .jpg mới nhất (ls -t = mới trước)
if ! files=$($SSH "$PI_HOST" "cd $PI_DIR && ls -t -- *.jpg 2>/dev/null | head -n $N"); then
    echo "Không lấy được danh sách ảnh từ $PI_HOST:~/$PI_DIR (Pi tắt, sai địa chỉ, hoặc sai thư mục?)"
    exit 1
fi
if [[ -z "$files" ]]; then
    echo "Chưa có ảnh .jpg nào trong ~/$PI_DIR trên Pi."
    exit 1
fi

# 2. Kéo đúng các file đó (file đã có sẵn và không đổi thì rsync bỏ qua)
printf '%s\n' "$files" | rsync -a --info=name1 --files-from=- -e "$SSH" "$PI_HOST:$PI_DIR/" "$LOCAL/"

newest="$(printf '%s\n' "$files" | head -n 1)"
echo "Ảnh mới nhất: captures/$newest"

# 3. Mở ảnh (trình xem ảnh mặc định của máy)
if [[ "$OPEN" == 1 ]]; then
    if command -v xdg-open >/dev/null; then
        xdg-open "$LOCAL/$newest" >/dev/null 2>&1 &
    else
        echo "Không có xdg-open; mở tay: $LOCAL/$newest"
    fi
fi
