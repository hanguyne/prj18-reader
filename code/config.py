"""
config.py - read config.yaml.

Every path in config.yaml is relative to the project root (where config.yaml is),
so "models" always means ~/prj18-reader/models.

Values can be changed from the command line without editing the file:
    python eval/eval_accuracy.py --set ocr.psm=6 --set preprocess.long_side=2400
"""
from pathlib import Path

import yaml

WEEK_DIR = Path(__file__).resolve().parents[1]          # .../prj18-reader


def _set(cfg, dotted, value):
    keys = dotted.split(".")
    d = cfg
    for k in keys[:-1]:
        d = d.setdefault(k, {})
    d[keys[-1]] = yaml.safe_load(value)                  # "6" -> 6, "[a, b]" -> list


def load(path=None, overrides=None):
    path = Path(path) if path else WEEK_DIR / "config.yaml"
    with open(path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    for item in overrides or []:
        key, _, value = item.partition("=")
        _set(cfg, key.strip(), value.strip())
    cfg["_week_dir"] = str(WEEK_DIR)
    return cfg


def path(cfg, p):
    """Turn a path from config.yaml into an absolute path."""
    p = Path(p).expanduser()
    return p if p.is_absolute() else (Path(cfg["_week_dir"]) / p).resolve()


def lang_info(cfg, lang=None):
    """Tesseract language code (and Piper voice) of a language: en, vi, or auto (= vie+eng)."""
    lang = lang or cfg["language"]
    return cfg["languages"][lang]


def default_lang(cfg):
    """Language used when the setting is not auto, or when auto cannot decide."""
    d = cfg.get("lang_detect", {}).get("default", "en")
    return d if cfg["language"] == "auto" else cfg["language"]


def page_languages(cfg):
    """Languages whose Piper voice must be loaded: both for auto, otherwise the one language."""
    return ["en", "vi"] if cfg["language"] == "auto" else [cfg["language"]]
