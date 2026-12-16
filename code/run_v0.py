"""
run_v0.py - week 2 main program: press a key -> the page is read aloud.

    python code/run_v0.py              # keys: c capture, p pause, r repeat, s speed, q quit
    python code/run_v0.py --bench 10   # 10 automatic runs, only to measure TTFA

Every run writes its timings to eval/results/timings.csv (see metrics.py).
TTFA (time to first audio) = from the key press until the first block of
the first sentence is sent to the speaker.
"""
import argparse
import threading
import time

import config
from audio_out import AudioOut
from capture import Camera
from metrics import Metrics
from pipeline import process
from player import Player
from tts import Tts


class Reader:
    def __init__(self, cfg):
        self.cfg = cfg
        info = config.lang_info(cfg)
        print(f"Loading voice {info['voice']} ...")
        a = cfg["audio"]
        self.tts = Tts(info["voice"], config.path(cfg, cfg["models_dir"]), a["sample_rate"])
        self.out = AudioOut(a["sample_rate"], a["block"], a["device"]).start()
        self.player = Player(self.tts, self.out, speed=cfg["tts"]["speed"])
        self.cam = Camera(cfg)
        self.metrics = Metrics(config.path(cfg, cfg["log_dir"]) / "timings.csv")
        self.run_id = time.strftime("%Y%m%d-%H%M%S")
        self.n = 0
        self.first_audio = threading.Event()

    def capture_and_read(self):
        self.n += 1
        rid = f"{self.run_id}-{self.n:03d}"
        image = self.cfg["image_path"] if self.cfg["camera_source"] == "file" else "camera"
        t0 = time.perf_counter()
        self.player.stop()
        self.first_audio.clear()

        img, t_cap = self.cam.grab()
        sentences, info = process(img, self.cfg)
        print(f"  page_found={info['page_found']} skew={info['skew_deg']} deg, "
              f"{len(sentences)} sentences  (cap {t_cap:.2f} s, pre {info['t_pre']:.2f} s, "
              f"ocr {info['t_ocr']:.2f} s)")
        if not sentences:
            print("  no text found")
            return
        print("  first sentence:", sentences[0][:80])

        def on_first():
            ttfa = time.perf_counter() - t0
            print(f"  TTFA = {ttfa:.2f} s")
            self.metrics.log(rid, "ttfa", ttfa, image)
            first = self.player.stats["first_synth_s"]
            if first is not None:
                self.metrics.log(rid, "t_tts1", first, image)
            self.first_audio.set()

        def on_done(rtf):
            print(f"  end of page (RTF {rtf:.2f})" if rtf else "  end of page")
            if rtf:
                self.metrics.log(rid, "rtf", rtf, image)

        for stage, v in (("t_cap", t_cap), ("t_pre", info["t_pre"]),
                         ("t_ocr", info["t_ocr"]), ("n_sentences", len(sentences))):
            self.metrics.log(rid, stage, v, image)
        self.player.load(sentences, on_first, on_done)

    def change_speed(self):
        speeds = self.cfg["tts"]["speeds"]
        i = speeds.index(self.player.speed) if self.player.speed in speeds else 0
        s = speeds[(i + 1) % len(speeds)]
        self.player.set_speed(s)
        print(f"SPEED {s}x")

    def close(self):
        self.player.stop()
        self.out.stop()
        self.cam.close()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bench", type=int, default=0, help="N automatic runs (no keys)")
    ap.add_argument("--set", action="append", default=[], help="override, e.g. ocr.psm=6")
    args = ap.parse_args()
    cfg = config.load(overrides=args.set)
    r = Reader(cfg)
    try:
        if args.bench:
            for k in range(args.bench):
                print(f"run {k + 1}/{args.bench}")
                r.capture_and_read()
                r.first_audio.wait(timeout=120)
                time.sleep(1.0)                  # hear a little, then next run
            print("timings ->", r.metrics.path)
            return
        from input_keyboard import keyboard_events
        print("Ready. Keys: c = capture, p = pause, r = repeat, s = speed, q = quit")
        for ev in keyboard_events():
            if ev == "capture":
                print("CAPTURE")
                r.capture_and_read()
            elif ev == "pause":
                print("PAUSE" if r.player.toggle_pause() else "PLAY")
            elif ev == "repeat":
                print("REPEAT")
                r.player.restart()
            elif ev == "speed":
                r.change_speed()
            elif ev == "quit":
                break
    finally:
        r.close()


if __name__ == "__main__":
    main()
