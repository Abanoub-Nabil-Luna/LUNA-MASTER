"""luna_bst_insert_find — شجرة البحث الثنائية.

إدراج وبحث في BST. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class BSTNode:
        "عقدة شجرة بحث ثنائية."
        __slots__ = ("value", "left", "right")

        def __init__(self, value):
                self.value = value
                self.left = None
                self.right = None


def insert(root, value):
        "يُدرج قيمة؛ يعيد الجذر."
        if root is None:
                return BSTNode(value)
        if value < root.value:
                root.left = insert(root.left, value)
        elif value > root.value:
                root.right = insert(root.right, value)
        return root


def contains(root, value):
        "هل القيمة موجودة؟"
        node = root
        while node is not None:
                if value == node.value:
                        return True
                node = node.left if value < node.value else node.right
        return False


def inorder(root):
        "ترتيب داخلي."
        if root is None:
                return []
        return inorder(root.left) + [root.value] + inorder(root.right)


def min_value(root):
        "أصغر قيمة."
        if root is None:
                raise ValueError("empty tree")
        while root.left is not None:
                root = root.left
        return root.value


def max_value(root):
        "أكبر قيمة."
        if root is None:
                raise ValueError("empty tree")
        while root.right is not None:
                root = root.right
        return root.value


def is_bst(root, low=None, high=None):
        "هل الشجرة BST صحيحة؟"
        if root is None:
                return True
        if low is not None and root.value <= low:
                return False
        if high is not None and root.value >= high:
                return False
        return is_bst(root.left, low, root.value) and is_bst(root.right, root.value, high)


def build_bst(values):
        "يبني BST من قائمة."
        root = None
        for value in values:
                root = insert(root, value)
        return root


__all__ = [
        "BSTNode", "insert", "contains", "inorder",
        "min_value", "max_value", "is_bst", "build_bst",
]
