"""اختبارات luna_path_join — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_path_join import (
        normalize_path,
        path_extension,
        path_is_under,
        path_join,
        path_split,
        path_stem,
        relative_path,
)


def test_path_join():
        assert path_join("a", "b", "c.txt") == "a/b/c.txt"
        assert path_join("/root", "sub") == "/root/sub"
        assert path_join("a/", "/b") == "/b"


def test_normalize():
        assert normalize_path("a/./b/../c") == "a/c"
        assert normalize_path("/a/../b") == "/b"
        assert normalize_path("") == "."
        assert normalize_path("../x") == "../x"


def test_path_split():
        assert path_split("a/b/c.txt") == ("a/b", "c.txt")
        assert path_split("file.txt") == ("", "file.txt")
        assert path_split("/root") == ("/", "root")


def test_path_extension():
        assert path_extension("a/b.txt") == "txt"
        assert path_extension("archive.tar.gz") == "gz"
        assert path_extension("noext") == ""
        assert path_extension(".hidden") == ""


def test_path_stem():
        assert path_stem("a/b.txt") == "b"
        assert path_stem("archive.tar.gz") == "archive.tar"
        assert path_stem(".hidden") == ".hidden"


def test_path_is_under():
        assert path_is_under("/a", "/a/b/c") is True
        assert path_is_under("/a", "/ab/c") is False
        assert path_is_under("/", "/anything") is True


def test_relative_path():
        assert relative_path("/a/b", "/a/c/d") == "../c/d"
        assert relative_path("a", "a") == "."
