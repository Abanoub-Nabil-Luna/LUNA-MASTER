"""اختبارات luna_bst — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_bst import BST, build_bst


def test_insert_and_contains():
    t = BST()
    for k in [5, 3, 8, 1]:
        t.insert(k)
    assert t.contains(5) is True
    assert t.contains(4) is False
    assert len(t) == 4


def test_insert_updates_value():
    t = BST()
    t.insert(1, "a")
    t.insert(1, "b")
    assert t.get(1) == "b"
    assert len(t) == 1


def test_get_default():
    t = build_bst([2])
    assert t.get(99, "none") == "none"


def test_in_order_sorted():
    t = build_bst([5, 3, 8, 1, 4])
    assert t.in_order() == [1, 3, 4, 5, 8]


def test_pre_order():
    t = build_bst([5, 3, 8])
    assert t.pre_order() == [5, 3, 8]


def test_min_max():
    t = build_bst([5, 3, 8, 1])
    assert t.min_key() == 1
    assert t.max_key() == 8


def test_min_max_empty_raises():
    t = BST()
    try:
        t.min_key()
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_delete_leaf():
    t = build_bst([5, 3, 8])
    assert t.delete(3) is True
    assert t.in_order() == [5, 8]
    assert t.delete(3) is False


def test_delete_two_children():
    t = build_bst([5, 3, 8, 7, 9])
    assert t.delete(8) is True
    assert t.in_order() == [3, 5, 7, 9]
    assert t.is_valid() is True


def test_delete_root():
    t = build_bst([2, 1, 3])
    t.delete(2)
    assert t.in_order() == [1, 3]


def test_height():
    t = build_bst([1, 2, 3])
    assert t.height() == 3
    assert BST().height() == 0


def test_is_valid():
    t = build_bst([10, 5, 15])
    assert t.is_valid() is True


def test_range_query():
    t = build_bst([1, 2, 3, 4, 5])
    assert t.range_query(2, 4) == [2, 3, 4]


def test_floor_ceil():
    t = build_bst([1, 3, 5, 7])
    assert t.floor_key(4) == 3
    assert t.ceil_key(4) == 5
    assert t.floor_key(0) is None
    assert t.ceil_key(10) is None


def test_build_bst_pairs():
    t = build_bst([(1, "one"), (2, "two")])
    assert t.get(1) == "one"
    assert t.get(2) == "two"
