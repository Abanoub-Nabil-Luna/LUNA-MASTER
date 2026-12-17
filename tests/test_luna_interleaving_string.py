"""اختبارات luna_interleaving_string — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_interleaving_string import (
    count_interleavings,
    interleaving_paths,
    is_interleaving,
    min_interleave_distance,
)


def test_interleaving():
    assert is_interleaving("aab", "axy", "aaxaby") is True
    assert is_interleaving("aab", "axy", "abaaxy") is False
    assert is_interleaving("", "", "") is True
    assert is_interleaving("a", "b", "ab") is True
    assert is_interleaving("a", "b", "ba") is True
    assert is_interleaving("abc", "def", "abcdef") is True


def test_paths():
    paths = interleaving_paths("ab", "cd")
    assert "abcd" in paths and "acbd" in paths
    assert len(paths) == 6
    assert interleaving_paths("", "") == [""]


def test_count():
    assert count_interleavings("ab", "cd") == 6
    assert count_interleavings("", "xyz") == 1


def test_distance():
    assert min_interleave_distance("ab", "cd") == 4
    assert min_interleave_distance("", "") == 0
