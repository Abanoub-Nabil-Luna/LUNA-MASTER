# -*- coding: utf-8 -*-
"""اختبارات مصيّر عنوان النافذة — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_window_title_formatter.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_window_title_formatter", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def fmt(mod):
    return mod.WindowTitleFormatter(app_name="VEIO")


def test_order_document_project_app(fmt):
    result = fmt.format(document="تقرير.md", project="لونا")
    assert result["title"] == "تقرير.md — لونا — VEIO"


def test_dirty_marker_before_document(fmt):
    result = fmt.format(document="تقرير.md", dirty=True)
    assert result["title"] == "*تقرير.md — VEIO"


def test_no_document_no_marker(fmt):
    result = fmt.format(dirty=True)
    assert result["title"] == "VEIO"


def test_blank_parts_dropped(fmt):
    result = fmt.format(document="   ", project="  ")
    assert result["title"] == "VEIO"


def test_project_only(fmt):
    assert fmt.format(project="مشروع")["title"] == "مشروع — VEIO"


def test_truncation_drops_middle_part_first(fmt, mod):
    fmt = mod.WindowTitleFormatter(app_name="VEIO", max_length=40)
    result = fmt.format(document="مستند-طويل-الاسم-جدا-بالمللي.md",
                        project="مشروع-بعنوان-ممتطويل-كذلك-بالمللي")
    assert result["truncated"] is True
    assert result["length"] <= 40


def test_hard_truncation_with_ellipsis(fmt, mod):
    fmt = mod.WindowTitleFormatter(app_name="س" * 80, max_length=30)
    result = fmt.format()
    assert result["title"].endswith(mod.ELLIPSIS)
    assert result["length"] <= 30


def test_format_validation(fmt, mod):
    with pytest.raises(mod.TitleError):
        fmt.format(document=42)
    with pytest.raises(mod.TitleError):
        fmt.format(project=["مشروع"])
    with pytest.raises(mod.TitleError):
        fmt.format(dirty="نعم")


def test_init_validation(mod):
    for bad_app in ("", "   ", None, 42):
        with pytest.raises(mod.TitleError):
            mod.WindowTitleFormatter(app_name=bad_app)
    for bad_max in (19, 201, True, "عشرون"):
        with pytest.raises(mod.TitleError):
            mod.WindowTitleFormatter(max_length=bad_max)


def test_length_matches_title(fmt):
    result = fmt.format(document="ملف.txt", project="م")
    assert result["length"] == len(result["title"])
