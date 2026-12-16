"""
test_controller.py - check the button / session / error behaviour of
code/controller.py against CLAUDE.md 1.1 and 1.4a, without a camera,
a sound card or a Piper voice (a fake voice and a fake sound card are used).

    python eval/test_controller.py

Every check prints PASS or FAIL. Test images are drawn in a temporary folder;
measurements go to a temporary timings.csv (not eval/results/).
"""
import sys
import tempfile
import time
import types
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
try:                                                  # the fake voice does not need Piper,
    import piper_tts  # noqa: F401                    # but tts.py imports it
except ImportError:
    try:
        import piper  # noqa: F401
    except ImportError:
        m = types.ModuleType("piper")
        m.PiperVoice = m.SynthesisConfig = object
        sys.modules["piper"] = m
import config        # noqa: E402
import controller    # noqa: E402


class FakeTts:
    def __init__(self, name, models_dir, sample_rate=22050):
        self.name, self.sample_rate = name, sample_rate

    def synth(self, text, speed=1.0):
        time.sleep(0.05)
        n = int(len(text) * 0.012 / speed * self.sample_rate)   # ~12 ms of sound per letter
        return np.full(n, 1000, np.int16), 0.05


def draw_photo(path, lines, with_page=True):
    img = np.full((1500, 2000, 3), 60, np.uint8)               # dark table
    if with_page:
        pg = np.full((1300, 950, 3), 245, np.uint8)
        for k, line in enumerate(lines):
            cv2.putText(pg, line, (60, 120 + 60 * k), cv2.FONT_HERSHEY_SIMPLEX, 1.1,
                        (20, 20, 20), 2, cv2.LINE_AA)
        M = cv2.getRotationMatrix2D((475, 650), 5, 1.0)        # page turned by 5 degrees
        img[100:1400, 500:1450] = cv2.warpAffine(pg, M, (950, 1300), borderValue=(60, 60, 60))
    cv2.imwrite(str(path), img)


def main():
    tmp = Path(tempfile.mkdtemp(prefix="reader_test_"))
    draw_photo(tmp / "page.jpg", ["The reader takes a photo of the page.",
                                  "Then it cleans the image and reads it.",
                                  "Each sentence is spoken with Piper.",
                                  "The user can pause at any time.",
                                  "This is the end of the test page."])
    draw_photo(tmp / "blank_page.jpg", [])
    draw_photo(tmp / "table.jpg", [], with_page=False)
    (tmp / "models").mkdir()
    cfg = config.load(overrides=[f"image_path={tmp / 'page.jpg'}", f"models_dir={tmp / 'models'}",
                                 f"log_dir={tmp}", "camera_source=file"])
    for v in (config.lang_info(cfg)["voice"], cfg["errors"]["voice"]):
        (tmp / "models" / f"{v}.onnx").touch()
    controller.Tts = FakeTts

    ctl = controller.Controller(cfg, fake_audio=True)
    said, beeps = [], []
    say, bp = ctl.say_error, ctl.beep
    ctl.say_error = lambda n, rid: (said.append(n), say(n, rid))
    ctl.beep = lambda: (beeps.append(ctl.state), bp())
    failed = []

    def wait(cond, t=60):
        t0 = time.time()
        while not cond() and time.time() - t0 < t:
            time.sleep(0.02)
        return cond()

    def check(name, ok):
        print(("PASS  " if ok else "FAIL  ") + name)
        if not ok:
            failed.append(name)

    ctl.handle("repeat")
    check("ĐỌC LẠI khi chưa có trang -> lỗi 5, không píp", said == [5] and beeps == [])
    ctl.handle("pause")
    check("TẠM DỪNG khi không có gì -> không làm gì, không píp", beeps == [])

    beeps.clear()
    ctl.handle("capture")
    check("CHỤP -> píp ngay", beeps == ["CAPTURING"])
    check("trang bình thường -> bắt đầu đọc", wait(lambda: ctl.state == "READING"))
    check("đọc hết trang -> DONE + píp", wait(lambda: ctl.state == "DONE") and beeps[-1] == "DONE")

    beeps.clear()
    ctl.handle("repeat")
    check("ĐỌC LẠI sau khi đọc xong -> đọc lại + píp", ctl.state == "READING" and beeps == ["READING"])

    time.sleep(0.3)
    ctl.handle("pause")
    pos = (ctl.player.i, ctl.player.pos)
    time.sleep(0.5)
    check("TẠM DỪNG khi đang đọc -> dừng ngay", ctl.player.paused and (ctl.player.i, ctl.player.pos) == pos)
    ctl.handle("pause")
    time.sleep(0.3)
    check("bấm lần nữa -> đọc tiếp từ chỗ đã dừng",
          not ctl.player.paused and ctl.player.i == pos[0] and ctl.player.pos > pos[1])

    ctl.handle("pause")
    ctl.handle("repeat")
    check("ĐỌC LẠI khi đang tạm dừng -> bỏ tạm dừng, đọc từ đầu", not ctl.player.paused and ctl.player.i == 0)

    beeps.clear()
    s0 = ctl.player.speed
    ctl.handle("speed")
    check("TỐC ĐỘ -> píp + tốc độ mới", beeps != [] and ctl.player.speed != s0)

    ctl.handle("capture")
    time.sleep(0.05)
    ctl.handle("pause")
    time.sleep(3)
    check("TẠM DỪNG khi đang xử lý -> không bắt đầu đọc", ctl.state in ("CAPTURING", "PROCESSING"))
    ctl.handle("pause")
    check("bấm lần nữa -> xử lý tiếp rồi đọc", wait(lambda: ctl.state == "READING"))

    ctl.handle("capture")
    time.sleep(0.05)
    beeps.clear()
    n_said = len(said)
    ctl.handle("repeat")
    check("ĐỌC LẠI khi đang xử lý -> không làm gì, không píp", beeps == [] and len(said) == n_said)

    first = ctl.session
    ctl.handle("capture")
    check("CHỤP khi đang xử lý -> huỷ phiên cũ, phiên mới đọc được",
          wait(lambda: ctl.state == "READING") and ctl.session is not first and first.cancelled)

    for name, n in (("missing.jpg", 1), ("table.jpg", 2), ("blank_page.jpg", 4)):
        cfg["image_path"] = str(tmp / name)
        said.clear()
        ctl.handle("capture")
        check(f"{name} -> lỗi {n}, về IDLE, xoá phiên",
              wait(lambda: ctl.state == "IDLE" and said == [n]) and ctl.session is None)

    said.clear()
    ctl.handle("repeat")
    check("ĐỌC LẠI sau khi lỗi -> lỗi 5", said == [5])

    cfg["image_path"] = str(tmp / "page.jpg")
    cfg["capture"]["blur_threshold"] = 1e9
    said.clear()
    ctl.handle("capture")
    check("độ nét dưới ngưỡng -> lỗi 3", wait(lambda: said == [3]))

    ctl.close()
    print(f"\n{'ALL PASS' if not failed else str(len(failed)) + ' FAILED'}  (log: {tmp / 'timings.csv'})")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
