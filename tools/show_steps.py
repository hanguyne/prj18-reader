"""
show_steps.py - ghép 3 ảnh của một lần chụp cạnh nhau để cho người khác xem (chạy trên laptop).

    captures/<tên>.jpg             1. Ảnh gốc từ camera
    processed_out/<tên>_page.png   2. Đã cắt lấy trang giấy
    processed_out/<tên>_clean.png  3. Đã làm sạch (ảnh đưa cho OCR)
                                   -> show/<tên>_3anh.jpg

Pi lưu sẵn 3 ảnh này khi chạy deploy/run_pi.sh. Chương trình chỉ ghép, không xử lý lại ảnh.

Chạy từ thư mục gốc của dự án, sau khi đã kéo ảnh từ Pi về:
    python tools/show_steps.py                       # lần chụp mới nhất có đủ 3 ảnh
    python tools/show_steps.py --list                # xem các lần chụp có đủ 3 ảnh
    python tools/show_steps.py 2026-12-23_07-08-25   # chọn lần chụp (gõ được nhiều tên)
    python tools/show_steps.py --no-open             # chỉ tạo ảnh, không mở lên
"""
import argparse
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[1]
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
TITLES = ["1. Ảnh gốc từ camera", "2. Đã cắt trang (_page)", "3. Đã làm sạch (_clean)"]


def files_of(root, name):
    return [root / "captures" / f"{name}.jpg", root / "processed_out" / f"{name}_page.png",
            root / "processed_out" / f"{name}_clean.png"]


def complete(root):
    """Names (date and time) of the photos that have all 3 images, oldest first."""
    names = (p.stem for p in (root / "captures").glob("*.jpg"))
    return sorted(n for n in names if all(f.exists() for f in files_of(root, n)))


def join(files, height=1400):
    """The 3 images at the same height, next to each other, each with a title."""
    try:
        font = ImageFont.truetype(FONT, height // 38)
    except OSError:
        font = ImageFont.load_default(height // 38)
    gap, top = height // 60, height // 17
    imgs = []
    for f in files:
        im = ImageOps.exif_transpose(Image.open(f)).convert("RGB")
        imgs.append(im.resize((round(im.width * height / im.height), height), Image.LANCZOS))
    # a column is at least as wide as its title
    cols = [max(im.width, round(font.getlength(t))) for im, t in zip(imgs, TITLES)]
    out = Image.new("RGB", (sum(cols) + gap * 4, height + top + gap), (225, 225, 225))
    draw, x = ImageDraw.Draw(out), gap
    for im, title, w in zip(imgs, TITLES, cols):
        draw.text((x, top // 2), title, font=font, fill=(0, 0, 0), anchor="lm")
        out.paste(im, (x, top))
        x += w + gap
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("name", nargs="*", help="tên lần chụp, vd 2026-12-23_07-08-25 (mặc định: mới nhất)")
    ap.add_argument("--list", action="store_true", help="liệt kê các lần chụp có đủ 3 ảnh")
    ap.add_argument("--no-open", action="store_true", help="không mở ảnh sau khi ghép")
    ap.add_argument("--root", type=Path, default=ROOT, help="thư mục chứa captures/ và processed_out/")
    a = ap.parse_args()

    names = complete(a.root)
    if a.list:
        print("\n".join(names) or "Chưa có lần chụp nào đủ 3 ảnh.")
        return
    if not a.name and not names:
        raise SystemExit("Chưa có lần chụp nào đủ 3 ảnh trong captures/ và processed_out/. Kéo ảnh từ Pi về trước.")
    for name in a.name or names[-1:]:
        name = Path(name).stem.removesuffix("_page").removesuffix("_clean")
        files = files_of(a.root, name)
        missing = [str(f.relative_to(a.root)) for f in files if not f.exists()]
        if missing:
            sys.exit(f"Lần chụp {name} thiếu: {', '.join(missing)}")
        out = a.root / "show" / f"{name}_3anh.jpg"
        out.parent.mkdir(exist_ok=True)
        join(files).save(out, quality=92)
        print("Đã tạo:", out)
        if not a.no_open:
            try:
                subprocess.Popen(["xdg-open", str(out)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            except FileNotFoundError:
                print("  (không có xdg-open; mở ảnh bằng tay)")


if __name__ == "__main__":
    main()
