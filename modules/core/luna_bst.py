"""luna_bst — شجرة بحث ثنائية بعمليات إدراج وبحث ومسارات.

ترتيب، أدنى/أقصى، حذف، وتحقق صحة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class BSTNode:
    "عقدة شجرة بحث ثنائية."

    __slots__ = ("key", "value", "left", "right")

    def __init__(self, key, value=None):
        self.key = key
        self.value = value
        self.left = None
        self.right = None


class BST:
    "شجرة بحث ثنائية بمفاتيح قابلة للمقارنة."

    def __init__(self):
        self.root = None
        self._size = 0

    def insert(self, key, value=None):
        "يُدرج مفتاحًا؛ يحدّث القيمة إن وُجد."
        if self.root is None:
            self.root = BSTNode(key, value)
            self._size += 1
            return
        node = self.root
        while True:
            if key == node.key:
                node.value = value
                return
            elif key < node.key:
                if node.left is None:
                    node.left = BSTNode(key, value)
                    self._size += 1
                    return
                node = node.left
            else:
                if node.right is None:
                    node.right = BSTNode(key, value)
                    self._size += 1
                    return
                node = node.right

    def contains(self, key):
        "هل المفتاح موجود؟"
        return self._find(key) is not None

    def _find(self, key):
        node = self.root
        while node is not None:
            if key == node.key:
                return node
            node = node.left if key < node.key else node.right
        return None

    def get(self, key, default=None):
        "قيمة مفتاح أو افتراضي."
        node = self._find(key)
        return default if node is None else node.value

    def delete(self, key):
        "يحذف مفتاحًا؛ يرجع True لو حُذف."
        if not self.contains(key):
            return False
        self.root = self._delete(self.root, key)
        self._size -= 1
        return True

    def _delete(self, node, key):
        if node is None:
            return None
        if key < node.key:
            node.left = self._delete(node.left, key)
        elif key > node.key:
            node.right = self._delete(node.right, key)
        else:
            if node.left is None:
                return node.right
            if node.right is None:
                return node.left
            successor = self._min_node(node.right)
            node.key = successor.key
            node.value = successor.value
            node.right = self._delete(node.right, successor.key)
        return node

    def _min_node(self, node):
        while node.left is not None:
            node = node.left
        return node

    def min_key(self):
        "أصغر مفتاح."
        if self.root is None:
            raise ValueError("empty tree")
        return self._min_node(self.root).key

    def max_key(self):
        "أكبر مفتاح."
        if self.root is None:
            raise ValueError("empty tree")
        node = self.root
        while node.right is not None:
            node = node.right
        return node.key

    def in_order(self):
        "المفاتيح مرتبة صعودًا."
        out = []
        stack = []
        node = self.root
        while stack or node is not None:
            while node is not None:
                stack.append(node)
                node = node.left
            node = stack.pop()
            out.append(node.key)
            node = node.right
        return out

    def pre_order(self):
        "جذر ثم يسار ثم يمين."
        out = []
        if self.root is None:
            return out
        stack = [self.root]
        while stack:
            node = stack.pop()
            out.append(node.key)
            if node.right is not None:
                stack.append(node.right)
            if node.left is not None:
                stack.append(node.left)
        return out

    def height(self):
        "الارتفاع (شجرة فارغة = 0)."
        return self._height(self.root)

    def _height(self, node):
        if node is None:
            return 0
        return 1 + max(self._height(node.left), self._height(node.right))

    def __len__(self):
        return self._size

    def is_valid(self):
        "تحقق خاصية BST."
        keys = self.in_order()
        return all(keys[i] < keys[i + 1] for i in range(len(keys) - 1))

    def range_query(self, low, high):
        "المفاتيح داخل مجال مغلق."
        return [k for k in self.in_order() if low <= k <= high]

    def floor_key(self, key):
        "أكبر مفتاح <= المفتاح."
        best = None
        node = self.root
        while node is not None:
            if node.key <= key:
                best = node.key
                node = node.right
            else:
                node = node.left
        return best

    def ceil_key(self, key):
        "أصغر مفتاح >= المفتاح."
        best = None
        node = self.root
        while node is not None:
            if node.key >= key:
                best = node.key
                node = node.left
            else:
                node = node.right
        return best


def build_bst(items):
    "يبني شجرة من أزواج (مفتاح، قيمة) أو مفاتيح فقط."
    tree = BST()
    for item in items:
        if isinstance(item, tuple) and len(item) == 2:
            tree.insert(item[0], item[1])
        else:
            tree.insert(item)
    return tree


__all__ = [
    "BST", "BSTNode", "build_bst",
]
