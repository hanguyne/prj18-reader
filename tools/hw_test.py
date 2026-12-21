#!/usr/bin/env python3
"""Test phần cứng: 5 nút và đèn chiếu sáng qua module MKE-M06.

Chạy trên Pi 5, từ thư mục gốc:  python tools/hw_test.py
(cần: sudo apt install python3-gpiozero python3-lgpio)

Chân lấy từ mục gpio: trong config.yaml (capture, pause, back, speed, repeat, light),
không viết cứng ở đây. Chip GPIO do code/gpio_chip.py chọn (gpio.chip): trên Pi của
nhóm, header là /dev/gpiochip15 và gpiozero không tự tìm được (docs/nhat-ky-loi.md E13).

Bấm CAPTURE: bật đèn 2 s. Bấm SPEED: đổi độ sáng đèn (0.25 / 0.5 / 1.0).
Các nút khác: in tên nút. Dòng "GIỮ LÂU" chỉ để kiểm tra nút giữ ổn định;
sản phẩm không có thao tác giữ lâu.
"""
import sys
from pathlib import Path
from signal import pause
from time import sleep

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))

from gpiozero import PWMLED, Button, Device  # noqa: E402

import config      # noqa: E402
import gpio_chip   # noqa: E402

cfg = config.load()
g = cfg["gpio"]

factory = gpio_chip.pin_factory(cfg)
if factory is not None:
    Device.pin_factory = factory
    print(f"Dùng /dev/gpiochip{factory.chip}")
else:
    print("gpio.chip: gpiozero tự chọn chip")

LABELS = {"capture": "CAPTURE", "pause": "PLAY/PAUSE", "back": "BACK 10s",
          "speed": "SPEED", "repeat": "REPEAT"}
light = PWMLED(g["light"])    # đèn chiếu sáng qua module MKE-M06 (chân S), value 0.0–1.0 = độ sáng
levels = [0.25, 0.5, 1.0]
lvl = 2


def capture():
    print("CAPTURE: bật đèn 2 s")
    light.value = levels[lvl]
    sleep(2)                     # sau này: chụp ảnh ở đây
    light.off()
    print("CAPTURE: tắt đèn")


def speed():
    global lvl
    lvl = (lvl + 1) % len(levels)
    print(f"SPEED: độ sáng đèn = {levels[lvl]:.2f}")


actions = {"capture": capture, "speed": speed}
buttons = []
for name, label in LABELS.items():
    b = Button(g[name], pull_up=True, bounce_time=g.get("bounce_s") or None, hold_time=1.0)
    b.when_pressed = actions.get(name, lambda t=label, n=name: print(f"{t} (GPIO{g[n]}): nhấn"))
    b.when_held = lambda t=label: print(f"{t}: GIỮ LÂU (>1 s)")
    buttons.append(b)            # giữ tham chiếu, nếu không Python xoá nút

print("Sẵn sàng. Bấm từng nút (Ctrl+C để thoát):",
      ", ".join(f"{LABELS[n]}=GPIO{g[n]}" for n in LABELS), f"| đèn=GPIO{g['light']}")
pause()
