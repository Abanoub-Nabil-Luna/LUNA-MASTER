"""luna_longest_word — أطول وأقصر الكلمات ومقارناتها.

ترتيب بالطول مع فلاتر. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def _clean_words(text):
    "كلمات منزوعة ترقيم."
    out = []
    for word in str(text or "").split():
        cleaned = word.strip("،.؟!؛:()[]{}\"'«»")
        if cleaned:
            out.append(cleaned)
    return out


def longest_word(text):
    "أطول كلمة (الأولى عند التعادل)."
    all_words = _clean_words(text)
    if not all_words:
        return ""
    return max(all_words, key=len)


def shortest_word(text):
    "أقصر كلمة."
    all_words = _clean_words(text)
    if not all_words:
        return ""
    return min(all_words, key=len)


def top_longest(text, limit=5):
    "أطول n كلمات فريدة."
    unique = list(dict.fromkeys(_clean_words(text)))
    unique.sort(key=lambda w: (-len(w), w))
    return unique[: max(0, int(limit))]


def top_shortest(text, limit=5):
    "أقصر n كلمات فريدة."
    unique = list(dict.fromkeys(_clean_words(text)))
    unique.sort(key=lambda w: (len(w), w))
    return unique[: max(0, int(limit))]


def words_of_length(text, length):
    "كلمات بطول محدد."
    length = int(length)
    return [w for w in dict.fromkeys(_clean_words(text)) if len(w) == length]


def length_histogram(text):
    "توزيع أطوال الكلمات."
    hist = {}
    for word in _clean_words(text):
        hist[len(word)] = hist.get(len(word), 0) + 1
    return dict(sorted(hist.items()))


def length_spread(text):
    "الفرق بين أطول وأقصر كلمة."
    all_words = _clean_words(text)
    if not all_words:
        return 0
    return max(len(w) for w in all_words) - min(len(w) for w in all_words)


def longer_than(text, threshold):
    "كلمات أطول من حد."
    threshold = int(threshold)
    return [w for w in dict.fromkeys(_clean_words(text)) if len(w) > threshold]


def avg_length(text):
    "متوسط الطول."
    all_words = _clean_words(text)
    if not all_words:
        return 0.0
    return round(sum(len(w) for w in all_words) / len(all_words), 2)


def median_length(text):
    "وسيط الطول."
    lengths = sorted(len(w) for w in _clean_words(text))
    if not lengths:
        return 0.0
    size = len(lengths)
    if size % 2:
        return float(lengths[size // 2])
    return round((lengths[size // 2 - 1] + lengths[size // 2]) / 2, 1)


__all__ = [
    "longest_word", "shortest_word", "top_longest", "top_shortest",
    "words_of_length", "length_histogram", "length_spread", "longer_than",
    "avg_length", "median_length",
]
