"""luna_utf8_analyze — تحليل نصوص UTF-8 وإحصاء محارف.

فئات المحارف، اتجاه، وطول بايتات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import unicodedata as _unicodedata


def analyze(text):
    "إحصاء شامل لنص."
    data = str(text or "")
    if not data:
        return {"chars": 0, "bytes": 0, "words": 0, "lines": 0,
                "arabic": 0, "latin": 0, "digits": 0, "spaces": 0,
                "punct": 0, "rtl_ratio": 0.0}
    arabic = sum(1 for c in data if "\u0600" <= c <= "\u06FF")
    latin = sum(1 for c in data if c.isascii() and c.isalpha())
    digits = sum(1 for c in data if c.isdigit())
    spaces = sum(1 for c in data if c.isspace())
    punct = sum(1 for c in data if _is_punct(c))
    letters = arabic + latin
    return {
        "chars": len(data),
        "bytes": len(data.encode("utf-8")),
        "words": len(data.split()),
        "lines": data.count("\n") + 1,
        "arabic": arabic,
        "latin": latin,
        "digits": digits,
        "spaces": spaces,
        "punct": punct,
        "rtl_ratio": round(arabic / letters, 4) if letters else 0.0,
    }


def _is_punct(char):
    return _unicodedata.category(char).startswith("P")


def byte_length(text):
    "طول UTF-8 بالبايت."
    return len(str(text or "").encode("utf-8"))


def char_classes(text):
    "تصنيف كل محرف."
    out = []
    for c in str(text or ""):
        if "\u0600" <= c <= "\u06FF":
            out.append("arabic")
        elif c.isdigit():
            out.append("digit")
        elif c.isascii() and c.isalpha():
            out.append("latin")
        elif c.isspace():
            out.append("space")
        else:
            out.append("other")
    return out


def has_rtl(text):
    "هل يحتوي نص على حروف RTL؟"
    return any("\u0590" <= c <= "\u08FF" or "\uFB1D" <= c <= "\uFDFF" or "\uFE70" <= c <= "\uFEFC" for c in str(text or ""))


def is_rtl_dominant(text):
    "هل الحروف العربية الغالب؟"
    stats = analyze(text)
    letters = stats["arabic"] + stats["latin"]
    return letters > 0 and stats["arabic"] > letters / 2


def bidi_safe_wrap(text):
    "يرجع النص مع علامات عزل ثنائي الاتجاه."
    data = str(text or "")
    if has_rtl(data):
        return "\u202B" + data + "\u202C"
    return data


def strip_diacritics_count(text):
    "يحذف التشكيل ويرجع (نص، عدد المحذوف)."
    data = str(text or "")
    stripped = "".join(c for c in data if not _is_diacritic(c))
    return stripped, len(data) - len(stripped)


def _is_diacritic(char):
    return "\u064B" <= char <= "\u065F" or char == "\u0670"


def longest_word(text):
    "أطول كلمة."
    words = str(text or "").split()
    if not words:
        return ""
    return max(words, key=len)


def truncate_bytes(text, max_bytes):
    "يقصّ نصًا بحد بايتات دون كسر محرف."
    max_bytes = int(max_bytes)
    if max_bytes < 0:
        raise ValueError("max_bytes must be >= 0")
    data = str(text or "").encode("utf-8")
    if len(data) <= max_bytes:
        return str(text or "")
    cut = data[:max_bytes]
    while cut:
        try:
            return cut.decode("utf-8")
        except UnicodeDecodeError:
            cut = cut[:-1]
    return ""


__all__ = [
    "analyze", "byte_length", "char_classes", "has_rtl",
    "is_rtl_dominant", "bidi_safe_wrap", "strip_diacritics_count",
    "longest_word", "truncate_bytes",
]
