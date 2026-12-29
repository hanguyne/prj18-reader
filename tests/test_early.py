"""
test_early.py - the voice starts with the top of the page while the rest is being read
(docs/giai-doan-2.md D2, D3): nothing is spoken twice, nothing is lost.

    python tests/test_early.py          # must print ALL PASS (needs Tesseract; no Piper, no sound card)
"""
import re
import sys
import tempfile
import threading
import time
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
sys.path.insert(0, str(ROOT / "tests"))
from test_controller import FakeTts, config, controller      # noqa: E402  (also stands in for Piper)
from pipeline import read_head, read_text, to_sentences      # noqa: E402
from textproc import rest_after                              # noqa: E402

fails = []


def check(name, ok, extra=""):
    print(("PASS  " if ok else "FAIL  ") + name + (f"\n      {extra}" if extra and not ok else ""), flush=True)
    if not ok:
        fails.append(name)


# --- J: joining the two readings
full = ["One two three four.", "Five six seven eight.", "Nine ten eleven twelve.", "The end is here now."]
check("J1 the rest starts after the last sentence of the top", rest_after(full[:2], full)[0] == full[2:])
check("J2 a letter read differently", rest_after(["One two three four.", "Five slx seven eight,"], full)[0] == full[2:])
check("J3 the top ended in the middle of a sentence", rest_after(["One two three four.", "Five six"], full)[0]
      == ["seven eight."] + full[2:], rest_after(["One two three four.", "Five six"], full))
check("J4 a sentence the top missed is still spoken", rest_after([full[0], full[2]], full)[0] == [full[1], full[3]])
check("J5 the top was wrong -> the whole page", rest_after(["Abc def ghi jkl mno."], full)[0] == full)
check("J6 the top was the whole page", rest_after(full, full)[0] == [])
check("J7 the same words again later on the page", rest_after(full[:1], full + full)[0] == (full + full)[1:])

# --- H: when is the top given?
LINES = ["The reader takes a photo of the page.", "Then it cleans the image and reads it.",
         "Each sentence is spoken with Piper.", "The user can pause at any time.",
         "A short beep confirms every button.", "The light is on during the photo.",
         "The page may lie upside down.", "Every table is read row by row."]


def sheet(n=30, start=150):
    img = np.full((2400, 1700), 245, np.uint8)
    for k in range(n):
        cv2.putText(img, f"{LINES[k % 8][:-1]} {k + 1}.", (120, start + 70 * k), cv2.FONT_HERSHEY_SIMPLEX, 1.4, 20, 3, cv2.LINE_AA)
    return img


cfg = config.load(overrides=["language=en"])
page = sheet()
head, info = read_head(page, cfg)
whole = to_sentences(read_text(page, cfg)[0], cfg)
check("H1 normal page: first sentences, the same as in the whole page", head and head == whole[:len(head)], (head, whole[:9]))
check("H2 not the whole page", head and len(head) < 0.5 * len(whole), (len(head or []), len(whole)))
check("H3 upside down: nothing is spoken", read_head(cv2.rotate(page, cv2.ROTATE_180), cfg)[0] is None)
check("H4 empty page", read_head(np.full((2400, 1700), 245, np.uint8), cfg)[0] is None)
check("H5 text only at the bottom", read_head(sheet(10, 1500), cfg)[0] is None)
table = sheet()
for y in range(200, 1000, 160):
    cv2.line(table, (100, y), (1600, y), 20, 4)
for x in (100, 800, 1600):
    cv2.line(table, (x, 200), (x, 840), 20, 4)
check("H6 a table at the top: wait for the whole page", read_head(table, cfg)[0] is None)
wide = np.full((1700, 2400), 245, np.uint8)               # printed landscape (A4 or A5, the same shape)
for k in range(20):
    cv2.putText(wide, f"{LINES[k % 8][:-1]} and is ready for the next page {k + 1}.", (120, 150 + 70 * k),
                cv2.FONT_HERSHEY_SIMPLEX, 1.4, 20, 3, cv2.LINE_AA)
check("H8 landscape page: speaks early too", bool(read_head(wide, cfg)[0]))
cut = sheet()[60:]                                      # another place of the cut: through a line
check("H9 the cut goes through a line: that line does not count", bool(read_head(cut, cfg)[0]), read_head(cut, cfg)[1])
cfg["early"]["enabled"] = False
check("H7 early.enabled: false", read_head(page, cfg)[0] is None)

# --- C: the controller
tmp = Path(tempfile.mkdtemp(prefix="reader_early_"))


def photo(name, img):
    table_ = np.full((2700, 2000), 60, np.uint8)
    table_[150:2550, 150:1850] = img
    cv2.imwrite(str(tmp / name), table_)
    return str(tmp / name)


up, down = photo("up.png", page), photo("down.png", cv2.rotate(page, cv2.ROTATE_180))
(tmp / "models").mkdir()
cfg = config.load(overrides=[f"image_path={up}", f"models_dir={tmp / 'models'}", f"log_dir={tmp}",
                             "debug.processed_dir=", "camera_source=file", "language=en"])
for v in (config.lang_info(cfg)["voice"], cfg["errors"]["voice"]):
    (tmp / "models" / f"{v}.onnx").touch()
spoken = []


class Voice(FakeTts):
    def synth(self, text, speed=1.0):
        spoken.append(text)
        return np.full(int(len(text) * 0.0015 * self.sample_rate), 1000, np.int16), 0.0     # very fast speech


controller.Tts = Voice
slow, real = threading.Event(), controller.read_text
errors, langs = [], []


def slow_read(clean, cfg_, lang=None, stop=None, threads=0):
    """The whole page takes longer than speaking its top."""
    slow.wait(20)
    langs.append(lang)
    return real(clean, cfg_, lang, stop=stop, threads=threads)


controller.read_text = slow_read
ctl = controller.Controller(cfg, fake_audio=True)
ctl._system_error = lambda msg: errors.append(msg)


def lines_once():
    """The line numbers 1 ... 30 of the page, each once and in order (a letter may be read differently)."""
    text = " ".join(ctl.session.sentences) if ctl.session else ""
    return [int(m) for m in re.findall(r"(\d+)[.,]", text)] == list(range(1, 31))


def wait(cond, t=60):
    t0 = time.time()
    while not cond() and time.time() - t0 < t:
        time.sleep(0.02)
    return cond()


ctl.handle("capture")
check("C1 speaks although the whole page is not read yet", wait(lambda: ctl.state == "READING") and not slow.is_set())
n = len(ctl.player.sentences)
check("C2 top spoken, rest not there: waits, not DONE", wait(lambda: ctl.player.i >= n) and not time.sleep(0.4)
      and ctl.state == "READING")
ctl.handle("back")
check("C3 LÙI 10 S during that time", ctl.player.i < n and ctl.state == "READING")
slow.set()
check("C4 then the rest and DONE", wait(lambda: ctl.state == "DONE"))
check("C5 every sentence once, in order", lines_once(), ctl.session.sentences)
check("C5 the rest is read with the language of the top only", langs == ["en"], langs)
spoken.clear()
ctl.handle("repeat")
check("C6 ĐỌC LẠI: the whole page", wait(lambda: ctl.state == "DONE") and ctl.player.i == len(ctl.session.sentences))
cfg["image_path"] = down
ctl.handle("capture")
check("C7 upside-down page: turned, read from its top", wait(lambda: ctl.state == "DONE" and ctl.session.sentences)
      and lines_once(), ctl.session and ctl.session.sentences[:4])
for name, img in (("lies on its left side", cv2.rotate(page, cv2.ROTATE_90_COUNTERCLOCKWISE)),
                  ("lies on its right side", cv2.rotate(page, cv2.ROTATE_90_CLOCKWISE))):
    f = np.full((3000, 3000), 60, np.uint8)
    f[300:300 + img.shape[0], 300:300 + img.shape[1]] = img
    cv2.imwrite(str(tmp / "side.png"), f)
    cfg["image_path"] = str(tmp / "side.png")
    langs.clear()
    ctl.handle("capture")
    check(f"C7 page {name}: turned, read from its top", wait(lambda: ctl.state == "DONE" and ctl.session.sentences)
          and lines_once() and langs == ["en"], (langs, ctl.session and ctl.session.sentences[:4]))
slow.clear()
cfg["image_path"] = up
ctl.handle("capture")
wait(lambda: ctl.state == "READING")
slow.set()
first = ctl.session
ctl.handle("capture")
check("C8 CHỤP while the rest is being read: new session", wait(lambda: ctl.state == "DONE") and ctl.session is not first
      and lines_once(), ctl.session and ctl.session.sentences)


def broken(*a, **k):
    raise RuntimeError("test")


controller.read_text = broken
errors.clear()
ctl.handle("capture")
check("C9 a bug while reading the rest: logged, the page still ends", wait(lambda: ctl.state == "DONE") and len(errors) == 1, errors)
ctl.close()

print()
print("ALL PASS" if not fails else f"FAILED: {fails}")
sys.exit(1 if fails else 0)
