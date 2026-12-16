"""
metrics.py - write every measurement as one CSV row, for the latency report.

Columns: time, run_id, device, image, stage, value, temp_c
stage = t_cap | t_pre | t_ocr | t_tts1 | ttfa | rtf | n_sentences ...

Mean +- std of each stage:
    python -c "import pandas as pd; d=pd.read_csv('eval/results/timings.csv');
               print(d.groupby(['device','stage']).value.agg(['count','mean','std']).round(3))"
"""
import csv
import datetime
import platform
import subprocess
import threading
from pathlib import Path


def cpu_temp():
    """CPU temperature in degrees C (Pi and most Linux laptops), or None."""
    try:
        return round(int(Path("/sys/class/thermal/thermal_zone0/temp").read_text()) / 1000, 1)
    except (OSError, ValueError):
        return None


def throttled():
    """Pi only: '0x0' = never slowed down (power and temperature are fine)."""
    try:
        out = subprocess.run(["vcgencmd", "get_throttled"], capture_output=True,
                             text=True, timeout=2).stdout
        return out.strip().split("=")[-1]
    except (OSError, subprocess.SubprocessError):
        return None


def device_name():
    model = Path("/proc/device-tree/model")
    if model.exists():
        return "pi5" if "Raspberry Pi 5" in model.read_text(errors="ignore") else "pi"
    return "laptop-" + platform.node()


class Metrics:
    FIELDS = ["time", "run_id", "device", "image", "stage", "value", "temp_c"]
    _lock = threading.Lock()            # several threads log at the same time

    def __init__(self, csv_path):
        self.path = Path(csv_path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.device = device_name()
        if not self.path.exists():
            with open(self.path, "w", newline="") as f:
                csv.writer(f).writerow(self.FIELDS)

    def log(self, run_id, stage, value, image=""):
        with self._lock, open(self.path, "a", newline="") as f:
            csv.writer(f).writerow([
                datetime.datetime.now().isoformat(timespec="seconds"), run_id,
                self.device, image, stage,
                round(value, 4) if isinstance(value, float) else value, cpu_temp()])
