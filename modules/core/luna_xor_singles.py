"""luna_xor_singles — الفريد بأكس-أور.

عنصران وحيدان بين مكررات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def two_unique(values):
        "العنصران اللذان يظهران مرة واحدة."
        values = [int(v) for v in values]
        combined = 0
        for value in values:
                combined ^= value
        lowest = combined & -combined
        first = 0
        second = 0
        for value in values:
                if value & lowest:
                        first ^= value
                else:
                        second ^= value
        return sorted([first, second])


def one_unique(values):
        "عنصر وحيد بين أزواج مكررة."
        values = [int(v) for v in values]
        result = 0
        for value in values:
                result ^= value
        return result


def xor_all_pairs(values):
        "مجموع أكس-أور كل الأزواج."
        values = [int(v) for v in values]
        total = 0
        size = len(values)
        for i in range(size):
                for j in range(i + 1, size):
                        total += values[i] ^ values[j]
        return total


def xor_prefix_sum(values, queries):
        "أكس-أور مجالات من قائمة."
        values = [int(v) for v in values]
        prefix = [0]
        for value in values:
                prefix.append(prefix[-1] ^ value)
        out = []
        for left, right in queries:
                left = int(left)
                right = int(right)
                if not (0 <= left <= right < len(values)):
                        raise IndexError("bad range")
                out.append(prefix[right + 1] ^ prefix[left])
        return out


def missing_two(values, n):
        "العددان المفقودان من 1..n."
        values = [int(v) for v in values]
        n = int(n)
        combined = 0
        for value in range(1, n + 1):
                combined ^= value
        for value in values:
                combined ^= value
        lowest = combined & -combined
        first = 0
        second = 0
        for value in range(1, n + 1):
                if value & lowest:
                        first ^= value
                else:
                        second ^= value
        for value in values:
                if value & lowest:
                        first ^= value
                else:
                        second ^= value
        return sorted([first, second])


__all__ = [
        "two_unique", "one_unique", "xor_all_pairs",
        "xor_prefix_sum", "missing_two",
]
