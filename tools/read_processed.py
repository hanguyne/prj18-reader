"""
read_processed.py - read the processed images of the Pi aloud on the laptop (development tool).

The loop to test the text steps quickly:

    Pi      press CHỤP  ->  photo -> page -> clean   saved as  processed_out/<name>_clean.png
    laptop  python tools/read_processed.py
                pull processed_out/ from the Pi (rsync)
                -> OCR (Tesseract) -> reading order -> sentences     (steps after "clean")
                -> Piper voice -> the LAPTOP speaker (not the Pi speaker)

Run from the project root. The Pi must run with debug.processed_dir set (it is in config.yaml):
    python code/main.py --set camera_source=picamera --set audio.fake=true

Language: auto by default - each page is OCR'd with vie+eng, its language is detected
(code/langid.py) and it is read with the English or the Vietnamese voice. --lang en | vi = fixed.

Examples
    python tools/read_processed.py                    # pull, read the newest clean image aloud
    python tools/read_processed.py --no-pull          # newest clean image already on the laptop
                                                      # (e.g. made by tools/preprocess_photo.py)
    python tools/read_processed.py --lang en          # fixed language, no detection
    python tools/read_processed.py --watch            # keep pulling; read every NEW image at once
    python tools/read_processed.py --all              # read all clean images, oldest first
    python tools/read_processed.py --no-pull          # no Pi: use the files already in processed_out/
    python tools/read_processed.py --no-audio         # OCR only (text + sentences, no sound)
    python tools/read_processed.py a_clean.png b_clean.png   # these files (no pull)
    python tools/read_processed.py --truth dataset/ground_truth/en_p03.txt   # also print the CER
    python tools/read_processed.py --kind page        # the page image (before deskew) instead of clean
    python tools/read_processed.py --speed 1.25 --set ocr.psm=6 --set layout.method=xycut

For every image it prints the text, the number of sentences and the time of each step, and
saves the text next to the image (<name>_clean.txt) so it can be compared later.
Ctrl+C stops the sound; in --watch mode it stops the program.
"""
import argparse
import re
import subprocess
import sys
import threading
import time
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))

import config  # noqa: E402

PUNCT = {"‘": "'", "’": "'", "“": '"', "”": '"', "–": "-", "—": "-", "…": "...", "|": "I"}


# ----------------------------------------------------------------------------- pull
def pull(cfg):
    """rsync processed_out/ from the Pi. Returns True if it worked."""
    dev = cfg.get("dev", {})
    src = f"{dev['pi_host']}:{dev['pi_dir'].rstrip('/')}/"
    local = config.path(cfg, dev.get("local_dir", "processed_out"))
    local.mkdir(parents=True, exist_ok=True)
    cmd = ["rsync", "-a", "--exclude", "*.tmp.png",
           "-e", "ssh -o ConnectTimeout=5", src, f"{local}/"]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    except FileNotFoundError:
        print("  rsync not found: install it (sudo apt install rsync) or use --no-pull")
        return False
    except subprocess.TimeoutExpired:
        print("  rsync timed out (is the Pi on?)")
        return False
    if r.returncode != 0:
        print(f"  pull from {src} failed (rsync code {r.returncode}): {r.stderr.strip()[:300]}")
        print("  -> using the files already in", local)
        return False
    return True


def find_images(cfg, kind):
    local = config.path(cfg, cfg.get("dev", {}).get("local_dir", "processed_out"))
    # oldest first, by the time the file was made (not by name: the names
    # "2026-12-18_14-18-47" and "20261218-141412-007" would sort in the wrong order)
    return sorted((p for p in local.glob(f"*_{kind}.png") if ".tmp." not in p.name),
                  key=lambda p: (p.stat().st_mtime, p.name))


# ----------------------------------------------------------------------------- text
def norm(s):
    s = unicodedata.normalize("NFC", s)
    for a, b in PUNCT.items():
        s = s.replace(a, b)
    return re.sub(r"\s+", " ", s).strip()


def cer(text, truth_file):
    import jiwer
    ref = norm(Path(truth_file).read_text(encoding="utf-8"))
    return jiwer.cer(ref, norm(text))


def read_image(path):
    import cv2
    img = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    for _ in range(3):                              # a file that is still being copied
        if img is not None:
            break
        time.sleep(0.5)
        img = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
    return img


def process_image(path, cfg, lang=None, truth=None):
    """processed image -> (text, sentences, info). Prints each step; saves <name>.txt."""
    from pipeline import read_text, to_sentences
    img = read_image(path)
    if img is None:
        print(f"  cannot read {path}")
        return None
    print(f"\n=== {path.name}  ({img.shape[1]}x{img.shape[0]})")
    text, info = read_text(img, cfg, lang)
    sentences = to_sentences(text, cfg)
    path.with_suffix(".txt").write_text(text + "\n", encoding="utf-8")
    print(text if text else "(no text)")
    if "vi_ratio" in info:                              # language auto: what was found
        print(f"--- language {info['lang']} (vi_ratio {info['vi_ratio']}, {info.get('n_words')} words"
              f"{'' if info.get('sure', True) else ', not sure -> default'})")
    cols = f", {info['columns']} column(s)" if info.get("columns") else ""
    print(f"--- OCR {info['t_ocr']:.2f} s, {len(sentences)} sentences{cols}"
          f"  -> {path.with_suffix('.txt').name}")
    if truth:
        print(f"--- CER vs {Path(truth).name}: {100 * cer(text, truth):.2f} %")
    if not sentences:
        print("--- No sentences: on the device this is error 4 'Không tìm thấy chữ trên trang.'")
    return text, sentences, info


# ----------------------------------------------------------------------------- sound
class Speaker:
    """Piper voices + the laptop's sound card (same Player and AudioOut as the product).

    One voice per language (en / vi), loaded the first time a page of that language is read,
    so with language auto an English page is read with the English voice and a Vietnamese
    page with the Vietnamese voice (like the device, controller.py)."""

    def __init__(self, cfg, speed=None):
        from audio_out import AudioOut
        from player import Player
        from tts import Tts
        self.cfg, self.speed, self._Player, self._Tts = cfg, speed, Player, Tts
        a = cfg["audio"]
        self.voices = {}                                # voice name -> Tts
        self.out = AudioOut(a["sample_rate"], a["block"], a["device"], fake=a.get("fake", False),
                            dither=a.get("dither_lsb", 0)).start()
        self.player = None

    def voice(self, lang):
        name = config.lang_info(self.cfg, lang)["voice"]
        if name not in self.voices:
            print(f"Loading voice {name} ...")
            self.voices[name] = self._Tts(name, config.path(self.cfg, self.cfg["models_dir"]),
                                          self.cfg["audio"]["sample_rate"])
        return self.voices[name]

    def say(self, sentences, lang=None):
        """lang: "en" | "vi" (the language found by OCR); None = the default language."""
        lang = lang if lang in ("en", "vi") else config.default_lang(self.cfg)
        tts = self.voice(lang)
        if self.player is None:
            t = self.cfg["tts"]
            self.player = self._Player(tts, self.out, speed=self.speed or t["speed"],
                                       lookahead=t.get("lookahead", 2),
                                       gap_s=t.get("sentence_gap_s", 0.15))
        done, first = threading.Event(), threading.Event()
        t0 = time.perf_counter()

        def on_first():
            print(f"--- sound starts after {time.perf_counter() - t0:.2f} s (voice only, no OCR)")
            first.set()

        print(f"--- reading in {'Vietnamese' if lang == 'vi' else 'English'} ({tts.name})")
        self.player.load(sentences, on_first, lambda rtf: done.set(), tts=tts)
        try:
            while not done.wait(0.2):
                pass
            time.sleep(0.6)                             # let the last block finish
        except KeyboardInterrupt:
            self.player.stop()
            print("\n--- stopped")
            raise

    def close(self):
        if self.player:
            self.player.stop()
        self.out.stop()


def audio_available():
    try:
        import sounddevice as sd
        sd.query_devices(kind="output")
        return True
    except Exception as e:
        print(f"No laptop speaker found ({e}): OCR only.")
        return False


# ----------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("files", nargs="*", help="PNG files to read (default: newest in processed_out/)")
    ap.add_argument("--no-pull", action="store_true", help="do not copy from the Pi first")
    ap.add_argument("--all", action="store_true", help="read all images (oldest first), not only the newest")
    ap.add_argument("--watch", action="store_true", help="keep pulling; read every new image")
    ap.add_argument("--every", type=float, default=3.0, help="seconds between two pulls in --watch")
    ap.add_argument("--kind", default="clean", choices=["clean", "page"], help="which processed image")
    ap.add_argument("--no-audio", action="store_true", help="OCR only, no sound")
    ap.add_argument("--speed", type=float, default=None, help="0.8 | 1.0 | 1.25 | 1.5")
    ap.add_argument("--lang", default="auto",
                    help="auto (default: detect each page, English voice for English, Vietnamese "
                         "voice for Vietnamese) | en | vi (fixed language)")
    ap.add_argument("--truth", default=None, help="ground-truth text file: also print the CER")
    ap.add_argument("--set", action="append", default=[], help="config override, e.g. ocr.psm=6")
    args = ap.parse_args()

    cfg = config.load(overrides=args.set)
    if args.lang:
        cfg["language"] = args.lang                     # this run only; config.yaml is not changed
    print(f"Language: {cfg['language']}")
    speaker = None
    if not args.no_audio and (cfg["audio"].get("fake") or audio_available()):
        speaker = Speaker(cfg, args.speed)

    def handle(paths):
        for p in paths:
            r = process_image(p, cfg, None, args.truth)
            if r and speaker and r[1]:
                speaker.say(r[1], r[2].get("lang"))

    try:
        if args.files:
            handle([Path(f) for f in args.files])
            return
        if not args.no_pull:
            print("Pulling from the Pi ...")
            pull(cfg)
        images = find_images(cfg, args.kind)
        if not images:
            print(f"No *_{args.kind}.png in {config.path(cfg, cfg['dev']['local_dir'])}. "
                  "Did the Pi take a photo with debug.processed_dir set?")
            if not args.watch:
                return
        if args.watch:
            seen = set() if args.all else set(images)
            print(f"Watching: press CHỤP on the Pi (Ctrl+C to stop). {len(seen)} old image(s) skipped.")
            while True:
                new = [p for p in find_images(cfg, args.kind) if p not in seen]
                if new:
                    seen.update(new)
                    handle(new)
                    print("\nWaiting for the next photo ...")
                time.sleep(args.every)
                if not args.no_pull:
                    pull(cfg)
        else:
            handle(images if args.all else images[-1:])
    except KeyboardInterrupt:
        print("\nBye.")
    finally:
        if speaker:
            speaker.close()


if __name__ == "__main__":
    main()
