"""اختبارات luna_longest_common_prefix — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_longest_common_prefix import (
    common_prefix_count,
    longest_common_prefix,
    longest_common_substring,
    longest_common_suffix,
    prefix_shared_by,
)


def test_prefix():
    assert longest_common_prefix(["flower", "flow", "flight"]) == "fl"
    assert longest_common_prefix(["dog", "racecar", "car"]) == ""
    assert longest_common_prefix([]) == []
    assert longest_common_prefix(["same"]) == "same"
    assert longest_common_prefix(["", "abc"]) == ""


def test_suffix():
    assert longest_common_suffix(["walking", "running"]) == "ing"
    assert longest_common_suffix(["abc", "def"]) == ""
    assert longest_common_suffix([]) == ""


def test_count():
    assert common_prefix_count(["interspecies", "interstellar"]) == 5
    assert common_prefix_count(["a", "b"]) == 0


def test_substring():
    assert longest_common_substring("abcdxyz", "xyzabcd") == "abcd"
    assert longest_common_substring("abc", "def") == ""
    assert longest_common_substring("", "abc") == ""


def test_shared():
    assert prefix_shared_by(["inter1", "inter2"], "inter") is True
    assert prefix_shared_by(["abc", "xbc"], "a") is False
