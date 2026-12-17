# -*- coding: utf-8 -*-
"""اختبارات أسطر الشجرة (luna_indent_tree_lines) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_indent_tree_lines.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_indent_tree_lines", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_root_zero_depth(mod):
    assert mod.render_tree_lines([(0, "جذر")]) == ["- جذر"]


def test_child_one_depth(mod):
    assert mod.render_tree_lines([(0, "جذر"), (1, "فرع")]) == ["- جذر", "  - فرع"]


def test_grandchild_two_depth(mod):
    result = mod.render_tree_lines([(2, "حفيد")])
    assert result == ["    - حفيد"]


def test_max_depth_eight(mod):
    result = mod.render_tree_lines([(8, "عميق")])
    assert result[0].startswith("        - عميق")


def test_order_preserved(mod):
    nodes = [(1, "ب"), (0, "أ"), (1, "ج")]
    result = mod.render_tree_lines(nodes)
    assert result.index("- أ") < result.index("  - ب") < result.index("  - ج")


def test_empty_list(mod):
    assert mod.render_tree_lines([]) == []


def test_dash_prefix_present(mod):
    result = mod.render_tree_lines([(0, "عنصر")])
    assert result[0].startswith("- ")


def test_two_spaces_per_level(mod):
    result = mod.render_tree_lines([(3, "عمق")])
    assert result[0].startswith("      - عمق")


def test_reject_depth_nine(mod):
    with pytest.raises(mod.IndentTreeError):
        mod.render_tree_lines([(9, "بعيد")])


def test_reject_negative_depth(mod):
    with pytest.raises(mod.IndentTreeError):
        mod.render_tree_lines([(-1, "خطأ")])


def test_message_mentions_range(mod):
    with pytest.raises(mod.IndentTreeError) as excinfo:
        mod.render_tree_lines([(20, "بعيد")])
    assert "0..8" in str(excinfo.value)


def test_reject_bool_depth(mod):
    with pytest.raises(mod.IndentTreeError):
        mod.render_tree_lines([(True, "خطأ")])


def test_reject_empty_text(mod):
    with pytest.raises(mod.IndentTreeError):
        mod.render_tree_lines([(0, "")])


def test_reject_non_string_text(mod):
    with pytest.raises(mod.IndentTreeError):
        mod.render_tree_lines([(0, 5)])


def test_reject_non_list(mod):
    with pytest.raises(mod.IndentTreeError):
        mod.render_tree_lines("نص")


def test_reject_bad_pair(mod):
    with pytest.raises(mod.IndentTreeError):
        mod.render_tree_lines([(0,)])


def test_error_is_value_error(mod):
    assert issubclass(mod.IndentTreeError, ValueError)
