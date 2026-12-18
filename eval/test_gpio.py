"""
test_gpio.py - check code/input_gpio.py without a Raspberry Pi.

gpiozero has a pretend pin factory (MockFactory): "drive_low()" is a press
(button to GND), "drive_high()" is a release. So the pin mapping and the rules
(one press = one event, release = nothing, no long press) are tested on the laptop.

    python eval/test_gpio.py

This does NOT prove the wires are right: that is checked on the Pi with
code/buttons_test.py (CLAUDE.md: say which part ran on the laptop and which on the Pi).
"""
import queue
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))

from gpiozero.pins.mock import MockFactory   # noqa: E402

import config        # noqa: E402
import input_gpio    # noqa: E402


def main():
    cfg = config.load()
    g = cfg["gpio"]
    factory = MockFactory()
    inp = input_gpio.GpioInput(cfg, pin_factory=factory)
    failed = []

    def check(name, ok):
        print(("PASS  " if ok else "FAIL  ") + name)
        if not ok:
            failed.append(name)

    def get(t=0.3):
        try:
            return inp.q.get(timeout=t)
        except queue.Empty:
            return None

    def press(name, hold_s=0.0):
        pin = factory.pin(g[name])
        pin.drive_low()                       # button pressed: pin goes to GND
        time.sleep(hold_s)
        pin.drive_high()                      # button released

    check("chân GPIO lấy từ config.yaml, không viết cứng",
          [b.pin.number for b in inp.buttons] == [g[n] for n in input_gpio.NAMES])

    for name in input_gpio.NAMES:
        press(name)
        check(f"nút {name} (GPIO{g[name]}) -> sự kiện '{name}'", get() == name)

    check("thả nút không tạo sự kiện thừa", get(0.2) is None)

    press("pause", hold_s=1.5)
    ev = [get(0.2), get(0.2)]
    check("giữ nút lâu vẫn chỉ 1 sự kiện (không có thao tác giữ lâu)", ev == ["pause", None])

    for name in ("capture", "speed"):
        press(name)
    check("bấm hai nút liên tiếp -> đủ hai sự kiện, đúng thứ tự", [get(), get()] == ["capture", "speed"])

    got = []
    for _ in range(3):
        press("repeat")
        got.append(get())
    check("bấm cùng một nút nhiều lần -> mỗi lần một sự kiện", got == ["repeat"] * 3)

    inp.close()
    check("close() giải phóng các nút", inp.buttons == [])

    print(f"\n{'ALL PASS' if not failed else str(len(failed)) + ' FAILED'}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
