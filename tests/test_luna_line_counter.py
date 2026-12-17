"""اختبارات luna_line_counter — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_line_counter import (
    blank_line_positions,
    indent_of,
    line_stats,
    longest_line,
    strip_common_indent,
)


def test_stats():
    stats = line_stats("a\n\nb")
    assert stats == {"lines": 3, "empty": 1, "non_empty": 2, "chars": 5}
    assert line_stats("")["lines"] == 1


def test_longest_line():
    assert longest_line("ab\nabc\na") == "abc"
    assert longest_line("") == ""


def test_blank_positions():
    assert blank_line_positions("a\n\nb") == [1]
    assert blank_line_positions("x") == []


def test_indent():
    assert indent_of("  a\n    b") == 2
    assert indent_of("a\nb") == 0
    assert indent_of("") == 0


def test_strip_indent():
    assert strip_common_indent("  a\n  b") == "a\nb"
    assert strip_common_indent("a\nb") == "a\nb"
