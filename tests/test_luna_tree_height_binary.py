"""اختبارات luna_tree_height_binary — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_tree_height_binary import (
    TreeNode,
    depth_of,
    height,
    is_balanced,
    leaf_count,
    tree_min,
)


def test_height():
    tree = TreeNode(1, TreeNode(2, TreeNode(3)))
    assert height(tree) == 3
    assert height(None) == 0
    assert height(TreeNode(5)) == 1


def test_depth_of():
    tree = TreeNode(1, TreeNode(2), TreeNode(3, TreeNode(4)))
    assert depth_of(tree, 1) == 1
    assert depth_of(tree, 4) == 3
    assert depth_of(tree, 99) is None


def test_balanced():
    balanced = TreeNode(1, TreeNode(2), TreeNode(3))
    unbalanced = TreeNode(1, TreeNode(2, TreeNode(3, TreeNode(4))))
    assert is_balanced(balanced) is True
    assert is_balanced(unbalanced) is False


def test_leaves():
    tree = TreeNode(1, TreeNode(2), TreeNode(3))
    assert leaf_count(tree) == 2
    assert leaf_count(None) == 0
    assert leaf_count(TreeNode(7)) == 1


def test_min():
    tree = TreeNode(5, TreeNode(2), TreeNode(8))
    assert tree_min(tree) == 2
    assert tree_min(None) is None

