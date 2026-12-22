"""
ocr.py - call Tesseract.

ocr_text()   whole page -> plain text, Tesseract decides the reading order.
ocr_words()  every word with its box and confidence -> layout.py puts the
             words in reading order itself (columns, page number removed ...).
page_text()  chooses one of the two with  layout.method  in config.yaml
             (xycut = layout.py, tesseract = Tesseract's own order).
             With  table.enabled: true  it first looks for tables with ruling
             lines (table.py); a page with a table is read cell by cell, a page
             without one exactly as before.

Which trained model ("tessdata") is used  (ocr.tessdata in config.yaml):
    apt   the files installed by apt (Ubuntu/Pi OS: the "fast" models)
    fast  models/tessdata_fast/  (downloaded from github.com/tesseract-ocr/tessdata_fast)
    best  models/tessdata_best/  (more accurate, slower)
"""
import os
import time

import cv2
import pytesseract

import config


def tess_config(oem=1, psm=3, tessdata_dir=None):
    cfg = f"--oem {oem} --psm {psm}"
    if tessdata_dir:
        cfg += f' --tessdata-dir "{tessdata_dir}"'
    return cfg


def tessdata_dir(cfg):
    kind = cfg["ocr"].get("tessdata", "apt")
    if kind in (None, "apt"):
        return None
    d = config.path(cfg, cfg["models_dir"]) / f"tessdata_{kind}"
    if not d.exists():
        raise SystemExit(f"{d} not found: download the .traineddata files into it")
    return str(d)


def to_rgb(img):
    return img if img.ndim == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2RGB)


def ocr_text(img, lang="eng", oem=1, psm=3, tdir=None):
    """Whole page -> text. Lines of one paragraph joined, one paragraph per line."""
    raw = pytesseract.image_to_string(to_rgb(img), lang=lang, config=tess_config(oem, psm, tdir))
    paras = [" ".join(p.split()) for p in raw.split("\n\n")]
    return "\n".join(p for p in paras if p)


def ocr_words(img, lang="eng", oem=1, psm=3, tdir=None):
    """Every recognized word: text, conf (0-100), box (x, y, w, h), Tesseract ids."""
    d = pytesseract.image_to_data(to_rgb(img), lang=lang, config=tess_config(oem, psm, tdir),
                                  output_type=pytesseract.Output.DICT)
    words = []
    for k in range(len(d["text"])):
        t = d["text"][k].strip()
        if not t:
            continue
        words.append({"text": t, "conf": float(d["conf"][k]),
                      "x": d["left"][k], "y": d["top"][k], "w": d["width"][k], "h": d["height"][k],
                      "block": d["block_num"][k], "par": d["par_num"][k], "line": d["line_num"][k]})
    return words


def page_text(img, cfg, lang=None):
    """OCR + reading order. Returns (text with one paragraph per line, info)."""
    from layout import order_words
    tess_lang = config.lang_info(cfg, lang)["ocr"]
    oc = cfg["ocr"]
    tdir = tessdata_dir(cfg)
    if oc.get("threads"):                              # CPU threads of Tesseract
        os.environ["OMP_THREAD_LIMIT"] = str(oc["threads"])
    method = cfg.get("layout", {}).get("method", "tesseract")
    t = time.perf_counter()
    t_table = None
    if (cfg.get("table") or {}).get("enabled"):        # tables with ruling lines: cell by cell (table.py)
        from table import read_with_tables
        paras, tinfo = read_with_tables(
            img, cfg, lambda im: ocr_words(im, tess_lang, oc["oem"], oc["psm"], tdir))
        if paras is not None:
            tinfo["t_ocr"] = time.perf_counter() - t
            return "\n".join(paras), tinfo
        t_table = tinfo["t_table_s"]                    # no table: read the page as before
    if method == "tesseract":
        text = ocr_text(img, tess_lang, oc["oem"], oc["psm"], tdir)
        info = {}
    else:
        words = ocr_words(img, tess_lang, oc["oem"], oc["psm"], tdir)
        paras, info = order_words(words, img.shape, cfg.get("layout", {}))
        text = "\n".join(paras)
    if t_table is not None:
        info["tables"], info["t_table_s"] = 0, t_table
    info["t_ocr"] = time.perf_counter() - t
    return text, info


def tesseract_threads():
    """Tesseract may use several CPU threads (OpenMP). OMP_THREAD_LIMIT sets it."""
    return os.environ.get("OMP_THREAD_LIMIT", "default")
