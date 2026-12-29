"""
test_led.py - check code/led.py and the light during the photo, without a Raspberry Pi.

    python tests/test_led.py

gpiozero's pretend pins (MockFactory) and a pretend camera are used. This does NOT prove
that the photo is well lit: that is checked on the Pi with
    python code/capture.py --set camera_source=picamera --set capture.rotate=90
"""
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))

from gpiozero.pins.mock import MockFactory, MockPWMPin   # noqa: E402

import config        # noqa: E402
from capture import Camera   # noqa: E402
from led import Led          # noqa: E402


class FakeCam:
    """Stands in for the opened webcam: notes how bright the light is at the photo."""

    def __init__(self, led, ok=True):
        self.led, self.ok, self.seen = led, ok, []

    def grab(self):
        pass

    def read(self):
        self.seen.append(self.led.dev.value if self.led.dev else None)
        return self.ok, np.zeros((4, 4, 3), np.uint8)

    def release(self):
        pass


def main():
    failed = []

    def check(name, ok):
        print(("PASS  " if ok else "FAIL  ") + name)
        if not ok:
            failed.append(name)

    def conf(*extra):
        return config.load(overrides=["led.settle_s=0", "debug.photo_dir=''", *extra])

    factory = MockFactory(pin_class=MockPWMPin)

    check("laptop (camera_source: file) -> không dùng đèn, không cần GPIO", Led(conf()).dev is None)
    led = Led(conf("camera_source=picamera"), pin_factory=factory)
    check("Pi (camera_source: picamera) -> có đèn, đúng chân gpio.light",
          led.dev is not None and led.dev.pin.number == conf()["gpio"]["light"])
    check("lúc khởi động đèn tắt", led.dev.value == 0)
    led.close()
    check("led.enabled: false -> không dùng đèn cả trên Pi",
          Led(conf("camera_source=picamera", "led.enabled=false"), pin_factory=factory).dev is None)

    # the light during a photo (webcam path: same code around it as for the Pi camera)
    cfg = conf("led.enabled=true", "led.brightness=0.5")
    cam = Camera(conf())                      # "file": opens nothing
    cam.cfg, cam.source = cfg, "webcam"
    cam.led = Led(cfg, pin_factory=factory)
    cam.dev = FakeCam(cam.led)
    cam.grab()
    check("đèn sáng đúng led.brightness lúc chụp", cam.dev.seen == [0.5])
    check("chụp xong đèn tắt", cam.led.dev.value == 0)

    cam.dev = FakeCam(cam.led, ok=False)
    try:
        cam.grab()
        raised = False
    except RuntimeError:
        raised = True
    check("camera lỗi -> vẫn báo lỗi (lỗi 1) và đèn vẫn tắt",
          raised and cam.dev.seen == [0.5] and cam.led.dev.value == 0)

    cam.led.on()
    pin = cam.led.dev.pin
    cam.close()
    check("đóng chương trình khi đèn đang sáng -> chân về 0", cam.led.dev is None and not pin.state)
    cam.led.off()                             # a worker thread may still finish its photo
    check("tắt đèn sau khi đã đóng -> không lỗi", True)

    # led.wait: auto (Pi camera path): a pretend camera whose exposure adapts after some frames
    class PiCam:
        def __init__(self, exposures):
            self.exp, self.n = exposures, 0

        def capture_metadata(self):
            e = self.exp[min(self.n, len(self.exp) - 1)]
            self.n += 1
            time.sleep(0.01)
            return {"ExposureTime": e, "AnalogueGain": 2.0}

        def capture_array(self, name):
            self.lit = cam.led.dev.value
            return np.zeros((4, 4, 3), np.uint8)

        def stop(self):
            pass

        close = stop

    def shoot(exposures, wait, limit):
        nonlocal cam
        cfg = conf("led.enabled=true", f"led.wait={wait}", f"led.settle_s={limit}", "picamera.autofocus=false",
                   "picamera.fast_photo=false")
        cam = Camera(conf())
        cam.cfg, cam.source, cam.dev = cfg, "picamera", PiCam(exposures)
        cam.led = Led(cfg, pin_factory=factory)
        t = time.perf_counter()
        cam.grab()
        t = time.perf_counter() - t
        ok = cam.dev.lit == 1.0 and cam.led.dev.value == 0
        n = cam.dev.n
        cam.close()
        return t, n, ok

    t, n, ok = shoot([1000] * 5 + [600, 300, 150, 100, 100, 100], "auto", 2)
    check("wait: auto -> chờ tới khi độ phơi sáng đổi rồi đứng yên, không chờ đủ 2 s", ok and n == 11 and t < 1)
    t, n, ok = shoot([1000], "auto", 0.3)
    check("wait: auto, độ phơi sáng không đổi -> chờ tối đa settle_s", ok and 0.3 <= t < 0.6)
    t, n, ok = shoot([1000], "fixed", 0.2)
    check("wait: fixed -> chờ đúng settle_s", ok and n == 0 and 0.2 <= t < 0.4)

    # fast photo: the exposure of the last good page is used again, without the 2 s wait
    class PiCam2(PiCam):
        """Brightness of the photo = room x exposure; automatic exposure aims at 200 (with light on)."""

        def __init__(self):
            self.room, self.auto, self.exp, self.log = 1.0, True, 200, []

        def set_controls(self, c):
            if "AeEnable" in c:
                self.auto = c["AeEnable"]
            self.exp = c.get("ExposureTime", self.exp)

        def capture_metadata(self):
            time.sleep(0.01)
            if self.auto:
                self.exp = int(200 / self.room)
            return {"ExposureTime": self.exp, "AnalogueGain": 1.0,
                    "SensorTimestamp": time.clock_gettime_ns(time.CLOCK_BOOTTIME)}

        def capture_array(self, name):
            self.capture_metadata()
            self.log.append(cam.led.dev.value)
            return np.full((64, 64, 3), min(255, int(self.room * self.exp)), np.uint8)

    cfg = conf("led.enabled=true", "led.settle_s=0.4", "picamera.autofocus=false", "picamera.fast_photo=true")
    cam = Camera(conf())
    cam.cfg, cam.source, cam.dev = cfg, "picamera", PiCam2()
    cam.led = Led(cfg, pin_factory=factory)

    def timed():
        img, t = cam.grab()
        return int(img[0, 0, 0]), t

    v, t1 = timed()
    check("ảnh đầu tiên: chờ đủ settle_s", t1 >= 0.4 and v == 200)
    v, t2 = timed()
    check("chưa biết ảnh trước đọc được không -> vẫn chụp chậm", t2 >= 0.4)
    cam.photo_was(True)
    v, t3 = timed()
    check("trang trước đọc được -> chụp nhanh, sáng như trước", t3 < 0.2 and v == 200)
    check("đèn sáng lúc chụp nhanh và tắt sau đó", cam.dev.log[-1] == 1.0 and cam.led.dev.value == 0)
    cam.photo_was(True)
    cam.dev.room = 2.0                                    # somebody switched on the room light
    v, t4 = timed()
    check("ánh sáng phòng đổi -> tự đo lại, ảnh không bị cháy sáng", t4 >= 0.4 and v == 200)
    cam.photo_was(True)
    check("lần sau lại chụp nhanh", timed()[1] < 0.2)
    cam.photo_was(False)
    check("trang trước bị lỗi 1-4 -> chụp chậm", timed()[1] >= 0.4)
    cam.cfg["picamera"]["fast_photo"] = False
    cam.photo_was(True)
    timed()
    cam.photo_was(True)
    check("fast_photo: false -> luôn chụp chậm như cũ", timed()[1] >= 0.4)
    cam.close()

    bad = Led(conf("camera_source=picamera", "gpio.light=999"), pin_factory=factory)
    with bad:
        pass
    check("đèn hỏng / sai chân -> chỉ in SYSTEM ERROR, vẫn chụp được", bad.dev is None)

    print(f"\n{'ALL PASS' if not failed else str(len(failed)) + ' FAILED'}")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
