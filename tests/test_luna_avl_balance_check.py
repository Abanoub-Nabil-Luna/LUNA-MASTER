"""اختبارات luna_avl_balance_check — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_avl_balance_check import (
    AVLNode,
    balance_factor,
    is_avl_balanced,
    node_height,
    rebalance,
    rotate_left,
    rotate_right,
)


def test_height_factor():
    tree = AVLNode(1, AVLNode(2), AVLNode(3))
    assert node_height(tree) == 2
    assert balance_factor(tree) == 0
    assert node_height(None) == 0


def test_balanced():
    balanced = AVLNode(1, AVLNode(2), AVLNode(3))
    assert is_avl_balanced(balanced) is True
    unbalanced = AVLNode(1, AVLNode(2, AVLNode(3, AVLNode(4))))
    assert is_avl_balanced(unbalanced) is False


def test_rotations():
    tree = AVLNode(3, AVLNode(2, AVLNode(1)))
    rotated = rotate_right(tree)
    assert rotated.value == 2
    assert rotated.right.value == 3
    back = rotate_left(rotated)
    assert back.value == 3


def test_rebalance():
    tree = AVLNode(3, AVLNode(2, AVLNode(1)))
    fixed = rebalance(tree)
    assert is_avl_balanced(fixed) is True
    assert rebalance(None) is None
