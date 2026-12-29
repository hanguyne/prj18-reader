"""
player.py - Player v1: read a list of sentences aloud, sentence by sentence.

Two threads work at the same time:
  * producer (here): turns the next sentences into sound with Piper
  * AudioOut (audio_out.py): asks next_block() every 46 ms and plays it
While sentence 1 is playing, sentences 2 and 3 are already prepared.

Controls (CLAUDE.md 1.1):
  toggle_pause()   pause / resume (reacts within one 46 ms block)
  rewind(s)        go back about s seconds (button LÙI 10 S, CLAUDE.md 1.1): to the start of
                   the sentence that was playing s seconds ago, then read on (un-pause)
  restart()        read the whole page again from the beginning (button ĐỌC LẠI)
  set_speed(s)     new speed; sentences already prepared at the old speed are
                   thrown away and made again at the new speed

Each prepared sentence is kept in `cache` as (audio, speed it was made at).
Sentences already read stay in `cache` until the next page, so rewind() can go
back without making them again (22050 Hz int16 = 44 kB per second of speech:
a 3-minute page is about 8 MB).
"""
import threading

import numpy as np


class Player:
    def __init__(self, tts, audio_out, speed=1.0, lookahead=2, gap_s=0.15):
        self.tts, self.out = tts, audio_out
        self.speed, self.lookahead = speed, lookahead
        self.gap = audio_out.quiet(int(gap_s * audio_out.sr))      # faint noise if audio.dither_lsb > 0
        self.cv = threading.Condition()
        self.sentences, self.cache = [], {}
        self.i = 0               # sentence being played
        self.pos = 0             # sample position inside it
        self.gen = 0             # +1 at every new page -> old results are thrown away
        self.active = self.paused = False
        self.on_first_audio = self.on_done = None
        self._first = False
        self.more = False        # the rest of the page is still being read (extend())
        self._reset_stats()
        audio_out.source = self.next_block
        self.closed = False
        self._thread = threading.Thread(target=self._producer, daemon=True)
        self._thread.start()

    def _reset_stats(self):
        self.stats = {"synth_s": 0.0, "audio_s": 0.0, "first_synth_s": None, "underruns": 0, "wait_blocks": 0}

    # ---------------------------------------------------------- commands
    def load(self, sentences, on_first_audio=None, on_done=None, tts=None, more=False):
        """tts: the voice for this page (language auto: the voice of the detected language).
        more: these are only the first sentences, extend() brings the others. Until then the end
        of the list is not the end of the page: the player waits there in silence."""
        with self.cv:
            self.gen += 1
            if tts is not None:
                self.tts = tts
            self.sentences, self.cache = list(sentences), {}
            self.i = self.pos = 0
            self.active, self.paused = bool(sentences), False
            self.on_first_audio, self.on_done = on_first_audio, on_done
            self._first = True
            self.more = more
            self._reset_stats()
            self.cv.notify_all()

    def extend(self, sentences):
        """The other sentences of the page that load(..., more=True) started."""
        with self.cv:
            self.sentences = self.sentences + list(sentences)
            self.more = False
            self.cv.notify_all()

    def toggle_pause(self):
        with self.cv:
            self.paused = not self.paused
            return self.paused

    def restart(self):
        """Read the whole page again from the start (button ĐỌC LẠI). Un-pauses."""
        with self.cv:
            for j in [j for j in self.cache if self.cache[j][1] != self.speed]:
                del self.cache[j]                         # made at an old speed: make again at this one
            self.i = self.pos = 0
            self.paused = False
            self.active = bool(self.sentences)
            self.cv.notify_all()

    def _duration(self, j):
        """Seconds sentence j lasts at the current speed (from its audio if made, else a guess)."""
        if j in self.cache:
            audio, made_at = self.cache[j]
            return len(audio) / self.out.sr * made_at / self.speed
        return len(self.sentences[j]) / 14.0 / self.speed + len(self.gap) / self.out.sr   # ~14 letters/s

    def spare(self):
        """Seconds of speech left in the sentences known so far (0 = the voice is waiting)."""
        with self.cv:
            left = sum(self._duration(j) for j in range(self.i, len(self.sentences)))
            return max(0.0, left - self.pos / self.out.sr)

    def rewind(self, seconds):
        """Go back about `seconds`: to the start of the sentence that was playing then.
        Less than `seconds` into the page -> back to the first sentence. Un-pauses."""
        with self.cv:
            if not self.sentences:
                return False
            i = min(self.i, len(self.sentences))          # len(...) = page finished (DONE)
            back = seconds
            if i < len(self.sentences):
                back -= self.pos / self.out.sr            # part of the current sentence already heard
            while back > 0 and i > 0:
                i -= 1
                back -= self._duration(i)
            for j in [j for j in self.cache if j >= i and self.cache[j][1] != self.speed]:
                del self.cache[j]                         # made at an old speed: make again at this one
            self.i, self.pos = i, 0
            self.paused = False
            self.active = True
            self.cv.notify_all()
            return True

    def set_speed(self, speed):
        with self.cv:
            self.speed = speed       # _next_job() now sees the waiting sentences as "old"
            self.cv.notify_all()

    def stop(self):
        with self.cv:
            self.gen += 1
            self.active = self.more = False
            self.sentences, self.cache = [], {}
            self.cv.notify_all()

    def status(self):
        with self.cv:
            return {"active": self.active, "paused": self.paused, "index": self.i,
                    "n": len(self.sentences), "speed": self.speed}

    def close(self):
        """End of the program: stop, and wait until Piper has finished its sentence. A thread
        that is still inside Piper when Python exits can end the program with "Aborted"."""
        self.closed = True
        self.stop()
        self._thread.join(10)

    # ------------------------------------------------- AudioOut asks this
    def next_block(self):
        done_cb = first_cb = None
        with self.cv:
            if not self.active or self.paused:
                return None
            if self.i >= len(self.sentences) and self.more:
                self.stats["wait_blocks"] += 1           # silence: the rest of the page is not read yet
                return None
            if self.i >= len(self.sentences):
                self.active = False
                done_cb = self.on_done
                block = None
            elif self.i not in self.cache:
                if not self._first:
                    self.stats["underruns"] += 1     # speech waits for the synthesizer
                return None
            else:
                audio = self.cache[self.i][0]
                n = self.out.block
                block = audio[self.pos:self.pos + n]
                self.pos += n
                if self.pos >= len(audio):            # sentence finished -> next one
                    self.i += 1                        # (its audio stays in cache for rewind)
                    self.pos = 0
                    self.cv.notify_all()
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
        """Index of the next sentence to (re)synthesize, or None."""
        if not self.active:
            return None
        last = min(self.i + 1 + self.lookahead, len(self.sentences))
        for j in range(self.i, last):
            if j not in self.cache:
                return j
            playing_now = (j == self.i and self.pos > 0)
            if self.cache[j][1] != self.speed and not playing_now:
                return j                              # made at an old speed: make again
        return None

    def _producer(self):
        while True:
            with self.cv:
                j = self._next_job()
                while j is None and not self.closed:
                    self.cv.wait()
                    j = self._next_job()
                if self.closed:
                    return
                gen, text, speed, tts = self.gen, self.sentences[j], self.speed, self.tts
            audio, dt = tts.synth(text, speed)                 # slow part, outside the lock
            audio = np.concatenate([audio, self.gap])
            with self.cv:
                if gen != self.gen or speed != self.speed:     # page or speed changed meanwhile
                    continue
                if j == self.i and self.pos > 0:               # already playing the old one
                    continue
                self.cache[j] = (audio, speed)
                self.stats["synth_s"] += dt
                self.stats["audio_s"] += len(audio) / self.out.sr
                if j == 0 and self.stats["first_synth_s"] is None:
                    self.stats["first_synth_s"] = dt
                self.cv.notify_all()
