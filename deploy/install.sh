#!/usr/bin/env bash
# install.sh - install everything the reader needs on the Raspberry Pi 5 (Pi OS 64-bit).
#
#   cd ~/prj18-reader && bash deploy/install.sh
#
# Safe to run again: it only adds what is missing.
#   * apt: Picamera2, OpenCV, numpy (Pi builds), Tesseract + eng/vie/osd, PortAudio
#   * .venv with --system-site-packages (so Python sees the apt Picamera2/OpenCV)
#   * Python packages from requirements.txt (opencv/numpy are skipped on the Pi)
#   * the two Piper voices in models/
#   * finally the behaviour test (eval/test_controller.py) must print ALL PASS
set -euo pipefail
cd "$(dirname "$0")/.."

echo "== 1/4 apt packages"
sudo apt update
sudo apt install -y python3-picamera2 python3-opencv python3-numpy python3-venv \
    tesseract-ocr tesseract-ocr-eng tesseract-ocr-vie tesseract-ocr-osd libportaudio2 git \
    python3-gpiozero python3-lgpio

echo "== 2/4 Python environment (.venv)"
[ -d .venv ] || python3 -m venv --system-site-packages .venv
# shellcheck disable=SC1091
. .venv/bin/activate
pip install -r requirements.txt

echo "== 3/4 Piper voices (models/)"
mkdir -p models
( cd models
  for v in en_US-lessac-medium vi_VN-vais1000-medium; do
      [ -f "$v.onnx" ] || python -m piper.download_voices "$v"
  done )

echo "== 4/4 behaviour test"
python eval/test_controller.py

echo
echo "Done. Try the reader with the camera (no speaker yet):"
echo "   source .venv/bin/activate"
echo "   python code/main.py --set camera_source=picamera --set audio.fake=true"
