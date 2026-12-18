"""
buttons_test.py - check the 4 wires of the buttons on the Pi (gpiozero, works on Pi 5).

Wiring: each button between one GPIO pin and GND. The Pi's internal pull-up
resistor keeps the pin at 1; pressing the button connects it to GND (0).

    python code/buttons_test.py
Press each button once. Each press must print the right name, once.
(There is no long press in the design, so holding a button prints nothing more.)
Ctrl+C to stop.
"""
from signal import pause

from gpiozero import Button

import config

cfg = config.load()
g = cfg["gpio"]
PINS = {"CAPTURE": g["capture"], "PAUSE": g["pause"],
        "REPEAT": g["repeat"], "SPEED": g["speed"]}


def make_callback(name, pin):
    # No parameters on purpose: gpiozero passes the device to a function that has one.
    def pressed():
        print(f"{name:8s} (GPIO{pin}) pressed")
    return pressed


buttons = []
for name, pin in PINS.items():
    b = Button(pin, pull_up=True, bounce_time=g.get("bounce_s") or None)
    b.when_pressed = make_callback(name, pin)
    buttons.append(b)                         # keep a reference, or Python deletes it

print("Press the buttons (Ctrl+C to stop):", ", ".join(f"{k}=GPIO{v}" for k, v in PINS.items()))
pause()
