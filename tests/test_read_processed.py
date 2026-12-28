"""
test_read_processed.py - check the "Pi photo -> processed_out/*.png -> laptop reads it aloud" loop
without a Pi, a camera, a Piper voice or a sound card.

    python tests/test_read_processed.py

Part 1  Controller with debug.processed_dir: the session writes <name>_page.png and
        <name>_clean.png (no half-written .tmp.png left behind).
Part 2  tools/read_processed.py on those PNG files: OCR -> text file -> sentences -> player
        (fake voice + fake sound card) -> the sentences are really "played".
What this does NOT test: the rsync copy from the real Pi and the real laptop speaker
(see docs/cong-viec-con-lai.md, Việc 3A).
"""
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "tools"))

import test_controller as tc   # noqa: E402  (also puts code/ on sys.path and fakes piper)
import config                  # noqa: E402
import controller              # noqa: E402
import read_processed as rp    # noqa: E402

LINES = ["The reader takes a photo of the page.",
         "Then it cleans the image and reads it.",
         "Each sentence is spoken with Piper.",
         "The user can pause at any time.",
         "This is the end of the test page."]


def main():
    tmp = Path(tempfile.mkdtemp(prefix="reader_test_rp_"))
    out_dir = tmp / "processed_out"
    tc.draw_photo(tmp / "page.jpg", LINES)
    (tmp / "models").mkdir()
    cfg = config.load(overrides=[f"image_path={tmp / 'page.jpg'}", f"models_dir={tmp / 'models'}",
                                 f"log_dir={tmp}", "camera_source=file", "audio.fake=true",
                                 f"debug.processed_dir={out_dir}", "debug.photo_dir=",
                                 # a name that never exists: 127.0.0.1 has an SSH server on the Pi
                                 # and would ask for a password
                                 "dev.pi_host=nobody@pi.invalid", f"dev.local_dir={out_dir}"])
    for v in (config.lang_info(cfg)["voice"], cfg["errors"]["voice"]):
        (tmp / "models" / f"{v}.onnx").touch()
    controller.Tts = tc.FakeTts
    failed = []

    def check(name, ok):
        print(("PASS  " if ok else "FAIL  ") + name)
        if not ok:
            failed.append(name)

    def wait(cond, t=60):
        t0 = time.time()
        while not cond() and time.time() - t0 < t:
            time.sleep(0.05)
        return cond()

    # ---- part 1: the controller writes the processed images -------------------------
    ctl = controller.Controller(cfg, fake_audio=True)
    ctl.handle("capture")
    check("phiên bình thường vẫn đọc được khi bật processed_dir", wait(lambda: ctl.state == "DONE"))
    wait(lambda: len(list(out_dir.glob("*_clean.png"))) == 1 and len(list(out_dir.glob("*_page.png"))) == 1, 10)
    check("có 1 file _page.png và 1 file _clean.png", len(list(out_dir.glob("*_page.png"))) == 1
          and len(list(out_dir.glob("*_clean.png"))) == 1)
    check("không còn file .tmp.png ghi dở", not list(out_dir.glob("*.tmp.png")))
    ctl.handle("capture")                        # close right after the first sentence (--bench)
    wait(lambda: ctl.first_audio.is_set())
    ctl.close()
    check("đóng chương trình ngay sau câu đầu -> vẫn ghi đủ ảnh, không ghi dở",
          len(list(out_dir.glob("*_page.png"))) == 2 and len(list(out_dir.glob("*_clean.png"))) == 2
          and not list(out_dir.glob("*.tmp.png")))
    for f in sorted(out_dir.glob("*-002_*.png")):
        f.unlink()                               # part 2 works on one page

    cfg["debug"]["processed_dir"] = ""
    before = set(out_dir.iterdir())
    ctl = controller.Controller(cfg, fake_audio=True)
    ctl.handle("capture")
    wait(lambda: ctl.state == "DONE")
    time.sleep(0.5)
    check("processed_dir = \"\" -> không ghi thêm file nào (sản phẩm)", set(out_dir.iterdir()) == before)
    ctl.close()

    # ---- part 2: read_processed on those files ----------------------------------------
    imgs = rp.find_images(cfg, "clean")
    check("find_images thấy ảnh _clean.png", len(imgs) == 1)
    res = rp.process_image(imgs[0], cfg)
    text, sentences, info = res if res else ("", [], {})
    check("OCR ra chữ từ ảnh PNG đã xử lý", "reader" in text.lower() and "page" in text.lower())
    check("tách được câu", len(sentences) >= 3)
    check("lưu text cạnh ảnh (<tên>_clean.txt)", imgs[0].with_suffix(".txt").exists())

    truth = tmp / "truth.txt"
    truth.write_text(" ".join(LINES), encoding="utf-8")
    c = rp.cer(text, truth)
    print(f"      (CER của ảnh thử: {100 * c:.1f} %)")
    check("tính được CER so với ground truth", 0 <= c < 0.5)

    import tts as tts_module
    tts_module.Tts = tc.FakeTts                            # no Piper in this test
    sp = rp.Speaker(cfg)
    t0 = time.time()
    sp.say(sentences)
    check("Speaker phát hết các câu (giọng giả, loa giả)",
          sp.player.stats["audio_s"] > 1.0 and time.time() - t0 < 30)
    sp.close()

    check("pull khi không có Pi -> báo lỗi nhẹ nhàng, không văng", rp.pull(cfg) is False)

    sys.argv = ["read_processed.py", "--no-pull", "--no-audio"] + [f"--set={s}" for s in
                [f"models_dir={tmp / 'models'}", f"dev.local_dir={out_dir}"]]
    rp.main()
    check("chạy main() với --no-pull --no-audio không lỗi", True)

    print(f"\n{'ALL PASS' if not failed else str(len(failed)) + ' FAILED'}  (files: {tmp})")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
