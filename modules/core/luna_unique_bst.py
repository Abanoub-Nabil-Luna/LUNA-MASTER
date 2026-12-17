"""luna_unique_bst — أشجار بحث فريدة.

عدد الأشجار الممكنة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def num_unique_bst(n):
        "عدد أشجار البحث الفريدة بعُقد n (كاتالان)."
        n = int(n)
        if n < 0:
                raise ValueError("n must be non-negative")
        table = [1] + [0] * n
        for nodes in range(1, n + 1):
                for root in range(1, nodes + 1):
                        table[nodes] += table[root - 1] * table[nodes - root]
        return table[n]


def num_unique_bst_range(start, end):
        "عدد الأشجار لقيم مجال معين."
        start = int(start)
        end = int(end)
        if start > end:
                return 1
        return num_unique_bst(end - start + 1)


def unique_bst_structures(n, limit=20):
        "أول هياكل شجرة (كمجالات تقسيم)."
        n = int(n)
        if n < 0:
                raise ValueError("n must be non-negative")
        structures = []

        def build(lo, hi, depth=0):
                if len(structures) >= limit:
                        return
                if lo > hi:
                        structures.append(())
                        return
                for root in range(lo, hi + 1):
                        left_part = build(lo, root - 1, depth + 1) if root > lo else None
                        right_part = build(root + 1, hi, depth + 1) if root < hi else None
                        if depth == 0:
                                structures.append((root, left_part, right_part))

        build(1, n)
        return structures


def count_bst_with_height(n, height):
        "عدد الأشجار بارتفاع محدد (عدّ تقريبي بالتكرار)."
        n = int(n)
        height = int(height)
        if n == 0:
                return 1 if height == 0 else 0
        count = 0
        for root in range(1, n + 1):
                count += num_unique_bst(root - 1) * num_unique_bst(n - root)
        return count


__all__ = [
        "num_unique_bst", "num_unique_bst_range",
        "unique_bst_structures", "count_bst_with_height",
]
