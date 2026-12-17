"""اختبارات luna_ini_edit — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_ini_edit import (
    diff_sections,
    get_in_section,
    locate_section,
    remove_in_section,
    rename_section,
    section_keys,
    set_in_section,
)


DOC = """# رأس
root = 1
[server]
host = 127.0.0.1
port = 80
[extra]
x = y
"""


def test_locate_section():
    bounds = locate_section(DOC, "server")
    assert bounds is not None
    start, end = bounds
    lines = DOC.splitlines()
    assert lines[start] == "[server]"
    assert lines[end] == "[extra]"


def test_locate_missing():
    assert locate_section(DOC, "ghost") is None


def test_get_in_section():
    assert get_in_section(DOC, "server", "port") == "80"
    assert get_in_section(DOC, "server", "nope") is None


def test_set_existing_key():
    out = set_in_section(DOC, "server", "port", 9090)
    assert "port = 9090" in out
    assert "port = 80" not in out
    assert "[extra]" in out


def test_set_new_key_preserves():
    out = set_in_section(DOC, "server", "timeout", 30)
    assert "timeout = 30" in out
    assert get_in_section(out, "server", "host") == "127.0.0.1"
    assert "[extra]" in out


def test_set_in_new_section():
    out = set_in_section(DOC, "fresh", "k", "v")
    assert "[fresh]" in out
    assert get_in_section(out, "fresh", "k") == "v"


def test_remove_key():
    out, removed = remove_in_section(DOC, "server", "port")
    assert removed is True
    assert "port" not in section_keys(out, "server")
    assert get_in_section(out, "server", "host") == "127.0.0.1"


def test_remove_missing_key():
    _, removed = remove_in_section(DOC, "server", "ghost")
    assert removed is False


def test_rename_section():
    out = rename_section(DOC, "server", "srv")
    assert "[srv]" in out
    assert "[server]" not in out
    assert get_in_section(out, "srv", "host") == "127.0.0.1"


def test_rename_missing():
    try:
        rename_section(DOC, "ghost", "x")
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_section_keys_order():
    assert section_keys(DOC, "server") == ["host", "port"]


def test_diff_sections():
    new_doc = DOC.replace("port = 80", "port = 443").replace("x = y", "x = z")
    out = diff_sections(DOC, new_doc, "server")
    assert out["changed"] == ["port"]
    out2 = diff_sections(DOC, new_doc, "extra")
    assert out2["changed"] == ["x"]
