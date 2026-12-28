"""
pipeline.py - photo -> list of sentences, as separate steps.

The controller runs the steps one by one, so between two steps it can
pause (button TẠM DỪNG) or give up (a new CHỤP), and check the errors of
CLAUDE.md 1.4a in pipeline order:

    find_page(img, cfg)        -> page (gray, flattened) or None   -> error 2
    sharpness(page)            -> below the threshold               -> error 3
    orient.start(page, cfg)    -> looks in the background which way up the page is (0/90/180/270)
    clean_page(page, cfg)      -> clean image (deskew, light, clahe)
    read_upright(page, clean, cfg, turn) -> like read_text(), but turns the page first if needed
    read_text(clean, cfg)      -> text in reading order (Tesseract + layout.py), info incl. lang
    to_sentences(text, cfg)    -> [] means no text                  -> error 4
"""
import threading

import config
import orient
from langid import detect
from ocr import Stopped, page_text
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


def read_upright(page, clean, cfg, turn):
    """read_text() for a page that may lie upside down or on its side. turn = orient.start(page, cfg).
    The page is read as it lies while `turn` is still looking, so that a page the right way up
    costs (almost) no extra time; when `turn` finds another direction, that reading is given up,
    the page is turned and read again.
    Returns (text, info, page, clean): the images the right way up, info["turn_deg"]."""
    if turn is None:
        text, info = read_text(clean, cfg)
        return text, {**info, "turn_deg": 0}, page, clean
    text = info = None
    if page.shape[1] <= page.shape[0]:                 # a page on its side: do not even try
        stop = threading.Event()
        turn.when_done(lambda: turn.result()[0] and stop.set())
        try:
            text, info = read_text(clean, cfg, stop=stop)
        except Stopped:
            pass
    deg, how = turn.result()
    if deg:
        page = orient.rotate(page, deg)
        clean = orient.rotate(clean, deg) if deg == 180 else clean_page(page, cfg)[0]
    if deg or text is None:
        text, info = read_text(clean, cfg)
    return text, {**info, "turn_deg": deg, "turn": how}, page, clean


def read_text(clean, cfg, lang=None, stop=None):
    """OCR + reading order (layout.method: xycut = layout.py, tesseract = Tesseract's own).
    Returns (text with one paragraph per line, info: columns, mean_conf, t_ocr, lang).

    language: en | vi   one OCR with that language.
    language: auto      OCR with vie+eng, then guess the language of the page from the text
                        (langid.py). lang_detect.mode:
                          one_pass  keep that text
                          two_pass  OCR again with the guessed language only
                        info["lang"] = "en" | "vi" (the voice to use), info["vi_ratio"],
                        info["t_ocr1"], info["t_ocr2"] (0 for one_pass), info["t_ocr"] = their sum."""
    kw = {} if stop is None else {"stop": stop}
    lang = lang or cfg["language"]
    if lang != "auto":
        text, info = page_text(clean, cfg, lang, **kw)
        info["lang"] = lang
        return text, info
    ld = cfg.get("lang_detect", {})
    text, info = page_text(clean, cfg, "auto", **kw)
    guess, ratio, n = detect(text, ld.get("vi_threshold", 0.15), ld.get("min_words", 8))
    chosen = guess or config.default_lang(cfg)
    info.update(lang=chosen, vi_ratio=round(ratio, 3), n_words=n, sure=guess is not None,
                t_ocr1=info["t_ocr"], t_ocr2=0.0)
    if ld.get("mode", "one_pass") == "two_pass" and guess is not None:
        text, info2 = page_text(clean, cfg, guess, **kw)
        info.update({k: v for k, v in info2.items() if k != "t_ocr"})
        info["t_ocr2"] = info2["t_ocr"]
    info["t_ocr"] = info["t_ocr1"] + info["t_ocr2"]
    return text, info


def to_sentences(text, cfg):
    tp = cfg.get("textproc", {})
    return split_sentences(text, tp.get("max_chars", 220), tp.get("first_chunk", 0))
