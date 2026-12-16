"""
ocr.py - call Tesseract.

Week 2: whole page -> plain text (Tesseract decides the reading order itself).
"""
import os

import cv2
import pytesseract


def tess_config(oem=1, psm=3, tessdata_dir=None):
    cfg = f"--oem {oem} --psm {psm}"
    if tessdata_dir:
        cfg += f' --tessdata-dir "{tessdata_dir}"'
    return cfg


def to_rgb(img):
    if img.ndim == 2:
        return img
    return cv2.cvtColor(img, cv2.COLOR_BGR2RGB)


def ocr_text(img, lang="eng", oem=1, psm=3, tessdata_dir=None):
    """Return the text of the page. Lines of one paragraph are joined,
    paragraphs are separated by one newline."""
    raw = pytesseract.image_to_string(to_rgb(img), lang=lang,
                                      config=tess_config(oem, psm, tessdata_dir))
    paras = [" ".join(p.split()) for p in raw.split("\n\n")]
    return "\n".join(p for p in paras if p)


def tesseract_threads():
    """Tesseract may use several CPU threads (OpenMP). OMP_THREAD_LIMIT sets it."""
    return os.environ.get("OMP_THREAD_LIMIT", "default")
