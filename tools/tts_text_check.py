"""
tts_text_check.py - find out WHERE a voice goes wrong: in the synthesis or in the speaker.

For every sentence of a text it makes the sound with Piper (no speaker involved) and prints
how long it is, how loud, how much silence is at the start, and any error. It also writes one
WAV file with all sentences, so the same sound can be played on any device.

    python tools/tts_text_check.py --lang vi                              # text: dataset/ground_truth/vi_p05.txt
    python tools/tts_text_check.py --lang vi --text dataset/ground_truth/vi_p03.txt
    python tools/tts_text_check.py --lang en --max 15                     # only the first 15 sentences

Reading the table:
    ERROR           Piper stopped on this sentence (the Player would stop here, too)
    SHORT / QUIET   the sound is much shorter / quieter than the text suggests: synthesis problem
    everything OK   the sound is made correctly -> if you still do not hear it, the problem is
                    in playing (speaker, sleep between sentences, E11), not in Piper.
Run from the project root. Log: eval/results/tts_text_check_<lang>.txt
"""
import argparse
import sys
import time
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "code"))

import config                      # noqa: E402
import textproc                    # noqa: E402
from tts import Tts                # noqa: E402


def lead_silence_ms(a, sr, thr=300):
    idx = np.flatnonzero(np.abs(a.astype(np.int32)) > thr)
    return 1000.0 * (idx[0] if len(idx) else len(a)) / sr


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", default="vi")
    ap.add_argument("--text", default=None)
    ap.add_argument("--max", type=int, default=0)
    ap.add_argument("--set", action="append", default=[])
    a = ap.parse_args()
    cfg = config.load(overrides=a.set)
    text_path = Path(a.text) if a.text else ROOT / "dataset" / "ground_truth" / f"{a.lang}_p05.txt"
    text = text_path.read_text(encoding="utf-8")
    sents = textproc.split_sentences(text, cfg["textproc"]["max_chars"], cfg["textproc"].get("first_chunk", 0))
    if a.max:
        sents = sents[:a.max]
    voice = config.lang_info(cfg, a.lang)["voice"]
    tts = Tts(voice, config.path(cfg, cfg["models_dir"]), cfg["audio"]["sample_rate"])
    sr = tts.sample_rate
    print(f"voice {voice}   text {text_path.name}   {len(sents)} sentences   speed {cfg['tts']['speed']}")
    print(f"{'#':>3} {'chars':>5} {'sound s':>7} {'s/char':>7} {'peak':>6} {'lead ms':>7} {'synth s':>7}  note")

    lines, allaudio, bad = [], [], 0
    gap = np.zeros(int(cfg["tts"]["sentence_gap_s"] * sr), np.int16)
    for k, s in enumerate(sents, 1):
        try:
            t = time.perf_counter()
            audio, dt = tts.synth(s, cfg["tts"]["speed"])
        except Exception as e:            # the Player's producer thread would die here
            note = f"ERROR {type(e).__name__}: {e}"
            line = f"{k:>3} {len(s):>5} {'-':>7} {'-':>7} {'-':>6} {'-':>7} {'-':>7}  {note}  | {s[:60]}"
            print(line); lines.append(line); bad += 1
            continue
        dur = len(audio) / sr
        peak = int(np.abs(audio.astype(np.int32)).max()) if len(audio) else 0
        per = dur / max(1, len(s))
        notes = []
        if len(audio) == 0:
            notes.append("EMPTY")
        if per < 0.035:
            notes.append("SHORT")
        if peak < 3000:
            notes.append("QUIET")
        if notes:
            bad += 1
        line = (f"{k:>3} {len(s):>5} {dur:>7.2f} {per:>7.3f} {peak:>6} {lead_silence_ms(audio, sr):>7.0f} "
                f"{dt:>7.2f}  {' '.join(notes) or 'ok'}")
        if notes:
            line += f"  | {s[:60]}"
        print(line); lines.append(line)
        allaudio += [audio, gap]

    out = ROOT / "eval" / "results"
    out.mkdir(parents=True, exist_ok=True)
    (out / f"tts_text_check_{a.lang}.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    if allaudio:
        wavp = out / f"tts_text_check_{a.lang}.wav"
        with wave.open(str(wavp), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
            w.writeframes(np.concatenate(allaudio).tobytes())
        print(f"sound of all sentences -> {wavp}")
    print(f"{len(sents) - bad}/{len(sents)} sentences ok, {bad} with a problem")


if __name__ == "__main__":
    main()
