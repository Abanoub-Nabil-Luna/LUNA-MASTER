"""luna_merge_two_sorted — دمج مرتبين.

دمج قائمتين مرتبتين بخطوة واحدة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def merge_two_sorted(left, right):
        "يدمج قائمتين مرتبتين."
        left = list(left)
        right = list(right)
        out = []
        i = j = 0
        while i < len(left) and j < len(right):
                if left[i] <= right[j]:
                        out.append(left[i])
                        i += 1
                else:
                        out.append(right[j])
                        j += 1
        out.extend(left[i:])
        out.extend(right[j:])
        return out


def merge_k_sorted(lists):
        "يدمج عدة قوائم مرتبة (دمج ثنائي متتابع)."
        lists = [list(l) for l in lists]
        if not lists:
                return []
        current = lists[0]
        for other in lists[1:]:
                current = merge_two_sorted(current, other)
        return current


def merge_in_place_style(left, right):
        "دمج مع معرفة مصدر كل عنصر."
        left = list(left)
        right = list(right)
        out = []
        i = j = 0
        while i < len(left) and j < len(right):
                if left[i] <= right[j]:
                        out.append(("L", left[i]))
                        i += 1
                else:
                        out.append(("R", right[j]))
                        j += 1
        while i < len(left):
                out.append(("L", left[i]))
                i += 1
        while j < len(right):
                out.append(("R", right[j]))
                j += 1
        return out


def is_merged_sorted(values):
        "هل القائمة نتيجة دمج صحيحة (مرتبة)؟"
        values = list(values)
        return all(values[i] <= values[i + 1] for i in range(len(values) - 1))


def median_of_merge(left, right):
        "وسيط ناتج الدمج."
        merged = merge_two_sorted(left, right)
        if not merged:
                raise ValueError("both empty")
        size = len(merged)
        mid = size // 2
        if size % 2:
                return float(merged[mid])
        return (merged[mid - 1] + merged[mid]) / 2


__all__ = [
        "merge_two_sorted", "merge_k_sorted", "merge_in_place_style",
        "is_merged_sorted", "median_of_merge",
]
