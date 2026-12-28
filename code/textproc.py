"""
textproc.py - turn OCR text into a list of sentences to speak.

Week 2:
  * drop junk lines (1-2 odd characters, page numbers such as "- 3 -")
  * split into sentences after . ! ? (not after Mr. Dr. e.g. or inside 3.5)
  * cut very long sentences at ; or , so that each TTS piece stays short
  * first_chunk: the FIRST piece is cut even shorter (at a comma or a space),
    because TTFA waits for the synthesis of the first piece only
"""
import re
import unicodedata

ABBREV = {"mr", "mrs", "ms", "dr", "prof", "st", "vs", "etc", "e.g", "i.e", "no",
          "fig", "jan", "feb", "mar", "apr", "jun", "jul", "aug", "sep", "oct",
          "nov", "dec",
          # Vietnamese (week 3)
          "tp", "ths", "ts", "pgs", "gs", "th.s", "q", "p", "tr"}

# A number or letter that only names what follows: not a sentence of its own.
ENUM = re.compile(r"\(?(\d{1,2}|[A-Za-z])|(question|exercise|unit|chapter|figure|fig|table|part|"
                  r"câu|bài|hình|bảng|chương|phần|mục)\s+\d{1,3}(\.\d{1,2})*", re.I)

MAX_CHARS = 220          # longer sentences are cut at ; or ,


def normalize(text):
    text = unicodedata.normalize("NFC", text)
    return (text.replace("’", "'").replace("‘", "'")
                .replace("“", '"').replace("”", '"')
                .replace("—", "-").replace("–", "-"))


def is_junk(line):
    s = line.strip()
    if not s:
        return True
    if re.fullmatch(r"[-–—\s]*\d{1,4}[-–—\s]*", s):         # page number
        return True
    if re.fullmatch(r"[-–—]\s*[A-Za-z]\d{1,3}\s*[-–—]", s):    # page label "- h1 -"
        return True
    # Digits count as content, like letters: a table row such as "Printing. Monday: 08:00 - 19:00."
    # or a line "x = 5" must be read. Until 28/12 only letters counted and such lines were dropped
    # (docs/nhat-ky-loi.md E18). Lines that are mostly symbols ("5 : ? ;") are still junk, and
    # so is a single letter or digit with symbols ("š &", read from a creased page edge).
    content = sum(ch.isalnum() for ch in s)
    return len(s) <= 2 or content < 2 or content < 0.5 * len(s.replace(" ", ""))


def clean(text):
    """Remove junk lines, join the lines of each paragraph."""
    paras = []
    for para in re.split(r"\n\s*\n|\n", normalize(text)):
        if not is_junk(para):
            paras.append(" ".join(para.split()))
    return paras


def _split_long(sentence, max_chars=MAX_CHARS):
    if len(sentence) <= max_chars:
        return [sentence]
    parts, cur = [], ""
    for piece in re.split(r"(?<=[;,])\s+", sentence):
        if cur and len(cur) + len(piece) + 1 > max_chars:
            parts.append(cur)
            cur = piece
        else:
            cur = f"{cur} {piece}".strip()
    if cur:
        parts.append(cur)
    return parts


def shorten_first(sentences, first_chunk):
    """Cut the first sentence at a comma (or a space) before `first_chunk` chars."""
    if not sentences or not first_chunk or len(sentences[0]) <= first_chunk:
        return sentences
    s = sentences[0]
    cut = s.rfind(", ", 20, first_chunk)
    if cut < 0:
        cut = s.rfind(" ", 20, first_chunk)
    if cut < 0:
        return sentences
    return [s[:cut + 1].strip(), s[cut + 1:].strip()] + sentences[1:]


def split_sentences(text, max_chars=MAX_CHARS, first_chunk=0):
    sentences = []
    for para in clean(text):
        start = 0
        for m in re.finditer(r"[.!?]+[\"')\]]*\s+", para):
            end = m.end()
            before = para[start:m.start()].split()
            last = before[-1].lower().rstrip(".") if before else ""
            nxt = para[end:end + 1]
            if last in ABBREV:                       # "Dr. Smith"
                continue
            if ENUM.fullmatch(para[start:m.start()].strip()):    # "1. Put", "Question 1. Where"
                continue
            if nxt and not (nxt.isupper() or nxt.isdigit() or nxt in "\"'("):
                continue                             # "e.g. this" -> not a new sentence
            sentences.append(para[start:end].strip())
            start = end
        if para[start:].strip():
            sentences.append(para[start:].strip())
    out = []
    for s in sentences:
        out += _split_long(s, max_chars)
    return shorten_first(out, first_chunk)


if __name__ == "__main__":
    demo = ("Dr. Smith paid 3.5 dollars, e.g. for tea. Then he left!\n- 3 -\n"
            "A new paragraph starts here. Is it split? Yes.")
    for s in split_sentences(demo):
        print("-", s)
