"""
test_layout.py - lists, answers, contents and forms are read item by item (layout.split_items).

    python tests/test_layout.py          # must print ALL PASS (no Tesseract, no photos)
"""
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "code"))
from layout import close_leaders, find_columns, invert_dark, split_items, unroll                            # noqa: E402
from textproc import split_sentences                      # noqa: E402

fails = []


def check(name, got, want):
    ok = got == want
    print(("PASS  " if ok else "FAIL  ") + name + ("" if ok else f"\n   got  {got}\n   want {want}"))
    if not ok:
        fails.append(name)


def items(text):
    return [" ".join(g) for g in split_items(text.split("\n"))]


# --- normal text must not change
for name, t in {
    "prose": "The reader takes a photo of the page and\nspeaks every sentence aloud.",
    "prose, one line starts with a number": "They came back in the month of May\n5. The next day they left\nthe town again.",
    "prose, one line starts with a dash": "The town was quiet\n- as always - and nobody\nsaw the train.",
    "prose, a colon": "Note: the page must be flat\nand the light must be on.",
    "prose, dots and no page number": "He waited .......\nand then he left.",
    "Vietnamese prose": "Phở là món ăn quen thuộc của người\nViệt. Nước dùng được ninh từ xương.",
}.items():
    check(name, items(t), [" ".join(t.split())])

# --- lists
check("numbers and bullets", items("1. Put the page\nunder the camera\n¢ Keep it flat\n* Use a dark table\n2. Press the button"),
      ["1. Put the page under the camera", "Keep it flat", "Use a dark table", "2. Press the button"])
check("bullets read as e", items("e Keep it flat\ne Use a dark table"), ["Keep it flat", "Use a dark table"])
check("text before a list", items("You need:\n- a page\n- a table"), ["You need:", "a page", "a table"])
check("answers on one line", items("A. in water B. in trees C. in sand D. in clouds"),
      ["A. in water", "B. in trees", "C. in sand", "D. in clouds"])
check("answers, one letter lost", items("A. books B. stones . spoons D. shoes"),
      ["A. books", "B. stones", "C. spoons", "D. shoes"])
check("question and answers", items("Câu 1. Cá sống ở đâu?\nA. dưới nước B. trên cây"),
      ["Câu 1. Cá sống ở đâu?", "A. dưới nước", "B. trên cây"])

# --- contents, forms
page = np.full((2400, 1700), 245, np.uint8)
for y, number in ((400, "19"), (600, "")):                  # contents line; a blank to fill in
    cv2.putText(page, "Paper", (150, y), cv2.FONT_HERSHEY_SIMPLEX, 1.4, 20, 4)
    for x in range(320, 1300, 14):
        cv2.circle(page, (x, y - 3), 2, 20, -1)
    cv2.putText(page, number, (1320, y), cv2.FONT_HERSHEY_SIMPLEX, 1.4, 20, 4)
closed, n = close_leaders(page)
check("dots of a contents line are erased, the number moves", (n, bool((closed[340:420, 420:] < 128).any())), (1, False))
check("a blank to fill in stays", bool((closed[540:620] == page[540:620]).all()), True)
check("contents without dots", [" ".join(g) for g in split_items(["Paper and ink 19", "Conclusion 71"], True)],
      ["Paper and ink, 19", "Conclusion, 71"])
check("contents", items("History of printing ........ccceecc 7\nPaper and ink 2.00.... ... ec eee 19\nConclusion. ........... cece ec 71"),
      ["History of printing, 7", "Paper and ink, 19", "Conclusion, 71"])
check("form", items("Name: Peter White\nDate of birth: 4 May 1990\nPhone: 0912 345 678"),
      ["Name: Peter White", "Date of birth: 4 May 1990", "Phone: 0912 345 678"])
check("empty", items("\n \n"), [])

# --- sentences: the number stays with its text
check("number + text = one sentence", split_sentences("1. Put the page down. Then wait.\nQuestion 2. Where is it?\nA. He left."),
      ["1. Put the page down.", "Then wait.", "Question 2. Where is it?", "A. He left."])
check("a normal sentence that ends with a number", split_sentences("It was room 12. Then he left."),
      ["It was room 12.", "Then he left."])

# --- columns in the image (part 6): an open book, two pages with two columns each
FONT = cv2.FONT_HERSHEY_SIMPLEX


def columns(xs, rows, w=2400, h=1700, width=22):
    img = np.full((h, w), 240, np.uint8)
    for x, n in zip(xs, rows):
        for k in range(n):
            text = "".join(chr(97 + (k * 7 + j * 3) % 26) if (j + k) % 6 else " " for j in range(width))
            cv2.putText(img, text, (x, 200 + 50 * k), FONT, 1.0, 20, 2, cv2.LINE_AA)
    return img


def centres(masks):
    return [int(np.median(np.where(m.any(axis=0))[0]) / m.shape[1] * 100) for m in masks]


book = columns((100, 600, 1300, 1800), (28, 28, 28, 28))
m = find_columns(book)
check("book: 4 columns, left to right", (len(m), centres(m) == sorted(centres(m))), (4, True))
m = find_columns(columns((100, 600, 1300, 1800), (28, 20, 28, 14)))
check("columns of different length: still 4 parts", (len(m), centres(m) == sorted(centres(m))), (4, True))
yy, xx = np.mgrid[0:1700, 0:2400].astype(np.float32)
bent = cv2.remap(book, xx + 40 * np.sin(yy / 500), yy + 25 * np.sin(xx / 380), cv2.INTER_LINEAR, borderValue=240)
check("curved paper", len(find_columns(bent)), 4)
long_, n = unroll(book)
check("one long column", (n, long_.shape[0] > 3 * 1400, long_.shape[1] < 800), (4, True, True))
one = columns((150,), (28,), w=1700, h=2400, width=60)
check("one column: unchanged", unroll(one)[0] is one, True)
check("empty page: unchanged", unroll(np.full((1700, 2400), 240, np.uint8))[1], 1)

# --- white letters on a dark bar
bar = np.full((2400, 1700), 240, np.uint8)
cv2.rectangle(bar, (200, 400), (1500, 470), 120, -1)
for x, t in ((260, "Item"), (700, "Price"), (1150, "Remark")):
    cv2.putText(bar, t, (x, 450), FONT, 1.3, 250, 4, cv2.LINE_AA)
light = invert_dark(bar)
check("dark bar: becomes light, letters dark", (int(np.median(light[405:465, 200:1500])) > 200, bool((light[410:460] < 90).any())), (True, True))
check("no bar: unchanged", invert_dark(one) is one, True)

print()
print("ALL PASS" if not fails else f"FAILED: {fails}")
sys.exit(1 if fails else 0)
