"""luna_word_frequency_top — أعلى الكلمات تكرارًا.

تردد الكلمات مع حد أقصى. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
from collections import Counter


def word_frequencies(text, lowercase=True):
        "خريطة تردد الكلمات."
        words = str(text).split()
        if lowercase:
                words = [word.lower() for word in words]
        return dict(Counter(words))


def top_words(text, k, lowercase=True):
        "أعلى k كلمات كأزواج (كلمة، عدد)."
        k = int(k)
        if k < 0:
                raise ValueError("k must be >= 0")
        frequencies = word_frequencies(text, lowercase)
        ordered = sorted(frequencies.items(), key=lambda pair: (-pair[1], pair[0]))
        return ordered[:k]


def word_count_total(text):
        "إجمالي الكلمات."
        return len(str(text).split())


def unique_word_count(text):
        "عدد الكلمات المميزة."
        return len(word_frequencies(text))


def rarest_word(text):
        "أندر كلمة (أقل تكرارًا ثم أوله أبجديًا)."
        frequencies = word_frequencies(text)
        if not frequencies:
                return None
        return min(frequencies, key=lambda word: (frequencies[word], word))


def words_above(text, threshold):
        "الكلمات التي تكررها فوق حد."
        if threshold < 1:
                raise ValueError("threshold must be >= 1")
        frequencies = word_frequencies(text)
        return sorted(word for word, count in frequencies.items() if count > threshold)


__all__ = [
        "word_frequencies", "top_words", "word_count_total",
        "unique_word_count", "rarest_word", "words_above",
]
