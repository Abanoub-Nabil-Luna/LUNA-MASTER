"""اختبارات luna_path_ops — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_path_ops import (
    change_extension,
    common_ancestor,
    extension,
    filename,
    is_absolute,
    is_safe,
    join,
    normalize,
    parent,
    parts,
    relative_to,
    stem,
)


def test_normalize_dots():
    assert normalize("a/./b") == "a/b"
    assert normalize("a/b/../c") == "a/c"
    assert normalize("../a") == "../a"
    assert normalize("/a/../b") == "/b"


def test_normalize_slashes():
    assert normalize("a\\\\b\\\\c") == "a/b/c"
    assert normalize("a//b///c") == "a/b/c"


def test_is_safe():
    assert is_safe("docs/file.txt") is True
    assert is_safe("../etc/passwd") is False
    assert is_safe("a/../../b") is False
    assert is_safe("") is False


def test_join():
    assert join("a", "b", "c.txt") == "a/b/c.txt"
    assert join("a", "../b") == "b"
    assert join("a", "", "b") == "a/b"


def test_parts():
    assert parts("a/b/c") == ["a", "b", "c"]
    assert parts("") == []


def test_filename_stem_extension():
    assert filename("dir/archive.tar.gz") == "archive.tar.gz"
    assert extension("photo.JPG") == "jpg"
    assert stem("report.md") == "report"
    assert stem(".hidden") == ".hidden"


def test_parent():
    assert parent("a/b/c.txt") == "a/b"
    assert parent("file.txt") == ""
    assert parent("/root/x") == "/root"


def test_change_extension():
    assert change_extension("a/b.txt", "md") == "a/b.md"
    assert change_extension("noext", "json") == "noext.json"
    assert change_extension("a/b.tar.gz", "tgz") == "a/b.tar.tgz"


def test_relative_to():
    assert relative_to("a/b/c.txt", "a") == "b/c.txt"
    assert relative_to("a/b/c.txt", "a/b") == "c.txt"
    assert relative_to("a/b/c.txt", "x") is None
    assert relative_to("same", "same") == "."


def test_is_absolute():
    assert is_absolute("/etc/x") is True
    assert is_absolute("etc/x") is False


def test_common_ancestor():
    got = common_ancestor(["a/b/x.txt", "a/b/y.txt", "a/c/z.txt"])
    assert got == "a"
    assert common_ancestor([]) == ""


def test_normalize_root():
    assert normalize("/") == "/"
