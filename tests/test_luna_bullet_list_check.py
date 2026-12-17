# -*- coding: utf-8 -*-
"""اختبارات luna_bullet_list_check — عقد القوائم النقطية محفوظ بالكامل."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_bullet_list_check.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_bullet_list_check", _MODULE_PATH)
    assert spec is not None and spec.loader is not None
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_clean_list_no_issues(mod):
    src = "ملاحظات:\n- أول بند\n- ثانٍ بند"
    assert mod.check_bullet_issues(src) == []


def test_non_uniform_marker(mod):
    issues = mod.check_bullet_issues("* بند")
    assert len(issues) == 1
    assert "غير موحدة" in issues[0]
    assert "السطر 1" in issues[0]


def test_unicode_markers_recognized(mod):
    src = "\u2022 بند\n\u2013 بند آخر"
    issues = mod.check_bullet_issues(src)
    assert len(issues) == 2


def test_extra_spaces_after_marker(mod):
    issues = mod.check_bullet_issues("-  بند")
    assert any("مسافات زائدة بعد العلامة" in s for s in issues)


def test_empty_bullet(mod):
    issues = mod.check_bullet_issues("-\n- بند")
    assert any("بلا نص" in s for s in issues)


def test_tab_indent_and_trailing(mod):
    src = "\t- بند  "
    issues = mod.check_bullet_issues(src)
    assert any("جدولة في البادئة" in s for s in issues)
    assert any("نهاية السطر" in s for s in issues)


def test_line_numbers_reported(mod):
    src = "نص عادي\n* بند"
    issues = mod.check_bullet_issues(src)
    assert issues and "السطر 2" in issues[0]


def test_normalize_unifies_markers(mod):
    src = "* واحد\n\u2022 اثنان\n\u2013 ثلاثة"
    out = mod.normalize_bullets(src)
    assert out == "- واحد\n- اثنان\n- ثلاثة"


def test_normalize_collapses_spaces(mod):
    assert mod.normalize_bullets("-   بند") == "- بند"


def test_normalize_fixes_indent_and_trailing(mod):
    src = "\t*  بند  "
    assert mod.normalize_bullets(src) == "  - بند"


def test_normalize_drops_empty_bullets(mod):
    src = "-\n- بند"
    assert mod.normalize_bullets(src) == "- بند"


def test_non_bullet_lines_untouched(mod):
    src = "print('hi')  \n\nنص"
    out = mod.normalize_bullets(src)
    assert out == "print('hi')\n\nنص"


def test_empty_text(mod):
    assert mod.check_bullet_issues("") == []
    assert mod.normalize_bullets("") == ""


def test_type_error_arabic(mod):
    with pytest.raises(mod.BulletListCheckError) as ei:
        mod.check_bullet_issues(5)
    assert "نصًا" in str(ei.value)
