"""
input_gpio.py - the 5 real buttons on the Raspberry Pi 5.

    from input_gpio import gpio_events
    for event in gpio_events(cfg):    # "capture", "pause", "back", "speed", "repeat"
        ...

Same idea as input_keyboard.py: it gives the controller a stream of event names.

Wiring (CLAUDE.md 1.1): each button sits between one GPIO pin and GND.
The Pi's internal pull-up keeps the pin at 1; a press connects it to GND (0).
Pins come from config.yaml:  gpio: {capture: 17, pause: 27, back: 22, speed: 23, repeat: 24, bounce_s: 0.05, ...}

Rules from the design:
  * one press = one event. There is no long press (CLAUDE.md 1.1).
  * releasing a button gives no event.
  * Pi 5 has no RPi.GPIO: gpiozero with the lgpio backend is used.
  * The GPIO chip is chosen by gpio_chip.py (gpio.chip in config.yaml): on our Pi
    the header is /dev/gpiochip15, which gpiozero does not find by itself
    (docs/nhat-ky-loi.md E13).

gpiozero calls our function in its own thread, so the function only puts the
event name in a queue. The main thread takes events out one by one, exactly
like it does with keyboard keys, so the controller never sees two events at once.
"""
import queue

NAMES = ("capture", "pause", "back", "speed", "repeat")


class GpioInput:
    def __init__(self, cfg, pin_factory=None):
        from gpiozero import Button          # imported here: laptops without gpiozero can still run

        g = cfg["gpio"]
        bounce = g.get("bounce_s") or None   # gpiozero wants None (off) or a number > 0
        self._own_factory = None
        if pin_factory is None:              # tests pass their own (MockFactory)
            import gpio_chip
            pin_factory = self._own_factory = gpio_chip.pin_factory(cfg)
        self.q = queue.Queue()
        self.buttons = []
        for name in NAMES:
            b = Button(g[name], pull_up=True, bounce_time=bounce, pin_factory=pin_factory)
            b.when_pressed = self._make_callback(name)
            self.buttons.append(b)           # keep a reference, or Python deletes the button

    def _make_callback(self, name):
        # No parameters on purpose: gpiozero passes the device to a function that has one.
        def pressed():
            self.q.put(name)
        return pressed

    def events(self):
        """Endless stream of event names. Ctrl+C or SIGTERM in the main thread ends it."""
        while True:
            try:
                yield self.q.get(timeout=0.5)    # timeout: the main thread stays interruptible
            except queue.Empty:
                pass

    def close(self):
        for b in self.buttons:
            b.close()
        self.buttons = []
        if self._own_factory is not None:    # opened by us: close the gpiochip too
            self._own_factory.close()
            self._own_factory = None


def gpio_events(cfg, pin_factory=None):
    """The buttons are opened here, at the call (not at the first event), so that main.py can
    beep "ready" only when they really work."""
    inp = GpioInput(cfg, pin_factory)

    def stream():
        try:
            yield from inp.events()
        finally:
            inp.close()
    return stream()
