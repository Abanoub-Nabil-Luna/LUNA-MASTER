# -*- coding: utf-8 -*-
"""اختبارات luna_indent_detector — عقد كشف الإزاحة محفوظ بالكامل."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_indent_detector.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_indent_detector", _MODULE_PATH)
    assert spec is not None and spec.loader is not None
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_spaces_width4(mod):
    src = "بداية\n    سطر\n    آخر"
    assert mod.detect_indent(src) == {"style": "spaces", "width": 4, "mixed": False}


def test_spaces_gcd(mod):
    src = "a\n    b\n        c"
    assert mod.detect_indent(src) == {"style": "spaces", "width": 2, "mixed": False}


def test_single_width(mod):
    src = "a\n      b"
    assert mod.detect_indent(src)["width"] == 6


def test_tabs_only(mod):
    src = "a\n\tb\n\t\tc"
    assert mod.detect_indent(src) == {"style": "tabs", "width": 0, "mixed": False}


def test_mixed_spaces_dominate(mod):
    src = "a\n    b\n    c\n\td"
    r = mod.detect_indent(src)
    assert r["style"] == "spaces"
    assert r["mixed"] is True


def test_mixed_tabs_dominate(mod):
    src = "a\n\tb\n\tc\n    d"
    r = mod.detect_indent(src)
    assert r["style"] == "tabs"
    assert r["mixed"] is True


def test_tab_in_indent_counts_as_tab(mod):
    src = "a\n  \tb"
    r = mod.detect_indent(src)
    assert r["style"] == "tabs"
    assert r["mixed"] is False


def test_blank_and_ws_lines_ignored(mod):
    src = "\n  \n    x"
    assert mod.detect_indent(src) == {"style": "spaces", "width": 4, "mixed": False}


def test_crlf_handled(mod):
    src = "a\r\n    b"
    assert mod.detect_indent(src)["width"] == 4


def test_no_indent(mod):
    src = "سطر\nآخر"
    assert mod.detect_indent(src) == {"style": "none", "width": 0, "mixed": False}


def test_empty_text(mod):
    assert mod.detect_indent("") == {"style": "none", "width": 0, "mixed": False}


def test_width_one(mod):
    src = " x\n  y"
    r = mod.detect_indent(src)
    assert r["style"] == "spaces"
    assert r["width"] == 1


def test_type_error_arabic(mod):
    with pytest.raises(mod.IndentDetectorError) as ei:
        mod.detect_indent(None)
    assert "نصًا" in str(ei.value)
