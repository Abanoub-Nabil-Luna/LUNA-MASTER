"""اختبارات luna_case_insensitive_find — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_case_insensitive_find import (
    contains_insensitive,
    count_insensitive,
    ends_with_insensitive,
    find_all_insensitive,
    find_insensitive,
    starts_with_insensitive,
)


def test_find():
    assert find_insensitive("Hello World", "WORLD") == 6
    assert find_insensitive("abc", "z") == -1
    assert find_insensitive("abc", "") == 0


def test_find_all():
    assert find_all_insensitive("aAa", "aa") == [0, 1]
    assert find_all_insensitive("xyz", "a") == []
    assert find_all_insensitive("abc", "") == []


def test_contains():
    assert contains_insensitive("Hello", "ELL") is True
    assert contains_insensitive("Hello", "xyz") is False


def test_prefix_suffix():
    assert starts_with_insensitive("HELLO", "he") is True
    assert ends_with_insensitive("HELLO", "LO") is True
    assert ends_with_insensitive("HELLO", "lo") is True


def test_count():
    assert count_insensitive("aA aA", "aa") == 2
    assert count_insensitive("", "x") == 0
