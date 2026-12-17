"""luna_char_histogram — مدرج الحروف.

توزيع تكرار الحروف. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
from collections import Counter


def char_histogram(text, skip_spaces=True):
        "توزيع الحروف (تجاهل المسافات اختياريًا)."
        text = str(text)
        if skip_spaces:
                text = text.replace(" ", "").replace("\t", "")
        return dict(Counter(text))


def most_common_char(text):
        "أكثر حرف تكرارًا (التعادل لأوله)."
        histogram = char_histogram(text)
        if not histogram:
                return None
        return min(histogram, key=lambda ch: (-histogram[ch], ch))


def is_isogram(text):
        "هل كل حرف يظهر مرة واحدة؟"
        histogram = char_histogram(text)
        return all(count == 1 for count in histogram.values())


def are_anagram_chars(a, b):
        "هل النصان متجانسو الحروف؟"
        return char_histogram(a) == char_histogram(b)


def letter_only_histogram(text):
        "توزيع الحروف الأبجدية فقط."
        return dict(Counter(ch for ch in str(text) if ch.isalpha()))


__all__ = [
        "char_histogram", "most_common_char", "is_isogram",
        "are_anagram_chars", "letter_only_histogram",
]
