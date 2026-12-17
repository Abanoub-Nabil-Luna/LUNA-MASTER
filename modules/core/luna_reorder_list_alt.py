"""luna_reorder_list_alt — إعادة ترتيب قائمة.

أنماط إعادة ترتيب عناصر. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def interleave(a, b):
        "يشبك قائمتين بالتناوب."
        out = []
        for i in range(max(len(a), len(b))):
                if i < len(a):
                        out.append(a[i])
                if i < len(b):
                        out.append(b[i])
        return out


def reorder_half_swap(values):
        "يشبك النصف الأول بالثاني المعكوس."
        n = len(values)
        half = n // 2
        first = list(values[:half])
        second = list(values[half:])[::-1]
        return interleave(first, second)


def move_odds_front(values):
        "الفردية للأمام والزوجية للخلف مع الحفاظ على الترتيب النسبي."
        odds = [v for v in values if v % 2 != 0]
        evens = [v for v in values if v % 2 == 0]
        return odds + evens


def rotate_k_alt(values, k):
        "تدوير يمينًا بقطع الشريحة."
        if not values:
                return []
        k = int(k) % len(values)
        if k == 0:
                return list(values)
        return values[-k:] + values[:-k]


def zigzag_order(values):
        "يرتب بنمط متعرج صغير كبير صغير."
        ordered = sorted(values)
        out = []
        left, right = 0, len(ordered) - 1
        take_low = True
        while left <= right:
                if take_low:
                        out.append(ordered[left])
                        left += 1
                else:
                        out.append(ordered[right])
                        right -= 1
                take_low = not take_low
        return out


def reverse_in_groups(values, size):
        "يعكس مجموعات بطول محدد."
        size = int(size)
        if size <= 0:
                raise ValueError("size must be positive")
        out = []
        for start in range(0, len(values), size):
                out.extend(values[start:start + size][::-1])
        return out


__all__ = [
        "interleave", "reorder_half_swap", "move_odds_front",
        "rotate_k_alt", "zigzag_order", "reverse_in_groups",
]
