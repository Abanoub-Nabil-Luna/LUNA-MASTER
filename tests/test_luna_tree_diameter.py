"""اختبارات luna_tree_diameter — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_tree_diameter import (
    Node,
    deepest_leaves_sum,
    diameter,
    diameter_path_nodes,
    max_path_sum,
)


def test_diameter():
    tree = Node(1, Node(2, Node(4), Node(5)), Node(3))
    assert diameter(tree) == 3
    assert diameter(Node(1)) == 0
    assert diameter(None) == 0


def test_path_nodes():
    tree = Node(1, Node(2, Node(4), Node(5)), Node(3))
    assert diameter_path_nodes(tree) == 4


def test_max_path_sum():
    tree = Node(1, Node(2), Node(3))
    assert max_path_sum(tree) == 6
    negative = Node(-10, Node(9), Node(20, Node(15), Node(7)))
    assert max_path_sum(negative) == 42
    assert max_path_sum(Node(-5)) == -5


def test_deepest_sum():
    tree = Node(1, Node(2, Node(4)), Node(3))
    assert deepest_leaves_sum(tree) == 4
    assert deepest_leaves_sum(Node(9)) == 9
