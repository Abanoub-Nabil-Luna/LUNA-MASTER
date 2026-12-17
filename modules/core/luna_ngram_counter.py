"""luna_ngram_counter — عداد الثنائيات.

n-grams للكلمات والحروف. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
from collections import Counter


def word_ngrams(text, n):
        "قائمة ثنائيات/ثلاثيات الكلمات."
        n = int(n)
        if n <= 0:
                raise ValueError("n must be positive")
        words = str(text).split()
        if len(words) < n:
                return []
        return [tuple(words[i:i + n]) for i in range(len(words) - n + 1)]


def char_ngrams(text, n, skip_spaces=True):
        "n-grams حرفية."
        n = int(n)
        if n <= 0:
                raise ValueError("n must be positive")
        text = str(text)
        if skip_spaces:
                text = text.replace(" ", "")
        if len(text) < n:
                return []
        return [tuple(text[i:i + n]) for i in range(len(text) - n + 1)]


def ngram_frequencies(items):
        "خريطة تكرار الثنائيات."
        return dict(Counter(items))


def top_ngrams(text, n, k):
        "أعلى k ثنائيات كلمات."
        k = int(k)
        if k < 0:
                raise ValueError("k must be >= 0")
        frequencies = ngram_frequencies(word_ngrams(text, n))
        return sorted(frequencies.items(), key=lambda pair: (-pair[1], pair[0]))[:k]


def ngram_overlap(a, b, n):
        "نسبة تداخل ثنائيات نصين (جاكار)."
        set_a = set(word_ngrams(a, n))
        set_b = set(word_ngrams(b, n))
        if not set_a and not set_b:
                return 0.0
        union = set_a | set_b
        if not union:
                return 0.0
        return round(len(set_a & set_b) / len(union), 3)


__all__ = [
        "word_ngrams", "char_ngrams", "ngram_frequencies",
        "top_ngrams", "ngram_overlap",
]
