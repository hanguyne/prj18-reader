"""
test_page_finder.py - check the page finders v2 and v3 (code/preprocess.py) on drawn scenes.

    python tests/test_page_finder.py          # must print ALL PASS

No camera and no photos are needed: every scene is drawn with OpenCV. The real
photos are measured by eval/compare_page_finder.py.

What is checked:
  * v1 (the old finder) is still there and still behaves as before;
  * v2 finds the page when v1 does (no regression);
  * v2 finds a small page on a 3-level background (grey chair + black floor) where v1 fails;
  * v2 refuses shapes that are not a page (thin strip, slanted parallelogram, only background);
  * v3 corrects a corner that v2 puts on a bright strip next to the page, and otherwise keeps v2;
  * going back = page_finder "v1" in the settings gives exactly the v1 result.
"""
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
import preprocess as pp                                   # noqa: E402

RNG = np.random.default_rng(7)
fails = []


def check(name, ok, detail=""):
    print(("PASS  " if ok else "FAIL  ") + name + (f"  ({detail})" if detail else ""))
    if not ok:
        fails.append(name)


def noisy(img, sigma=5):
    n = RNG.normal(0, sigma, img.shape)
    return np.clip(img.astype(np.float32) + n, 0, 255).astype(np.uint8)


def page_quad(cx, cy, w, h, angle_deg):
    """Corners tl, tr, br, bl of a w x h rectangle turned by angle_deg around (cx, cy)."""
    a = np.radians(angle_deg)
    R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
    pts = np.array([[-w / 2, -h / 2], [w / 2, -h / 2], [w / 2, h / 2], [-w / 2, h / 2]])
    return (pts @ R.T + [cx, cy]).astype(np.float32)


def draw_page(img, quad, paper=235):
    cv2.fillPoly(img, [quad.astype(np.int32)], paper)
    # some "text": dark bars inside the page
    tl, tr, br, bl = quad
    for k in range(1, 12):
        t = 0.12 + 0.07 * k
        a = tl + (bl - tl) * t + (tr - tl) * 0.12
        b = tl + (bl - tl) * t + (tr - tl) * 0.88
        cv2.line(img, tuple(a.astype(int)), tuple(b.astype(int)), 60, 5)


def err(found, truth, shape):
    """Largest corner error as a part of the photo diagonal."""
    f = pp.order_corners(np.asarray(found, np.float32))
    t = pp.order_corners(np.asarray(truth, np.float32))
    return float(np.max(np.linalg.norm(f - t, axis=1)) / np.hypot(*shape))


H, W = 3556, 2000                                  # 9:16 photo, like the camera turned by 90 degrees

# ---- S1: plain scene: white A4 page (turned 5 degrees) on a dark-grey table --------------
img = noisy(np.full((H, W), 70, np.uint8))
q1 = page_quad(1000, 1700, 1300, 1840, 5)           # 1300/1840 = 0.707
draw_page(img, q1)
s1 = noisy(img, 3)
v1 = pp.find_page_quad(s1)
v2 = pp.find_page_quad_v2(s1)
check("S1 v1 finds the page", v1 is not None and err(v1, q1, s1.shape) < 0.02)
check("S1 v2 finds the same page (no regression)",
      v2 is not None and err(v2, q1, s1.shape) < 0.02,
      "" if v2 is None else f"error {100 * err(v2, q1, s1.shape):.2f} % of the diagonal")

# ---- S2: small page, grey chair + black floor + a bright object (like error 2, 18/12) ---
img = np.zeros((H, W), np.uint8)
img[:] = 15                                         # black floor
img[: int(H * 0.55)] = 120                          # grey chair
cv2.rectangle(img, (1500, 80), (1900, 420), 225, -1)   # a white charger
q2 = page_quad(1230, 1250, 1050, 1485, 0)           # about 22 % of the photo
draw_page(img, q2)
s2 = noisy(img, 4)
area = cv2.contourArea(q2) / (H * W)
v1 = pp.find_page_quad(s2)
v2 = pp.find_page_quad_v2(s2)
check("S2 the scene really has a small page", area < 0.25, f"page = {100 * area:.1f} % of the photo")
check("S2 v1 fails (the reason for v2)", v1 is None)
check("S2 v2 finds the page", v2 is not None and err(v2, q2, s2.shape) < 0.03,
      "None" if v2 is None else f"error {100 * err(v2, q2, s2.shape):.2f} % of the diagonal")

# ---- S3: a thin strip (ratio 0.2) is not a page -------------------------------------------
img = noisy(np.full((H, W), 70, np.uint8))
draw_page(img, page_quad(1000, 1700, 400, 2000, 0))
s3 = noisy(img, 3)
check("S3 v2 refuses a thin strip", pp.find_page_quad_v2(s3) is None)

# ---- S4: a slanted parallelogram (corners 67 / 113 degrees) is not a page -----------------
img = noisy(np.full((H, W), 70, np.uint8))
quad = np.float32([[700, 900], [1700, 1400], [1700, 3000], [700, 2500]])
draw_page(img, quad)
s4 = noisy(img, 3)
check("S4 v2 refuses a slanted parallelogram", pp.find_page_quad_v2(s4) is None,
      f"corners {[round(a) for a in pp.corner_angles(quad)]}")

# ---- S5: only the table (error 2) --------------------------------------------------------
s5 = noisy(np.full((H, W), 90, np.uint8), 8)
check("S5 v1 and v2: nothing but the table -> None",
      pp.find_page_quad(s5) is None and pp.find_page_quad_v2(s5) is None)

# ---- S7: v3 = v2 with a wrong corner corrected (E16, Pi, 23/12) ------------------------
q7 = page_quad(1000, 1700, 1300, 1840, 0)
tl, tr, br, bl = q7
wrong = np.float32([tl, tr, br, bl + [-130, 90]])   # bottom-left corner on the table
old = pp.find_page_quad_v2
img = np.full((H, W), 70, np.uint8)
draw_page(img, q7)
s7 = noisy(img, 3)
pp.find_page_quad_v2 = lambda *a, **k: wrong
v3 = pp.find_page_quad_v3(s7)
pp.find_page_quad_v2 = old
check("S7 v3 corrects a wrong corner", err(v3, q7, s7.shape) < 0.01 < err(wrong, q7, s7.shape),
      f"error {100 * err(wrong, q7, s7.shape):.1f} -> {100 * err(v3, q7, s7.shape):.1f} % of the diagonal")
for name, s, q in (("S1", s1, q1), ("S2", s2, q2)):
    v3 = pp.find_quad(s, "v3")
    check(f"S7 v3 on {name}: still the right page", v3 is not None and err(v3, q, s.shape) < 0.03)
check("S7 v3 also refuses S3, S4, S5", all(pp.find_quad(s, "v3") is None for s in (s3, s4, s5)))

# ---- S6: going back to v1 --------------------------------------------------------------
for name, s in (("S1", s1), ("S2", s2)):
    a = pp.find_quad(s, "v1")
    b = pp.find_page_quad(s)
    same = (a is None and b is None) or (a is not None and b is not None and np.allclose(a, b))
    check(f"S6 {name} finder 'v1' gives exactly the v1 result", same)
_, info = pp.preprocess(s2, ["page"], 3200, page_finder="v1")
check("S6 preprocess(page_finder='v1') on S2: page not found, as before", not info["page_found"])
_, info = pp.preprocess(s2, ["page"], 3200, **pp.page_opts({"page_finder": "v2"}))
check("S6 preprocess(page_finder='v2') on S2: page found", info["page_found"],
      f"ratio {info.get('quad_ratio')}")
check("S6 no setting at all = v1", pp.page_opts({})["page_finder"] == "v1")

print()
print("ALL PASS" if not fails else f"FAILED: {fails}")
sys.exit(1 if fails else 0)
