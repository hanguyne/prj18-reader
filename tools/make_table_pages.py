"""
make_table_pages.py - test pages with TABLES, with the answer, to test reading tables (WP2).

    python tools/make_table_pages.py

Every page is drawn by code, so the right text of every cell is known (no typing by hand).

    en_t01  paragraph + 3-column comparison table with 2-line cells + paragraph
    en_t02  4-column timetable, short cells, thin lines, small font (9 pt)
    en_t03  two tables on one page, paragraphs before, between and after
    en_t04  a title row over the whole width (merged cells), then header + rows
    en_t05  grey header row, thick outer border, cells of up to 3 lines
    en_t06  narrow 2-column table (half the page width) between paragraphs
    vi_t01  Vietnamese 3-column table + paragraphs

Two images per page:
    dataset/tables/<id>.png        the page itself, A4 at 300 DPI (like dataset/pages/en_hXX.png)
    dataset/tables/<id>_photo.jpg  the page as a photo: on a dark desk, in perspective, a little
                                   rotated, light from one side, slightly blurred (2592 x 4608, the
                                   size of the Pi camera photo after capture.rotate) -> the whole
                                   pipeline (find page, clean, OCR) is tested
Answer:
    dataset/tables/<id>.json       {"page_id", "lang", "blocks": [{"para": text} | {"table": rows}]}
                                   rows = list of rows, each a list of cell texts, top to bottom
The images are not in Git (run this script again); the .json files are.
"""
import json
import random
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "dataset" / "tables"
DPI, W, H, MARGIN = 300, 2480, 3508, 240
FONT_DIR = Path("/usr/share/fonts/truetype/dejavu")
FONT, BOLD = FONT_DIR / "DejaVuSans.ttf", FONT_DIR / "DejaVuSans-Bold.ttf"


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
    def __init__(self, pid, lang="en"):
        self.pid, self.lang = pid, lang
        self.img = Image.new("L", (W, H), 255)
        self.d = ImageDraw.Draw(self.img)
        self.y = MARGIN
        self.blocks = []

    def title(self, text, pt=16):
        f = ImageFont.truetype(str(BOLD), px(pt))
        self.d.text((MARGIN, self.y), text, font=f, fill=0)
        self.y += round(px(pt) * 2.0)
        self.blocks.append({"para": text})

    def para(self, text, pt=11):
        f = ImageFont.truetype(str(FONT), px(pt))
        lh = round(px(pt) * 1.45)
        for line in wrap(text, f, W - 2 * MARGIN):
            self.d.text((MARGIN, self.y), line, font=f, fill=0)
            self.y += lh
        self.y += lh
        self.blocks.append({"para": text})

    def table(self, rows, widths=None, pt=11, line=3, outer=None, shade_header=False,
              x0=MARGIN, width=None, title_row=None, header_bold=True):
        """rows: list of rows (lists of cell texts). widths: share of the width per column.
        title_row: text of one merged cell over the whole width, drawn above the header."""
        f = ImageFont.truetype(str(FONT), px(pt))
        fb = ImageFont.truetype(str(BOLD), px(pt))
        width = width or (W - 2 * MARGIN)
        n = len(rows[0])
        widths = widths or [1 / n] * n
        xs = [x0]
        for wpart in widths:
            xs.append(xs[-1] + round(wpart * width))
        xs[-1] = x0 + width
        pad = px(pt) // 2 + 6
        lh = round(px(pt) * 1.35)
        outer = outer or line
        y_top = self.y
        all_rows = ([("title", [title_row])] if title_row else []) + \
            [("head" if i == 0 else "body", r) for i, r in enumerate(rows)]
        y = y_top
        hlines = [y]
        cell_lines = []
        for kind, r in all_rows:
            font = fb if (kind in ("head", "title") and header_bold) else f
            if kind == "title":
                cells = [(xs[0], xs[-1], wrap(r[0], font, xs[-1] - xs[0] - 2 * pad))]
            else:
                cells = [(xs[c], xs[c + 1], wrap(t, font, xs[c + 1] - xs[c] - 2 * pad)) for c, t in enumerate(r)]
            h = max(len(c[2]) for c in cells) * lh + 2 * pad
            if kind == "head" and shade_header:
                self.d.rectangle([xs[0], y, xs[-1], y + h], fill=215)
            for xa, xb, lines in cells:
                for k, ln in enumerate(lines):
                    self.d.text((xa + pad, y + pad + k * lh), ln, font=font, fill=0)
            cell_lines.append((kind, y, y + h))
            y += h
            hlines.append(y)
        for k, yy in enumerate(hlines):                                  # horizontal lines
            lw = outer if k in (0, len(hlines) - 1) else line
            self.d.rectangle([xs[0], yy - lw // 2, xs[-1], yy - lw // 2 + lw - 1], fill=0)
        for c, xx in enumerate(xs):                                       # vertical lines
            lw = outer if c in (0, len(xs) - 1) else line
            for kind, ya, yb in cell_lines:
                if kind == "title" and 0 < c < len(xs) - 1:
                    continue                                              # merged title cell
                self.d.rectangle([xx - lw // 2, ya, xx - lw // 2 + lw - 1, yb], fill=0)
        self.y = y + px(pt) * 2
        gt_rows = ([[title_row]] if title_row else []) + [list(r) for r in rows]
        self.blocks.append({"table": gt_rows})


def as_photo(page_img, seed):
    """Put the page on a dark desk like the Pi camera sees it (portrait 2592 x 4608)."""
    rng = random.Random(seed)
    PW, PH = 2592, 4608
    noise = np.random.default_rng(seed).normal(0, 12, (PH // 8, PW // 8)).astype(np.float32)
    desk = (70 + cv2.resize(noise, (PW, PH))).clip(0, 255).astype(np.uint8)   # dark, uneven mat
    src = np.float32([[0, 0], [W, 0], [W, H], [0, H]])
    scale = 0.72 * PH / H
    cx, cy = PW / 2 + rng.uniform(-80, 80), PH / 2 + rng.uniform(-80, 80)
    ang = np.deg2rad(rng.uniform(-6, 6))
    pts = []
    for x, y in src:
        x, y = (x - W / 2) * scale, (y - H / 2) * scale
        xr, yr = x * np.cos(ang) - y * np.sin(ang), x * np.sin(ang) + y * np.cos(ang)
        pts.append([cx + xr + rng.uniform(-60, 60), cy + yr + rng.uniform(-60, 60)])
    M = cv2.getPerspectiveTransform(src, np.float32(pts))
    page = np.array(page_img)
    warped = cv2.warpPerspective(page, M, (PW, PH), flags=cv2.INTER_AREA, borderValue=0)
    mask = cv2.warpPerspective(np.full_like(page, 255), M, (PW, PH), flags=cv2.INTER_NEAREST)
    photo = np.where(mask > 0, (warped.astype(np.float32) * 0.92 + 8), desk.astype(np.float32))
    yy, xx = np.mgrid[0:PH, 0:PW].astype(np.float32)                    # light from one side
    side = rng.choice([1, -1])
    light = 1.0 - 0.30 * ((xx / PW) if side > 0 else (1 - xx / PW)) - 0.10 * (yy / PH)
    photo = (photo * light).clip(0, 255).astype(np.uint8)
    photo = cv2.GaussianBlur(photo, (0, 0), 1.1)
    return cv2.cvtColor(photo, cv2.COLOR_GRAY2BGR)


def pages():
    src_en = [" ".join(p.split()) for p in (ROOT / "dataset" / "source_en.txt").read_text(encoding="utf-8").split("\n\n") if p.strip()]
    src_vi = [" ".join(p.split()) for p in (ROOT / "dataset" / "source_vi.txt").read_text(encoding="utf-8").split("\n\n") if p.strip()]
    out = []

    p = Page("en_t01")
    p.title("Reading Aids Compared")
    p.para(src_en[0])
    p.table([["Feature", "Braille display", "Camera reader"],
             ["Input", "Text files sent from a computer or phone", "Any printed page placed under the camera"],
             ["Output", "Raised dots under the fingers", "Speech from a small speaker"],
             ["Learning time", "Months to read Braille fluently", "A few minutes to learn four buttons"],
             ["Price", "High, because of many small moving pins", "Low, built from common parts"]],
            widths=[0.24, 0.38, 0.38])
    p.para(src_en[1])
    out.append(p)

    p = Page("en_t02")
    p.title("Library Opening Hours")
    p.table([["Room", "Monday", "Wednesday", "Friday"],
             ["Reading room", "08:00 - 20:00", "08:00 - 20:00", "08:00 - 17:00"],
             ["Computer lab", "09:00 - 18:00", "09:00 - 18:00", "closed"],
             ["Audio books", "10:00 - 16:00", "closed", "10:00 - 16:00"],
             ["Group study", "13:00 - 21:00", "13:00 - 21:00", "13:00 - 19:00"],
             ["Help desk", "08:30 - 17:30", "08:30 - 17:30", "08:30 - 12:00"],
             ["Printing", "08:00 - 19:00", "08:00 - 19:00", "08:00 - 16:00"]],
            widths=[0.31, 0.23, 0.23, 0.23], pt=9, line=2)
    p.para(src_en[2], pt=10)
    out.append(p)

    p = Page("en_t03")
    p.title("Device Test Report")
    p.para(src_en[3])
    p.table([["Item", "Value"],
             ["Board", "Raspberry Pi 5, 8 GB"],
             ["Camera", "Camera Module 3 Wide, 12 megapixels"],
             ["Distance to page", "About 25 centimetres"],
             ["Buttons", "Five large tactile buttons"],
             ["Speaker", "Small USB speaker"]], widths=[0.35, 0.65])
    p.para(src_en[4])
    p.table([["Test", "Target", "Result"],
             ["Button to beep", "Below 200 ms", "Passed"],
             ["Pause to silence", "Below 200 ms", "Passed"],
             ["First sentence heard", "Below 3 seconds", "Not yet on the Pi"]], widths=[0.4, 0.3, 0.3])
    p.para(src_en[5])
    out.append(p)

    p = Page("en_t04")
    p.title("Results by Lighting")
    p.para(src_en[6])
    p.table([["Lighting", "Straight page", "Tilted 10 degrees", "Tilted 20 degrees"],
             ["Even light", "Very good", "Very good", "Good"],
             ["Light from one side", "Good", "Good", "Fair"],
             ["Dim room", "Good", "Fair", "Fair"]],
            title_row="Table 2. Reading quality of the device under three kinds of light",
            widths=[0.28, 0.24, 0.24, 0.24], pt=10)
    p.para(src_en[7])
    out.append(p)

    p = Page("en_t05")
    p.title("Common Problems and Fixes")
    p.table([["Problem", "Likely cause", "What to do"],
             ["The device says no page was found", "The page is not fully inside the photo or lies on a white table", "Place the whole page on the dark mat and press capture again"],
             ["Words are read in a strange order", "The page has several columns or a table without lines", "Hold the page straight; tables with lines are read cell by cell"],
             ["The voice stops in the middle", "The pause button was pressed by accident", "Press pause once more to continue from the same place"],
             ["Nothing is heard at all", "The speaker is switched off or not connected", "Check the speaker cable and the volume knob"]],
            widths=[0.30, 0.34, 0.36], pt=10, line=2, outer=6, shade_header=True)
    out.append(p)

    p = Page("en_t06")
    p.title("Quick Reference")
    p.para(src_en[8])
    p.table([["Button", "What it does"],
             ["Capture", "Take a photo and start reading"],
             ["Pause", "Stop and continue"],
             ["Back", "Go back ten seconds"],
             ["Repeat", "Read the whole page again"],
             ["Speed", "Slow, normal or fast"]],
            widths=[0.35, 0.65], pt=10, x0=MARGIN + 500, width=W - 2 * MARGIN - 1000)
    p.para(src_en[9])
    out.append(p)

    p = Page("vi_t01", "vi")
    p.title("So sánh hai cách đọc tài liệu")
    p.para(src_vi[0])
    p.table([["Tiêu chí", "Màn hình chữ nổi", "Máy đọc dùng camera"],
             ["Đầu vào", "Tệp văn bản gửi từ máy tính", "Trang in đặt dưới camera"],
             ["Đầu ra", "Các chấm nổi dưới đầu ngón tay", "Giọng đọc phát ra từ loa"],
             ["Thời gian học", "Nhiều tháng để đọc thành thạo", "Vài phút để làm quen với các nút"],
             ["Giá thành", "Cao vì có nhiều chi tiết nhỏ", "Thấp vì dùng linh kiện phổ biến"]],
            widths=[0.24, 0.38, 0.38])
    p.para(src_vi[1])
    out.append(p)
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for k, p in enumerate(pages()):
        p.img.save(OUT / f"{p.pid}.png", dpi=(DPI, DPI))
        cv2.imwrite(str(OUT / f"{p.pid}_photo.jpg"), as_photo(p.img, seed=100 + k),
                    [cv2.IMWRITE_JPEG_QUALITY, 90])
        (OUT / f"{p.pid}.json").write_text(
            json.dumps({"page_id": p.pid, "lang": p.lang, "blocks": p.blocks}, ensure_ascii=False, indent=1) + "\n",
            encoding="utf-8")
        n_cells = sum(len(r) for b in p.blocks if "table" in b for r in b["table"])
        print(f"{p.pid}: {sum('table' in b for b in p.blocks)} table(s), {n_cells} cells, "
              f"{sum('para' in b for b in p.blocks)} paragraphs")
    print(f"-> {OUT}")


if __name__ == "__main__":
    main()
