"""اختبارات luna_suffix_array — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_suffix_array import (
    count_occurrences,
    kasai_lcp,
    longest_repeated_substring,
    suffix_array,
)


def test_suffix_array_basic():
    assert suffix_array("banana") == [5, 3, 1, 0, 4, 2]
    assert suffix_array("") == []
    assert suffix_array("a") == [0]


def test_kasai():
    text = "banana"
    sa = suffix_array(text)
    lcp = kasai_lcp(text, sa)
    assert lcp[1] == 3
    assert lcp[3] == 0


def test_count():
    text = "ababab"
    assert count_occurrences(text, "ab") == 3
    assert count_occurrences(text, "aba") == 3
    assert count_occurrences(text, "zz") == 0
    assert count_occurrences("aaaa", "aa") == 3


def test_longest_repeated():
    assert longest_repeated_substring("banana") == "ana"
    assert longest_repeated_substring("abcd") == ""
