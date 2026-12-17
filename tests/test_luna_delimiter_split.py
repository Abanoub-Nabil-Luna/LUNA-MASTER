"""اختبارات luna_delimiter_split — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_delimiter_split import (
    join_with,
    split_any,
    split_keep_empty,
    split_maxsplit,
    split_pairs,
)


def test_split_any():
    assert split_any("a,b;c", [",", ";"]) == ["a", "b", "c"]
    assert split_any("a,,b", [","]) == ["a", "b"]
    assert split_any("abc", []) == ["abc"]


def test_keep_empty():
    assert split_keep_empty("a,,b", ",") == ["a", "", "b"]


def test_maxsplit():
    assert split_maxsplit("a,b,c", ",", 1) == ["a", "b,c"]
    assert split_maxsplit("a,b,c", ",", 0) == ["a,b,c"]
    try:
        split_maxsplit("a", ",", -1)
        assert False
    except ValueError:
        pass


def test_pairs():
    pairs = split_pairs("a=1;b=2", ";", "=")
    assert pairs == {"a": "1", "b": "2"}
    assert split_pairs("", ";", "=") == {}


def test_join():
    assert join_with([1, 2, 3], "-") == "1-2-3"
    assert join_with([], "-") == ""

