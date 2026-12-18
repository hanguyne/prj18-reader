"""
langid.py - guess the language of a page (English or Vietnamese) from its OCR text.

Idea (CLAUDE.md 1.4c, item 2): Vietnamese words very often carry a letter or a mark that
English never uses: the letters  ă â ê ô ơ ư đ  and the five tone marks (grave, acute,
hook above, tilde, dot below).  So we count

        vi_ratio = words with such a letter or mark / all words

A Vietnamese page has a high ratio (about half of the words), an English page a ratio
near 0 (OCR may invent a mark now and then).  A page is Vietnamese when
vi_ratio >= vi_threshold.  The threshold must be chosen from numbers measured on the
dataset (eval/eval_langid.py prints them); the default in config.yaml is only a start.

Too few words (min_words) = not sure: detect() returns None and the caller uses
lang_detect.default. That is not an error.
"""
import re
import unicodedata

# Combining marks that only Vietnamese uses (of the languages we read): circumflex, breve,
# horn, and the tone marks grave / acute / hook above / tilde / dot below.
_VI_MARKS = {"\u0302", "\u0306", "\u031b", "\u0300", "\u0301", "\u0309", "\u0303", "\u0323"}
_WORD = re.compile(r"[^\W\d_]+", re.UNICODE)          # runs of letters (digits and symbols are not words)


def is_vi_word(word):
    """True when the word has đ, or a Vietnamese vowel shape / tone mark."""
    w = unicodedata.normalize("NFD", word.lower())
    return "đ" in word.lower() or any(ch in _VI_MARKS for ch in w)


def vi_ratio(text):
    """(share of words with Vietnamese-only letters or marks, number of words)."""
    words = _WORD.findall(unicodedata.normalize("NFC", text))
    # NFC first so "ê" is one letter; _WORD splits at the combining marks otherwise.
    words = [w for w in words if len(w) >= 1]
    if not words:
        return 0.0, 0
    n_vi = sum(is_vi_word(w) for w in words)
    return n_vi / len(words), len(words)


def detect(text, vi_threshold=0.15, min_words=8):
    """Return ("vi" | "en" | None, vi_ratio, n_words). None = too few words to decide."""
    ratio, n = vi_ratio(text)
    if n < min_words:
        return None, ratio, n
    return ("vi" if ratio >= vi_threshold else "en"), ratio, n


if __name__ == "__main__":
    for t in ("The reader takes a photo of the page and reads it aloud.",
              "Máy đọc sách giúp người khiếm thị nghe được các trang in."):
        print(detect(t), "-", t)
