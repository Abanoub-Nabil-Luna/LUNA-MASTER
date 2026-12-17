# -*- coding: utf-8 -*-
"""اختبارات مرحلة إقلاع التطبيق — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_app_startup_stage.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_app_startup_stage", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_five_stages(mod):
    assert mod.STARTUP_STAGES_COUNT == 5
    assert len(mod.STARTUP_STAGES) == 5


def test_first_init(mod):
    assert mod.startup_stage_name(0) == "التهيئة"


def test_last_ready(mod):
    assert mod.startup_stage_name(4) == "جاهز"


def test_all_round_trip(mod):
    for s in range(5):
        assert mod.startup_stage_name(s) == mod.STARTUP_STAGES[s]


def test_names_unique(mod):
    assert len(set(mod.STARTUP_STAGES)) == 5


def test_reject_negative(mod):
    with pytest.raises(mod.StartupStageError):
        mod.startup_stage_name(-1)


def test_reject_five(mod):
    with pytest.raises(mod.StartupStageError):
        mod.startup_stage_name(5)


def test_reject_bool(mod):
    with pytest.raises(mod.StartupStageError):
        mod.startup_stage_name(True)


def test_reject_float(mod):
    with pytest.raises(mod.StartupStageError):
        mod.startup_stage_name(2.0)


def test_reject_str(mod):
    with pytest.raises(mod.StartupStageError):
        mod.startup_stage_name("2")


def test_error_is_value_error(mod):
    assert issubclass(mod.StartupStageError, ValueError)
