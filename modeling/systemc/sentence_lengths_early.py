"""
sentence_lengths_early.py - input data of compare_early.py, made on a laptop (about 5 minutes).

For every page of the measurement of 29/12 (eval/results/pi_20261229): draw dataset/pages/<page>.pdf as
an image, read its top and then the whole page with the same code as the product, and synthesize
every sentence with the same Piper voice, to know how long its audio is.
The page file is used and not the photos, because the photos of that day are not kept; the text
read on the Pi has 0.1 % wrong letters, so the sentences are nearly the same.

    .venv/bin/python modeling/systemc/sentence_lengths_early.py      # needs pdftoppm (poppler-utils)

Output: sentences_early.csv = page, chars (length of the text), n_head (sentences spoken from the top part),
head_letters (letters of each of them), sentence_s (audio of each sentence, s; without the pause).
"""
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "code"))
import config                                             # noqa: E402
from pipeline import clean_page, read_head, read_text, to_sentences   # noqa: E402
from textproc import rest_after                           # noqa: E402
from tts import Tts                                       # noqa: E402


def main():
    cfg = config.load(overrides=["language=auto"])
    pages = sorted(set(pd.read_csv(ROOT / "eval" / "results" / "pi_20261229" / "device_captures.csv")["trang"]))
    voices, rows = {}, []
    for page in pages:
        with tempfile.TemporaryDirectory() as d:
            subprocess.run(["pdftoppm", "-r", "205", "-png", "-singlefile",
                            str(ROOT / "dataset" / "pages" / f"{page}.pdf"), f"{d}/p"], check=True)
            img = cv2.imread(f"{d}/p.png")
        clean, _ = clean_page(img, cfg)
        head, info = read_head(clean, cfg)
        if head is None:
            print(f"{page}: not spoken early, skipped")
            continue
        text, _ = read_text(clean, cfg, lang=info["lang"])
        rest, _ = rest_after(head, to_sentences(text, cfg))
        lang = info["lang"]
        if lang not in voices:
            voices[lang] = Tts(config.lang_info(cfg, lang)["voice"], config.path(cfg, cfg["models_dir"]))
        secs = [len(voices[lang].synth(s, 1.0)[0]) / voices[lang].sample_rate for s in head + rest]
        rows.append({"page": page, "chars": len(text), "n_head": len(head),
                     "head_letters": " ".join(str(len(s)) for s in head),
                     "sentence_s": " ".join(f"{s:.2f}" for s in secs)})
        print(f"{page}: {len(head)} + {len(rest)} sentences, {sum(secs):.0f} s", flush=True)
    pd.DataFrame(rows).to_csv(HERE / "sentences_early.csv", index=False)


if __name__ == "__main__":
    main()
