"""
bench_head.py - which way of reading the top of the page is the fastest on this machine?
(docs/giai-doan-2.md D2; run it on the Pi, the reader must not be running)

    .venv/bin/python tools/bench_head.py            # the 5 newest images of processed_out/
    .venv/bin/python tools/bench_head.py 8          # the 8 newest

Every way reads the same images 2 times; the table shows the mean time. Nothing is changed.
"""
import statistics
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
import config                      # noqa: E402
from ocr import Stopped, ocr_words          # noqa: E402


LIMIT = 15                         # seconds; a way that takes longer is left out


def one(lang, threads=0, k=1.0):
    def way(img, stop):
        if k != 1.0:
            img = cv2.resize(img, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
        ocr_words(img, lang, stop=stop, threads=threads)
    return way


def both(threads):
    """English and Vietnamese at the same time, one process each."""
    def way(img, stop):
        with ThreadPoolExecutor(2) as ex:
            list(ex.map(lambda lang: ocr_words(img, lang, stop=stop, threads=threads), ("eng", "vie")))
    return way


WAYS = [("vie+eng (đang dùng)", one("vie+eng"))]
WAYS += [(f"vie+eng, {n} luồng", one("vie+eng", n)) for n in (1, 2, 3)]
WAYS += [("vie+eng, ảnh nhỏ 0,8", one("vie+eng", 0, 0.8)), ("chỉ eng", one("eng")), ("chỉ eng, 3 luồng", one("eng", 3)),
         ("eng và vie song song, 1 luồng", both(1)), ("eng và vie song song, 2 luồng", both(2))]


def main():
    cfg = config.load()
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    files = sorted((ROOT / "processed_out").glob("*_clean.png"))[-n:]
    if not files:
        raise SystemExit("Chưa có ảnh trong processed_out/. Chụp vài trang bằng deploy/run_pi.sh trước.")
    part = cfg["early"]["part"]
    tops = []
    for f in files:
        img = cv2.imread(str(f), cv2.IMREAD_GRAYSCALE)
        tops.append(img[:int(part * len(img))])
    print(f"{len(files)} ảnh, {100 * part:.0f} % đầu trang")
    ocr_words(tops[0], "vie+eng")                    # the first call also loads the models from disk
    for name, way in WAYS:
        ts = []
        try:
            for im in tops + tops:
                stop = threading.Event()
                timer = threading.Timer(LIMIT, stop.set)
                timer.start()
                t = time.perf_counter()
                way(im, stop)
                ts.append(time.perf_counter() - t)
                timer.cancel()
        except Stopped:
            print(f"  {name:32s} quá {LIMIT} s, bỏ qua", flush=True)
            continue
        print(f"  {name:32s} {statistics.mean(ts):5.2f} s   (chậm nhất {max(ts):.2f})", flush=True)


if __name__ == "__main__":
    main()
