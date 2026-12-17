"""luna_char_frequency — إحصاء تكرار الحروف والكلمات.

عدّ عربي/لاتيني مع فلاتر. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

ARABIC_DIACRITICS = set("ًٌٍَُِّْ")


def char_counts(text, case_sensitive=False, ignore_spaces=True):
    "قاموس تكرار كل حرف."
    text = str(text or "")
    if not case_sensitive:
        text = text.lower()
    counts = {}
    for ch in text:
        if ignore_spaces and ch.isspace():
            continue
        counts[ch] = counts.get(ch, 0) + 1
    return counts


def letter_counts(text):
    "حروف فقط (isalpha)."
    counts = char_counts(text, ignore_spaces=True)
    return {ch: n for ch, n in counts.items() if ch.isalpha()}


def strip_diacritics(text):
    "يزيل التشكيل العربي."
    return "".join(ch for ch in str(text or "") if ch not in ARABIC_DIACRITICS)


def arabic_letter_counts(text):
    "تكرار الحروف العربية بلا تشكيل."
    text = strip_diacritics(str(text or ""))
    counts = letter_counts(text)
    return {ch: n for ch, n in counts.items() if "\u0600" <= ch <= "\u06FF"}


def word_counts(text, min_length=1):
    "تكرار الكلمات بعد إزالة التشكيل."
    text = strip_diacritics(str(text or ""))
    counts = {}
    for word in text.split():
        cleaned = word.strip("،.؟!؛:()[]{}\"'«»")
        if len(cleaned) >= min_length:
            counts[cleaned] = counts.get(cleaned, 0) + 1
    return counts


def top_items(counts, limit=10):
    "أكثر العناصر تكرارًا."
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[: max(0, int(limit))]


def frequency_percent(counts, total=None):
    "نسبة كل عنصر من المجموع."
    total = sum(counts.values()) if total is None else int(total)
    if total <= 0:
        raise ValueError("empty corpus")
    return {k: round(v * 100.0 / total, 2) for k, v in counts.items()}


def unique_chars(text):
    "حروف فريدة بترتيب الظهور."
    seen = []
    for ch in str(text or ""):
        if ch not in seen:
            seen.append(ch)
    return seen


def longest_words(text, limit=5):
    "أطول الكلمات فريدًا."
    words = set(word_counts(text).keys())
    return sorted(words, key=lambda w: (-len(w), w))[: max(0, int(limit))]


def sentence_count(text):
    "عدد الجمل التقريبي بفواصل . ? ! ؟"
    text = str(text or "")
    if not text.strip():
        return 0
    pieces = [p for p in text.replace("؟", ".").replace("!", ".").split(".") if p.strip()]
    return len(pieces)


def readability_hint(text):
    "متوسط طول كلمة كتلميح قراءة."
    words = [w for w in strip_diacritics(str(text or "")).split() if w.strip("،.؟!؛:")]
    if not words:
        raise ValueError("no words")
    total = sum(len(w.strip("،.؟!؛:")) for w in words)
    return round(total / len(words), 2)


__all__ = [
    "ARABIC_DIACRITICS", "char_counts", "letter_counts", "strip_diacritics",
    "arabic_letter_counts", "word_counts", "top_items", "frequency_percent",
    "unique_chars", "longest_words", "sentence_count", "readability_hint",
]
