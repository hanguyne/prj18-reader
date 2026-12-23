"""
tts_bench.py - T9: how fast is Piper on this computer?

    python tools/tts_bench.py               # voice of the current language
    python tools/tts_bench.py --lang vi     # (week 3+)

For 5 fixed sentences, at speed 1.0x and 1.25x, prints the synthesis time and
RTF = synthesis time / length of the audio.  RTF < 1 = faster than real time.
Results are also appended to eval/results/laptop/tts_bench.csv.
"""
import argparse
import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
import config                      # noqa: E402
from metrics import device_name    # noqa: E402
from tts import Tts                # noqa: E402

SENTENCES = {
    "en": ["Hello, this is a reader for the visually impaired.",
           "The printing press made books cheaper and helped more people learn to read.",
           "Rivers carry sand and small stones from the mountains to the sea.",
           "Please place the page under the camera and press the first button.",
           "A single bee may visit several hundred flowers in one day."],
    "vi": ["Xin chào, đây là máy đọc sách cho người khiếm thị.",
           "Thư viện là nơi yên tĩnh nhất trong trường học.",
           "Sông Hồng mang theo rất nhiều phù sa nên nước có màu đỏ nâu.",
           "Hãy đặt trang sách dưới camera rồi bấm nút thứ nhất.",
           "Tết Trung thu diễn ra vào ngày rằm tháng tám âm lịch."],
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", default=None)
    args = ap.parse_args()
    cfg = config.load()
    lang = args.lang or cfg["language"]
    voice = config.lang_info(cfg, lang)["voice"]
    tts = Tts(voice, config.path(cfg, cfg["models_dir"]), cfg["audio"]["sample_rate"])
    print(f"voice load: {tts.load_s:.2f} s, voice rate {tts.voice_rate} Hz")
    tts.synth("Warm up.")                      # the first call is slower: not measured

    out = config.path(cfg, cfg["log_dir"]) / "laptop" / "tts_bench.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    new = not out.exists()
    with open(out, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["device", "voice", "speed", "sentence", "synth_s", "audio_s", "rtf"])
        for speed in (1.0, 1.25):
            print(f"-- speed {speed}x")
            rtfs, times = [], []
            for k, s in enumerate(SENTENCES[lang], 1):
                audio, dt = tts.synth(s, speed)
                dur = len(audio) / tts.sample_rate
                rtfs.append(dt / dur)
                times.append(dt)
                w.writerow([device_name(), voice, speed, k, round(dt, 3), round(dur, 3),
                            round(dt / dur, 3)])
                print(f"   {dt:5.2f} s for {dur:5.2f} s of audio (RTF {dt / dur:.2f})  {s[:45]}...")
            print(f"   first sentence ready after {times[0]:.2f} s, "
                  f"mean RTF {sum(rtfs) / len(rtfs):.2f}")
    print(f"-> {Path(out)}")


if __name__ == "__main__":
    main()
