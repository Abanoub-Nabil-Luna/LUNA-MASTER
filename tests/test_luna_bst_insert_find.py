"""اختبارات luna_bst_insert_find — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_bst_insert_find import (
    build_bst,
    contains,
    inorder,
    is_bst,
    max_value,
    min_value,
)


def test_insert_find():
    root = build_bst([5, 3, 8, 1])
    assert contains(root, 3) is True
    assert contains(root, 9) is False
    assert inorder(root) == [1, 3, 5, 8]


def test_duplicates_ignored():
    root = build_bst([5, 5, 3])
    assert inorder(root) == [3, 5]


def test_min_max():
    root = build_bst([5, 3, 8, 1, 9])
    assert min_value(root) == 1
    assert max_value(root) == 9
    try:
        min_value(None)
        assert False
    except ValueError:
        pass


def test_is_bst():
    root = build_bst([5, 3, 8])
    assert is_bst(root) is True
    assert is_bst(None) is True


def test_empty_build():
    assert build_bst([]) is None
    assert inorder(None) == []
