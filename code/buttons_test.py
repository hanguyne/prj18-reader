"""
buttons_test.py - T11: check the 4 buttons on the Pi (gpiozero, works on Pi 5).

Wiring: each button between one GPIO pin and GND. The Pi's internal pull-up
resistor keeps the pin at 1; pressing the button connects it to GND (0).

    python code/buttons_test.py
Press each button shortly, then hold it longer than 1 s. Ctrl+C to stop.
"""
import time
from signal import pause

from gpiozero import Button

import config

cfg = config.load()
g = cfg["gpio"]
PINS = {"CAPTURE": g["capture"], "PAUSE": g["pause"],
        "REPEAT": g["repeat"], "SPEED": g["speed"]}

buttons = []
for name, pin in PINS.items():
    b = Button(pin, pull_up=True, bounce_time=g["bounce_s"], hold_time=g["hold_s"])
    b.held_flag = False
    b.t_press = 0.0

    def pressed(b=b):
        b.held_flag = False
        b.t_press = time.perf_counter()

    def held(b=b, name=name):
        b.held_flag = True
        print(f"{name:8s} (GPIO{b.pin.number}) LONG press")

    def released(b=b, name=name):
        if not b.held_flag:                   # a long press already printed
            ms = (time.perf_counter() - b.t_press) * 1000
            print(f"{name:8s} (GPIO{b.pin.number}) short press ({ms:.0f} ms)")

    b.when_pressed, b.when_held, b.when_released = pressed, held, released
    buttons.append(b)                         # keep a reference, or Python deletes it

print("Press the buttons (Ctrl+C to stop):", ", ".join(f"{k}=GPIO{v}" for k, v in PINS.items()))
pause()
