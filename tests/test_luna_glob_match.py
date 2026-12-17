"""اختبارات luna_glob_match — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_glob_match import (
    best_match,
    filter_matches,
    ignore_match,
    match,
    match_any,
    split_patterns,
    translate,
)


def test_star_single_segment():
    assert match("*.py", "main.py") is True
    assert match("*.py", "dir/main.py") is False


def test_double_star_crosses():
    assert match("**/*.py", "deep/dir/main.py") is True
    assert match("src/**", "src/a/b/c.txt") is True


def test_question_mark():
    assert match("file?.txt", "file1.txt") is True
    assert match("file?.txt", "file10.txt") is False


def test_brackets():
    assert match("file[0-9].txt", "file3.txt") is True
    assert match("file[!0-9].txt", "file3.txt") is False
    assert match("file[!0-9].txt", "filea.txt") is True


def test_literal_escape():
    assert match("a.b", "axb") is False
    assert match("a.b", "a.b") is True


def test_translate_anchors():
    assert translate("*.py").startswith("^")
    assert translate("*.py").endswith("$")


def test_match_any():
    assert match_any(["*.py", "*.md"], "readme.md") is True
    assert match_any(["*.py"], "readme.md") is False


def test_filter_matches():
    items = ["a.py", "b.md", "c.py", "d.txt"]
    assert filter_matches(["*.py"], items) == ["a.py", "c.py"]
    assert filter_matches(["*.py", "*.md"], items) == ["a.py", "b.md", "c.py"]


def test_best_match():
    assert best_match(["*.md", "readme*"], "readme.md") == "*.md"
    assert best_match(["*.py"], "x.md") is None


def test_split_patterns():
    assert split_patterns("*.py, *.md , *.txt") == ["*.py", "*.md", "*.txt"]
    assert split_patterns("") == []


def test_ignore_match_basic():
    text = "# comment\n*.log\nbuild/**\n"
    assert ignore_match(text, "debug.log") is True
    assert ignore_match(text, "build/x/y.js") is True
    assert ignore_match(text, "src/app.js") is False


def test_ignore_negation():
    text = "*.log\n!keep.log\n"
    assert ignore_match(text, "drop.log") is True
    assert ignore_match(text, "keep.log") is False


def test_empty_pattern_matches_empty():
    assert match("", "") is True
