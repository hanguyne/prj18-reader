#!/usr/bin/env bash
# run_pi.sh - start the reader on the Raspberry Pi with the real buttons, camera and light.
#
#   bash deploy/run_pi.sh                             # normal use; stop with Ctrl+C (not Ctrl+Z)
#   bash deploy/run_pi.sh --set led.settle_s=1        # change a setting for this run only
#
# language=auto: the page language (English / Vietnamese) and the voice are chosen by the program.
#
# Every session keeps 3 images: captures/<name>.jpg (photo), processed_out/<name>_page.png and
# <name>_clean.png. On the laptop, tools/show_steps.py puts them side by side.
#
# config.yaml keeps the laptop settings (keyboard, photo from a file); the Pi settings are here.
# capture.rotate is here too, because in config.yaml it would also turn the laptop's sample photo.
set -euo pipefail
cd "$(dirname "$0")/.."

# Started at power-on by deploy/autostart.sh? Then the camera is taken: say it clearly.
if [ -z "${READER_SERVICE:-}" ] && systemctl --user is-active --quiet reader.service 2>/dev/null; then
    echo "Máy đọc đang tự chạy và giữ camera. Dừng nó trước:  bash deploy/autostart.sh stop"
    exit 1
fi

ROTATE=270                      # how the camera is mounted (checked on the Pi, 22/12/2026)

exec .venv/bin/python code/main.py --set camera_source=picamera --set input=gpio \
    --set language=auto --set debug.processed_dir=processed_out \
    --set capture.rotate="$ROTATE" "$@"
