# -*- coding: utf-8 -*-
"""اختبارات سياسة التنظيف (veio_temp_file_cleanup_policy) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_temp_file_cleanup_policy.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_temp_file_cleanup_policy", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_old_temp_prefix_deleted(mod):
    decision = mod.decide_entry({"name": "tmp_report", "age_minutes": 120})
    assert decision == {"name": "tmp_report", "delete": True, "reason": "stale_temp"}


def test_old_temp_suffix_deleted(mod):
    decision = mod.decide_entry({"name": "cache.tmp", "age_minutes": 61})
    assert decision["delete"] is True


def test_young_temp_kept(mod):
    decision = mod.decide_entry({"name": "tmp_report", "age_minutes": 30})
    assert decision == {"name": "tmp_report", "delete": False, "reason": "too_young"}


def test_boundary_age_exact(mod):
    decision = mod.decide_entry({"name": "tmp_x", "age_minutes": 60})
    assert decision["delete"] is True


def test_non_temp_kept(mod):
    decision = mod.decide_entry({"name": "notes.txt", "age_minutes": 999})
    assert decision == {"name": "notes.txt", "delete": False, "reason": "not_temp"}


def test_zero_min_age_deletes_now(mod):
    decision = mod.decide_entry({"name": "tmp_x", "age_minutes": 0}, 0)
    assert decision["delete"] is True


def test_is_temp_name_rules(mod):
    assert mod.is_temp_name("tmp_a") is True
    assert mod.is_temp_name("a.tmp") is True
    assert mod.is_temp_name("tmp") is False
    assert mod.is_temp_name("report.tmp2") is False


def test_batch_order_and_length(mod):
    entries = [
        {"name": "tmp_a", "age_minutes": 100},
        {"name": "keep.txt", "age_minutes": 100},
        {"name": "tmp_b", "age_minutes": 1},
    ]
    decisions = mod.decide_batch(entries, 60)
    assert [d["delete"] for d in decisions] == [True, False, False]
    assert len(decisions) == len(entries)


def test_batch_empty(mod):
    assert mod.decide_batch([]) == []


def test_reject_missing_keys(mod):
    with pytest.raises(mod.CleanupError):
        mod.decide_entry({"name": "tmp_a"})


def test_reject_negative_age(mod):
    with pytest.raises(mod.CleanupError):
        mod.decide_entry({"name": "tmp_a", "age_minutes": -5})


def test_reject_bool_age(mod):
    with pytest.raises(mod.CleanupError):
        mod.decide_entry({"name": "tmp_a", "age_minutes": True})


def test_reject_empty_name(mod):
    with pytest.raises(mod.CleanupError):
        mod.decide_entry({"name": "", "age_minutes": 10})


def test_reject_non_dict_entry(mod):
    with pytest.raises(mod.CleanupError):
        mod.decide_entry("tmp_a")


def test_reject_bad_min_age(mod):
    with pytest.raises(mod.CleanupError):
        mod.decide_entry({"name": "tmp_a", "age_minutes": 10}, -1)


def test_error_is_value_error(mod):
    assert issubclass(mod.CleanupError, ValueError)
