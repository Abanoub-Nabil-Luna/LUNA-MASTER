# -*- coding: utf-8 -*-
"""اختبارات مسافة التحرير (luna_edit_distance_capped) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "luna_edit_distance_capped.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_edit_distance_capped", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_identical_zero(mod):
    assert mod.edit_distance("نص", "نص") == 0


def test_single_substitution(mod):
    assert mod.edit_distance("سلام", "سلاق") == 1


def test_single_insertion(mod):
    assert mod.edit_distance("سلم", "سلام") == 1


def test_single_deletion(mod):
    assert mod.edit_distance("سلام", "سلم") == 1


def test_empty_to_text(mod):
    assert mod.edit_distance("", "abc") == 3
    assert mod.edit_distance("abc", "") == 3


def test_empty_to_empty(mod):
    assert mod.edit_distance("", "") == 0


def test_classic_kitten_sitting(mod):
    assert mod.edit_distance("kitten", "sitting") == 3


def test_symmetry(mod):
    assert mod.edit_distance("سلام", "قلم") == mod.edit_distance("قلم", "سلام")


def test_cap_exceeded_raises(mod):
    with pytest.raises(mod.DistanceError):
        mod.edit_distance("aaaa", "bbbb", 2)


def test_cap_message_mentions_cap(mod):
    with pytest.raises(mod.DistanceError) as excinfo:
        mod.edit_distance("aaaaaaaa", "bbbbbbbb", 4)
    assert "4" in str(excinfo.value)


def test_is_within_true(mod):
    assert mod.is_within_distance("سلام", "سلم", 2) is True


def test_is_within_false(mod):
    assert mod.is_within_distance("aaaa", "bbbb", 2) is False


def test_reject_negative_cap(mod):
    with pytest.raises(mod.DistanceError):
        mod.edit_distance("a", "b", -1)


def test_reject_cap_over_max(mod):
    with pytest.raises(mod.DistanceError):
        mod.edit_distance("a", "b", 65)


def test_reject_bool_cap(mod):
    with pytest.raises(mod.DistanceError):
        mod.edit_distance("a", "b", True)


def test_reject_non_string(mod):
    with pytest.raises(mod.DistanceError):
        mod.edit_distance(5, "b")


def test_error_is_value_error(mod):
    assert issubclass(mod.DistanceError, ValueError)
