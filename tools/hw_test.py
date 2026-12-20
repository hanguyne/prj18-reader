#!/usr/bin/env python3
"""Test phần cứng: 4 nút, LED trạng thái, đèn chiếu sáng qua MOSFET.
Chạy trên Pi 5:  python3 hw_test.py   (cần: sudo apt install python3-gpiozero python3-lgpio)
"""
from gpiozero import Button, LED, PWMLED
from signal import pause
from time import sleep

PINS = {"CAPTURE": 17, "PLAY/PAUSE": 27, "REPEAT": 22, "SPEED": 23}
status = LED(24)      # LED xanh: sáng = sẵn sàng, nháy = đang xử lý
light = PWMLED(25)    # đèn chiếu sáng qua module MKE-M06 (chân S), value 0.0–1.0 = độ sáng
levels = [0.25, 0.5, 1.0]
lvl = 2

def capture():
    print("CAPTURE: bật đèn 2 s, LED trạng thái nháy")
    status.blink(on_time=0.15, off_time=0.15)
    light.value = levels[lvl]
    sleep(2)                     # sau này: chụp ảnh ở đây
    light.off()
    status.on()

def speed():
    global lvl
    lvl = (lvl + 1) % len(levels)
    print(f"SPEED: độ sáng đèn = {levels[lvl]:.2f}")

actions = {"CAPTURE": capture, "SPEED": speed}
buttons = []
for name, gpio in PINS.items():
    b = Button(gpio, pull_up=True, bounce_time=0.05, hold_time=1.0)
    b.when_pressed = actions.get(name, lambda n=name: print(f"{n}: nhấn"))
    b.when_held = lambda n=name: print(f"{n}: GIỮ LÂU (>1 s)")
    buttons.append(b)

status.on()
print("Sẵn sàng. Bấm từng nút (Ctrl+C để thoát).")
pause()
