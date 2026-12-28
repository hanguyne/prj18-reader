#!/usr/bin/env bash
# autostart.sh - run on the PI: start the reader by itself when the Pi gets power.
#
#   bash deploy/autostart.sh on        # install, start now and at every power-on
#   bash deploy/autostart.sh stop      # stop until the next power-on (to run something by hand)
#   bash deploy/autostart.sh start     # start again after "stop"
#   bash deploy/autostart.sh off       # no longer start at power-on
#   bash deploy/autostart.sh status    # is it running?
#   bash deploy/autostart.sh log       # what it prints (Ctrl+C = leave)
#
# Only one program can use the camera: "stop" first, before run_pi.sh or code/capture.py.
set -euo pipefail
cd "$(dirname "$0")/.."

UNIT=reader.service
UNIT_DIR="$HOME/.config/systemd/user"
export XDG_RUNTIME_DIR="${XDG_RUNTIME_DIR:-/run/user/$(id -u)}"

case "${1:-}" in
    on)
        if [ ! -x .venv/bin/python ]; then
            echo "Chưa cài đặt. Chạy trước: bash deploy/install.sh"
            exit 1
        fi
        mkdir -p "$UNIT_DIR"
        sed "s|@DIR@|$PWD|g" deploy/reader.service > "$UNIT_DIR/$UNIT"
        sudo loginctl enable-linger "$(id -un)"      # start at boot, without login
        systemctl --user daemon-reload
        systemctl --user enable "$UNIT"
        systemctl --user restart "$UNIT"
        echo "Đã bật. Chờ 1 tiếng píp là máy sẵn sàng. Xem log: bash deploy/autostart.sh log" ;;
    off)
        systemctl --user disable --now "$UNIT"
        echo "Đã tắt. Từ nay cắm điện máy không tự chạy." ;;
    start|stop)
        systemctl --user "$1" "$UNIT"
        echo "$1: xong" ;;
    status)
        systemctl --user status "$UNIT" --no-pager ;;
    log)
        journalctl --user-unit="$UNIT" -n 50 -f ;;
    *)
        sed -n '2,12p' "$0"
        exit 1 ;;
esac
