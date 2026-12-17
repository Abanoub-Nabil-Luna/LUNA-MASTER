"""luna_count_inversions — عدّ الانقلابات.

زوجان خارج الترتيب بخوارزميتين. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def count_inversions(values):
        "عدد الأزواج i<j مع values[i] > values[j] بفرق دمج."
        values = list(values)
        buffer = [0] * len(values)

        def sort_range(lo, hi):
                if hi - lo <= 1:
                        return 0
                mid = (lo + hi) // 2
                count = sort_range(lo, mid) + sort_range(mid, hi)
                left = lo
                right = mid
                index = lo
                while left < mid and right < hi:
                        if values[left] <= values[right]:
                                buffer[index] = values[left]
                                left += 1
                        else:
                                buffer[index] = values[right]
                                right += 1
                                count += mid - left
                        index += 1
                while left < mid:
                        buffer[index] = values[left]
                        left += 1
                        index += 1
                while right < hi:
                        buffer[index] = values[right]
                        right += 1
                        index += 1
                values[lo:hi] = buffer[lo:hi]
                return count

        return sort_range(0, len(values))


def count_inversions_bruteforce(values):
        "نفس العد بالقوة الغاشمة (للتدقيق)."
        values = list(values)
        size = len(values)
        count = 0
        for i in range(size):
                for j in range(i + 1, size):
                        if values[i] > values[j]:
                                count += 1
        return count


def is_sorted_ascending(values):
        "هل القائمة مرتبة تصاعديًا (يسمح بالتساوي)؟"
        values = list(values)
        return all(values[i] <= values[i + 1] for i in range(len(values) - 1))


def inversion_pairs(values, limit=100):
        "أول أزواج الانقلاب (فهارس)."
        values = list(values)
        pairs = []
        for i in range(len(values)):
                for j in range(i + 1, len(values)):
                        if values[i] > values[j]:
                                pairs.append((i, j))
                                if len(pairs) >= limit:
                                        return pairs
        return pairs


def local_inversions(values):
        "عدد الانقلابات المجاورة فقط."
        values = list(values)
        return sum(1 for i in range(len(values) - 1) if values[i] > values[i + 1])


__all__ = [
        "count_inversions", "count_inversions_bruteforce",
        "is_sorted_ascending", "inversion_pairs", "local_inversions",
]
