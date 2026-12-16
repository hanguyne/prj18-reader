"""
player.py - Player v0: read a list of sentences aloud, sentence by sentence.

Two threads work at the same time:
  * producer (here): turns sentence i+1, i+2 into sound with Piper
  * AudioOut (audio_out.py): asks next_block() every 46 ms and plays it
So while sentence 1 is playing, sentence 2 is already being prepared.

Controls (week 2): pause/resume, repeat the current sentence, speed.
A new speed is used for sentences that are not synthesized yet.
(Week 3 / Player v1: step back, re-synthesize waiting sentences, beep.)
"""
import threading
import time

import numpy as np


class Player:
    def __init__(self, tts, audio_out, speed=1.0, lookahead=2, gap_s=0.15):
        self.tts, self.out = tts, audio_out
        self.speed, self.lookahead = speed, lookahead
        self.gap = np.zeros(int(gap_s * audio_out.sr), np.int16)   # pause between sentences
        self.cv = threading.Condition()
        self.sentences, self.cache = [], {}
        self.i = 0               # sentence being played
        self.pos = 0             # sample position inside it
        self.gen = 0             # +1 at every new page -> old results are thrown away
        self.active = self.paused = False
        self.on_first_audio = self.on_done = None
        self._first = False
        self.stats = {"synth_s": 0.0, "audio_s": 0.0, "first_synth_s": None}
        audio_out.source = self.next_block
        threading.Thread(target=self._producer, daemon=True).start()

    # ---------------------------------------------------------- commands
    def load(self, sentences, on_first_audio=None, on_done=None):
        with self.cv:
            self.gen += 1
            self.sentences, self.cache = list(sentences), {}
            self.i = self.pos = 0
            self.active, self.paused = bool(sentences), False
            self.on_first_audio, self.on_done = on_first_audio, on_done
            self._first = True
            self.stats = {"synth_s": 0.0, "audio_s": 0.0, "first_synth_s": None}
            self.cv.notify_all()

    def toggle_pause(self):
        with self.cv:
            self.paused = not self.paused
            return self.paused

    def repeat(self):
        """Start the current sentence again."""
        with self.cv:
            self.pos = 0

    def set_speed(self, speed):
        with self.cv:
            self.speed = speed             # v0: only sentences not yet synthesized

    def stop(self):
        with self.cv:
            self.gen += 1
            self.active = False
            self.sentences, self.cache = [], {}
            self.cv.notify_all()

    # ------------------------------------------------- AudioOut asks this
    def next_block(self):
        done_cb = first_cb = None
        with self.cv:
            if not self.active or self.paused:
                return None
            if self.i >= len(self.sentences):
                self.active = False
                done_cb = self.on_done
                block = None
            elif self.i not in self.cache:
                return None                # not synthesized yet (underrun) -> silence
            else:
                audio = self.cache[self.i]
                n = self.out.block
                block = audio[self.pos:self.pos + n]
                self.pos += n
                if self.pos >= len(audio):  # sentence finished -> next one
                    self.cache.pop(self.i - 1, None)
                    self.i += 1
                    self.pos = 0
                    self.cv.notify_all()   # producer may prepare one more
                if self._first:
                    self._first = False
                    first_cb = self.on_first_audio
        if first_cb:
            first_cb()
        if done_cb:
            done_cb(self.rtf())
        return block

    def rtf(self):
        s = self.stats
        return s["synth_s"] / s["audio_s"] if s["audio_s"] else None

    # ------------------------------------------------------- producer
    def _next_job(self):
        """Index of the next sentence to synthesize, or None."""
        if not self.active:
            return None
        for j in range(self.i, min(self.i + 1 + self.lookahead, len(self.sentences))):
            if j not in self.cache:
                return j
        return None

    def _producer(self):
        while True:
            with self.cv:
                j = self._next_job()
                while j is None:
                    self.cv.wait()
                    j = self._next_job()
                gen, text, speed = self.gen, self.sentences[j], self.speed
            audio, dt = self.tts.synth(text, speed)          # slow part, outside the lock
            audio = np.concatenate([audio, self.gap])
            with self.cv:
                if gen != self.gen:                          # page changed meanwhile
                    continue
                self.cache[j] = audio
                self.stats["synth_s"] += dt
                self.stats["audio_s"] += len(audio) / self.out.sr
                if j == 0:
                    self.stats["first_synth_s"] = dt
                self.cv.notify_all()
