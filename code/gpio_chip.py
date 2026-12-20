"""
gpio_chip.py - give gpiozero the right GPIO chip on the Raspberry Pi 5.

    import gpio_chip
    factory = gpio_chip.pin_factory(cfg)          # None = let gpiozero choose
    b = Button(17, pin_factory=factory)

Why this file exists (found on the Pi on 20/12/2026, docs/nhat-ky-loi.md E13):

  * The 40 pins of the header belong to the RP1 chip, whose Linux label is
    "pinctrl-rp1". On our Pi (kernel 6.12.115) the chips are numbered from 11,
    so RP1 is /dev/gpiochip15. There is no /dev/gpiochip0 and no /dev/gpiochip4.
  * gpiozero (lgpio backend) opens gpiochip4 if it exists, otherwise gpiochip0.
    The Raspberry Pi build python3-gpiozero 2.0.1-0+rpt1 even ignores the
    "chip" argument of LGPIOFactory. So gpiozero fails with
    "can not open gpiochip" and falls back to RPi.GPIO, which does not work on Pi 5.

Fix: find the chip by its label (not by a fixed number, which can change with
the kernel), and open it with a small subclass of LGPIOFactory that really uses
the chip number it is given.

config.yaml:  gpio.chip: auto | <number> | default
  auto    = the chip labelled pinctrl-rp1; if there is none (not a Pi 5), gpiozero chooses
  number  = that /dev/gpiochipN
  default = gpiozero chooses (old behaviour)

gpiozero and lgpio are imported only inside the functions, so a laptop without
them can still import this file.
"""
import glob
import os

RP1_LABEL = "pinctrl-rp1"

# Linux ioctl GPIO_GET_CHIPINFO = _IOR(0xB4, 0x01, struct gpiochip_info);
# struct gpiochip_info = name[32] + label[32] + lines (u32) = 68 bytes.
GPIO_GET_CHIPINFO_IOCTL = 0x8044B401
CHIPINFO_SIZE = 68


def label_from_info(buf):
    """Label (bytes 32..63, ended by a zero byte) of a gpiochip_info buffer."""
    return bytes(buf[32:64]).split(b"\0")[0].decode(errors="replace")


def chip_label(path):
    """Label of one /dev/gpiochipN, read straight from the kernel (like gpiodetect).
    lgpio is not used here, so nothing is left open."""
    import fcntl                                     # Linux only: imported here
    buf = bytearray(CHIPINFO_SIZE)
    fd = os.open(path, os.O_RDONLY)
    try:
        fcntl.ioctl(fd, GPIO_GET_CHIPINFO_IOCTL, buf)
    finally:
        os.close(fd)
    return label_from_info(buf)


def find_chip(label=RP1_LABEL):
    """Number N of the /dev/gpiochipN with this label, or None if there is none."""
    for path in sorted(glob.glob("/dev/gpiochip*")):
        try:
            if chip_label(path) == label:
                return int(path[len("/dev/gpiochip"):])
        except (OSError, ValueError):                # no permission, or not a chip: skip it
            continue
    return None


def chip_setting(cfg):
    """The chip to open: a number, or None (= gpiozero chooses)."""
    chip = cfg.get("gpio", {}).get("chip", "auto")
    if chip is None or chip == "default":
        return None
    if chip == "auto":
        return find_chip()
    return int(chip)


def open_factory(chip):
    """An lgpio pin factory that opens /dev/gpiochip<chip>."""
    import lgpio
    from gpiozero.pins.lgpio import LGPIOFactory, LGPIOPin

    class ChipFactory(LGPIOFactory):
        # Same as LGPIOFactory.__init__, except that the chip number is really used.
        def __init__(self, chip):
            super(LGPIOFactory, self).__init__()     # skip LGPIOFactory.__init__ (it picks 4 or 0)
            self._handle = lgpio.gpiochip_open(chip)
            self._chip = chip
            self.pin_class = LGPIOPin

    return ChipFactory(chip)


def pin_factory(cfg):
    """Pin factory for gpiozero devices, from gpio.chip in config.yaml.
    Returns None when gpiozero should choose by itself."""
    chip = chip_setting(cfg)
    return None if chip is None else open_factory(chip)
