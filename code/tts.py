"""
tts.py - Piper neural TTS, one sentence at a time.

    tts = Tts("en_US-lessac-medium", "models")
    audio, seconds = tts.synth("Hello there.", speed=1.25)   # int16 numpy array

Speed: Piper has `length_scale` = how long each sound lasts.
length_scale = 1 / speed  ->  speed 1.25 = 25 % faster.
"""
import time
from pathlib import Path

import numpy as np

try:                                    # piper-tts >= 1.9
    from piper_tts import PiperVoice, SynthesisConfig
except ImportError:                     # piper-tts 1.3 - 1.8
    from piper import PiperVoice, SynthesisConfig


class Tts:
    def __init__(self, voice, models_dir, sample_rate=22050):
        onnx = Path(models_dir) / f"{voice}.onnx"
        if not onnx.exists():
            raise SystemExit(
                f"Voice not found: {onnx}\n"
                f"  cd {Path(models_dir)} && python -m piper.download_voices {voice}")
        t = time.perf_counter()
        self.voice = PiperVoice.load(str(onnx))
        self.load_s = time.perf_counter() - t
        self.name = voice
        self.voice_rate = self.voice.config.sample_rate
        self.sample_rate = sample_rate          # rate of the sound card stream

    def synth(self, text, speed=1.0):
        """Return (int16 mono audio at self.sample_rate, synthesis time in s)."""
        t = time.perf_counter()
        cfg = SynthesisConfig(length_scale=1.0 / speed)
        parts = [c.audio_int16_array for c in self.voice.synthesize(text, syn_config=cfg)]
        audio = np.concatenate(parts) if parts else np.zeros(0, np.int16)
        if self.voice_rate != self.sample_rate and len(audio):
            audio = resample(audio, self.voice_rate, self.sample_rate)
        return audio, time.perf_counter() - t


def resample(audio, src, dst):
    """Simple linear resampling (only needed if a voice is not 22050 Hz)."""
    n = int(round(len(audio) * dst / src))
    x = np.linspace(0, len(audio) - 1, n)
    return np.interp(x, np.arange(len(audio)), audio).astype(np.int16)
