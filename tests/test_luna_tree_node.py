"""اختبارات luna_tree_node — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_tree_node import TreeNode, from_pairs, tree_height


def build_sample():
    root = TreeNode("A")
    b = root.add(TreeNode("B"))
    c = root.add(TreeNode("C"))
    b.add(TreeNode("D"))
    c.add(TreeNode("E"))
    return root


def test_add_and_size():
    root = build_sample()
    assert root.size() == 5


def test_add_non_node_raises():
    root = TreeNode(1)
    try:
        root.add("not-a-node")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_is_leaf():
    root = build_sample()
    assert root.children[0].children[0].is_leaf() is True
    assert root.is_leaf() is False


def test_depth():
    root = build_sample()
    assert root.depth() == 3
    assert tree_height(root) == 3
    assert tree_height(None) == 0


def test_preorder_postorder():
    root = build_sample()
    assert root.preorder() == ["A", "B", "D", "C", "E"]
    assert root.postorder() == ["D", "E", "C", "B", "A"]


def test_level_order():
    root = build_sample()
    assert root.level_order() == ["A", "B", "C", "D", "E"]


def test_find():
    root = build_sample()
    node = root.find("E")
    assert node is not None and node.value == "E"
    assert root.find("Z") is None


def test_find_all():
    root = TreeNode(1)
    root.add(TreeNode(1))
    root.children[0].add(TreeNode(2))
    assert len(root.find_all(1)) == 2


def test_path_to():
    root = build_sample()
    assert root.values_path("E") == ["A", "C", "E"]
    assert root.values_path("Z") is None


def test_leaves():
    root = build_sample()
    assert root.leaf_values() == ["D", "E"]


def test_count_nodes():
    root = build_sample()
    assert root.count_nodes(lambda n: isinstance(n.value, str)) == 5


def test_map_values():
    root = TreeNode(1)
    root.add(TreeNode(2))
    mapped = root.map_values(lambda v: v * 10)
    assert mapped.preorder() == [10, 20]


def test_prune():
    root = TreeNode(1)
    root.add(TreeNode(2))
    root.add(TreeNode(3))
    root.prune(lambda n: n.value == 2)
    assert [c.value for c in root.children] == [3]


def test_render_contains_values():
    root = build_sample()
    text = root.render()
    for v in ["A", "B", "C", "D", "E"]:
        assert v in text


def test_from_pairs():
    root = from_pairs([("r", "x"), ("x", "y")], root_value="r")
    assert root.preorder() == ["r", "x", "y"]
