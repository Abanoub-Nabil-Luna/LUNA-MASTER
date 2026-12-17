"""luna_word_positions — مواضع الكلمات.

فهرس مواضع الكلمات في النص. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def word_positions(text):
        "قاموس كلمة -> قائمة مواضع (فهرس الكلمة)."
        positions = {}
        for index, word in enumerate(str(text).split()):
                positions.setdefault(word, []).append(index)
        return positions


def first_occurrence(text, word):
        "أول مواضع لكلمة، أو None."
        positions = word_positions(text).get(word)
        return positions[0] if positions else None


def last_occurrence(text, word):
        "آخر مواضع لكلمة، أو None."
        positions = word_positions(text).get(word)
        return positions[-1] if positions else None


def word_at(text, index):
        "الكلمة عند فهرس، أو None."
        words = str(text).split()
        if 0 <= index < len(words):
                return words[index]
        return None


def distance_between(text, word_a, word_b):
        "أقصر مسافة بين كلمتين، أو None."
        positions = word_positions(text)
        if word_a not in positions or word_b not in positions:
                return None
        if word_a == word_b:
            spots = positions[word_a]
            return min((spots[i + 1] - spots[i] for i in range(len(spots) - 1)), default=0)
        return min(abs(pa - pb) for pa in positions[word_a] for pb in positions[word_b])


__all__ = [
        "word_positions", "first_occurrence", "last_occurrence",
        "word_at", "distance_between",
]
