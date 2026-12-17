"""اختبارات luna_boyer_moore — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_boyer_moore import (
    boyer_moore_all,
    boyer_moore_search,
    build_bad_char_table,
)


def test_bad_char():
    assert build_bad_char_table("abc") == {"a": 0, "b": 1, "c": 2}
    assert build_bad_char_table("aaa") == {"a": 2}
    assert build_bad_char_table("") == {}


def test_search():
    assert boyer_moore_search("ABAAABCDABABCD", "ABCD") == 4
    assert boyer_moore_search("hello world", "world") == 6
    assert boyer_moore_search("hello", "xyz") == -1
    assert boyer_moore_search("short", "longer pattern") == -1
    assert boyer_moore_search("anything", "") == 0
    assert boyer_moore_search("aaa", "aaa") == 0


def test_all():
    assert boyer_moore_all("ababab", "ab") == [0, 2, 4]
    assert boyer_moore_all("aaaa", "aa") == [0, 1, 2]
    assert boyer_moore_all("abc", "zz") == []
    assert boyer_moore_all("abc", "") == []
