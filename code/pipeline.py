"""
pipeline.py - photo -> list of sentences, as separate steps.

The controller runs the steps one by one, so between two steps it can
pause (button TẠM DỪNG) or give up (a new CHỤP), and check the errors of
CLAUDE.md 1.4a in pipeline order:

    find_page(img, cfg)        -> page (gray, flattened) or None   -> error 2
    sharpness(page)            -> below the threshold               -> error 3
    clean_page(page, cfg)      -> clean image (deskew, light, clahe)
    read_text(clean, cfg)      -> text in reading order (Tesseract + layout.py), info incl. lang
    to_sentences(text, cfg)    -> [] means no text                  -> error 4

process(img, cfg) runs everything at once (used by run_v0.py and tests).
"""
import time

import config
from langid import detect
from ocr import page_text
from preprocess import page_opts, preprocess, sharpness  # noqa: F401  (sharpness used by the controller)
from textproc import split_sentences


def find_page(img, cfg):
    """Return (flattened gray page or None, info)."""
    pp = cfg["preprocess"]
    if "page" not in pp["steps"]:
        g, info = preprocess(img, [], pp["long_side"])
        return g, info                                  # page step switched off
    g, info = preprocess(img, ["page"], pp["long_side"], **page_opts(pp))
    return (g if info["page_found"] else None), info


def clean_page(page, cfg):
    pp = cfg["preprocess"]
    steps = [s for s in pp["steps"] if s != "page"]
    return preprocess(page, steps, pp["long_side"], **page_opts(pp))


def read_text(clean, cfg, lang=None):
    """OCR + reading order (layout.method: xycut = layout.py, tesseract = Tesseract's own).
    Returns (text with one paragraph per line, info: columns, mean_conf, t_ocr, lang).

    language: en | vi   one OCR with that language.
    language: auto      OCR with vie+eng, then guess the language of the page from the text
                        (langid.py). lang_detect.mode:
                          one_pass  keep that text
                          two_pass  OCR again with the guessed language only
                        info["lang"] = "en" | "vi" (the voice to use), info["vi_ratio"],
                        info["t_ocr1"], info["t_ocr2"] (0 for one_pass), info["t_ocr"] = their sum."""
    lang = lang or cfg["language"]
    if lang != "auto":
        text, info = page_text(clean, cfg, lang)
        info["lang"] = lang
        return text, info
    ld = cfg.get("lang_detect", {})
    text, info = page_text(clean, cfg, "auto")
    guess, ratio, n = detect(text, ld.get("vi_threshold", 0.15), ld.get("min_words", 8))
    chosen = guess or config.default_lang(cfg)
    info.update(lang=chosen, vi_ratio=round(ratio, 3), n_words=n, sure=guess is not None,
                t_ocr1=info["t_ocr"], t_ocr2=0.0)
    if ld.get("mode", "one_pass") == "two_pass" and guess is not None:
        text, info2 = page_text(clean, cfg, guess)
        info.update({k: v for k, v in info2.items() if k != "t_ocr"})
        info["t_ocr2"] = info2["t_ocr"]
    info["t_ocr"] = info["t_ocr1"] + info["t_ocr2"]
    return text, info


def to_sentences(text, cfg):
    tp = cfg.get("textproc", {})
    return split_sentences(text, tp.get("max_chars", 220), tp.get("first_chunk", 0))


def process(img, cfg, lang=None):
    """All steps at once (no error checks)."""
    pp = cfg["preprocess"]
    t = time.perf_counter()
    clean, pinfo = preprocess(img, pp["steps"], pp["long_side"], **page_opts(pp))
    t_pre = time.perf_counter() - t
    text, oinfo = read_text(clean, cfg, lang)
    sentences = to_sentences(text, cfg)
    return sentences, {"page_found": pinfo["page_found"], "skew_deg": pinfo["skew_deg"],
                       "columns": oinfo.get("columns"), "mean_conf": oinfo.get("mean_conf"),
                       "lang": oinfo.get("lang"),
                       "t_pre": t_pre, "t_ocr": oinfo["t_ocr"], "text": text}
