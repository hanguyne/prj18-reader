"""
make_hard_pages.py - test pages with a HARDER layout, to test the reading order (WP2).

    python tools/make_hard_pages.py

The normal pages (make_pages.py) have wide, regular columns, and Tesseract
already reads them in the right order. These pages add what often goes wrong:

    en_h01  2 columns with a very narrow gap (2.5 mm)
    en_h02  2 columns, a full-width paragraph in the middle, then 2 columns again
    en_h03  3 narrow columns with narrow gaps, small font (9 pt)
    en_h04  2 unbalanced columns (right one short) + a full-width note at the bottom
    en_h05  2 columns with bold sub-headings inside the columns

Input : dataset/source_en.txt (paragraphs separated by an empty line)
Output: dataset/pages/en_hXX.png               page image, A4 at 300 DPI
        dataset/pages/print_en_hard.pdf        all 5 pages, print at 100 %
        dataset/ground_truth/en_hXX.txt        text in reading order, one blank
                                               line between paragraphs
        dataset/pages.csv                      rows en_h01 ... en_h05 added
The page number ("- h1 -") is drawn but not in the ground truth.
"""
import csv
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

DATASET = Path(__file__).resolve().parents[1] / "dataset"
DPI, W, H, MARGIN = 300, 2480, 3508, 240
FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
FONT, BOLD = FONT_DIR / "DejaVuSerif.ttf", FONT_DIR / "DejaVuSerif-Bold.ttf"


def px(pt):
    return round(pt * DPI / 72)


def wrap(text, font, width):
    lines, cur = [], ""
    for word in text.split():
        trial = f"{cur} {word}".strip()
        if font.getlength(trial) <= width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    return lines + ([cur] if cur else [])


class Page:
    def __init__(self):
        self.img = Image.new("L", (W, H), 255)
        self.d = ImageDraw.Draw(self.img)
        self.y = MARGIN
        self.gt = []                                  # paragraphs in reading order

    def title(self, text, pt=16):
        f = ImageFont.truetype(str(BOLD), px(pt))
        self.d.text((MARGIN, self.y), text, font=f, fill=0)
        self.y += round(px(pt) * 2.2)
        self.gt.append(text)

    def full(self, paras, pt=11):
        """Paragraphs over the whole width."""
        f = ImageFont.truetype(str(FONT), px(pt))
        lh = round(px(pt) * 1.45)
        for p in paras:
            for line in wrap(p, f, W - 2 * MARGIN):
                self.d.text((MARGIN, self.y), line, font=f, fill=0)
                self.y += lh
            self.y += lh // 2
            self.gt.append(p)
        self.y += lh // 2

    def columns(self, cols_content, pt=10, gap=110, heads_pt=None):
        """cols_content: one list per column of ("h", text) sub-heading or ("p", text)."""
        f = ImageFont.truetype(str(FONT), px(pt))
        hf = ImageFont.truetype(str(BOLD), px(heads_pt or pt))
        lh = round(px(pt) * 1.45)
        n = len(cols_content)
        cw = (W - 2 * MARGIN - (n - 1) * gap) // n
        y_end = self.y
        for c, items in enumerate(cols_content):
            x, y = MARGIN + c * (cw + gap), self.y
            for kind, text in items:
                font = hf if kind == "h" else f
                for line in wrap(text, font, cw):
                    self.d.text((x, y), line, font=font, fill=0)
                    y += lh
                y += lh // 2
                self.gt.append(text)
            y_end = max(y_end, y)
        self.y = y_end + lh

    def number(self, label, pt=10):
        f = ImageFont.truetype(str(FONT), px(pt))
        num = f"- {label} -"
        self.d.text(((W - f.getlength(num)) / 2, H - MARGIN), num, font=f, fill=0)


def main():
    src = (DATASET / "source_en.txt").read_text(encoding="utf-8")
    P = [" ".join(p.split()) for p in src.split("\n\n") if p.strip()]
    pages = {}

    p = Page()                                         # h01: narrow gap
    p.title("Two Columns, Narrow Gap")
    p.columns([[("p", P[0]), ("p", P[1]), ("p", P[2])],
               [("p", P[3]), ("p", P[4]), ("p", P[5])]], pt=10, gap=30)
    p.number("h1")
    pages["en_h01"] = (p, 2, 10)

    p = Page()                                         # h02: band in the middle
    p.title("Columns Around a Full-Width Paragraph")
    p.columns([[("p", P[6]), ("p", P[7])], [("p", P[8]), ("p", P[9])]], pt=11)
    p.full([P[10]], pt=11)
    p.columns([[("p", P[11]), ("p", P[12])], [("p", P[13]), ("p", P[14])]], pt=11)
    p.number("h2")
    pages["en_h02"] = (p, 2, 11)

    p = Page()                                         # h03: 3 narrow columns, small font
    p.title("Three Narrow Columns")
    p.columns([[("p", P[0]), ("p", P[3])], [("p", P[5]), ("p", P[7])],
               [("p", P[9]), ("p", P[11])]], pt=9, gap=45)
    p.number("h3")
    pages["en_h03"] = (p, 3, 9)

    p = Page()                                         # h04: unbalanced + footnote
    p.title("Unbalanced Columns and a Note")
    p.columns([[("p", P[2]), ("p", P[4]), ("p", P[6]), ("p", P[8])], [("p", P[10])]], pt=10)
    p.full(["Note: " + P[12]], pt=9)
    p.number("h4")
    pages["en_h04"] = (p, 2, 10)

    p = Page()                                         # h05: sub-headings in columns
    p.title("Sub-Headings Inside Columns")
    p.columns([[("h", "Printing"), ("p", P[0]), ("h", "Reading Devices"), ("p", P[1])],
               [("h", "Recognition"), ("p", P[2]), ("h", "Speech"), ("p", P[3])]],
              pt=10, gap=60, heads_pt=12)
    p.number("h5")
    pages["en_h05"] = (p, 2, 10)

    (DATASET / "pages").mkdir(parents=True, exist_ok=True)
    (DATASET / "ground_truth").mkdir(parents=True, exist_ok=True)
    images = []
    for pid, (pg, cols, pt) in pages.items():
        pg.img.save(DATASET / "pages" / f"{pid}.png", dpi=(DPI, DPI))
        (DATASET / "ground_truth" / f"{pid}.txt").write_text("\n\n".join(pg.gt) + "\n", encoding="utf-8")
        images.append(pg.img.convert("RGB"))
        print(f"{pid}: {cols} col, {pt} pt, {len(pg.gt)} paragraphs")
    pdf = DATASET / "pages" / "print_en_hard.pdf"
    images[0].save(pdf, save_all=True, append_images=images[1:], resolution=DPI)
    print(f"-> {pdf}  (print at 100 %, no 'fit to page')")

    meta = DATASET / "pages.csv"
    rows = {}
    if meta.exists():
        with open(meta, newline="", encoding="utf-8") as f:
            rows = {r["page_id"]: r for r in csv.DictReader(f)}
    for k, (pid, (pg, cols, pt)) in enumerate(pages.items(), 1):
        rows[pid] = {"page_id": pid, "lang": "en", "page": f"h{k}", "columns": cols, "font_pt": pt}
    with open(meta, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["page_id", "lang", "page", "columns", "font_pt"])
        w.writeheader()
        for k in sorted(rows):
            w.writerow(rows[k])
    print(f"-> {meta}")


if __name__ == "__main__":
    main()
