"""
rename_photos.py - give the phone photos their dataset names, automatically.

Take the photos in this fixed order (see the week-2 guide, part 1):
    page 1: angle 0, angle 10, angle 20;  page 2: angle 0, 10, 20;  ...
Copy them from the phone into one folder, e.g. ~/Pictures/en_raw, then:

    python tools/rename_photos.py ~/Pictures/en_raw --lang en            # only shows the plan
    python tools/rename_photos.py ~/Pictures/en_raw --lang en --apply    # copies with new names

The photos are sorted by the time they were taken (EXIF), or by file name.
Originals are not changed: renamed copies go to dataset/<lang>/.
Light for photo k of page n:  L0 = even light, L1 = light from one side, L2 = dim,
rotating so every page gets all three:  light = L[(n - 1 + k) % 3].

--source cam (week 4-5): per page LED on/0 deg, LED on/10 deg, LED off/0 deg.
"""
import argparse
import csv
import shutil
from pathlib import Path

from PIL import Image

DATASET = Path(__file__).resolve().parents[1] / "dataset"
ANGLES = [0, 10, 20]
CAM_PLAN = [("LED1", 0), ("LED1", 10), ("LED0", 0)]


def taken_time(p):
    try:
        exif = Image.open(p).getexif()
        t = exif.get_ifd(0x8769).get(36867) or exif.get(306)   # DateTimeOriginal / DateTime
        if t:
            return t, p.name
    except Exception:
        pass
    return "~", p.name                                        # no EXIF: sort by name


def plan(lang, source):
    with open(DATASET / "pages.csv", encoding="utf-8") as f:
        pages = [r for r in csv.DictReader(f) if r["lang"] == lang]
    pages.sort(key=lambda r: int(r["page"]))
    names = []
    for r in pages:
        n = int(r["page"])
        for k in range(3):
            if source == "phone":
                light = f"L{(n - 1 + k) % 3}"
                names.append(f"{r['page_id']}_{light}_A{ANGLES[k]}.jpg")
            else:
                led, ang = CAM_PLAN[k]
                names.append(f"{r['page_id']}_cam_{led}_A{ang}.jpg")
    return names


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--lang", required=True, choices=["en", "vi"])
    ap.add_argument("--source", default="phone", choices=["phone", "cam"])
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()

    photos = [p for p in Path(args.folder).expanduser().iterdir()
              if p.suffix.lower() in (".jpg", ".jpeg", ".png")]
    photos.sort(key=taken_time)
    names = plan(args.lang, args.source)
    print(f"{len(photos)} photos found, {len(names)} expected")
    for p, n in zip(photos, names):
        print(f"  {p.name:30s} -> {n}")
    if len(photos) != len(names):
        print("Count does not match: check for missing or extra photos before --apply.")
        if args.apply:
            return
    if args.apply:
        out = DATASET / args.lang
        out.mkdir(parents=True, exist_ok=True)
        for p, n in zip(photos, names):
            shutil.copy2(p, out / n)
        print(f"copied to {out}.  Next: python tools/build_metadata.py")
    else:
        print("Nothing copied yet. Check the list, then run again with --apply.")


if __name__ == "__main__":
    main()
