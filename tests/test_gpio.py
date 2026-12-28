"""
test_gpio.py - check code/input_gpio.py without a Raspberry Pi.

gpiozero has a pretend pin factory (MockFactory): "drive_low()" is a press
(button to GND), "drive_high()" is a release. So the pin mapping and the rules
(one press = one event, release = nothing, no long press) are tested on the laptop.

    python tests/test_gpio.py

It also checks how code/gpio_chip.py picks the GPIO chip, with a pretend list of
chips copied from our Pi (gpiochip11-16, the header = gpiochip15 "pinctrl-rp1").

This does NOT prove the wires are right: that is checked on the Pi with
tools/hw_test.py (CLAUDE.md: say which part ran on the laptop and which on the Pi).
"""
import queue
import sys
import time
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))

from gpiozero.pins.mock import MockFactory   # noqa: E402

import config        # noqa: E402
import gpio_chip     # noqa: E402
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

    f2 = MockFactory()
    ev2 = input_gpio.gpio_events(cfg, pin_factory=f2)
    f2.pin(g["capture"]).drive_low()          # bấm trước khi vòng lặp chính lấy sự kiện đầu tiên
    check("gpio_events() mở nút ngay khi gọi (trước tiếng píp sẵn sàng)", next(ev2) == "capture")
    ev2.close()

    # --- chọn chip GPIO (code/gpio_chip.py, docs/nhat-ky-loi.md E13) ---------
    info = bytearray(gpio_chip.CHIPINFO_SIZE)
    info[0:10] = b"gpiochip15"
    info[32:43] = b"pinctrl-rp1"
    check("đọc nhãn chip từ gpiochip_info (68 byte)", gpio_chip.label_from_info(info) == "pinctrl-rp1")

    check("gpio.chip có trong config.yaml", "chip" in g)
    check("gpio.chip: default -> gpiozero tự chọn (None)",
          gpio_chip.chip_setting({"gpio": {"chip": "default"}}) is None)
    check("gpio.chip: 15 -> mở /dev/gpiochip15", gpio_chip.chip_setting({"gpio": {"chip": 15}}) == 15)

    # Danh sách chip giống hệt Pi của nhóm ngày 20/12 (không có gpiochip0, gpiochip4)
    pi_chips = {"/dev/gpiochip11": "gpio-brcmstb@107d517c00", "/dev/gpiochip12": "gpio-brcmstb@107d517c20",
                "/dev/gpiochip13": "gpio-brcmstb@107d508500", "/dev/gpiochip14": "gpio-brcmstb@107d508520",
                "/dev/gpiochip15": "pinctrl-rp1", "/dev/gpiochip16": "spi1.0"}
    saved = gpio_chip.glob, gpio_chip.chip_label
    try:
        gpio_chip.glob = types.SimpleNamespace(glob=lambda pattern: sorted(chips))
        gpio_chip.chip_label = lambda path: chips[path]
        chips = pi_chips
        check("gpio.chip: auto -> tìm đúng chip pinctrl-rp1 (gpiochip15)",
              gpio_chip.chip_setting({"gpio": {"chip": "auto"}}) == 15)
        chips = {k: v for k, v in pi_chips.items() if v != "pinctrl-rp1"}
        check("gpio.chip: auto, không có pinctrl-rp1 -> gpiozero tự chọn (None)",
              gpio_chip.chip_setting({"gpio": {"chip": "auto"}}) is None)
    finally:
        gpio_chip.glob, gpio_chip.chip_label = saved

    print(f"\n{'ALL PASS' if not failed else str(len(failed)) + ' FAILED'}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
