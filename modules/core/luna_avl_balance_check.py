"""luna_avl_balance_check — فحص توازن AVL.

عامل التوازن لشجرة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class AVLNode:
        "عقدة شجرة متوازنة."
        __slots__ = ("value", "left", "right")

        def __init__(self, value, left=None, right=None):
                self.value = value
                self.left = left
                self.right = right


def node_height(root):
        "ارتفاع العقدة."
        if root is None:
                return 0
        return 1 + max(node_height(root.left), node_height(root.right))


def balance_factor(root):
        "عامل التوازن (يسار - يمين)."
        if root is None:
                return 0
        return node_height(root.left) - node_height(root.right)


def is_avl_balanced(root):
        "هل الشجرة متوازنة AVL (|BF| <= 1)؟"
        if root is None:
                return True
        if abs(balance_factor(root)) > 1:
                return False
        return is_avl_balanced(root.left) and is_avl_balanced(root.right)


def rotate_right(root):
        "دوران يمين."
        if root is None or root.left is None:
                return root
        pivot = root.left
        root.left = pivot.right
        pivot.right = root
        return pivot


def rotate_left(root):
        "دوران يسار."
        if root is None or root.right is None:
                return root
        pivot = root.right
        root.right = pivot.left
        pivot.left = root
        return pivot


def rebalance(root):
        "يعيد التوازن لعقدة واحدة إن لزم."
        if root is None:
                return None
        factor = balance_factor(root)
        if factor > 1:
                if balance_factor(root.left) < 0:
                        root.left = rotate_left(root.left)
                return rotate_right(root)
        if factor < -1:
                if balance_factor(root.right) > 0:
                        root.right = rotate_right(root.right)
                return rotate_left(root)
        return root


__all__ = [
        "AVLNode", "node_height", "balance_factor", "is_avl_balanced",
        "rotate_right", "rotate_left", "rebalance",
]
