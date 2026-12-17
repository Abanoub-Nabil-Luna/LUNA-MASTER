"""اختبارات luna_paren_balance — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_paren_balance import (
    autoclose,
    balance_status,
    count_pairs,
    is_balanced,
    max_depth,
    remove_unbalanced,
)


def test_is_balanced():
    assert is_balanced("(a[b]{c})") is True
    assert is_balanced("(a]") is False
    assert is_balanced("") is True


def test_balance_status_mismatch():
    status = balance_status("(a]")
    assert status["balanced"] is False
    assert status["error_index"] == 2


def test_balance_status_unclosed():
    status = balance_status("(a")
    assert status["balanced"] is False


def test_max_depth():
    assert max_depth("(a(b(c)))") == 3
    assert max_depth("()()") == 1


def test_max_depth_unbalanced():
    try:
        max_depth("(")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_autoclose():
    assert autoclose("(a[") == "(a[])"
    assert autoclose("()") == "()"


def test_remove_unbalanced():
    assert remove_unbalanced("(a]") == "a"
    assert remove_unbalanced("(a(b)") == "(a(b)"


def test_count_pairs():
    assert count_pairs("(a)(b)") == 2
    assert count_pairs(")(") == 0


def test_mixed_types():
    assert is_balanced("{[()]}") is True
    assert is_balanced("{[(])}") is False
