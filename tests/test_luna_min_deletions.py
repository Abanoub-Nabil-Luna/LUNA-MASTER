"""اختبارات luna_min_deletions — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_min_deletions import (
    deletions_to_alternate,
    min_deletions_sorted,
    min_deletions_to_balance,
    min_deletions_unique,
)


def test_unique():
    assert min_deletions_unique("aab") == 1
    assert min_deletions_unique("aaabbbcc") == 2
    assert min_deletions_unique("abc") == 0
    assert min_deletions_unique("") == 0
    assert min_deletions_unique("aaaa") == 3


def test_sorted():
    assert min_deletions_sorted([5, 4, 3, 2, 1]) == 4
    assert min_deletions_sorted([1, 2, 3]) == 0
    assert min_deletions_sorted([1, 1, 1]) == 2
    assert min_deletions_sorted([]) == 0


def test_balance():
    assert min_deletions_to_balance("())") == 1
    assert min_deletions_to_balance("(((") == 3
    assert min_deletions_to_balance("()") == 0


def test_alternate():
    assert deletions_to_alternate("AAB") == 1
    assert deletions_to_alternate("AAAA") == 3
    assert deletions_to_alternate("ABA") == 0
    assert deletions_to_alternate("") == 0
