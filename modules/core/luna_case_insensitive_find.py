"""luna_case_insensitive_find — بحث بلا حساسية.

إيجاد مواضع بلا حالة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def find_insensitive(text, needle):
        "أول مواضع بلا حساسية للحالة."
        text = str(text)
        needle = str(needle)
        if needle == "":
                return 0
        return text.lower().find(needle.lower())


def find_all_insensitive(text, needle):
        "كل المواضع بلا حساسية."
        text = str(text)
        needle = str(needle)
        if needle == "":
                return []
        lower_text = text.lower()
        lower_needle = needle.lower()
        positions = []
        index = 0
        while True:
                found = lower_text.find(lower_needle, index)
                if found < 0:
                        break
                positions.append(found)
                index = found + 1
        return positions


def contains_insensitive(text, needle):
        "هل يحتوي النص النمط؟"
        return find_insensitive(text, needle) >= 0


def starts_with_insensitive(text, prefix):
        "هل يبدأ بالبادئة؟"
        return str(text).lower().startswith(str(prefix).lower())


def ends_with_insensitive(text, suffix):
        "هل ينتهي باللاحقة؟"
        return str(text).lower().endswith(str(suffix).lower())


def count_insensitive(text, needle):
        "عدد الظهور بلا حساسية."
        return len(find_all_insensitive(text, needle))


__all__ = [
        "find_insensitive", "find_all_insensitive", "contains_insensitive",
        "starts_with_insensitive", "ends_with_insensitive", "count_insensitive",
]
