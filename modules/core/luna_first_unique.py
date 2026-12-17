"""luna_first_unique — أول عنصر فريد.

حرف وقيمة بلا تكرار. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
from collections import Counter


def first_unique_char(text):
        "أول حرف لا يتكرر، أو None."
        text = str(text)
        counts = Counter(text)
        for ch in text:
                if counts[ch] == 1:
                        return ch
        return None


def first_unique_index(text):
        "فهرس أول حرف فريد، أو -1."
        text = str(text)
        counts = Counter(text)
        for index, ch in enumerate(text):
                if counts[ch] == 1:
                        return index
        return -1


def first_unique_value(values):
        "أول قيمة لا تتكرر في القائمة."
        counts = Counter(values)
        for value in values:
                if counts[value] == 1:
                        return value
        return None


def all_unique_values(values):
        "كل القيم غير المكررة بترتيبها."
        counts = Counter(values)
        return [value for value in values if counts[value] == 1]


def unique_char_count(text):
        "عدد الأحرف الفريدة."
        return len(set(str(text)))


def second_unique_char(text):
        "ثاني حرف فريد بالترتيب، أو None."
        text = str(text)
        counts = Counter(text)
        uniques = [ch for ch in text if counts[ch] == 1]
        return uniques[1] if len(uniques) > 1 else None


__all__ = [
        "first_unique_char", "first_unique_index", "first_unique_value",
        "all_unique_values", "unique_char_count", "second_unique_char",
]
