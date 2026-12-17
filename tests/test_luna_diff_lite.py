"""اختبارات luna_diff_lite — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_diff_lite import (
    changed_count,
    diff_ops,
    lcs_table,
    similarity,
    unified,
    word_diff,
)


def test_lcs_table_basic():
    table = lcs_table(["a", "b", "c"], ["a", "c"])
    assert table[3][2] == 2


def test_diff_ops_identical():
    ops = diff_ops(["x", "y"], ["x", "y"])
    assert all(kind == "equal" for kind, _ in ops)


def test_diff_ops_insert():
    ops = diff_ops(["a", "c"], ["a", "b", "c"])
    inserted = [line for kind, line in ops if kind == "insert"]
    assert inserted == ["b"]


def test_diff_ops_delete():
    ops = diff_ops(["a", "b", "c"], ["a", "c"])
    deleted = [line for kind, line in ops if kind == "delete"]
    assert deleted == ["b"]


def test_diff_ops_replace():
    ops = diff_ops(["old"], ["new"])
    kinds = [kind for kind, _ in ops]
    assert "insert" in kinds and "delete" in kinds


def test_diff_ops_empty_sides():
    assert diff_ops([], ["a"]) == [("insert", "a")]
    assert diff_ops(["a"], []) == [("delete", "a")]


def test_unified_output_format():
    out = unified(["a", "b"], ["a", "c"], context=1, from_label="قديم", to_label="جديد")
    lines = out.split("\n")
    assert lines[0] == "--- قديم"
    assert lines[1] == "+++ جديد"
    assert "@@ @@" in out
    assert any(line.startswith("- b") for line in lines)
    assert any(line.startswith("+ c") for line in lines)


def test_unified_no_changes():
    assert unified(["same"], ["same"]) == ""


def test_unified_negative_context():
    try:
        unified(["a"], ["b"], context=-1)
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_changed_count():
    counts = changed_count(["a", "b", "c"], ["a", "x", "c", "d"])
    assert counts == {"added": 2, "removed": 1}


def test_similarity_identical():
    assert similarity(["a", "b"], ["a", "b"]) == 1.0


def test_similarity_disjoint():
    assert similarity(["a"], ["z"]) == 0.0


def test_similarity_empty():
    assert similarity([], []) == 1.0


def test_word_diff():
    ops = word_diff("شكرا جزيلا", "شكرا كثيرا")
    changed = [line for kind, line in ops if kind != "equal"]
    assert "جزيلا" in changed and "كثيرا" in changed
