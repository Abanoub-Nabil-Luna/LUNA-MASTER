"""اختبارات رندر الجداول: محاذاة، قطع، تحقق، وحتمية."""

import pytest

from modules.core.luna_table_render import (
    TableError,
    TableSpec,
    render_counts_table,
    render_table,
)


# -- المواصفة -----------------------------------------------------------------

def test_spec_validation_codes():
    with pytest.raises(TableError) as empty_headers:
        TableSpec(headers=(), aligns=())
    assert empty_headers.value.code == "headers_invalid"
    with pytest.raises(TableError) as bad_align:
        TableSpec(headers=("أ",), aligns=("X",))
    assert bad_align.value.code == "align_invalid"
    with pytest.raises(TableError) as length_mismatch:
        TableSpec(headers=("أ", "ب"), aligns=("L",))
    assert length_mismatch.value.code == "aligns_invalid"
    with pytest.raises(TableError) as empty_header:
        TableSpec(headers=("أ", "  "), aligns=("L", "L"))
    assert empty_header.value.code == "header_invalid"


# -- الرندر -------------------------------------------------------------------

def test_column_width_from_longest_cell_and_alignment():
    spec = TableSpec(headers=("النظام", "الحالة"), aligns=("L", "R"))
    rendered = render_table(spec, [
        ("الأول", "12"),
        ("نظام-باسم-طويل", "7"),
    ])
    lines = rendered.split("\n")
    assert len(lines) == 4          # رأس + فاصل + صفان
    header, separator, first, second = lines
    assert len(header) == len(first) == len(second)
    assert set(separator) == {"-", "+"}
    assert second.rstrip().endswith("7")            # محاذاة يمين للعمود الرقمي
    assert first.startswith("الأول ")               # محاذاة يسار للتسمية


def test_cell_clipped_with_marker():
    spec = TableSpec(headers=("م",), aligns=("L",))
    long_cell = "س" * 50
    rendered = render_table(spec, [(long_cell,)])
    line = rendered.split("\n")[2]
    assert line.endswith("…")
    assert len(line) <= 41          # السقف 40 + العلامة مقصوصة ضمنه


def test_row_validation_codes():
    spec = TableSpec(headers=("أ", "ب"), aligns=("L", "L"))
    with pytest.raises(TableError) as width_mismatch:
        render_table(spec, [("قصير",)])
    assert width_mismatch.value.code == "row_width_mismatch"
    with pytest.raises(TableError) as wrong_type:
        render_table(spec, [(1, 2)])  # type: ignore[arg-type]
    assert wrong_type.value.code == "cell_invalid"
    with pytest.raises(TableError) as not_list:
        render_table(spec, "صفوف")  # type: ignore[arg-type]
    assert not_list.value.code == "rows_invalid"


# -- جدول الأعداد -------------------------------------------------------------

def test_counts_table_right_aligned_numbers():
    rendered = render_counts_table("النظام", "الملفات", [("ألفا", 3), ("بيتا", 12)])
    lines = rendered.split("\n")
    assert lines[0].startswith("النظام")
    assert lines[2].rstrip().endswith("3")
    assert lines[3].rstrip().endswith("12")
    with pytest.raises(TableError) as bad_count:
        render_counts_table("النظام", "الملفات", [("ألفا", -1)])
    assert bad_count.value.code == "count_invalid"


# -- الحتمية ------------------------------------------------------------------

def test_render_is_deterministic():
    spec = TableSpec(headers=("أ", "ب"), aligns=("L", "R"))
    rows = [("واحد", "1"), ("اثنان", "22")]
    assert render_table(spec, rows) == render_table(spec, rows)
    with pytest.raises(TableError):
        render_table("nope", rows)  # type: ignore[arg-type]
