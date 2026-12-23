"""
sentence_lengths.py - input data of the SystemC comparison (compare.py), made on the laptop.

For every capture in eval/results/pi_20261223/device_captures.csv: read processed_out/<name>_clean.png again
(the image Tesseract read on the Pi), split the text into sentences and synthesize each sentence
with the same Piper voice, to know how long its audio is.

    .venv/bin/python modeling/systemc/sentence_lengths.py      # about 5 minutes

Output: sentences.csv = image, page, chars (length of the text), sentence_s (audio of each sentence, s;
without the pause between sentences).
"""
import sys
from pathlib import Path

import cv2
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "code"))
import config                                             # noqa: E402
from pipeline import read_text, to_sentences              # noqa: E402
from tts import Tts                                       # noqa: E402


def main():
    cfg = config.load(overrides=["language=auto"])
    voices, rows = {}, []
    for r in pd.read_csv(ROOT / "eval" / "results" / "pi_20261223" / "device_captures.csv").itertuples():
        img = cv2.imread(str(ROOT / "processed_out" / f"{Path(r.image).stem}_clean.png"), cv2.IMREAD_GRAYSCALE) \
            if (ROOT / "processed_out" / f"{Path(r.image).stem}_clean.png").exists() else None
        if img is None:
            print(f"{r.image}: no _clean image here, skipped")
            continue
        if r.lang not in voices:
            voices[r.lang] = Tts(config.lang_info(cfg, r.lang)["voice"], config.path(cfg, cfg["models_dir"]))
        text, _ = read_text(img, cfg)
        secs = [len(voices[r.lang].synth(s, 1.0)[0]) / voices[r.lang].sample_rate for s in to_sentences(text, cfg)]
        rows.append({"image": r.image, "page": r.trang, "chars": len(text),
                     "sentence_s": " ".join(f"{s:.2f}" for s in secs)})
        print(f"{r.image} {r.trang}: {len(secs)} sentences, {sum(secs):.0f} s", flush=True)
    pd.DataFrame(rows).to_csv(HERE / "sentences.csv", index=False)


if __name__ == "__main__":
    main()
