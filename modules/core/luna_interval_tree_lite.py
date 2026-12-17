"""luna_interval_tree_lite — شجرة فترات مصغرة.

فهرس فترات للاستعلام. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class IntervalNode:
        "عقدة شجرة فترات."
        __slots__ = ("start", "end", "left", "right", "max_end")

        def __init__(self, start, end):
                if end < start:
                        raise ValueError("end before start")
                self.start = start
                self.end = end
                self.left = None
                self.right = None
                self.max_end = end


class IntervalTree:
        "شجرة فترات مبسطة (BST حسب البداية)."

        def __init__(self):
                self.root = None

        def insert(self, start, end):
                "يُدرج فترة."
                node = IntervalNode(start, end)
                if self.root is None:
                        self.root = node
                        return
                current = self.root
                while True:
                        if node.max_end > current.max_end:
                                current.max_end = node.max_end
                        if start < current.start:
                                if current.left is None:
                                        current.left = node
                                        return
                                current = current.left
                        else:
                                if current.right is None:
                                        current.right = node
                                        return
                                current = current.right

        def query(self, start, end):
            "الفترات المتداخلة مع [start, end]."
            results = []

            def visit(node):
                if node is None:
                        return
                if node.start <= end and start <= node.end:
                        results.append((node.start, node.end))
                if node.left is not None and node.left.max_end >= start:
                        visit(node.left)
                if node.right is not None and node.start <= end:
                        visit(node.right)

            visit(self.root)
            return sorted(results)


def contains_point(tree, point):
        "هل النقطة داخل أي فترة؟"
        return any(start <= point <= end for start, end in tree.query(point, point))


def total_covered(tree):
        "الطول المغطى بعد الدمج."
        intervals = tree.query(float("-inf"), float("inf"))
        if not intervals:
                return 0
        ordered = sorted(intervals)
        total = 0
        current_start, current_end = ordered[0]
        for start, end in ordered[1:]:
                if start <= current_end:
                        current_end = max(current_end, end)
                else:
                        total += current_end - current_start
                        current_start, current_end = start, end
        total += current_end - current_start
        return total


__all__ = [
        "IntervalNode", "IntervalTree", "contains_point", "total_covered",
]
