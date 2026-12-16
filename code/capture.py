"""
capture.py - get one photo of the page, from a file, a webcam or the Pi camera.

    cam = Camera(cfg)          # open once (the Pi camera needs ~1 s to start)
    img, t = cam.grab()        # BGR image (OpenCV order), capture time in s
    cam.close()

camera_source in config.yaml:
    file      read image_path (laptop, no camera)
    webcam    USB webcam with OpenCV
    picamera  Camera Module 3 with Picamera2 (Pi only)
"""
import time

import cv2

from config import path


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

    def grab(self):
        t = time.perf_counter()
        if self.source == "file":
            img = cv2.imread(str(path(self.cfg, self.cfg["image_path"])))
            if img is None:
                raise RuntimeError(f"Cannot read image_path: {self.cfg['image_path']}")
        elif self.source == "webcam":
            for _ in range(3):                       # drop old frames in the buffer
                self.dev.grab()
            ok, img = self.dev.read()
            if not ok:
                raise RuntimeError("Webcam did not return a frame")
        else:
            if self.cfg["picamera"].get("autofocus", True):
                from libcamera import controls
                self.dev.set_controls({"AfMode": controls.AfModeEnum.Auto})
                self.dev.autofocus_cycle()           # blocks until the lens is focused
            img = self.dev.capture_array("main")
        return img, time.perf_counter() - t

    def close(self):
        if self.source == "webcam" and self.dev is not None:
            self.dev.release()
        elif self.source == "picamera" and self.dev is not None:
            self.dev.stop()
            self.dev.close()


if __name__ == "__main__":
    # Test: python code/capture.py   -> saves cam.jpg
    import config
    cfg = config.load()
    cam = Camera(cfg)
    img, t = cam.grab()
    cam.close()
    cv2.imwrite("cam.jpg", img)
    print(f"{cfg['camera_source']}: {img.shape[1]}x{img.shape[0]} in {t:.2f} s -> cam.jpg")
