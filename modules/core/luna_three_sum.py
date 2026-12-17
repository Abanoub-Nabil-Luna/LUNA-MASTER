"""luna_three_sum — مجموع ثلاثة.

أزواج ثلاثية تصاعديًا بمؤشرين. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def three_sum(values, target=0):
        "كل الثلاثيات الفريدة مجموعها الهدف."
        values = sorted(int(v) for v in values)
        size = len(values)
        out = []
        for i in range(size - 2):
            if i > 0 and values[i] == values[i - 1]:
                continue
            left, right = i + 1, size - 1
            while left < right:
                current = values[i] + values[left] + values[right]
                if current == target:
                    out.append([values[i], values[left], values[right]])
                    left += 1
                    right -= 1
                    while left < right and values[left] == values[left - 1]:
                        left += 1
                    while left < right and values[right] == values[right + 1]:
                        right -= 1
                elif current < target:
                    left += 1
                else:
                    right -= 1
        return out


def three_sum_closest(values, target):
        "أقرب مجموع ثلاثي إلى الهدف."
        values = sorted(int(v) for v in values)
        if len(values) < 3:
            raise ValueError("need three values")
        best = values[0] + values[1] + values[2]
        for i in range(len(values) - 2):
            left, right = i + 1, len(values) - 1
            while left < right:
                current = values[i] + values[left] + values[right]
                if abs(current - target) < abs(best - target):
                    best = current
                if current == target:
                    return current
                if current < target:
                    left += 1
                else:
                    right -= 1
        return best


def three_sum_smaller(values, target):
        "عدد الثلاثيات التي مجموعها أصغر من الهدف."
        values = sorted(int(v) for v in values)
        count = 0
        for i in range(len(values) - 2):
            left, right = i + 1, len(values) - 1
            while left < right:
                if values[i] + values[left] + values[right] < target:
                    count += right - left
                    left += 1
                else:
                    right -= 1
        return count


def has_three_sum(values, target):
        "هل توجد ثلاثية تحقق الهدف؟"
        return bool(three_sum(values, target))


__all__ = [
        "three_sum", "three_sum_closest", "three_sum_smaller", "has_three_sum",
]
