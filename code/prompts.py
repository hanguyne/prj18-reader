"""
prompts.py - the spoken error messages (CLAUDE.md 1.4a, error table).

Spoken messages are used ONLY for errors, always in Vietnamese, whatever the
language of the page. They are made once with the Vietnamese Piper voice and
cached in models/prompts_cache/, so later they play instantly.

    p = Prompts(tts_vi, cache_dir)       # tts_vi = None if the voice is missing
    p.prepare()                          # at start-up
    audio = p.get(2)                     # error number 1..5 -> int16 audio or None
"""
import hashlib
from pathlib import Path

import numpy as np

ERRORS = {
    1: "Lỗi camera. Hãy bấm chụp lại.",
    2: "Không thấy trang. Hãy đặt lại trang rồi bấm chụp.",
    3: "Ảnh bị mờ. Hãy giữ yên trang rồi bấm chụp lại.",
    4: "Không tìm thấy chữ trên trang.",
    5: "Chưa có trang nào. Hãy bấm chụp.",
}


class Prompts:
    def __init__(self, tts, cache_dir):
        self.tts = tts
        self.cache_dir = Path(cache_dir)
        self.mem = {}

    def _file(self, text):
        h = hashlib.md5(f"{self.tts.name}|{self.tts.sample_rate}|{text}".encode()).hexdigest()[:12]
        return self.cache_dir / f"{self.tts.name}_{h}.npy"

    def get(self, n):
        """Audio of error n, or None when there is no Vietnamese voice (system error)."""
        if self.tts is None:
            return None
        if n not in self.mem:
            text = ERRORS[n]
            f = self._file(text)
            if f.exists():
                audio = np.load(f)
            else:
                audio, _ = self.tts.synth(text, 1.0)
                self.cache_dir.mkdir(parents=True, exist_ok=True)
                np.save(f, audio)
            self.mem[n] = audio
        return self.mem[n]

    def prepare(self):
        for n in ERRORS:
            self.get(n)
