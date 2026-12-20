#!/usr/bin/env python3
"""Test phần cứng: 4 nút, LED trạng thái, đèn chiếu sáng qua MOSFET.

Chạy trên Pi 5, từ thư mục gốc:  python tools/hw_test.py
(cần: sudo apt install python3-gpiozero python3-lgpio)

Chân GPIO lấy từ mục gpio: trong config.yaml (capture, pause, repeat, speed,
status_led, light). Chip GPIO do code/gpio_chip.py chọn (gpio.chip): trên Pi của
nhóm, header là /dev/gpiochip15 và gpiozero không tự tìm được (docs/nhat-ky-loi.md E13).

Đã chạy đạt trên Pi ngày 20/12/2026: 4 nút, LED trạng thái, đèn (cả 3 mức độ sáng).
Dòng "GIỮ LÂU" chỉ để kiểm tra nút giữ ổn định; sản phẩm không có thao tác giữ lâu.
"""
import sys
from pathlib import Path
from signal import pause
from time import sleep

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))

from gpiozero import LED, PWMLED, Button, Device  # noqa: E402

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

NAMES = ("capture", "pause", "repeat", "speed")
status = LED(g["status_led"])    # LED xanh: sáng = sẵn sàng, nháy = đang xử lý
light = PWMLED(g["light"])       # đèn chiếu sáng qua module MKE-M06 (chân S), value 0.0–1.0 = độ sáng
levels = [0.25, 0.5, 1.0]
lvl = 2


def capture():
    print("capture: bật đèn 2 s, LED trạng thái nháy")
    status.blink(on_time=0.15, off_time=0.15)
    light.value = levels[lvl]
    sleep(2)                     # sau này: chụp ảnh ở đây
    light.off()
    status.on()


def speed():
    global lvl
    lvl = (lvl + 1) % len(levels)
    print(f"speed: độ sáng đèn = {levels[lvl]:.2f}")


actions = {"capture": capture, "speed": speed}
buttons = []
for name in NAMES:
    b = Button(g[name], pull_up=True, bounce_time=g.get("bounce_s") or None, hold_time=1.0)
    b.when_pressed = actions.get(name, lambda n=name: print(f"{n} (GPIO{g[n]}): nhấn"))
    b.when_held = lambda n=name: print(f"{n}: GIỮ LÂU (>1 s)")
    buttons.append(b)            # giữ tham chiếu, nếu không Python xoá nút

status.on()
print("Sẵn sàng. Bấm từng nút (Ctrl+C để thoát):",
      ", ".join(f"{n}=GPIO{g[n]}" for n in NAMES),
      f"| LED=GPIO{g['status_led']}, đèn=GPIO{g['light']}")
pause()
