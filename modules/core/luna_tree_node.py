"""luna_tree_node — شجرة عامة (N-ary) بعمليات مسارات وإجازات.

بناء، بحث، مسارات، عمق، وطباعة هرمية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class TreeNode:
    "عقدة شجرة عامة بأبناء مرتّبين."

    def __init__(self, value, children=None):
        self.value = value
        self.children = list(children) if children else []

    def add(self, child):
        "يضيف ابنًا."
        if not isinstance(child, TreeNode):
            raise ValueError("child must be a TreeNode")
        self.children.append(child)
        return child

    def is_leaf(self):
        "هل العقدة ورقة؟"
        return not self.children

    def size(self):
        "عدد العقد في الشجرة الفرعية."
        return 1 + sum(c.size() for c in self.children)

    def depth(self):
        "العمق الأقصى من هذه العقدة."
        if not self.children:
            return 1
        return 1 + max(c.depth() for c in self.children)

    def preorder(self):
        "جذر ثم أبناء."
        out = [self.value]
        for c in self.children:
            out.extend(c.preorder())
        return out

    def postorder(self):
        "أبناء ثم جذر."
        out = []
        for c in self.children:
            out.extend(c.postorder())
        out.append(self.value)
        return out

    def level_order(self):
        "ترتيب بالمستويات."
        out = []
        queue = [self]
        while queue:
            node = queue.pop(0)
            out.append(node.value)
            queue.extend(node.children)
        return out

    def find(self, value):
        "أول عقدة بقيمة معينة أو None."
        if self.value == value:
            return self
        for c in self.children:
            found = c.find(value)
            if found is not None:
                return found
        return None

    def find_all(self, value):
        "كل العقد بالقيمة المعينة."
        out = []
        if self.value == value:
            out.append(self)
        for c in self.children:
            out.extend(c.find_all(value))
        return out

    def path_to(self, value):
        "المسار من الجذر إلى قيمة أو None."
        if self.value == value:
            return [self]
        for c in self.children:
            sub = c.path_to(value)
            if sub is not None:
                return [self] + sub
        return None

    def values_path(self, value):
        "قيم المسار كقائمة أو None."
        chain = self.path_to(value)
        if chain is None:
            return None
        return [n.value for n in chain]

    def leaves(self):
        "كل الأوراق."
        if not self.children:
            return [self]
        out = []
        for c in self.children:
            out.extend(c.leaves())
        return out

    def leaf_values(self):
        "قيم الأوراق."
        return [n.value for n in self.leaves()]

    def count_nodes(self, predicate):
        "عدد العقد المطابقة لدالة شرط."
        count = 1 if predicate(self) else 0
        return count + sum(c.count_nodes(predicate) for c in self.children)

    def map_values(self, func):
        "ينشئ شجرة جديدة بقيم محولة."
        node = TreeNode(func(self.value))
        for c in self.children:
            node.add(c.map_values(func))
        return node

    def prune(self, predicate):
        "يحذف الأبناء المطابقين للشرط (في مكانه)."
        self.children = [c for c in self.children if not predicate(c)]
        for c in self.children:
            c.prune(predicate)

    def render(self, indent=0, step=2, mark="--"):
        "تمثيل هرمية نصي."
        lines = [" " * indent + mark + " " + str(self.value)]
        for c in self.children:
            lines.append(c.render(indent + step, step, mark).rstrip("\n"))
        return "\n".join(lines)


def from_pairs(pairs, root_value="جذر"):
    "يبني شجرة من قائمة (قيمة أب، قيمة ابن)."
    root = TreeNode(root_value)
    index = {root_value: root}
    for parent_value, child_value in pairs:
        parent = index.get(parent_value)
        if parent is None:
            parent = TreeNode(parent_value)
            index[parent_value] = parent
            root.add(parent)
        child = TreeNode(child_value)
        index[child_value] = child
        parent.add(child)
    return root


def tree_height(node):
    "ارتفاع شجرة (None = 0)."
    if node is None:
        return 0
    return node.depth()


__all__ = [
    "TreeNode", "from_pairs", "tree_height",
]
