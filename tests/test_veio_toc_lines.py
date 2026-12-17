# -*- coding: utf-8 -*-
"""اختبارات أسطر الفهرس (veio_toc_lines) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_toc_lines.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_toc_lines", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_bounds(mod):
    assert mod.MIN_LEVEL == 1
    assert mod.MAX_LEVEL == 6


def test_level_one_no_indent(mod):
    assert mod.toc_lines([(1, "مقدمة")]) == ["- مقدمة"]


def test_level_two_indent(mod):
    assert mod.toc_lines([(1, "مقدمة"), (2, "الأهداف")]) == ["- مقدمة", "  - الأهداف"]


def test_level_three_indent(mod):
    result = mod.toc_lines([(3, "تفصيل")])
    assert result == ["    - تفصيل"]


def test_level_six_ok(mod):
    result = mod.toc_lines([(6, "عميق")])
    assert result[0].startswith("          - عميق")


def test_order_preserved(mod):
    headings = [(2, "ب"), (1, "أ"), (3, "ج")]
    result = mod.toc_lines(headings)
    assert result.index("- أ") < result.index("  - ب") < result.index("    - ج")


def test_empty_list(mod):
    assert mod.toc_lines([]) == []


def test_dash_prefix(mod):
    result = mod.toc_lines([(1, "عنوان")])
    assert result[0].startswith("- ")


def test_reject_level_zero(mod):
    with pytest.raises(mod.TocLinesError):
        mod.toc_lines([(0, "خطأ")])


def test_reject_level_seven(mod):
    with pytest.raises(mod.TocLinesError):
        mod.toc_lines([(7, "خطأ")])


def test_message_mentions_range(mod):
    with pytest.raises(mod.TocLinesError) as excinfo:
        mod.toc_lines([(9, "خطأ")])
    assert "1..6" in str(excinfo.value)


def test_reject_empty_text(mod):
    with pytest.raises(mod.TocLinesError):
        mod.toc_lines([(1, "")])


def test_reject_non_string_text(mod):
    with pytest.raises(mod.TocLinesError):
        mod.toc_lines([(1, 5)])


def test_reject_bool_level(mod):
    with pytest.raises(mod.TocLinesError):
        mod.toc_lines([(True, "خطأ")])


def test_reject_non_list(mod):
    with pytest.raises(mod.TocLinesError):
        mod.toc_lines("عناوين")


def test_error_is_value_error(mod):
    assert issubclass(mod.TocLinesError, ValueError)
