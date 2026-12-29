"""
controller.py - the "brain" of the reader: 5 buttons, one session per photo.

Design: CLAUDE.md 1.1 (buttons, session) and 1.4a (beep, error table).

States
    IDLE        no page (start-up, or the last session ended with an error)
    CAPTURING   taking the photo
    PROCESSING  page -> sharpness -> clean -> OCR -> sentences
    READING     speaking the page (may be paused)
    DONE        page read to the end; its sentences are kept for REPEAT

Buttons (events from input_keyboard.py or input_gpio.py)
    capture   always: cancel the old session (delete its data), beep, start a new one
    pause     READING: stop/continue the sound at once
              CAPTURING/PROCESSING: pause after the current step / continue
              otherwise: nothing (no beep)
    repeat    READING or DONE: read the whole page again from the start (un-pause)
              CAPTURING/PROCESSING: nothing (no beep)
              IDLE: error 5 "Chưa có trang nào"
    back      READING or DONE: go back about tts.rewind_s (10 s) and read on (un-pause);
              from DONE it goes back from the end of the page
              CAPTURING/PROCESSING: nothing (no beep)
              IDLE: error 5 "Chưa có trang nào"
    speed     always: next speed in tts.speeds (1.0 -> 1.5 -> 0.5 -> 1.0 ...)
One beep = the action was carried out. The same beep marks the end of the page, and that the
device is ready after start-up.
Spoken messages are only the errors 1-5, always in Vietnamese (prompts.py).

The slow work runs in a worker thread; it stops at the next checkpoint when
a new CHỤP cancels its session, and waits there while TẠM DỪNG is on.
"""
import os
import threading
import time
import traceback

import config
from audio_out import AudioOut
from capture import Camera
from feedback import beep
from metrics import Metrics
from ocr import Stopped, spare_cores
import orient
from pipeline import clean_page, find_page, read_head, read_text, read_upright, sharpness, to_sentences
from player import Player
from prompts import Prompts
from textproc import rest_after
from tts import Tts

IDLE, CAPTURING, PROCESSING, READING, DONE = "IDLE", "CAPTURING", "PROCESSING", "READING", "DONE"


def _write_png(path, img):
    """Write a PNG so that nobody ever sees it half written (rsync may run at any time):
    write to <name>.tmp.png first, then rename."""
    import cv2
    tmp = path.with_name(path.stem + ".tmp.png")
    if cv2.imwrite(str(tmp), img, [cv2.IMWRITE_PNG_COMPRESSION, 3]):
        os.replace(tmp, path)


class Session:
    """Everything about one photo. Kept only in memory; dropped at the next CHỤP."""

    def __init__(self, sid, t0):
        self.id, self.t0 = sid, t0
        self.cancelled = False
        self.stop = threading.Event()    # set together with cancelled: ends a running OCR at once
        self.img = self.page = self.clean = None
        self.text, self.sentences = "", []
        self.pending = []                # processed images, written after the first sentence
        self.spoken = threading.Event()  # the first sentence is heard (or there is none)
        self.lang = None                 # "en" | "vi": language of this page (voice to use)


class Controller:
    def __init__(self, cfg, fake_audio=False):
        self.cfg = cfg
        self.cv = threading.Condition(threading.RLock())
        self.state = IDLE
        self.session = None
        self.proc_paused = False          # TẠM DỪNG while capturing/processing
        self.worker = None
        self.savers = []                  # threads writing processed images
        self.running = True
        self.n = 0
        self.run_id = time.strftime("%Y%m%d-%H%M%S")
        self.metrics = Metrics(config.path(cfg, cfg["log_dir"]) / "timings.csv")
        self._t_beep = self._t_pause = None
        self.first_audio = threading.Event()    # for --bench
        self.idle = threading.Event()           # set when a session ends (DONE or error)

        a, t = cfg["audio"], cfg["tts"]
        fake_audio = fake_audio or a.get("fake", False)       # no speaker yet: time it, play nothing
        self.out = AudioOut(a["sample_rate"], a["block"], a["device"], fake=fake_audio,
                            dither=a.get("dither_lsb", 0)).start()
        self.out.on_block = self._on_block
        self.system_check()
        # one Piper voice per page language; language auto loads both so that the language
        # of each page can be chosen without a delay (CLAUDE.md 1.4c, item 2)
        self.voices = {}
        for lg in config.page_languages(cfg):
            name = config.lang_info(cfg, lg)["voice"]
            self.voices[lg] = next((v for v in self.voices.values() if v.name == name), None) \
                or self._load_voice(name, required=True)
        self.tts = self.voices[config.default_lang(cfg)]
        self.player = Player(self.tts, self.out, speed=t["speed"],
                             lookahead=t.get("lookahead", 2), gap_s=t.get("sentence_gap_s", 0.15))
        err_name = cfg["errors"]["voice"]
        err_voice = next((v for v in self.voices.values() if v.name == err_name), None) \
            or self._load_voice(err_name, required=False)
        self.prompts = Prompts(err_voice, config.path(cfg, cfg["models_dir"]) / "prompts_cache")
        self.prompts.prepare()
        self.cam = Camera(cfg)

    # ------------------------------------------------------------ start-up
    def _system_error(self, msg):
        """Lỗi hệ thống: only printed and logged, never spoken (CLAUDE.md 1.4a)."""
        print("SYSTEM ERROR:", msg)
        self.metrics.log(self.run_id, "system_error", msg)

    def system_check(self):
        try:
            import pytesseract
            langs = pytesseract.get_languages(config="")
            need = config.lang_info(self.cfg)["ocr"].split("+")
            for lang in need:
                if lang not in langs:
                    self._system_error(f"Tesseract language '{lang}' is not installed")
        except Exception as e:
            self._system_error(f"Tesseract not found: {e}")

    def _load_voice(self, name, required):
        onnx = config.path(self.cfg, self.cfg["models_dir"]) / f"{name}.onnx"
        if not onnx.exists():
            self._system_error(f"Piper voice missing: {onnx}")
            if required:
                raise SystemExit(f"Download it:  cd models && python -m piper.download_voices {name}")
            return None
        return Tts(name, onnx.parent, self.cfg["audio"]["sample_rate"])

    # ------------------------------------------------------------ sounds
    def beep(self):
        self._t_beep = time.perf_counter()
        self.out.play_prompt(beep(self.out.sr))

    def ready(self):
        """Start-up is finished and the buttons work: one beep (CLAUDE.md 1.4a). The time since
        power-on is logged (docs/giai-doan-2.md C7). Not self.beep(): that measures press -> beep."""
        try:
            with open("/proc/uptime") as f:
                up = float(f.read().split()[0])
            self.metrics.log(f"{self.run_id}-btn", "ready_uptime_s", up)
            print(f"ready {up:.0f} s after power-on")
        except (OSError, ValueError):
            pass
        self.out.play_prompt(beep(self.out.sr))

    def say_error(self, n, rid):
        print(f"  ERROR {n}")
        self.metrics.log(rid, "error", n)
        audio = self.prompts.get(n)
        if audio is None:
            self._system_error(f"cannot speak error {n}: no Vietnamese voice")
        else:
            self.out.play_prompt(audio)

    def _on_block(self, kind):
        """Called by AudioOut after each 46 ms block: measure the reaction times."""
        now = time.perf_counter()
        if kind == "prompt" and self._t_beep is not None:
            self.metrics.log(f"{self.run_id}-btn", "t_beep_ms", (now - self._t_beep) * 1000)
            self._t_beep = None
        if kind != "speech" and self._t_pause is not None:
            self.metrics.log(f"{self.run_id}-btn", "t_pause_ms", (now - self._t_pause) * 1000)
            self._t_pause = None

    def set_state(self, s):
        if s != self.state:
            print(f"[{self.state} -> {s}]")
            self.state = s

    # ------------------------------------------------------------ buttons
    def handle(self, ev):
        t_press = time.perf_counter()
        with self.cv:
            st = self.state
            print(f"event {ev} in {st}")
            if ev == "capture":
                self._new_session(t_press)
            elif ev == "pause":
                if st == READING:
                    if self.player.toggle_pause():
                        self._t_pause = t_press
                    self.beep()
                elif st in (CAPTURING, PROCESSING):
                    self.proc_paused = not self.proc_paused
                    print("  processing", "paused (after this step)" if self.proc_paused else "continues")
                    self.cv.notify_all()
                    self.beep()
                # IDLE / DONE: nothing to pause -> no beep
            elif ev in ("repeat", "back"):
                if st in (READING, DONE) and self.session and self.session.sentences:
                    if ev == "repeat":
                        self.player.restart()                                   # whole page again
                    else:
                        self.player.rewind(self.cfg["tts"].get("rewind_s", 10))  # back about 10 s
                    self.set_state(READING)
                    self.beep()
                elif st == IDLE:
                    self.say_error(5, f"{self.run_id}-btn")
                # CAPTURING / PROCESSING: no text yet -> nothing, no beep
            elif ev == "speed":
                speeds = self.cfg["tts"]["speeds"]
                cur = self.player.speed
                s = speeds[(speeds.index(cur) + 1) % len(speeds)] if cur in speeds else 1.0
                self.player.set_speed(s)
                print(f"  speed {s}x")
                self.beep()
            elif ev == "quit":
                self.running = False

    def _new_session(self, t_press):
        old, old_worker = self.session, self.worker
        if old:
            old.stop.set()
            old.cancelled = True                 # the old worker stops at its next checkpoint
        self.player.stop()
        self.out.clear_prompts()                 # cut an error message that is still playing
        self.proc_paused = False
        self.cv.notify_all()                     # wake a worker waiting at a checkpoint
        self.n += 1
        s = Session(f"{self.run_id}-{self.n:03d}", t_press)
        self.session = s                         # old session data is dropped here
        self.idle.clear()
        self.first_audio.clear()
        self.set_state(CAPTURING)
        self.beep()
        self.worker = threading.Thread(target=self._run, args=(s, old_worker), daemon=True)
        self.worker.start()

    # ------------------------------------------------------------ worker
    def _checkpoint(self, s):
        """Between two steps: wait while paused; False if the session was cancelled."""
        with self.cv:
            while self.proc_paused and not s.cancelled:
                self.cv.wait()
            return not s.cancelled

    def _fail(self, s, n):
        """Errors 1-4: speak, drop the session, back to IDLE."""
        self.cam.photo_was(False)                # the next photo measures the light again
        with self.cv:
            if s.cancelled or s is not self.session:
                return
            self.session = None
            self.set_state(IDLE)
            self.say_error(n, s.id)
            self.idle.set()

    def _run(self, s, old_worker):
        if old_worker is not None:
            old_worker.join()                    # never use the camera twice at once
        reading = False
        try:
            reading = self._steps(s)
        except Stopped:
            pass                                 # a new CHỤP ended the OCR of this page
        except Exception:
            traceback.print_exc()                # a bug, not a user error: log only
            self._system_error(f"session {s.id}: unexpected error")
            with self.cv:
                if s is self.session:
                    self.session = None
                    self.set_state(IDLE)
                    self.idle.set()

        if s.pending:
            if not reading:
                s.spoken.set()                   # cancelled or an error: no sentence to wait for
            t = threading.Thread(target=self._write_pending, args=(s,), daemon=True)
            self.savers = [x for x in self.savers if x.is_alive()] + [t]
            t.start()

    @staticmethod
    def _write_pending(s):
        """Write the processed images when the first sentence is heard, so that saving
        does not slow down the OCR and the first sentence (5 s at the latest)."""
        s.spoken.wait(5)
        for path, img in s.pending:
            _write_png(path, img)
        if s.sentences and s.pending:            # what was really spoken (eval/eval_device.py)
            path = s.pending[0][0]
            path.with_name(path.name.rsplit("_", 1)[0] + "_spoken.txt").write_text(
                "\n".join(s.sentences) + "\n", encoding="utf-8")
        s.pending = []

    def _save_debug(self, s, name, img):
        """debug.save_images: keep the photo / page / clean image of each session
        in eval/debug/ (to find out why a page failed). Off in the product."""
        if img is not None and self.cfg.get("debug", {}).get("save_images"):
            import cv2
            d = config.path(self.cfg, self.cfg["log_dir"]).parent / "debug"
            d.mkdir(parents=True, exist_ok=True)
            cv2.imwrite(str(d / f"{s.id}_{name}.jpg"), img)

    def _save_processed(self, s, name, img):
        """debug.processed_dir: keep the straightened page ("page") and
        the final image Tesseract reads ("clean") as PNG, named like the kept photo:
        processed_out/2026-12-18_10-30-05_clean.png. Pull them to the laptop and read them
        aloud there with tools/read_processed.py, or show them with tools/show_steps.py.
        "" = off. Only noted here; _write_pending() writes them after the first sentence."""
        d = self.cfg.get("debug", {}).get("processed_dir") or ""
        if img is None or not d:
            return
        out = config.path(self.cfg, d)
        out.mkdir(parents=True, exist_ok=True)
        last = getattr(self.cam, "last_photo", None)
        stem = last.stem if last else s.id
        s.pending.append((out / f"{stem}_{name}.png", img))

    def _steps(self, s):
        cfg = self.cfg
        image = cfg["image_path"] if cfg["camera_source"] == "file" else "camera"
        log = lambda stage, v: self.metrics.log(s.id, stage, v, image)  # noqa: E731

        # 1. photo -> error 1
        if not self._checkpoint(s):
            return
        t = time.perf_counter()
        try:
            s.img, _ = self.cam.grab()
        except Exception as e:
            print("  camera:", e)
            s.img = None
        if s.img is None:
            return self._fail(s, 1)
        if getattr(self.cam, "last_photo", None):  # debug.photo_dir: the kept photo's name
            image = self.cam.last_photo.name     # goes in the "image" column of the log
            print("  photo:", self.cam.last_photo)
        log("t_cap", time.perf_counter() - t)
        self._save_debug(s, "1photo", s.img)
        if not self._checkpoint(s):
            return
        with self.cv:
            if s is self.session:
                self.set_state(PROCESSING)

        # 2. find the page -> error 2;  sharpness -> error 3
        t = time.perf_counter()
        s.page, pinfo = find_page(s.img, cfg)
        self._save_debug(s, "2page", s.page)
        if s.page is None:
            return self._fail(s, 2)
        turned = 0                                   # clockwise, degrees
        if (cfg.get("orient") or {}).get("enabled") and orient.on_its_side(s.page):
            s.page, turned = orient.rotate(s.page, 90), 90       # now the lines run across (maybe upside down)
        self._save_processed(s, "page", s.page)
        sharp = sharpness(s.page)
        log("sharpness", sharp)
        if sharp < cfg["capture"].get("blur_threshold", 0):
            return self._fail(s, 3)
        if not self._checkpoint(s):
            return

        # 3. clean the page (deskew, light, clahe)
        s.clean, cinfo = clean_page(s.page, cfg)
        log("t_pre", time.perf_counter() - t)
        log("skew_deg", cinfo["skew_deg"])
        self._save_debug(s, "3clean", s.clean)
        self._save_processed(s, "clean", s.clean)
        if not self._checkpoint(s):
            return

        # 4a. the top of the page first: speak it while the rest is being read
        t = time.perf_counter()
        head, hinfo = read_head(s.clean, cfg, s.stop)
        if head is None and 0 < hinfo.get("conf", 0) < cfg["early"].get("flip_conf", 70) \
                and (cfg.get("orient") or {}).get("enabled"):
            # hardly readable: upside down? Try the other way round (faster than asking Tesseract OSD)
            clean2 = orient.rotate(s.clean, 180)
            head, hinfo2 = read_head(clean2, cfg, s.stop)
            if head:
                hinfo = hinfo2
                s.page, s.clean = orient.rotate(s.page, 180), clean2
                turned += 180
                s.pending = []
                self._save_processed(s, "page", s.page)
                self._save_processed(s, "clean", s.clean)
        if hinfo.get("t_head"):
            log("t_head", time.perf_counter() - t)   # with the second try of a page upside down
        if not self._checkpoint(s):
            return
        if head:
            log("turn_deg", turned)
            if turned:
                print(f"  page turned by {turned} deg")
            return self._read_early(s, head, hinfo, log)

        # 4b. nothing to speak early: turn the page the right way up if needed, OCR + reading order (columns)
        t = time.perf_counter()
        turn = orient.start(s.page, cfg)             # which way up it is, is found during the OCR
        s.text, oinfo, s.page, s.clean = read_upright(s.page, s.clean, cfg, turn)
        log("t_ocr", oinfo["t_ocr"])
        log("t_read", time.perf_counter() - t)       # t_ocr + time lost for turning the page
        turned = (turned + oinfo["turn_deg"]) % 360
        log("turn_deg", turned)
        if turned:
            print(f"  page turned by {turned} deg ({oinfo.get('turn')})")
        if oinfo["turn_deg"]:
            s.pending = []                           # keep the images the right way up
            self._save_processed(s, "page", s.page)
            self._save_processed(s, "clean", s.clean)
        s.lang = oinfo.get("lang") or config.default_lang(cfg)
        if cfg["language"] == "auto":
            log("lang_" + s.lang, oinfo.get("vi_ratio", ""))      # logged value = vi_ratio
            print(f"  language {s.lang} (vi_ratio {oinfo.get('vi_ratio')}, {oinfo.get('n_words')} words"
                  f"{'' if oinfo.get('sure', True) else ', not sure -> default'})")
        if not self._checkpoint(s):
            return

        # 5. sentences -> error 4
        if cfg.get("debug", {}).get("save_images"):
            (config.path(cfg, cfg["log_dir"]).parent / "debug" / f"{s.id}_4text.txt").write_text(
                s.text, encoding="utf-8")
        s.sentences = to_sentences(s.text, cfg)
        log("n_sentences", len(s.sentences))
        cols = f", {oinfo['columns']} column(s)" if oinfo.get("columns") else ""
        print(f"  {len(s.sentences)} sentences, skew {cinfo['skew_deg']} deg{cols}")
        if not s.sentences:
            return self._fail(s, 4)
        if not self._checkpoint(s):              # paused here = start reading paused
            return

        # 6. read aloud
        return self._speak(s, s.sentences, log)

    def _speak(self, s, sentences, log, more=False):
        """Give the sentences to the player. more: the rest of the page follows with player.extend()."""
        def on_first():
            s.spoken.set()
            log("ttfa", time.perf_counter() - s.t0)
            if self.player.stats["first_synth_s"] is not None:
                log("t_tts1", self.player.stats["first_synth_s"])
            self.first_audio.set()

        def on_done(rtf):
            with self.cv:
                if s is not self.session:
                    return
                if rtf:
                    log("rtf", rtf)
                if self.player.stats["wait_blocks"]:  # the voice had to wait for the rest of the page
                    log("t_gap", self.player.stats["wait_blocks"] * self.out.block / self.out.sr)
                self.set_state(DONE)
                self.beep()                      # end of page: the same beep
                self.idle.set()

        with self.cv:
            if s.cancelled or s is not self.session:
                return False
            s.sentences = sentences
            self.cam.photo_was(True)
            self.player.load(sentences, on_first, on_done, tts=self.voices[s.lang], more=more)
            self.set_state(READING)
        return True

    def _read_early(self, s, head, hinfo, log):
        """The voice starts with `head` (the top of the page); meanwhile the whole page is read and
        the sentences after the head are added. Buttons work as always during this time."""
        s.lang = hinfo["lang"]
        if self.cfg["language"] == "auto":
            log("lang_" + s.lang, hinfo.get("vi_ratio", ""))
        print(f"  {len(head)} sentences from the top of the page, language {s.lang}")
        if not self._speak(s, list(head), log, more=True):
            return False
        s.spoken.wait(1.5)                       # first let Piper make sentence 1 with the whole CPU
        rest = []
        try:
            t = time.perf_counter()
            # the language is known now: only its own model (less wrong letters than vie+eng, and faster)
            s.text, oinfo = read_text(s.clean, self.cfg, lang=s.lang, stop=s.stop, threads=spare_cores())
            log("t_ocr", oinfo["t_ocr"])
            full = to_sentences(s.text, self.cfg)
            rest, share = rest_after(head, full)
            log("t_spare", self.player.spare())  # how much speech was left when the rest was ready
            log("n_sentences", len(head) + len(rest))
            print(f"  whole page read in {time.perf_counter() - t:.1f} s: {len(rest)} more sentences"
                  f" (top found again: {100 * share:.0f} %)")
        except Stopped:
            pass                                 # a new CHỤP
        except Exception:                        # a bug: only the top of the page is spoken
            traceback.print_exc()
            self._system_error(f"session {s.id}: the rest of the page could not be read")
        finally:                                 # also after an error: the page must come to its end
            with self.cv:
                if s is self.session and not s.cancelled:
                    s.sentences = head + rest
                    self.player.extend(rest)
        return True

    def close(self):
        with self.cv:
            if self.session:
                self.session.cancelled = True
                self.session.stop.set()
                self.session.spoken.set()
            self.cv.notify_all()
        if self.worker is not None:
            self.worker.join(10)                 # its OCR was told to stop; it hands over the images to write
        self.player.close()
        self.out.stop()
        for t in self.savers:                    # finish writing the processed images
            t.join(10)
        self.cam.close()
