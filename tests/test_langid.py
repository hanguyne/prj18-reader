"""
test_langid.py - check the language detection (CLAUDE.md 1.4c, item 2).

    python tests/test_langid.py

1. langid.py: English / Vietnamese / too short / Vietnamese without marks / decomposed marks
2. pipeline.read_text(): fixed language, auto one_pass, auto two_pass, cannot decide
   (Tesseract is replaced by a fake that counts the calls)
3. real Tesseract on two drawn pages (needs `vie` installed and the DejaVu font; skipped otherwise)
4. controller: language auto picks the Piper voice of the page language
Prints PASS or FAIL for each check; the last line is ALL PASS when every check passed.
"""
import sys
import tempfile
import time
import unicodedata
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
import test_controller as tc            # noqa: E402  (sets up sys.path and a Piper stub)
import config                           # noqa: E402
import controller                       # noqa: E402
import langid                           # noqa: E402
import pipeline                         # noqa: E402

EN = "The reader takes a photo of the page, cleans the image and reads every sentence aloud."
VI = "Máy đọc sách giúp người khiếm thị nghe được nội dung của các trang in một cách dễ dàng."
VI_PLAIN = "May doc sach giup nguoi khiem thi nghe duoc noi dung cua cac trang in mot cach de dang."

failed = []


def check(name, ok):
    print(("PASS  " if ok else "FAIL  ") + name)
    if not ok:
        failed.append(name)


def test_langid():
    check("tiếng Anh -> en", langid.detect(EN)[0] == "en")
    check("tiếng Việt -> vi", langid.detect(VI)[0] == "vi")
    check("tiếng Việt viết bằng ký tự NFD -> vi", langid.detect(unicodedata.normalize("NFD", VI))[0] == "vi")
    check("quá ít từ -> None (không chắc)", langid.detect("Xin chào bạn")[0] is None)
    check("không có chữ -> None", langid.detect("12 34 56 7.8 - 9")[0] is None)
    r_en, _ = langid.vi_ratio(EN)
    r_vi, _ = langid.vi_ratio(VI)
    check("tỉ lệ en = 0, tỉ lệ vi > 0.5", r_en == 0.0 and r_vi > 0.5)
    check("tiếng Anh có một từ mượn có dấu vẫn là en",
          langid.detect(EN + " A small café was open.")[0] == "en")
    check("ngưỡng đổi được", langid.detect(VI, vi_threshold=0.99)[0] == "en")
    # known limit, written down on purpose: Vietnamese typed with no marks cannot be told from English
    check("giới hạn đã biết: tiếng Việt không dấu bị coi là en", langid.detect(VI_PLAIN)[0] == "en")


def test_read_text():
    calls = []

    def fake(img, cfg, lang=None):
        calls.append(lang)
        text = VI if lang in ("vi", "auto") and fake.page == "vi" else (EN if fake.page == "en" else "ok ok")
        return text, {"t_ocr": 0.5, "columns": 1}

    real = pipeline.page_text
    pipeline.page_text = fake
    try:
        cfg = config.load()
        cfg["language"] = "vi"
        fake.page = "vi"
        calls.clear()
        _, info = pipeline.read_text(None, cfg)
        check("language vi: một lần OCR bằng vi, lang=vi", calls == ["vi"] and info["lang"] == "vi")

        cfg["language"] = "auto"
        cfg["lang_detect"]["mode"] = "one_pass"
        calls.clear()
        _, info = pipeline.read_text(None, cfg)
        check("auto one_pass trang việt: 1 lần OCR (auto), lang=vi", calls == ["auto"] and info["lang"] == "vi")
        check("one_pass: t_ocr = t_ocr1, t_ocr2 = 0", info["t_ocr"] == 0.5 and info["t_ocr2"] == 0.0)

        cfg["lang_detect"]["mode"] = "two_pass"
        calls.clear()
        _, info = pipeline.read_text(None, cfg)
        check("auto two_pass trang việt: OCR auto rồi OCR lại bằng vi", calls == ["auto", "vi"])
        check("two_pass: t_ocr = tổng hai lần", abs(info["t_ocr"] - 1.0) < 1e-9 and info["lang"] == "vi")

        fake.page = "en"
        calls.clear()
        _, info = pipeline.read_text(None, cfg)
        check("auto two_pass trang anh: OCR lại bằng en", calls == ["auto", "en"] and info["lang"] == "en")

        fake.page = "short"
        cfg["language"], cfg["lang_detect"]["default"] = "auto", "en"
        calls.clear()
        _, info = pipeline.read_text(None, cfg)
        check("không chắc: dùng default, không OCR lại", calls == ["auto"] and info["lang"] == "en"
              and info["sure"] is False)
    finally:
        pipeline.page_text = real


def test_real_tesseract():
    try:
        import pytesseract
        from PIL import Image, ImageDraw, ImageFont
        if "vie" not in pytesseract.get_languages(config=""):
            raise RuntimeError("no vie")
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 34)
    except Exception as e:
        print("SKIP  Tesseract thật trên trang vẽ:", e)
        return

    def page(text):
        im = Image.new("L", (1700, 700), 255)
        d = ImageDraw.Draw(im)
        words, line, y = text.split(), "", 40
        for w in words:
            if d.textlength(line + " " + w, font=font) > 1600:
                d.text((40, y), line, font=font, fill=0)
                line, y = w, y + 60
            else:
                line = (line + " " + w).strip()
        d.text((40, y), line, font=font, fill=0)
        return np.array(im)

    cfg = config.load()
    cfg["language"] = "auto"
    for mode in ("one_pass", "two_pass"):
        cfg["lang_detect"]["mode"] = mode
        for want, text in (("en", EN + " " + EN), ("vi", VI + " " + VI)):
            _, info = pipeline.read_text(page(text), cfg)
            check(f"Tesseract thật, {mode}, trang {want} -> {info['lang']} (vi_ratio {info['vi_ratio']})",
                  info["lang"] == want)


def test_controller():
    tmp = Path(tempfile.mkdtemp(prefix="reader_langid_"))
    tc.draw_photo(tmp / "page.jpg", ["The reader takes a photo of the page.",
                                     "Then it cleans the image and reads it."])
    (tmp / "models").mkdir()
    cfg = config.load(overrides=[f"image_path={tmp / 'page.jpg'}", f"models_dir={tmp / 'models'}",
                                 f"log_dir={tmp}", "debug.processed_dir=", "camera_source=file", "language=auto"])
    for lg in ("en", "vi"):
        (tmp / "models" / f"{config.lang_info(cfg, lg)['voice']}.onnx").touch()
    controller.Tts = tc.FakeTts
    ctl = controller.Controller(cfg, fake_audio=True)
    check("auto: nạp cả hai giọng", set(ctl.voices) == {"en", "vi"})
    check("giọng tiếng Việt cũng là giọng báo lỗi (nạp một lần)", ctl.prompts.tts is ctl.voices["vi"])

    for lang, text in (("vi", VI), ("en", EN), ("vi", VI)):
        controller.read_upright = lambda page, clean, c, turn, lang_=lang, text_=text: (
            text_, {"t_ocr": 0.01, "lang": lang_, "vi_ratio": 0.5, "n_words": 14, "sure": True, "turn_deg": 0},
            page, clean)
        ctl.handle("capture")
        t = time.time()
        while not ctl.first_audio.is_set() and time.time() - t < 30:
            time.sleep(0.05)
        want = config.lang_info(cfg, lang)["voice"]
        check(f"trang {lang}: Player dùng giọng {want}", ctl.player.tts.name == want)
    ctl.close()


if __name__ == "__main__":
    test_langid()
    test_read_text()
    test_real_tesseract()
    test_controller()
    print("\nALL PASS" if not failed else f"\n{len(failed)} FAILED: {failed}")
    sys.exit(1 if failed else 0)
