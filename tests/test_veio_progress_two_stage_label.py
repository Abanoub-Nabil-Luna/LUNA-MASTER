# -*- coding: utf-8 -*-
"""اختبارات تسمية المرحلة (veio_progress_two_stage_label) — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_progress_two_stage_label.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_progress_two_stage_label", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_thresholds_values(mod):
    assert mod.THRESHOLDS == {"تحضير": 50, "معالجة": 90, "إنهاء": 101}


def test_zero_prep(mod):
    assert mod.stage_label(0) == "تحضير"


def test_boundary_49_50(mod):
    assert mod.stage_label(49) == "تحضير"
    assert mod.stage_label(50) == "معالجة"


def test_boundary_89_90(mod):
    assert mod.stage_label(89) == "معالجة"
    assert mod.stage_label(90) == "إنهاء"


def test_hundred_finish(mod):
    assert mod.stage_label(100) == "إنهاء"


def test_result_from_labels_only(mod):
    labels = {"تحضير", "معالجة", "إنهاء"}
    for percent in (0, 25, 49, 50, 75, 89, 90, 100):
        assert mod.stage_label(percent) in labels


def test_reject_negative(mod):
    with pytest.raises(mod.StageLabelError):
        mod.stage_label(-1)


def test_reject_over_hundred(mod):
    with pytest.raises(mod.StageLabelError):
        mod.stage_label(101)


def test_message_mentions_range(mod):
    with pytest.raises(mod.StageLabelError) as excinfo:
        mod.stage_label(200)
    assert "0" in str(excinfo.value) and "100" in str(excinfo.value)


def test_reject_bool(mod):
    with pytest.raises(mod.StageLabelError):
        mod.stage_label(True)


def test_reject_float(mod):
    with pytest.raises(mod.StageLabelError):
        mod.stage_label(50.5)


def test_reject_non_int(mod):
    with pytest.raises(mod.StageLabelError):
        mod.stage_label("50")


def test_error_is_value_error(mod):
    assert issubclass(mod.StageLabelError, ValueError)
