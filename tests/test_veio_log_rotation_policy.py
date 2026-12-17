# -*- coding: utf-8 -*-
"""اختبارات سياسة تدوير السجل (veio_log_rotation_policy) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_log_rotation_policy.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_log_rotation_policy", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_no_rotation_below_limits(mod):
    result = mod.decide_rotate(100, 1000, 10, 100)
    assert result == {"rotate": False, "reason": "none"}


def test_rotate_on_size(mod):
    result = mod.decide_rotate(1000, 1000, 5, 100)
    assert result["rotate"] is True
    assert result["reason"] == "size"


def test_rotate_on_lines(mod):
    result = mod.decide_rotate(10, 1000, 100, 100)
    assert result["rotate"] is True
    assert result["reason"] == "lines"


def test_rotate_on_both(mod):
    result = mod.decide_rotate(1000, 1000, 100, 100)
    assert result["reason"] == "size+lines"


def test_archived_name_padding(mod):
    assert mod.archived_name("app", 1) == "app.0001.log"
    assert mod.archived_name("app", 42) == "app.0042.log"
    assert mod.archived_name("app", 9999) == "app.9999.log"


def test_next_index_empty(mod):
    assert mod.next_archive_index("app", []) == 1


def test_next_index_after_max(mod):
    existing = ["app.0001.log", "app.0003.log", "notes.txt"]
    assert mod.next_archive_index("app", existing) == 4


def test_next_index_ignores_other_base(mod):
    existing = ["other.0007.log"]
    assert mod.next_archive_index("app", existing) == 1


def test_rotation_plan_sorted(mod):
    existing = ["app.0003.log", "app.0001.log", "app.0002.log", "x.log"]
    plan = mod.rotation_plan("app", existing)
    assert plan == ["app.0001.log", "app.0002.log", "app.0003.log"]


def test_reject_negative_size(mod):
    with pytest.raises(mod.LogRotationError):
        mod.decide_rotate(-1, 1000, 0, 100)


def test_reject_zero_max_bytes(mod):
    with pytest.raises(mod.LogRotationError):
        mod.decide_rotate(0, 0, 0, 100)


def test_reject_bool_values(mod):
    with pytest.raises(mod.LogRotationError):
        mod.decide_rotate(True, 1000, 0, 100)


def test_reject_index_zero(mod):
    with pytest.raises(mod.LogRotationError):
        mod.archived_name("app", 0)


def test_reject_index_overflow(mod):
    with pytest.raises(mod.LogRotationError):
        mod.archived_name("app", 10000)


def test_reject_empty_base(mod):
    with pytest.raises(mod.LogRotationError):
        mod.archived_name("", 1)


def test_error_is_value_error(mod):
    assert issubclass(mod.LogRotationError, ValueError)

