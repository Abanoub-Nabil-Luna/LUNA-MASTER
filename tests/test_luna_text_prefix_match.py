# -*- coding: utf-8 -*-
"""اختبارات مطابقة بادئة النص — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_text_prefix_match.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_text_prefix_match", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_second_prefix_matched(mod):
    assert mod.match_prefix("افتح الموسيقى", ["شغل", "افتح"]) == "افتح"


def test_first_prefix_matched(mod):
    assert mod.match_prefix("شغل الأنشودة", ["شغل", "افتح"]) == "شغل"


def test_no_match_empty(mod):
    assert mod.match_prefix("أغلق النافذة", ["افتح"]) == ""


def test_leading_spaces_ignored(mod):
    assert mod.match_prefix("   افتح الباب", ["افتح"]) == "افتح"


def test_order_respected(mod):
    assert mod.match_prefix("أبجد", ["أب", "أ"]) == "أب"


def test_empty_prefix_ignored(mod):
    assert mod.match_prefix("نص", [""]) == ""


def test_empty_prefixes_empty_result(mod):
    assert mod.match_prefix("نص", []) == ""


def test_exact_prefix_equals_text(mod):
    assert mod.match_prefix("افتح", ["افتح"]) == "افتح"


def test_result_is_prefix_or_empty(mod):
    for t in ("شغل x", "افتح y", "z", ""):
        assert mod.match_prefix(t, ["شغل", "افتح"]) in ("شغل", "افتح", "")


def test_reject_non_str_text(mod):
    with pytest.raises(mod.PrefixMatchError):
        mod.match_prefix(5, ["a"])


def test_reject_non_list_prefixes(mod):
    with pytest.raises(mod.PrefixMatchError):
        mod.match_prefix("نص", "اب")


def test_reject_non_str_prefix(mod):
    with pytest.raises(mod.PrefixMatchError):
        mod.match_prefix("نص", [1])


def test_reject_none(mod):
    with pytest.raises(mod.PrefixMatchError):
        mod.match_prefix(None, ["a"])


def test_error_is_value_error(mod):
    assert issubclass(mod.PrefixMatchError, ValueError)
