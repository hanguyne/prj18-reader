"""
tts_check.py - find out WHY the beginning of a spoken sentence sounds cut
("Recycling" heard as "ecycling"). Development tool, not part of the product.
(docs/nhat-ky-loi.md, E11)

    python tools/tts_check.py                          # 3 test sentences
    python tools/tts_check.py "Recycling saves energy." "Streaming the speech."
    python tools/tts_check.py --lang en --speed 1.0

It uses the same Piper voice and the same Tts class as the product, and makes
each sentence in 3 ways:
    plain   exactly like the product does now
    sp1     one extra "space" sound put in front of the sentence's sounds
    sp3     three of them (a little more silence before the first word)
Every version is saved twice in processed_out/tts_check/ (not in Git):
    NN_<way>.wav       the sound as it is
    NN_<way>_pad.wav   the same sound with 0.5 s of silence before it and after it
The table printed for every file shows:
    lead_ms     silence before the first sound (below 5 % of the loudest point)
    start_%     loudness in the first 2 ms, in % of the loudest point.
                lead_ms > 5 or start_% near 0  = the sound grows from silence (normal);
                lead_ms near 0 AND start_% > 10 = the file starts "in the middle" of a sound
                                                  = the beginning is cut.

How to read the result (the point of the 2 files):
    * listen to NN_plain.wav and NN_plain_pad.wav   (ffplay -autoexit file.wav)
      - cut in the first, NOT cut in the _pad file  -> the sound card / player cuts the start
        (it wakes up late). The product keeps the stream open, so it is not affected;
        a fix would be a short lead-in silence.
      - cut in BOTH files, start_% high             -> the voice model cuts the start
      - cut in BOTH files, start_% near 0           -> the first sound is there but very weak
        (e.g. "A", "It", "Re-"): normal English reduction, not a bug
    * then listen to NN_sp1 / NN_sp3: if the cut is gone, tell me which one.
"""
import argparse
import sys
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
import config                                          # noqa: E402

TESTS = ["Recycling saves energy and raw materials.",
         "Streaming the speech sentence by sentence hides most of the computation time.",
         "Early navigators decorated empty oceans with sea monsters."]


def start_stats(audio, sr):
    """(lead_ms, start_pct) of a mono int16 array."""
    a = np.abs(audio.astype(np.float32))
    peak = float(a.max()) if len(a) else 0.0
    if peak <= 0:
        return 0.0, 0.0
    idx = np.flatnonzero(a > 0.05 * peak)
    lead = 1000.0 * (idx[0] if len(idx) else len(a)) / sr
    n = max(1, int(0.002 * sr))
    return lead, 100.0 * float(a[:n].max()) / peak


def write_wav(path, audio, sr):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(np.asarray(audio, np.int16).tobytes())


def synth_sentences(tts, text, speed, n_space):
    """Like Tts.synth(), but with n_space "space" sounds put before the first sound
    of every sentence Piper finds in `text`. Returns int16 audio at the voice rate."""
    from tts import SynthesisConfig
    v = tts.voice
    cfg = SynthesisConfig(length_scale=1.0 / speed)
    parts = []
    for ph in v.phonemize(text):
        if not ph:
            continue
        ph = [" "] * n_space + list(ph)
        ids = v.phonemes_to_ids(ph)
        audio = v.phoneme_ids_to_audio(ids, cfg)
        if isinstance(audio, tuple):
            audio = audio[0]
        audio = np.asarray(audio, np.float32)
        if cfg.normalize_audio:
            m = float(np.max(np.abs(audio)))
            audio = audio / m if m > 1e-8 else np.zeros_like(audio)
        parts.append(np.clip(audio * 32767.0, -32768, 32767).astype(np.int16))
    return np.concatenate(parts) if parts else np.zeros(0, np.int16)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("sentences", nargs="*", help="sentences to try (default: 3 test sentences)")
    ap.add_argument("--lang", default=None, help="en | vi (default: language in config.yaml)")
    ap.add_argument("--speed", type=float, default=1.0)
    ap.add_argument("--set", action="append", default=[], help="config override")
    args = ap.parse_args()

    cfg = config.load(overrides=args.set)
    from tts import Tts
    voice = config.lang_info(cfg, args.lang)["voice"]
    print(f"Loading voice {voice} ...")
    tts = Tts(voice, config.path(cfg, cfg["models_dir"]), cfg["audio"]["sample_rate"])
    sr = tts.voice_rate
    out = config.path(cfg, "processed_out") / "tts_check"
    out.mkdir(parents=True, exist_ok=True)
    pad = np.zeros(int(0.5 * sr), np.int16)

    print(f"\n{'sentence':34s} {'way':6s} {'lead_ms':>8s} {'start_%':>8s}   file")
    for k, text in enumerate(args.sentences or TESTS, 1):
        for way, n in (("plain", 0), ("sp1", 1), ("sp3", 3)):
            try:
                audio = synth_sentences(tts, text, args.speed, n)
            except Exception as e:            # other piper version: use the product's own way
                if n:
                    print(f"{text[:34]:34s} {way:6s}  skipped: {type(e).__name__}: {e}")
                    continue
                audio, _ = tts.synth(text, args.speed)
                sr = tts.sample_rate
            lead, pct = start_stats(audio, sr)
            f = out / f"{k:02d}_{way}.wav"
            write_wav(f, audio, sr)
            write_wav(out / f"{k:02d}_{way}_pad.wav", np.concatenate([pad, audio, pad]), sr)
            flag = "  <- starts abruptly (cut?)" if (pct > 10 and lead < 5) else ""
            print(f"{text[:34]:34s} {way:6s} {lead:8.0f} {pct:8.1f}   {f.name}{flag}")
    print(f"\nFiles are in {out}\nListen:  ffplay -autoexit {out}/01_plain.wav   (then 01_plain_pad.wav, 01_sp1.wav ...)")


if __name__ == "__main__":
    main()
