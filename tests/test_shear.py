"""
test_shear.py - check the "shear" step (code/preprocess.py, docs/nhat-ky-loi.md E9, section 8).

    python tests/test_shear.py          # must print ALL PASS

No camera and no photos are needed: pages are drawn with OpenCV. The real
photos are measured by eval/compare_shear.py.

What is checked:
  * a page whose line angle changes along the page (-1.2 deg at the top, +1.2 deg at the bottom)
    is straightened: after the step the angle at the top and at the bottom is within 0.3 deg;
  * a straight page is NOT touched (same pixels, "skip" = small);
  * a blank page, a page with text in the top third only and a page that is mostly a picture:
    no change, no error (the step only acts when the measurement is reliable);
  * the step can be switched off: steps without "shear" give the same image as before;
  * "shear" is a known step, and the default settings keep the old behaviour.
"""
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
import preprocess as pp                                   # noqa: E402

fails = []


def check(name, ok, detail=""):
    print(("PASS  " if ok else "FAIL  ") + name + (f"  ({detail})" if detail else ""))
    if not ok:
        fails.append(name)


WORDS = ("maps navigators oceans traffic weather satellite reading order column "
         "speech latency camera paper light shadow sentence voice device page").split()


def text_page(lines=40, only_top=None, W=1758, H=3200, seed=1):
    """White page with `lines` lines of text (about 70 px apart)."""
    rng = np.random.default_rng(seed)
    g = np.full((H, W), 245, np.uint8)
    for i in range(lines):
        y = 150 + i * 70
        if y > H - 120 or (only_top and y > only_top):
            break
        txt = " ".join(rng.choice(WORDS, 9))
        cv2.putText(g, txt, (140, y), cv2.FONT_HERSHEY_SIMPLEX, 1.5, 20, 3, cv2.LINE_AA)
    return g


def fan(g, top_deg, bottom_deg):
    """Make the line angle go from top_deg (top) to bottom_deg (bottom): the inverse of shear_page."""
    H = g.shape[0]
    b = (bottom_deg - top_deg) / H
    return pp.shear_page(g, -top_deg, -b)


def angles_top_bottom(g):
    a, b, m = pp.estimate_shear(g)
    if a is None:
        return None, None, m
    H = g.shape[0]
    return a, a + b * H, m


# --- S1: fan-shaped skew is straightened ------------------------------------
base = text_page()
a0, b0, m0 = angles_top_bottom(base)
check("S1 drawn straight page measures ~0 deg", a0 is not None and abs(a0) < 0.3 and abs(b0) < 0.3,
      f"top {a0}, bottom {b0}")
skewed = fan(base, -1.2, 1.2)
at, ab, _ = angles_top_bottom(skewed)
check("S1 fan-skewed page is measured (-1.2 -> +1.2 deg)",
      at is not None and abs(at + 1.2) < 0.35 and abs(ab - 1.2) < 0.35, f"top {at}, bottom {ab}")
fixed, info = pp.shear_step(skewed)
check("S1 shear_step applies", info.get("applied") is True, str(info))
at2, ab2, _ = angles_top_bottom(fixed)
check("S1 after the step top and bottom angle within 0.3 deg",
      at2 is not None and abs(at2) < 0.3 and abs(ab2) < 0.3, f"top {at2}, bottom {ab2}")
check("S1 image keeps its size and type", fixed.shape == skewed.shape and fixed.dtype == np.uint8)

# the other sign
skewed2 = fan(base, 1.0, -1.0)
fixed2, info2 = pp.shear_step(skewed2)
at3, ab3, _ = angles_top_bottom(fixed2)
check("S1 opposite sign (+1 -> -1 deg) is straightened too",
      info2.get("applied") is True and at3 is not None and abs(at3) < 0.3 and abs(ab3) < 0.3,
      f"top {at3}, bottom {ab3}")

# --- S2: straight page is left alone ----------------------------------------
out, info = pp.shear_step(base)
check("S2 straight page: not changed", np.array_equal(out, base) and info.get("skip") == "small", str(info))

# --- S3: nothing to measure ---------------------------------------------------
blank = np.full((3200, 1758), 245, np.uint8)
out, info = pp.shear_step(blank)
check("S3 blank page: not changed, no error", np.array_equal(out, blank) and "skip" in info, str(info))
top = fan(text_page(only_top=1000), -1.2, 1.2)
out, info = pp.shear_step(top)
check("S3 text only in the top third: not changed", np.array_equal(out, top) and "skip" in info, str(info))
pic = text_page()
cv2.rectangle(pic, (100, 600), (1650, 2800), 40, -1)             # a big dark picture
out, info = pp.shear_step(pic)
check("S3 mostly a picture: no error, image size kept", out.shape == pic.shape, str(info))

# --- S4: going back -----------------------------------------------------------
steps_old = ["deskew", "light", "clahe"]
g_old, i_old = pp.preprocess(skewed, steps_old)
g_new, i_new = pp.preprocess(skewed, ["deskew", "shear", "light", "clahe"])
check("S4 steps without shear: no 'shear' in info", "shear" not in i_old)
check("S4 steps with shear: image differs on a fan-skewed page", not np.array_equal(g_old, g_new))
g_s, i_s = pp.preprocess(base, steps_old)
g_s2, _ = pp.preprocess(base, ["deskew", "shear", "light", "clahe"])
check("S4 straight page: same result with or without shear", np.array_equal(g_s, g_s2))
check("S4 'shear' is a known step", "shear" in pp.ALL_STEPS)
check("S4 default settings", pp.page_opts({})["shear_min_change"] == 0.3 and pp.page_opts({})["shear_bands"] == 8)

print()
print("ALL PASS" if not fails else f"FAILED: {fails}")
sys.exit(1 if fails else 0)
