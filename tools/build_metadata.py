"""
build_metadata.py - list every photo of the dataset in dataset/metadata.csv.

The information is read from the file name:
    en_p03_L1_A10.jpg        phone photo: page en_p03, light L1, angle 10 deg
    en_p03_cam_LED1_A10.jpg  device camera photo (week 4-5): LED on, angle 10 deg
Columns and font size come from dataset/pages.csv (made by make_pages.py).

    python tools/build_metadata.py
"""
import csv
import re
from pathlib import Path

DATASET = Path(__file__).resolve().parents[1] / "dataset"
PHONE = re.compile(r"^(en|vi)_p(\d\d)_(L[012])_A(\d+)\.(jpg|jpeg|png)$", re.I)
CAM = re.compile(r"^(en|vi)_p(\d\d)_cam_LED([01])_A(\d+)\.(jpg|jpeg|png)$", re.I)
FIELDS = ["image", "lang", "source", "page_id", "columns", "font_pt",
          "light", "led", "angle_deg", "gt"]


def main():
    pages_csv = DATASET / "pages.csv"
    if not pages_csv.exists():
        raise SystemExit("pages.csv not found: run  python tools/make_pages.py  first")
    with open(pages_csv, encoding="utf-8") as f:
        pages = {r["page_id"]: r for r in csv.DictReader(f)}

    rows, unknown = [], []
    for lang in ("en", "vi"):
        folder = DATASET / lang
        if not folder.exists():
            continue
        for p in sorted(folder.iterdir()):
            m, src = PHONE.match(p.name), "phone"
            if not m:
                m, src = CAM.match(p.name), "cam"
            if not m:
                if p.suffix.lower() in (".jpg", ".jpeg", ".png"):
                    unknown.append(p.name)
                continue
            page_id = f"{m.group(1).lower()}_p{m.group(2)}"
            if page_id not in pages:
                unknown.append(p.name + "  (page not in pages.csv)")
                continue
            pg = pages[page_id]
            rows.append({
                "image": f"{lang}/{p.name}", "lang": lang, "source": src,
                "page_id": page_id, "columns": pg["columns"], "font_pt": pg["font_pt"],
                "light": m.group(3) if src == "phone" else "",
                "led": m.group(3) if src == "cam" else "",
                "angle_deg": m.group(4), "gt": f"ground_truth/{page_id}.txt"})

    with open(DATASET / "metadata.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)

    n_pages = {lang: sum(1 for p in pages.values() if p["lang"] == lang) for lang in ("en", "vi")}
    for lang in ("en", "vi"):
        for src in ("phone", "cam"):
            n = sum(1 for r in rows if r["lang"] == lang and r["source"] == src)
            print(f"{lang} {src:5s}: {n}/{3 * n_pages[lang]}")
    if unknown:
        print("Files with an unexpected name (not used):")
        for u in unknown:
            print("   ", u)
    print(f"-> {DATASET / 'metadata.csv'}  ({len(rows)} photos)")


if __name__ == "__main__":
    main()
