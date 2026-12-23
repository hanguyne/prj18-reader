"""
led.py - the page light: white LED strip switched by the MKE-M06 MOSFET module.

    led = Led(cfg)
    with led:                 # light on, wait until the camera has adapted
        ... take the photo ...
                              # light off again, also when the camera fails
    led.close()

Wiring: module pin S = gpio.light in config.yaml (GPIO25). HIGH = light on.

config.yaml:
    gpio.light       the pin (BCM number)
    led.enabled      auto  = only with the Pi camera (camera_source: picamera)
                     true  = always,  false = never (e.g. photos without light, "LED0")
    led.brightness   0.0-1.0. Below 1.0 the light is PWM = it flickers very fast, and the
                     camera may show dark stripes. 1.0 = constantly on, no stripes.
    led.settle_s     wait after switching on, so that the exposure adapts to the light
    led.wait         fixed = always settle_s; auto = Camera decides, settle_s at the latest

A light that does not work must not stop the reader: the problem is printed as a
SYSTEM ERROR (CLAUDE.md 1.4a: only logged, never spoken) and the photo is taken
without the light.
"""
import time


class Led:
    def __init__(self, cfg, pin_factory=None):
        c = cfg.get("led", {})
        enabled = c.get("enabled", "auto")
        if enabled == "auto":
            enabled = cfg["camera_source"] == "picamera"
        self.brightness = min(1.0, max(0.0, float(c.get("brightness", 1.0))))
        self.settle_s = max(0.0, float(c.get("settle_s", 2)))
        self.auto_wait = c.get("wait", "fixed") == "auto"
        self.dev = self._own_factory = None
        if not enabled:
            return
        try:
            from gpiozero import PWMLED              # imported here: laptops do not need it
            if pin_factory is None:                  # tests pass their own (MockFactory)
                import gpio_chip
                pin_factory = self._own_factory = gpio_chip.pin_factory(cfg)
            self.dev = PWMLED(cfg["gpio"]["light"], pin_factory=pin_factory)   # starts off
        except Exception as e:
            self._failed(e)
            self.close()

    @staticmethod
    def _failed(e):
        print(f"SYSTEM ERROR: page light does not work, photos are taken without it: {e}")

    def on(self, wait=time.sleep):
        """Light on, then wait(settle_s). `wait` may return earlier (Camera, led.wait: auto)."""
        if self.dev is None:
            return
        try:
            self.dev.value = self.brightness
        except Exception as e:
            self._failed(e)
            return
        wait(self.settle_s)

    def off(self):
        dev = self.dev
        if dev is None:
            return
        try:
            dev.off()
        except Exception as e:                       # e.g. closed while a photo was being taken
            self._failed(e)

    def __enter__(self):
        self.on()
        return self

    def __exit__(self, *exc):
        self.off()                                   # an error of the camera is passed on

    def close(self):
        dev, self.dev = self.dev, None
        if dev is not None:
            dev.close()                              # gpiozero switches the pin off
        if self._own_factory is not None:            # opened by us: close the gpiochip too
            self._own_factory.close()
            self._own_factory = None
