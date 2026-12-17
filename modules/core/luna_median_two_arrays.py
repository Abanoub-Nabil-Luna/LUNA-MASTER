"""luna_median_two_arrays — وسيط مصفوفتين.

دمج ووسيط بقسمة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def median_of_sorted(sorted_values):
        "وسيط قائمة مرتبة."
        values = list(sorted_values)
        size = len(values)
        if size == 0:
                raise ValueError("empty list")
        mid = size // 2
        if size % 2:
                return float(values[mid])
        return (values[mid - 1] + values[mid]) / 2


def median_two_arrays(left, right):
        "وسيط مصفوفتين مرتبتين بالدمج."
        left = [int(v) for v in left]
        right = [int(v) for v in right]
        merged = []
        i = j = 0
        while i < len(left) and j < len(right):
                if left[i] <= right[j]:
                        merged.append(left[i])
                        i += 1
                else:
                        merged.append(right[j])
                        j += 1
        merged.extend(left[i:])
        merged.extend(right[j:])
        return median_of_sorted(merged)


def median_two_arrays_kth(left, right):
        "وسيط عبر إيجاد العنصر k بخدمة ثنائية."
        left = [int(v) for v in left]
        right = [int(v) for v in right]
        total = len(left) + len(right)
        if total == 0:
                raise ValueError("both empty")
        if total % 2:
                return float(_kth_merged(left, right, total // 2 + 1))
        lower = _kth_merged(left, right, total // 2)
        upper = _kth_merged(left, right, total // 2 + 1)
        return (lower + upper) / 2


def _kth_merged(left, right, k):
        "العنصر k في الدمج (من 1) بثنائي الحدود."
        if len(left) > len(right):
                left, right = right, left
        lo = max(0, k - len(right))
        hi = min(k, len(left))
        while lo <= hi:
                cut_left = (lo + hi) // 2
                cut_right = k - cut_left
                left_max = left[cut_left - 1] if cut_left > 0 else float("-inf")
                left_min = left[cut_left] if cut_left < len(left) else float("inf")
                right_max = right[cut_right - 1] if cut_right > 0 else float("-inf")
                right_min = right[cut_right] if cut_right < len(right) else float("inf")
                if left_max <= right_min and right_max <= left_min:
                        return max(left_max, right_max)
                if left_max > right_min:
                        hi = cut_left - 1
                else:
                        lo = cut_left + 1
        raise RuntimeError("kth search failed")


def running_median(values):
        "وسيط تراكمي لكل بادئة."
        values = [int(v) for v in values]
        out = []
        window = []
        for value in values:
                from bisect import insort
                insort(window, value)
                out.append(median_of_sorted(window))
        return out


__all__ = [
        "median_of_sorted", "median_two_arrays", "median_two_arrays_kth",
        "running_median",
]
