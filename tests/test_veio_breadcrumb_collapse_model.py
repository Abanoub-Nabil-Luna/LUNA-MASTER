# -*- coding: utf-8 -*-
"""اختبارات نموذج التنقل (veio_breadcrumb_collapse_model) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_breadcrumb_collapse_model.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_breadcrumb_collapse_model", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_short_path_all_shown(mod):
    result = mod.build_breadcrumb(["أ", "ب", "ج"])
    assert result == {"parts": ["أ", "ب", "ج"], "collapsed": False}


def test_exact_limit_all_shown(mod):
    segments = ["أ", "ب", "ج", "د"]
    result = mod.build_breadcrumb(segments, 4)
    assert result["parts"] == segments
    assert result["collapsed"] is False


def test_overflow_collapses_middle(mod):
    result = mod.build_breadcrumb(["أ", "ب", "ج", "د", "هـ", "و"], 4)
    assert result["parts"] == ["أ", "…", "د", "هـ", "و"]
    assert result["collapsed"] is True


def test_last_segments_kept_in_order(mod):
    result = mod.build_breadcrumb(["1", "2", "3", "4", "5", "6", "7"], 5)
    assert result["parts"] == ["1", "…", "3", "4", "5", "6", "7"]


def test_parts_length_capped(mod):
    result = mod.build_breadcrumb(["a", "b", "c", "d", "e", "f", "g", "h", "i"], 4)
    assert len(result["parts"]) <= 4


def test_custom_ellipsis(mod):
    result = mod.build_breadcrumb(["a", "b", "c", "d", "e"], 4, "...")
    assert result["parts"] == ["a", "...", "c", "d", "e"]


def test_from_path_splits_and_builds(mod):
    result = mod.breadcrumb_from_path("مكتبتي/علم/فيزياء/ملاحظات/اليوم", 4)
    assert result["parts"] == ["مكتبتي", "…", "فيزياء", "ملاحظات", "اليوم"]


def test_from_path_ignores_extra_slashes(mod):
    result = mod.breadcrumb_from_path("/أ/ب/", 4)
    assert result["parts"] == ["أ", "ب"]


def test_reject_two_visible(mod):
    with pytest.raises(mod.BreadcrumbError):
        mod.build_breadcrumb(["أ", "ب", "ج"], 2)


def test_reject_bool_limit(mod):
    with pytest.raises(mod.BreadcrumbError):
        mod.build_breadcrumb(["أ", "ب", "ج"], True)


def test_reject_empty_segments(mod):
    with pytest.raises(mod.BreadcrumbError):
        mod.build_breadcrumb([])


def test_reject_non_string_segment(mod):
    with pytest.raises(mod.BreadcrumbError):
        mod.build_breadcrumb(["أ", 5])


def test_reject_empty_ellipsis(mod):
    with pytest.raises(mod.BreadcrumbError):
        mod.build_breadcrumb(["أ", "ب", "ج", "د", "هـ"], 4, "")


def test_reject_non_list(mod):
    with pytest.raises(mod.BreadcrumbError):
        mod.build_breadcrumb("أ/ب/ج")


def test_error_is_value_error(mod):
    assert issubclass(mod.BreadcrumbError, ValueError)
