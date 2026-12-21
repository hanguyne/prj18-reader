"""
buttons_test.py - check the 5 wires of the buttons on the Pi (gpiozero, works on Pi 5).

Wiring: each button between one GPIO pin and GND. The Pi's internal pull-up
resistor keeps the pin at 1; pressing the button connects it to GND (0).

    python code/buttons_test.py
Press each of the 5 buttons once. Each press must print the right name, once.
(There is no long press in the design, so holding a button prints nothing more.)
Ctrl+C to stop.

The GPIO chip comes from gpio_chip.py (gpio.chip in config.yaml); without it
gpiozero cannot open the header pins on our Pi (docs/nhat-ky-loi.md E13).
"""
from signal import pause

from gpiozero import Button

import config
import gpio_chip

cfg = config.load()
g = cfg["gpio"]
factory = gpio_chip.pin_factory(cfg)          # None = gpiozero chooses
PINS = {"CAPTURE": g["capture"], "PAUSE": g["pause"], "BACK": g["back"],
        "SPEED": g["speed"], "REPEAT": g["repeat"]}


def make_callback(name, pin):
    # No parameters on purpose: gpiozero passes the device to a function that has one.
    def pressed():
        print(f"{name:8s} (GPIO{pin}) pressed")
    return pressed


buttons = []
for name, pin in PINS.items():
    b = Button(pin, pull_up=True, bounce_time=g.get("bounce_s") or None, pin_factory=factory)
    b.when_pressed = make_callback(name, pin)
    buttons.append(b)                         # keep a reference, or Python deletes it

print("Press the buttons (Ctrl+C to stop):", ", ".join(f"{k}=GPIO{v}" for k, v in PINS.items()))
pause()
