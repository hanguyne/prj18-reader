"""
audio_out.py - one thread that keeps the sound card busy.

Every 46 ms (1024 samples at 22050 Hz) it asks: "what should I play now?"
    1. a short prompt (beep, spoken message) if one is waiting,
    2. otherwise the next block of the page being read (from the Player),
    3. otherwise silence.
Because the stream never stops, a beep or a pause reacts within one block.

fake=True: no sound card, the thread just waits the right time (for tests).
"""
import queue
import threading
import time

import numpy as np


class AudioOut:
    def __init__(self, sample_rate=22050, block=1024, device=None, fake=False, dither=0):
        self.sr, self.block, self.device, self.fake = sample_rate, block, device, fake
        self.dither = int(dither)          # 0 = digital silence; d > 0 = noise of +-d (out of 32767)
        self._rng = np.random.default_rng(1)
        self.source = None                 # function () -> int16 block or None
        self.prompts = queue.Queue()
        self._prompt, self._ppos = None, 0
        self._stop = threading.Event()
        self.on_block = None               # callback(kind) after each written block
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self):
        self._thread.start()
        return self

    def quiet(self, n):
        """n samples of "silence". With dither > 0 it is a very faint noise (+-dither out of
        32767, about -72 dBFS for 8): inaudible, but some USB / Bluetooth speakers switch their
        amplifier off after a short stretch of exact digital silence and then cut the first
        part of the next sound (docs/nhat-ky-loi.md, E11). dither = 0: exact zeros, as before."""
        if self.dither <= 0:
            return np.zeros(n, np.int16)
        return self._rng.integers(-self.dither, self.dither + 1, n).astype(np.int16)

    def stop(self):
        self._stop.set()
        self._thread.join(timeout=2)

    def play_prompt(self, audio):
        """Play a short sound now (interrupts the reading, which then continues)."""
        self.prompts.put(np.asarray(audio, dtype=np.int16))

    def clear_waiting(self):
        """Drop prompts that have not started yet (the current one finishes)."""
        while not self.prompts.empty():
            try:
                self.prompts.get_nowait()
            except queue.Empty:
                break

    def clear_prompts(self):
        """Drop all prompts, also the one playing now."""
        self.clear_waiting()
        self._prompt = None

    def _next(self):
        if self._prompt is None and not self.prompts.empty():
            self._prompt, self._ppos = self.prompts.get_nowait(), 0
        if self._prompt is not None:
            b = self._prompt[self._ppos:self._ppos + self.block]
            self._ppos += self.block
            if self._ppos >= len(self._prompt):
                self._prompt = None
            return b, "prompt"
        if self.source is not None:
            b = self.source()
            if b is not None and len(b):
                return b, "speech"
        return None, "silence"

    def _open(self):
        if self.fake:
            return None
        import sounddevice as sd
        stream = sd.OutputStream(samplerate=self.sr, channels=1, dtype="int16",
                                 blocksize=self.block, device=self.device)
        stream.start()
        return stream

    def _run(self):
        """Week 6: if the sound device fails (USB card unplugged, Bluetooth
        speaker off), wait and open it again instead of stopping for good."""
        while not self._stop.is_set():
            try:
                self._loop()
            except Exception as e:
                print("audio device error, retrying in 2 s:", e)
                self._stop.wait(2.0)
                self._rescan()

    def _rescan(self):
        """PortAudio lists the sound devices only once, when it starts. After power-on the USB
        speaker may appear later than the program: start PortAudio again to see it."""
        try:
            import sounddevice as sd
            sd._terminate()
            sd._initialize()
        except Exception as e:
            print("audio: cannot list the devices again:", e)

    def _loop(self):
        stream = self._open()
        try:
            while not self._stop.is_set():
                b, kind = self._next()
                if b is None:
                    b = self.quiet(self.block)
                elif len(b) < self.block:
                    b = np.concatenate([b, self.quiet(self.block - len(b))])
                if stream is None:
                    time.sleep(self.block / self.sr)
                else:
                    stream.write(b.reshape(-1, 1))
                if self.on_block:
                    self.on_block(kind)
        finally:
            if stream is not None:
                stream.stop()
                stream.close()
