"""
capture.py - get one photo of the page, from a file, a webcam or the Pi camera.

    cam = Camera(cfg)          # open once (the Pi camera needs ~1 s to start)
    img, t = cam.grab()        # BGR image (OpenCV order), capture time in s
    cam.close()

camera_source in config.yaml:
    file      read image_path (laptop, no camera)
    webcam    USB webcam with OpenCV
    picamera  Camera Module 3 with Picamera2 (Pi only)

capture.rotate in config.yaml (0 | 90 | 180 | 270, clockwise): how the camera is
mounted. The photo is turned right after capture, so the rest of the pipeline
always sees the page upright. Example: camera turned by 90 degrees so that the
long side of the A4 page lies along the long side of the 16:9 photo.

The page light (code/led.py) is on only while the photo is taken.

debug.photo_dir in config.yaml (development only): every photo from a real camera
(webcam / picamera, not "file") is also kept there, after rotation, named by the
date and time it was taken: 2026-12-17_14-30-05.jpg. Saving runs in a background
thread, so it does not add to the capture time. "" = off (product, CLAUDE.md 1.1).
Copy to the laptop: rsync -av nam@100.106.20.126:~/prj18-reader/captures/ captures/
"""
import threading
import time
from datetime import datetime

import cv2

from config import path
from led import Led

ROTATE = {90: cv2.ROTATE_90_CLOCKWISE, 180: cv2.ROTATE_180, 270: cv2.ROTATE_90_COUNTERCLOCKWISE}


class Camera:
    def __init__(self, cfg):
        self.cfg = cfg
        self.source = cfg["camera_source"]
        self.dev = None
        if self.source == "webcam":
            w = cfg["webcam"]
            self.dev = cv2.VideoCapture(w["index"])
            self.dev.set(cv2.CAP_PROP_FRAME_WIDTH, w["width"])
            self.dev.set(cv2.CAP_PROP_FRAME_HEIGHT, w["height"])
            if not self.dev.isOpened():
                raise RuntimeError("Cannot open the webcam (check: v4l2-ctl --list-devices)")
        elif self.source == "picamera":
            from picamera2 import Picamera2          # only on the Pi
            p = cfg["picamera"]
            self.dev = Picamera2()
            # "RGB888" in Picamera2 = bytes in B,G,R order = what OpenCV expects
            conf = self.dev.create_still_configuration(
                main={"size": (p["width"], p["height"]), "format": "RGB888"})
            self.dev.configure(conf)
            self.dev.start()
            time.sleep(1.0)                          # let exposure settle
        elif self.source != "file":
            raise ValueError(f"unknown camera_source: {self.source}")
        d = cfg.get("debug", {}).get("photo_dir") or ""
        self.photo_dir = path(cfg, d) if d and self.source != "file" else None
        self.last_photo = None                       # path of the last kept photo
        self._saver = None
        self.led = Led(cfg)                          # page light, off until grab()

    def grab(self):
        t = time.perf_counter()
        if self.source == "file":
            img = cv2.imread(str(path(self.cfg, self.cfg["image_path"])))
            if img is None:
                raise RuntimeError(f"Cannot read image_path: {self.cfg['image_path']}")
        elif self.source == "webcam":
            with self.led:                           # light on only for the photo
                for _ in range(3):                   # drop old frames in the buffer
                    self.dev.grab()
                ok, img = self.dev.read()
            if not ok:
                raise RuntimeError("Webcam did not return a frame")
        else:
            try:                                     # light on before focusing, off after the photo
                self._light_on()
                if self.cfg["picamera"].get("autofocus", True):
                    from libcamera import controls
                    self.dev.set_controls({"AfMode": controls.AfModeEnum.Auto})
                    self.dev.autofocus_cycle()       # blocks until the lens is focused
                img = self.dev.capture_array("main")
            finally:
                self.led.off()
        rot = int(self.cfg.get("capture", {}).get("rotate", 0)) % 360
        if rot:
            img = cv2.rotate(img, ROTATE[rot])
        dt = time.perf_counter() - t
        if self.photo_dir is not None:
            self._keep(img)
        return img, dt

    def _light_on(self):
        """Light on, then wait until the photo will not be overexposed (led.wait in config.yaml)."""
        if self.led.dev is None or not self.led.auto_wait:
            self.led.on()
            return
        dark = self._exposure()
        self.led.on(wait=lambda limit: self._wait_exposure(dark, limit))

    def _exposure(self):
        """Exposure time x gain of the next frame of the Pi camera."""
        m = self.dev.capture_metadata()
        return m["ExposureTime"] * m["AnalogueGain"]

    def _wait_exposure(self, dark, limit):
        """Wait until the automatic exposure has reacted to the light: it has moved away from
        the value without light (`dark`) and is the same (+-2 %) in 3 frames. The first frames
        after switching on still have the old value, so "the same" alone is not enough.
        Never longer than `limit` seconds (e.g. a bright room, where the value hardly moves)."""
        t0, last = time.perf_counter(), []
        while time.perf_counter() - t0 < limit:
            last = (last + [self._exposure()])[-3:]
            moved = abs(last[-1] - dark) > 0.1 * dark
            if moved and len(last) == 3 and max(last) - min(last) <= 0.02 * max(last):
                break
        print(f"  light: exposure {dark:.0f} -> {last[-1] if last else dark:.0f}, "
              f"waited {time.perf_counter() - t0:.2f} s")

    def _keep(self, img):
        """Save a copy of the photo as <photo_dir>/YYYY-MM-DD_HH-MM-SS.jpg (background)."""
        if self._saver is not None:
            self._saver.join()                       # one save at a time (and no name clash)
        self.photo_dir.mkdir(parents=True, exist_ok=True)
        name = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        f = self.photo_dir / f"{name}.jpg"
        n = 1
        while f.exists():                            # two photos in the same second
            f = self.photo_dir / f"{name}_{n}.jpg"
            n += 1
        self.last_photo = f
        self._saver = threading.Thread(
            target=cv2.imwrite, args=(str(f), img.copy(), [cv2.IMWRITE_JPEG_QUALITY, 95]))
        self._saver.start()

    def close(self):
        if self._saver is not None:
            self._saver.join()                       # finish writing the last photo
        if self.source == "webcam" and self.dev is not None:
            self.dev.release()
        elif self.source == "picamera" and self.dev is not None:
            self.dev.stop()
            self.dev.close()
        self.led.close()


if __name__ == "__main__":
    # Test: python code/capture.py --set camera_source=picamera --set capture.rotate=90
    #       -> saves cam.jpg (after rotation): is the page upright and complete?
    import sys
    import config
    sets = [a for k, a in zip(sys.argv, sys.argv[1:]) if k == "--set"]
    cfg = config.load(overrides=sets)
    cam = Camera(cfg)
    img, t = cam.grab()
    cam.close()
    cv2.imwrite("cam.jpg", img)
    print(f"{cfg['camera_source']}: {img.shape[1]}x{img.shape[0]} in {t:.2f} s -> cam.jpg")
    if cam.last_photo:
        print(f"kept: {cam.last_photo}")
