"""Arabic numeral handling: digits and number words.

LUNA hears and reads numbers in several shapes:

* Western digits            2024
* Arabic-Indic digits       ٢٠٢٤
* Arabic-Indic (Persian)    ۲۰۲۴
* Number words              خمسة وعشرون, مية وخمسة, ألفين

This module converts all of them to ``int``/``str`` forms the rest of the
runtime can rely on.  Number-word parsing supports the common Egyptian/MSA
vocabulary the assistant actually encounters (units, tens, hundreds,
thousands, millions), compound forms joined by ``و``, and negated by
context elsewhere.
"""

from __future__ import annotations

import re

from .normalize import to_western_digits

__all__ = [
    "digits_to_int",
    "has_digits",
    "parse_number_words",
    "words_to_int",
    "ARABIC_NUMBER_WORDS",
]

# Word -> value table for "small" numbers (units, tens, hundreds compounds).
# Keys are stored in normalized (folded) form so lookups work on normalized
# text only.  Use normalize() before calling words_to_int.
ARABIC_NUMBER_WORDS: dict[str, int] = {
    "صفر": 0,
    "واحد": 1, "واحدة": 1,
    "اتنين": 2, "اثنين": 2, "اثنان": 2, "ثنتين": 2, "ثنتان": 2,
    "تلاتة": 3, "ثلاثة": 3, "ثلاث": 3,
    "اربعة": 4, "أربعة": 4, "اربع": 4,
    "خمسة": 5, "خمس": 5,
    "ستة": 6, "ست": 6,
    "سبعة": 7, "سبع": 7,
    "تمانية": 8, "ثمانية": 8, "ثمان": 8,
    "تسعة": 9, "تسع": 9,
    "عشرة": 10, "عشر": 10,
    "عشرين": 20, "تلاتين": 30, "ثلاثين": 30, "اربعين": 40,
    "خمسين": 50, "ستين": 60, "سبعين": 70, "تمانين": 80, "ثمانين": 80,
    "تسعين": 90,
    # Hundreds: standalone compounds as they are actually spoken.
    "مية": 100, "ميةة": 100, "مائه": 100, "مائة": 100, "ماية": 100,
    "ميتين": 200, "مئتين": 200,
    "تلاتمية": 300, "تسمية": 300, "ثلاثمية": 300,
    "ربعمية": 400,
    "خمسمية": 500, "خمسمائة": 500,
    "ستمية": 600,
    "سبعمية": 700,
    "تمانمية": 800, "ثمانمية": 800,
    "تسعمية": 900,
}

# Scale words.  A pending small number multiplies into these; standalone they
# contribute their base value ("الف" = 1000, "خمسة الاف" = 5000).
_SCALE_WORDS: dict[str, int] = {
    "الف": 1_000, "ألف": 1_000, "الاف": 1_000, "آلاف": 1_000, "الفين": 2_000,
    "مليون": 1_000_000, "ملايين": 1_000_000,
    "مليار": 1_000_000_000, "مليارات": 1_000_000_000,
}

_WAW_PREFIX = "و"
_SPLIT_WS = re.compile(r"\s+")
_DIGITS_RE = re.compile(r"\d+")


def has_digits(text: str) -> bool:
    """True if the text contains any ASCII digit (after conversion)."""
    return bool(_DIGITS_RE.search(to_western_digits(text or "")))


def digits_to_int(text: str, default: int | None = None) -> int | None:
    """Extract the first digit run in the text and return it as int.

    Accepts Arabic-Indic digits.  Returns ``default`` when no digits exist.
    """
    cleaned = to_western_digits(text or "")
    match = _DIGITS_RE.search(cleaned)
    if not match:
        return default
    try:
        return int(match.group(0))
    except ValueError:  # pragma: no cover - regex guarantees digits
        return default


_COMPOUND_JOIN = "و"


def words_to_int(text: str, default: int | None = None) -> int | None:
    """Parse a number written in Arabic words inside free text.

    Scans word by word (not the whole phrase), so numbers inside sentences
    work: "بعد عشر دقايق" -> 10.  Handles:

    * simple values            خمسة -> 5
    * tens                     عشرين -> 20
    * hundreds compounds       خمسمية -> 500
    * additive compounds       خمسة وعشرين -> 25, مية وعشرين -> 120
    * scale words              الف وخمسمية -> 1500, خمسة الاف -> 5000,
                               مليون وخمسمية الف -> 1500000
    * attached waw             وخمسمية is treated as خمسمية

    Runs of recognized words are summed; an unrecognized word flushes the
    pending run, so only one number per sentence is extracted (the first).
    Returns ``default`` when nothing numeric is found.
    """
    if not text:
        return default
    words = _SPLIT_WS.split(text.strip())
    total = 0
    current = 0
    seen_any = False
    for raw in words:
        word = raw.strip(" .،,«»\"'")
        if word not in ARABIC_NUMBER_WORDS and word not in _SCALE_WORDS \
                and word.startswith(_WAW_PREFIX) and len(word) > 1:
            # Attached waw ("وخمسمية") — but only strip it when the word is
            # not already a number word itself ("واحد" starts with waw!).
            stripped = word[1:]
            if stripped in ARABIC_NUMBER_WORDS or stripped in _SCALE_WORDS:
                word = stripped
        if word in ARABIC_NUMBER_WORDS:
            value = ARABIC_NUMBER_WORDS[word]
            current += value
            seen_any = True
            continue
        if word in _SCALE_WORDS:
            scale = _SCALE_WORDS[word]
            if word in {"الفين"}:
                # الفين is lexical: exactly 2000, never 2*1000 twice.
                total += scale
            else:
                total += (current if current else 1) * scale
            current = 0
            seen_any = True
            continue
        # Not a number word: flush any pending run.
        if current:
            total += current
            current = 0
    if current:
        total += current
    return total if seen_any else default


def parse_number_words(text: str, default: int | None = None) -> int | None:
    """Parse a number from either digits or Arabic number words.

    Digit runs win when both appear ("عندى 5 سنين" -> 5).
    """
    as_digits = digits_to_int(text, None)
    if as_digits is not None:
        return as_digits
    return words_to_int(text, default)
