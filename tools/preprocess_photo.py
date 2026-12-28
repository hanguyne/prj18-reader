"""
preprocess_photo.py - tiền xử lý một ảnh chụp, giống hệt bước 2-3 của thiết bị (development tool).

    ảnh chụp  ->  tìm trang + làm phẳng        ->  processed_out/<tên>_page.png
              ->  đo độ nét (in ra)
              ->  làm sạch: các bước trong config.yaml (preprocess.steps:
                  deskew, shear, light, clahe)   ->  processed_out/<tên>_clean.png   (ảnh đưa cho OCR)

Dùng chung cho tiếng Anh và tiếng Việt: tiền xử lý không phụ thuộc ngôn ngữ (ngôn ngữ chỉ
được chọn ở bước OCR, trong tools/read_processed.py).

Chạy từ thư mục gốc của dự án (laptop hoặc Pi):
    python tools/preprocess_photo.py                       # ảnh mới nhất trong captures/
    python tools/preprocess_photo.py captures/2026-12-18_19-04-19.jpg
    python tools/preprocess_photo.py --open                # mở ảnh clean sau khi xử lý
    python tools/preprocess_photo.py --set preprocess.page_finder=v1   # thử cấu hình khác

Sau đó đọc ảnh vừa xử lý:  python tools/read_processed.py --no-pull
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))

import config  # noqa: E402


def newest_photo(cfg):
    d = config.path(cfg, cfg.get("debug", {}).get("photo_dir") or "captures")
    photos = [p for p in d.glob("*.jpg")] + [p for p in d.glob("*.jpeg")] + [p for p in d.glob("*.png")]
    return max(photos, key=lambda p: (p.stat().st_mtime, p.name)) if photos else None


def open_file(path):
    try:
        subprocess.Popen(["xdg-open", str(path)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except FileNotFoundError:
        print("  (không có xdg-open để mở ảnh; mở tay:", path, ")")


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("photo", nargs="?", help="ảnh chụp (mặc định: ảnh mới nhất trong captures/)")
    ap.add_argument("--open", action="store_true", help="mở ảnh clean sau khi xử lý")
    ap.add_argument("--set", action="append", default=[], help="đổi cấu hình, vd preprocess.page_finder=v1")
    args = ap.parse_args()

    cfg = config.load(overrides=args.set)
    photo = Path(args.photo) if args.photo else newest_photo(cfg)
    if photo is None:
        raise SystemExit("Không có ảnh nào trong captures/. Kéo ảnh về trước: bash tools/pull_latest.sh")

    import cv2
    import orient
    from pipeline import clean_page, find_page, sharpness

    img = cv2.imread(str(photo))
    if img is None:
        raise SystemExit(f"Không đọc được ảnh: {photo}")
    print(f"Ảnh: {photo}  ({img.shape[1]}x{img.shape[0]})")

    out_dir = config.path(cfg, cfg.get("dev", {}).get("local_dir", "processed_out"))
    out_dir.mkdir(parents=True, exist_ok=True)

    # bước 2: tìm trang (lỗi 2 trên thiết bị nếu không thấy)
    page, pinfo = find_page(img, cfg)
    if page is None:
        raise SystemExit("Không tìm thấy trang (lỗi 2 trên thiết bị: 'Không thấy trang sách').\n"
                         "Kiểm tra ảnh: trang có nằm trọn trong khung không? "
                         "Có thể thử --set preprocess.page_finder=v1")
    turn = orient.start(page, cfg)                  # trang ngược đầu hoặc nằm ngang -> xoay lại
    if turn is not None:
        deg, how = turn.result()
        page = orient.rotate(page, deg)
        print(f"  chiều trang: xoay {deg} độ ({how['how']})")
    page_png = out_dir / f"{photo.stem}_page.png"
    cv2.imwrite(str(page_png), page)
    sharp = sharpness(page)
    thr = cfg["capture"].get("blur_threshold", 0)
    note = f"  (< ngưỡng {thr}: lỗi 3 'Ảnh bị mờ' trên thiết bị)" if sharp < thr else ""
    print(f"  tìm trang  {pinfo['t_total']:.2f} s  -> {page_png.name}   độ nét {sharp:.0f}{note}")

    # bước 3: làm sạch
    clean, cinfo = clean_page(page, cfg)
    clean_png = out_dir / f"{photo.stem}_clean.png"
    cv2.imwrite(str(clean_png), clean)
    steps = [s for s in cfg["preprocess"]["steps"] if s != "page"]
    print(f"  làm sạch   {cinfo['t_total']:.2f} s  -> {clean_png.name}   "
          f"(các bước {', '.join(steps)}; nghiêng {cinfo['skew_deg']} độ)")
    print("Xong. Đọc ảnh này:  python tools/read_processed.py --no-pull")

    if args.open:
        open_file(clean_png)


if __name__ == "__main__":
    main()
