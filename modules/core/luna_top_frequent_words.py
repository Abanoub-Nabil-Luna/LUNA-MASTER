"""luna_top_frequent_words — الكلمات الأكثر تكرارًا.

ترتيب بالتكرار ثم معجميًا. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
from collections import Counter


def top_frequent_words(words, k):
        "أكثر k كلمات تكرارًا (تعادل: معجميًا)."
        words = [str(w) for w in words]
        k = int(k)
        if k < 0:
                raise ValueError("k must be non-negative")
        counts = Counter(words)
        return [word for word, _ in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:k]]


def word_frequencies(text):
        "تكرارات كلمات نص."
        words = str(text).lower().split()
        return Counter(words)


def frequent_words_min_count(words, min_count):
        "الكلمات التي ظهرت على الأقل عددًا معينًا."
        words = [str(w) for w in words]
        min_count = int(min_count)
        if min_count <= 0:
                raise ValueError("min_count must be positive")
        counts = Counter(words)
        return sorted(word for word, count in counts.items() if count >= min_count)


def rarest_word(words):
        "أندر كلمة (تعادل: الأولى معجميًا)."
        words = [str(w) for w in words]
        if not words:
                return None
        counts = Counter(words)
        rarest = min(counts.values())
        return sorted(word for word, count in counts.items() if count == rarest)[0]


def frequency_rank(words, target):
        "ترتيب كلمة بالتكرار (من 1) أو None."
        words = [str(w) for w in words]
        target = str(target)
        if target not in words:
                return None
        counts = Counter(words)
        ordered = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
        for index, (word, _) in enumerate(ordered, start=1):
                if word == target:
                        return index
        return None


__all__ = [
        "top_frequent_words", "word_frequencies", "frequent_words_min_count",
        "rarest_word", "frequency_rank",
]
