"""
feedback.py - the one beep of the reader (CLAUDE.md 1.4a).

The same short beep is used for:
  * a button press whose action is really carried out,
  * the end of the page,
  * the device is ready after start-up.
It is made with numpy (no TTS), so it is ready instantly (< 200 ms).

    out.play_prompt(beep(out.sr))
"""
import numpy as np


def beep(sr=22050, freq=880, dur=0.12, volume=0.35):
    t = np.arange(int(dur * sr)) / sr
    wave = np.sin(2 * np.pi * freq * t)
    fade = int(0.01 * sr)                       # 10 ms fade in/out: no "click"
    env = np.ones_like(wave)
    env[:fade] = np.linspace(0, 1, fade)
    env[-fade:] = np.linspace(1, 0, fade)
    return (wave * env * volume * 32767).astype(np.int16)
