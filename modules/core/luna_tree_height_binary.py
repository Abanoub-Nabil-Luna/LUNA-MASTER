"""luna_tree_height_binary — ارتفاع الشجرة.

حساب ارتفاع وعمق شجرة ثنائية مرتبطة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class TreeNode:
        "عقدة شجرة ثنائية."
        __slots__ = ("value", "left", "right")

        def __init__(self, value, left=None, right=None):
                self.value = value
                self.left = left
                self.right = right


def height(root):
        "الارتفاع (عدد المستويات)."
        if root is None:
                return 0
        return 1 + max(height(root.left), height(root.right))


def depth_of(root, target, depth=1):
        "عمق عقدة بقيمة معينة أو None."
        if root is None:
                return None
        if root.value == target:
                return depth
        left = depth_of(root.left, target, depth + 1)
        if left is not None:
                return left
        return depth_of(root.right, target, depth + 1)


def is_balanced(root):
        "هل الشجرة متوازنة الارتفاعات؟"
        def check(node):
                if node is None:
                        return 0, True
                left_height, left_ok = check(node.left)
                right_height, right_ok = check(node.right)
                balanced = left_ok and right_ok and abs(left_height - right_height) <= 1
                return 1 + max(left_height, right_height), balanced
        return check(root)[1]


def leaf_count(root):
        "عدد الأوراق."
        if root is None:
                return 0
        if root.left is None and root.right is None:
                return 1
        return leaf_count(root.left) + leaf_count(root.right)


def tree_min(root):
        "أصغر قيمة في الشجرة."
        if root is None:
                return None
        values = [root.value]
        for child in (root.left, root.right):
                value = tree_min(child)
                if value is not None:
                        values.append(value)
        return min(values)


__all__ = [
        "TreeNode", "height", "depth_of", "is_balanced",
        "leaf_count", "tree_min",
]
