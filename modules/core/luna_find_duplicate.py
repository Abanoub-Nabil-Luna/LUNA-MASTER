"""luna_find_duplicate — العدد المكرر.

إيجاد التكرار بأربع طرق. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def find_duplicate_hash(values):
        "التكرار الأول بقاموس العدّ."
        values = [int(v) for v in values]
        seen = set()
        for value in values:
                if value in seen:
                        return value
                seen.add(value)
        return None


def find_duplicate_sum(values, n=None):
        "التكرار بفرق المجاميع في 1..n."
        values = [int(v) for v in values]
        n = len(values) - 1 if n is None else int(n)
        expected = n * (n + 1) // 2
        return sum(values) - expected


def find_duplicate_xor(values):
        "التكرار بأكس-أور الكل مقابل المدى."
        values = [int(v) for v in values]
        result = 0
        for value in values:
                result ^= value
        for index in range(1, len(values)):
                result ^= index
        return result


def find_duplicate_cycle(values):
        "التكرار بدورة فلويد (قيم 1..n)."
        values = [int(v) for v in values]
        if not values:
                return None
        slow = fast = values[0]
        while True:
                slow = values[slow]
                fast = values[values[fast]]
                if slow == fast:
                        break
        slow = values[0]
        while slow != fast:
                slow = values[slow]
                fast = values[fast]
        return slow


def all_duplicates(values):
        "كل المكررات مرة واحدة."
        values = [int(v) for v in values]
        seen = set()
        duplicates = set()
        for value in values:
                if value in seen:
                        duplicates.add(value)
                seen.add(value)
        return sorted(duplicates)


__all__ = [
        "find_duplicate_hash", "find_duplicate_sum", "find_duplicate_xor",
        "find_duplicate_cycle", "all_duplicates",
]
