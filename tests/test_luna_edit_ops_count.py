"""اختبارات luna_edit_ops_count — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_edit_ops_count import (
    common_prefix_ops,
    counts_by_type,
    edit_operations,
    only_substitutions,
)


def test_operations_basic():
    ops = edit_operations("cat", "cut")
    assert ops == [("replace", 1, "u")]
    assert counts_by_type(ops) == {"replace": 1, "delete": 0, "insert": 0}


def test_operations_same():
    assert edit_operations("same", "same") == []


def test_operations_insert():
    ops = edit_operations("abc", "abxc")
    assert ops == [("insert", 2, "x")]


def test_operations_delete():
    ops = edit_operations("abxc", "abc")
    assert ops == [("delete", 2, "x")]


def test_counts_mixed():
    ops = edit_operations("kitten", "sitting")
    counts = counts_by_type(ops)
    total = sum(counts.values())
    assert total == 3


def test_only_substitutions():
    assert only_substitutions("cat", "cut") is True
    assert only_substitutions("cat", "cats") is False
    assert common_prefix_ops("prefix_a", "prefix_b") == 1

