# -*- coding: utf-8 -*-
"""اختبارات نقاط جودة الإشارة — قبول ورفض لكل قاعدة."""

import importlib.util
from pathlib import Path

import pytest

_MODULE_PATH = Path(__file__).resolve().parents[1] / "modules" / "core" / "veio_signal_quality_score.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_signal_quality_score", str(_MODULE_PATH))
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_five_scores(mod):
    assert mod.SIGNAL_SCORES == (0, 25, 50, 75, 100)


def test_zero_bars(mod):
    assert mod.signal_quality_score(0) == 0


def test_one_bar(mod):
    assert mod.signal_quality_score(1) == 25


def test_two_bars(mod):
    assert mod.signal_quality_score(2) == 50


def test_three_bars(mod):
    assert mod.signal_quality_score(3) == 75


def test_four_bars(mod):
    assert mod.signal_quality_score(4) == 100


def test_linear_step(mod):
    scores = [mod.signal_quality_score(b) for b in range(5)]
    for i in range(4):
        assert scores[i + 1] - scores[i] == 25


def test_result_from_table_only(mod):
    for b in range(5):
        assert mod.signal_quality_score(b) in mod.SIGNAL_SCORES


def test_reject_negative(mod):
    with pytest.raises(mod.SignalScoreError):
        mod.signal_quality_score(-1)


def test_reject_five(mod):
    with pytest.raises(mod.SignalScoreError):
        mod.signal_quality_score(5)


def test_reject_bool(mod):
    with pytest.raises(mod.SignalScoreError):
        mod.signal_quality_score(True)


def test_reject_float(mod):
    with pytest.raises(mod.SignalScoreError):
        mod.signal_quality_score(2.5)


def test_reject_str(mod):
    with pytest.raises(mod.SignalScoreError):
        mod.signal_quality_score("3")


def test_error_is_value_error(mod):
    assert issubclass(mod.SignalScoreError, ValueError)
