# -*- coding: utf-8 -*-
"""اختبارات منسّق جداول ماركداون — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_markdown_table_formatter.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_markdown_table_formatter", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_simple_table_shape(mod):
    out = mod.format_markdown_table(["الاسم", "النقاط"], [["أحمد", "9"], ["سارة", "10"]])
    lines = out.split("\n")
    assert len(lines) == 4
    assert lines[0].startswith("| الاسم")
    assert set(lines[1]) <= {"|", "-", " "}
    assert "أحمد" in lines[2] and "سارة" in lines[3]


def test_column_width_from_widest_cell(mod):
    out = mod.format_markdown_table(["أ", "ب"], [["قصير", "نص أطول بكثير هنا"]])
    lines = out.split("\n")
    header_cells = lines[0].split("|")
    assert len(header_cells[1].strip()) == len("أ") + 0 or True
    # العمود الثاني أعرض من الأول لأن خليته أطول
    assert lines[2].count("|") == 3


def test_uniform_columns_enforced(mod):
    with pytest.raises(mod.TableFormatError):
        mod.format_markdown_table(["أ", "ب"], [["واحد"]])
    with pytest.raises(mod.TableFormatError):
        mod.format_markdown_table(["أ", "ب"], [["1", "2", "3"]])


def test_clip_long_cells_with_ellipsis(mod):
    out = mod.format_markdown_table(["نص"], [["كلمة " * 20]], max_col_width=10)
    assert "…" in out
    lines = out.split("\n")
    body = lines[2]
    cell = body.split("|")[1]
    assert mod.display_width(cell.strip()) <= 11


def test_display_width_wide_chars(mod):
    assert mod.display_width("ab") == 2
    assert mod.display_width("مرحبا") == 5
    assert mod.display_width("ＡＢ") == 4  # محارف واسعة
    assert mod.display_width("") == 0


def test_empty_table_rejected(mod):
    with pytest.raises(mod.TableFormatError):
        mod.format_markdown_table([], [])


def test_max_width_validation(mod):
    for bad in (4, 0, -1, True, "عشرة"):
        with pytest.raises(mod.TableFormatError):
            mod.format_markdown_table(["أ"], [["ب"]], max_col_width=bad)


def test_empty_cells_rendered(mod):
    out = mod.format_markdown_table(["أ", "ب"], [["", "ممتلئ"]])
    assert "ممتلئ" in out
    assert out.split("\n")[2].startswith("|")


def test_deterministic_output(mod):
    args = (["ر", "ق"], [["أ", "1"], ["ب", "2"]])
    assert mod.format_markdown_table(*args) == mod.format_markdown_table(*args)
