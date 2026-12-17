"""luna_word_freq — تكرار الكلمات.

عدّ وجمع وتصفية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

STOP_AR = {"في", "من", "على", "عن", "إلى", "هذا", "هذه", "التي", "الذي", "مع"}


def tokenize(text):
    "كلمات أساسية بسيطة."
    tokens = []
    current = []
    for char in str(text):
        if char.isalnum() or char in "_":
            current.append(char)
        elif current:
            tokens.append("".join(current))
            current = []
    if current:
        tokens.append("".join(current))
    return tokens


def word_freq(text, lower=True):
    "قاموس تكرار."
    freq = {}
    for token in tokenize(text):
        if lower:
            token = token.lower()
        freq[token] = freq.get(token, 0) + 1
    return freq


def top_words(text, count=5, stopwords=None):
    "أعلى الكلمات تكرارًا."
    freq = word_freq(text)
    stop = set(stopwords or STOP_AR)
    items = [(word, count) for word, count in freq.items() if word not in stop]
    items.sort(key=lambda pair: (-pair[1], pair[0]))
    return items[: max(0, int(count))]


def frequency_of(text, word):
    "تكرار كلمة معينة."
    return word_freq(text).get(str(word).lower(), 0)


def rare_words(text, threshold=1):
    "كلمات نادرة (تكرار ≤ حد)."
    return [word for word, count in word_freq(text).items() if count <= int(threshold)]


def coverage(text, top_count):
    "نسبة تغطية أعلى الكلمات."
    freq = word_freq(text)
    total = sum(freq.values())
    if total == 0:
        return 0.0
    top = top_words(text, top_count)
    covered = sum(count for _, count in top)
    return round(covered / total, 4)


def distinct_count(text):
    "عدد الكلمات المميزة."
    return len(word_freq(text))


def freq_table(text, width=20):
    "جدول نصي للتكرار."
    freq = word_freq(text)
    lines = []
    for word, count in sorted(freq.items(), key=lambda p: (-p[1], p[0])):
        bar = "#" * count
        lines.append(word.ljust(width) + str(count).rjust(4) + "  " + bar)
    return "\n".join(lines)


__all__ = [
    "tokenize", "word_freq", "top_words", "frequency_of", "rare_words",
    "coverage", "distinct_count", "freq_table",
]
