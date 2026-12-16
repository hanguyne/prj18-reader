"""
pipeline.py - photo -> list of sentences (everything before speech).

    sentences, info = process(img, cfg)
    info = {"page_found", "skew_deg", "t_pre", "t_ocr", "text"}
"""
import time

from config import lang_info
from ocr import ocr_text
from preprocess import preprocess
from textproc import split_sentences


def process(img, cfg, lang=None):
    pp, oc = cfg["preprocess"], cfg["ocr"]
    t = time.perf_counter()
    clean, pinfo = preprocess(img, pp["steps"], pp["long_side"])
    t_pre = time.perf_counter() - t

    t = time.perf_counter()
    text = ocr_text(clean, lang_info(cfg, lang)["ocr"], oc["oem"], oc["psm"],
                    oc.get("tessdata_dir"))
    t_ocr = time.perf_counter() - t

    sentences = split_sentences(text)
    return sentences, {"page_found": pinfo["page_found"], "skew_deg": pinfo["skew_deg"],
                       "t_pre": t_pre, "t_ocr": t_ocr, "text": text}
