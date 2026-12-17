# -*- coding: utf-8 -*-
"""اختبارات مقدّر التقدم — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_progress_estimator.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_progress_estimator", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_ratio_basic(mod):
    report = mod.compute_progress(25, 100, elapsed_seconds=50)
    assert report.ratio == 0.25 and report.done == 25 and report.total == 100
    assert report.reliable is True


def test_remaining_from_rate(mod):
    report = mod.compute_progress(25, 100, elapsed_seconds=50)
    assert report.remaining_seconds == 150.0  # 75 / (25/50)


def test_early_estimates_unreliable(mod):
    report = mod.compute_progress(1, 100, elapsed_seconds=2)
    assert report.reliable is False and report.remaining_seconds == -1.0
    zero = mod.compute_progress(0, 100, elapsed_seconds=60)
    assert zero.reliable is False and zero.ratio == 0.0


def test_completion_always_reliable_zero_remaining(mod):
    report = mod.compute_progress(100, 100, elapsed_seconds=3)
    assert report.remaining_seconds == 0.0 and report.reliable is True


def test_regression_flagged(mod):
    report = mod.compute_progress(10, 100, previous_ratio=0.5)
    assert report.regression is True
    normal = mod.compute_progress(50, 100, previous_ratio=0.4)
    assert normal.regression is False


def test_validation(mod):
    for done in (-1, "خمسة", True, 2.5):
        with pytest.raises(mod.ProgressError):
            mod.compute_progress(done, 100)
    for total in (0, -5, "مئة", True):
        with pytest.raises(mod.ProgressError):
            mod.compute_progress(1, total)
    with pytest.raises(mod.ProgressError):
        mod.compute_progress(150, 100)
    with pytest.raises(mod.ProgressError):
        mod.compute_progress(5, 100, elapsed_seconds=-1)
    with pytest.raises(mod.ProgressError):
        mod.compute_progress(5, 100, previous_ratio=1.5)


def test_aggregate_steps(mod):
    assert mod.aggregate_steps([1.0, 0.5, 0.0]) == 0.5
    assert mod.aggregate_steps([0.25]) == 0.25
    with pytest.raises(mod.ProgressError):
        mod.aggregate_steps([])
    with pytest.raises(mod.ProgressError):
        mod.aggregate_steps([1.5])
    with pytest.raises(mod.ProgressError):
        mod.aggregate_steps("ليست قائمة")


def test_dict_shape(mod):
    payload = mod.compute_progress(5, 10, elapsed_seconds=10).to_dict()
    assert set(payload) == {"ratio", "done", "total", "remaining_seconds",
                            "reliable", "regression"}
