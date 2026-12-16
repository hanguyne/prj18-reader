"""
make_pages.py - create the printed test pages and their exact ground truth.

    python tools/make_pages.py            # both languages (en: 11 pages, vi: 9 pages)
    python tools/make_pages.py --lang en

Input : dataset/source_en.txt, dataset/source_vi.txt
        Each section starts with a line "# Title". One section = one page.
Output: dataset/pages/<lang>_pXX.png        page image, A4 at 300 DPI
        dataset/pages/print_<lang>.pdf      all pages of one language, print at 100 %
        dataset/ground_truth/<lang>_pXX.txt exactly the text drawn on the page,
                                               in reading order (left column first)
        dataset/pages.csv                   page, lang, columns, font_pt

The page number at the bottom ("- 3 -") is drawn but NOT written to the ground
truth: the reader should not read it aloud (layout.py removes it from week 3).
"""
import argparse
import csv
import unicodedata
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

DATASET = Path(__file__).resolve().parents[1] / "dataset"

DPI = 300
W, H = 2480, 3508            # A4 at 300 DPI
MARGIN = 240                 # about 2 cm
GAP = 110                    # space between columns, about 1 cm
FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")

# (columns, font size in pt) for each page, in order
LAYOUTS = {
    "en": [(1, 10), (1, 12), (1, 14), (1, 10), (1, 12),
           (2, 10), (2, 12), (2, 14), (2, 10), (3, 10), (3, 12)],
    "vi": [(1, 10), (1, 12), (1, 14), (1, 12),
           (2, 10), (2, 12), (2, 14), (3, 10), (3, 12)],
}

# Replace "smart" punctuation by plain ASCII, so OCR and ground truth agree
PUNCT = {"‘": "'", "’": "'", "“": '"', "”": '"',
         "–": "-", "—": "-", "…": "...", " ": " "}


def clean(text):
    text = unicodedata.normalize("NFC", text)
    for a, b in PUNCT.items():
        text = text.replace(a, b)
    return text


def read_sections(path):
    """Return a list of (title, [paragraph, ...])."""
    sections, title, paras, cur = [], None, [], []
    for line in clean(path.read_text(encoding="utf-8")).splitlines():
        line = line.strip()
        if line.startswith("# "):
            if cur:
                paras.append(" ".join(cur)); cur = []
            if title is not None:
                sections.append((title, paras))
            title, paras = line[2:].strip(), []
        elif not line:
            if cur:
                paras.append(" ".join(cur)); cur = []
        else:
            cur.append(line)
    if cur:
        paras.append(" ".join(cur))
    if title is not None:
        sections.append((title, paras))
    return sections


def wrap(paragraph, font, width):
    """Split one paragraph into lines that fit in `width` pixels (no hyphenation)."""
    lines, cur = [], ""
    for word in paragraph.split():
        trial = f"{cur} {word}".strip()
        if font.getlength(trial) <= width or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def make_page(title, paras, cols, pt, number, font_path, bold_path):
    px = round(pt * DPI / 72)                      # font size in pixels
    font = ImageFont.truetype(str(font_path), px)
    tfont = ImageFont.truetype(str(bold_path), round(px * 1.4))
    line_h = round(px * 1.45)

    img = Image.new("L", (W, H), 255)
    d = ImageDraw.Draw(img)

    # Title across the full width, then one empty line
    y0 = MARGIN
    d.text((MARGIN, y0), title, font=tfont, fill=0)
    y0 += round(px * 1.4 * 1.45) + line_h

    # Body: fill column 1 from top to bottom, then column 2, ...
    col_w = (W - 2 * MARGIN - (cols - 1) * GAP) // cols
    bottom = H - MARGIN - 2 * line_h               # keep room for the page number
    rows = (bottom - y0) // line_h

    body = []                                      # lines, "" = paragraph break
    for p in paras:
        body += wrap(p, font, col_w) + [""]
    body = body[:-1]

    # Balance the columns: short texts are spread over all columns
    per_col = min(rows, -(-len(body) // cols))     # ceil(len / cols)

    drawn = []                                     # what really fits on the page
    i = 0
    for c in range(cols):
        r = 0
        limit = per_col if c < cols - 1 else rows
        while r < limit and i < len(body):
            if r == 0 and body[i] == "":           # no empty line at a column top
                i += 1
                continue
            if body[i]:
                d.text((MARGIN + c * (col_w + GAP), y0 + r * line_h), body[i],
                       font=font, fill=0)
            drawn.append(body[i])
            r += 1
            i += 1
    cut = i < len(body)

    # Page number: drawn, but not part of the text to read
    num = f"- {number} -"
    d.text(((W - font.getlength(num)) / 2, H - MARGIN), num, font=font, fill=0)

    gt = title + "\n\n" + "\n".join(drawn).strip() + "\n"
    return img, gt, cut


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", choices=["en", "vi"], nargs="*", default=["en", "vi"])
    ap.add_argument("--font", default=str(FONT_DIR / "DejaVuSerif.ttf"))
    ap.add_argument("--bold", default=str(FONT_DIR / "DejaVuSerif-Bold.ttf"))
    args = ap.parse_args()

    for f in (args.font, args.bold):
        if not Path(f).exists():
            raise SystemExit(f"Font not found: {f}\n  sudo apt install fonts-dejavu-core")

    (DATASET / "pages").mkdir(parents=True, exist_ok=True)
    (DATASET / "ground_truth").mkdir(parents=True, exist_ok=True)
    meta_path = DATASET / "pages.csv"
    rows = {}
    if meta_path.exists():
        with open(meta_path, newline="", encoding="utf-8") as f:
            rows = {r["page_id"]: r for r in csv.DictReader(f)}

    for lang in args.lang:
        src = DATASET / f"source_{lang}.txt"
        sections = read_sections(src)
        layouts = LAYOUTS[lang]
        if len(sections) < len(layouts):
            print(f"[{lang}] WARNING: {src.name} has {len(sections)} sections, "
                  f"{len(layouts)} pages planned -> only {len(sections)} pages made")
        images = []
        for n, ((title, paras), (cols, pt)) in enumerate(zip(sections, layouts), 1):
            page_id = f"{lang}_p{n:02d}"
            img, gt, cut = make_page(title, paras, cols, pt, n, args.font, args.bold)
            img.save(DATASET / "pages" / f"{page_id}.png", dpi=(DPI, DPI))
            (DATASET / "ground_truth" / f"{page_id}.txt").write_text(gt, encoding="utf-8")
            images.append(img.convert("RGB"))
            rows[page_id] = {"page_id": page_id, "lang": lang, "page": n,
                             "columns": cols, "font_pt": pt}
            words = len(gt.split())
            print(f"[{lang}] {page_id}: {cols} col, {pt} pt, {words} words"
                  + ("  (text was longer than the page: cut)" if cut else ""))
        pdf = DATASET / "pages" / f"print_{lang}.pdf"
        images[0].save(pdf, save_all=True, append_images=images[1:], resolution=DPI)
        print(f"[{lang}] -> {pdf}  (print at 100 %, no 'fit to page')")

    with open(meta_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["page_id", "lang", "page", "columns", "font_pt"])
        w.writeheader()
        for k in sorted(rows):
            w.writerow(rows[k])
    print(f"-> {meta_path}")


if __name__ == "__main__":
    main()
