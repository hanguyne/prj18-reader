"""
ocr.py - call Tesseract.

ocr_text()   whole page -> plain text, Tesseract decides the reading order.
ocr_words()  every word with its box and confidence -> layout.py puts the
             words in reading order itself (columns, page number removed ...).
page_text()  chooses one of the two with  layout.method  in config.yaml
             (xycut = layout.py, tesseract = Tesseract's own order).
             With  table.enabled: true  it first looks for tables with ruling
             lines; a page with a table is read cell by cell, a page
             without one exactly as before.

Which trained model ("tessdata") is used  (ocr.tessdata in config.yaml):
    apt   the files installed by apt (Ubuntu/Pi OS: the "fast" models)
    fast  models/tessdata_fast/  (downloaded from github.com/tesseract-ocr/tessdata_fast)
    best  models/tessdata_best/  (more accurate, slower)
"""
import csv
import io
import os
import subprocess
import tempfile
import time

import cv2
import pytesseract

import config


class Stopped(Exception):
    """OCR was given up because its result is no longer needed."""


def spare_cores():
    """Threads for a Tesseract that runs beside something else (Piper, orientation detection).
    Never more busy threads than CPU cores: Tesseract's waiting threads keep their core busy, and with
    one thread too many the OCR takes 3 times as long, or minutes (docs/nhat-ky-loi.md E23)."""
    return max(1, (os.cpu_count() or 2) - 1)


def run_tesseract(img, lang, args, stop=None, threads=0):
    """Run Tesseract on an image and return its output. Same result as pytesseract, but it can be
    given up: stop = threading.Event, checked every 20 ms -> Tesseract is killed, Stopped raised.
    The image is Tesseract's stdin as an open file, NOT communicate(input=...): with a timeout,
    Python 3.11 (the Pi) stops sending the rest of the image after the first timeout and both
    programs wait for each other for ever (docs/nhat-ky-loi.md E22)."""
    if stop is not None and stop.is_set():
        raise Stopped
    ok, buf = cv2.imencode(".pgm" if img.ndim == 2 else ".ppm", img)
    with tempfile.TemporaryFile() as f:
        f.write(buf)
        f.seek(0)
        p = subprocess.Popen([pytesseract.pytesseract.tesseract_cmd, "stdin", "stdout", "-l", lang, *args],
                             stdin=f, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             env={**os.environ, "OMP_THREAD_LIMIT": str(threads)} if threads else None)
    while True:
        try:
            out, err = p.communicate(timeout=None if stop is None else 0.02)
            break
        except subprocess.TimeoutExpired:
            if stop.is_set():
                p.kill()
                p.communicate()
                raise Stopped from None
    if p.returncode:
        raise RuntimeError(f"tesseract: {err.decode(errors='replace').strip()[-300:]}")
    return out.decode("utf-8", errors="replace")


def tess_args(oem=1, psm=3, tdir=None):
    return ["--oem", str(oem), "--psm", str(psm)] + (["--tessdata-dir", str(tdir)] if tdir else [])


def tessdata_dir(cfg):
    kind = cfg["ocr"].get("tessdata", "apt")
    if kind in (None, "apt"):
        return None
    d = config.path(cfg, cfg["models_dir"]) / f"tessdata_{kind}"
    if not d.exists():
        raise SystemExit(f"{d} not found: download the .traineddata files into it")
    return str(d)


def ocr_text(img, lang="eng", oem=1, psm=3, tdir=None, stop=None, lists=True, threads=0):
    """Whole page -> text. Lines of one paragraph joined, one paragraph per line.
    lists: every item of a list, a form or a table of contents on its own line (layout.split_items)."""
    from layout import close_leaders, split_items
    n = 0
    if lists:
        img, n = close_leaders(img if img.ndim == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY))
    raw = run_tesseract(img, lang, tess_args(oem, psm, tdir), stop, threads).replace("\f", "")
    paras = [" ".join(g) for p in raw.split("\n\n") for g in (split_items(p.split("\n"), n > 0) if lists else [p.split()])]
    return "\n".join(p for p in paras if p)


def ocr_words(img, lang="eng", oem=1, psm=3, tdir=None, stop=None, threads=0):
    """Every recognized word: text, conf (0-100), box (x, y, w, h), Tesseract ids."""
    raw = run_tesseract(img, lang, tess_args(oem, psm, tdir) + ["tsv"], stop, threads)
    words = []
    for d in csv.DictReader(io.StringIO(raw), delimiter="\t", quoting=csv.QUOTE_NONE):
        t = (d["text"] or "").strip()
        if not t:
            continue
        words.append({"text": t, "conf": float(d["conf"]),
                      "x": int(d["left"]), "y": int(d["top"]), "w": int(d["width"]), "h": int(d["height"]),
                      "block": int(d["block_num"]), "par": int(d["par_num"]), "line": int(d["line_num"])})
    return words


def page_text(img, cfg, lang=None, stop=None, threads=0):
    """OCR + reading order (stop, threads: see run_tesseract; threads 0 = ocr.threads). Returns (text with one paragraph per line, info)."""
    from layout import close_leaders, order_words, read_page, read_with_tables
    tess_lang = config.lang_info(cfg, lang)["ocr"]
    oc = cfg["ocr"]
    tdir = tessdata_dir(cfg)
    threads = threads or oc.get("threads", 0)
    method = cfg.get("layout", {}).get("method", "tesseract")
    t = time.perf_counter()
    t_table = None
    if (cfg.get("table") or {}).get("enabled"):        # tables with ruling lines: cell by cell
        paras, tinfo = read_with_tables(
            img, cfg, lambda im, psm=None: ocr_words(im, tess_lang, oc["oem"], psm or oc["psm"], tdir, stop, threads))
        if paras is not None:
            tinfo["t_ocr"] = time.perf_counter() - t
            return "\n".join(paras), tinfo
        t_table = tinfo["t_table_s"]                    # no table: read the page as before
    if method == "tesseract":
        lay = cfg.get("layout", {}) or {}
        if lay.get("lists", True) and lay.get("aligned", True):       # tables without lines, letterheads
            page, n = close_leaders(img if img.ndim == 2 else cv2.cvtColor(img, cv2.COLOR_BGR2GRAY))
            paras, regions = read_page(
                page, cfg, lambda im, psm=None: ocr_words(im, tess_lang, oc["oem"], psm or oc["psm"], tdir, stop, threads), n > 0)
            text = "\n".join(paras)
        else:
            text = ocr_text(img, tess_lang, oc["oem"], oc["psm"], tdir, stop, lay.get("lists", True), threads)
        info = {}
    else:
        words = ocr_words(img, tess_lang, oc["oem"], oc["psm"], tdir, stop, threads)
        paras, info = order_words(words, img.shape, cfg.get("layout", {}))
        text = "\n".join(paras)
    if t_table is not None:
        info["tables"], info["t_table_s"] = 0, t_table
    info["t_ocr"] = time.perf_counter() - t
    return text, info


def top_text(clean, cfg, stop=None):
    """OCR of the top of the page only (layout.read_top). Returns (text or None, words)."""
    from layout import read_top
    oc = cfg["ocr"]
    gray = clean if clean.ndim == 2 else cv2.cvtColor(clean, cv2.COLOR_BGR2GRAY)
    return read_top(gray, cfg, lambda im: ocr_words(im, config.lang_info(cfg)["ocr"], oc["oem"], oc["psm"],
                                                    tessdata_dir(cfg), stop, oc.get("threads", 0)), cfg["early"].get("part", 0.35))
