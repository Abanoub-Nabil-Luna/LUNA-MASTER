"""اختبارات luna_text_table — دفعة w6."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.core.luna_text_table import (
    column_widths,
    parse_markdown_table,
    render,
    render_simple,
    to_markdown,
    transpose,
)


def test_render_basic():
    out = render([["a", "b"]], headers=["H1", "H2"])
    lines = out.splitlines()
    assert lines[0].startswith("+")
    assert "H1" in lines[1] and "H2" in lines[1]
    assert lines[2].startswith("+")
    assert " a " in lines[3]


def test_render_widths():
    out = render([["x", "longer"]], headers=["h", "h2"])
    lines = out.splitlines()
    header_line = lines[1]
    assert header_line.index("h2") > header_line.index("h")


def test_render_ragged():
    try:
        render([[1, 2], [3]])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_render_empty():
    try:
        render([])
        assert False, "expected ValueError"
    except ValueError:
        pass


def test_render_align():
    out = render([["a"]], headers=["h"], aligns=["right"])
    data_line = out.splitlines()[3]
    assert data_line.index("a") == data_line.index("h") + 1


def test_render_simple():
    out = render_simple([["b", "2"]], headers=["a", "1"])
    lines = out.splitlines()
    assert lines[0].split() == ["a", "1"]
    assert lines[1].startswith("--")
    assert lines[2].split() == ["b", "2"]


def test_render_simple_empty():
    assert render_simple([]) == ""


def test_column_widths():
    assert column_widths([["abc", "x"], ["a", "long"]]) == [3, 4]


def test_to_markdown_and_back():
    rows = [["1", "x"], ["22", "yy"]]
    headers = ["id", "name"]
    md = to_markdown(rows, headers)
    parsed_headers, parsed_rows = parse_markdown_table(md)
    assert parsed_headers == headers
    assert parsed_rows == rows


def test_parse_markdown_table_bad():
    for bad in ["", "| a | b |"]:
        try:
            parse_markdown_table(bad)
            assert False, "expected ValueError"
        except ValueError:
            pass


def test_transpose():
    assert transpose([[1, 2], [3, 4]]) == [[1, 3], [2, 4]]
    assert transpose([[1, 2, 3], [4]]) == [[1, 4], [2, ""], [3, ""]]
    assert transpose([]) == []
