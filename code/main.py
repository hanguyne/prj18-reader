"""
main.py - start the reader.

    python code/main.py                    # buttons from config.yaml (input: keyboard | gpio)
    python code/main.py --bench 10         # 10 automatic captures, to measure TTFA

Keyboard (laptop): c = CHỤP, p = TẠM DỪNG, b = LÙI 10 S, r = ĐỌC LẠI, s = TỐC ĐỘ, q = quit.
"""
import argparse
import signal
import sys
import time

import config
from controller import Controller


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bench", type=int, default=0, help="N automatic captures (TTFA)")
    ap.add_argument("--page", help="with --bench: the page on the table, e.g. en_p01 (for eval/eval_device.py)")
    ap.add_argument("--angle", type=int, default=0, help="with --page: how far the page is turned (degrees)")
    ap.add_argument("--set", action="append", default=[], help="override, e.g. ocr.psm=6")
    args = ap.parse_args()
    cfg = config.load(overrides=args.set)
    if args.page and not (config.path(cfg, cfg["dataset_dir"]) / "ground_truth" / f"{args.page}.txt").exists():
        raise SystemExit(f"--page {args.page}: no such page in dataset/ground_truth/ (example: en_p01, vi_p07)")
    ctl = Controller(cfg)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    try:
        if args.bench:
            for k in range(args.bench):
                print(f"run {k + 1}/{args.bench}")
                ctl.handle("capture")
                t = time.time()
                while not (ctl.first_audio.is_set() or ctl.idle.is_set()) and time.time() - t < 120:
                    time.sleep(0.05)
                if args.page:
                    sid = f"{ctl.run_id}-{ctl.n:03d}"
                    ctl.metrics.log(sid, "page", args.page)
                    ctl.metrics.log(sid, "angle", args.angle)
                if ctl.worker is not None:       # speaks the top of the page: let it read the rest too
                    ctl.worker.join(60)
                time.sleep(1.5)                  # hear a little; the next capture stops it
            print("timings ->", ctl.metrics.path)
            time.sleep(0.5)                      # let the last values be written
            sys.path.insert(0, str(config.path(cfg, "eval")))
            from latency_report import report
            report(ctl.metrics.path, run=ctl.run_id)
            return
        if cfg["input"] == "gpio":
            from input_gpio import NAMES, gpio_events
            events = gpio_events(cfg)
            print("Ready. Buttons:", ", ".join(f"{n} = GPIO{cfg['gpio'][n]}" for n in NAMES), "| Ctrl+C = quit")
        else:
            from input_keyboard import keyboard_events
            events = keyboard_events()
            print("Ready. Keys: c = CHỤP, p = TẠM DỪNG, b = LÙI 10 S, r = ĐỌC LẠI, s = TỐC ĐỘ, q = quit")
        ctl.ready()                              # one beep: the buttons can be used now
        for ev in events:
            ctl.handle(ev)
            if not ctl.running:
                break
    finally:
        ctl.close()


if __name__ == "__main__":
    main()
