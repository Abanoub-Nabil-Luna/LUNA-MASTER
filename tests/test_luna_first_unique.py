"""اختبارات luna_first_unique — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_first_unique import (
    all_unique_values,
    first_unique_char,
    first_unique_index,
    first_unique_value,
    second_unique_char,
    unique_char_count,
)


def test_char():
    assert first_unique_char("leetcode") == "l"
    assert first_unique_char("aabb") is None
    assert first_unique_char("") is None
    assert first_unique_char("swiss") == "w"


def test_index():
    assert first_unique_index("loveleetcode") == 2
    assert first_unique_index("aabb") == -1
    assert first_unique_index("") == -1


def test_value():
    assert first_unique_value([4, 5, 1, 2, 0, 4]) == 5
    assert first_unique_value([1, 1, 2, 2]) is None
    assert first_unique_value([]) is None


def test_all_unique():
    assert all_unique_values([1, 2, 2, 3, 1, 4]) == [3, 4]
    assert all_unique_values([]) == []
    assert all_unique_values([7]) == [7]


def test_count():
    assert unique_char_count("aabbcc") == 3
    assert unique_char_count("") == 0
    assert unique_char_count("abcabc") == 3


def test_second():
    assert second_unique_char("abcb") == "c"
    assert second_unique_char("abc") is None
    assert second_unique_char("") is None
