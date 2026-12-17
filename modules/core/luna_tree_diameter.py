"""luna_tree_diameter — قطر الشجرة.

أطول مسار بين عقدتين. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class Node:
        "عقدة شجرة ثنائية."
        __slots__ = ("value", "left", "right")

        def __init__(self, value, left=None, right=None):
                self.value = value
                self.left = left
                self.right = right


def diameter(root):
        "قطر الشجرة بعدد الحواف."
        best = [0]

        def depth(node):
                if node is None:
                        return 0
                left = depth(node.left)
                right = depth(node.right)
                best[0] = max(best[0], left + right)
                return 1 + max(left, right)

        depth(root)
        return best[0]


def diameter_path_nodes(root):
        "عدد عقد أطول مسار."
        return diameter(root) + 1 if root is not None else 0


def max_path_sum(root):
        "أكبر مجموع مسار (قد يكون بقيم سالبة)."
        best = [float("-inf")]

        def gain(node):
                if node is None:
                        return 0
                left = max(gain(node.left), 0)
                right = max(gain(node.right), 0)
                best[0] = max(best[0], node.value + left + right)
                return node.value + max(left, right)

        gain(root)
        return best[0]


def deepest_leaves_sum(root):
        "مجموع قيم الأوراق الأعمق."
        level = [root] if root else []
        while level:
                nxt = []
                for node in level:
                        if node.left:
                                nxt.append(node.left)
                        if node.right:
                                nxt.append(node.right)
                if not nxt:
                        return sum(node.value for node in level)
                level = nxt
        return 0


__all__ = [
        "Node", "diameter", "diameter_path_nodes",
        "max_path_sum", "deepest_leaves_sum",
]
