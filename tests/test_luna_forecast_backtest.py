# -*- coding: utf-8 -*-
"""اختبارات الاختبار الرجعي — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_forecast_backtest.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_forecast_backtest", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_walk_forward_windows_never_see_future(mod):
    series = [1, 2, 3, 4, 5, 6, 7, 8]
    seen_lengths = []

    def decision(train):
        seen_lengths.append(len(train))
        return "act" if sum(train) > 10 else "skip"

    result = mod.walk_forward(series, decision, train_size=4, test_size=2)
    assert len(result.windows) == 2
    assert all(length == 4 for length in seen_lengths)
    assert result.windows[0].test_start == 4
    assert result.windows[1].test_start == 5


def test_walk_forward_validation(mod):
    with pytest.raises(ValueError):
        mod.walk_forward([1, 2, 3], lambda t: "act", train_size=1, test_size=1)
    with pytest.raises(ValueError):
        mod.walk_forward([1, 2, 3], lambda t: "act", train_size=2, test_size=0)


def test_walk_forward_skips_short_remainder(mod):
    result = mod.walk_forward([1, 2, 3, 4, 5], lambda t: "act", train_size=3, test_size=2)
    assert len(result.windows) == 1


def test_window_realized_and_delta(mod):
    result = mod.walk_forward([1, 2, 3, 4, 5, 6], lambda t: "act", train_size=3, test_size=3)
    window = result.windows[0]
    assert window.realized == sum([4.0, 5.0, 6.0])
    assert window.delta == window.realized - window.baseline


def test_summarize_walk_counts_decisions(mod):
    series = [1, 2, 3, 4, 5, 6, 7, 8]
    result = mod.walk_forward(series, lambda train: "act", train_size=4, test_size=2)
    summary = mod.summarize_walk(result)
    assert summary["windows"] == 2
    assert summary["decisions"] == {"act": 2}
    assert summary["best"]["index"] == 1
    assert summary["worst"]["index"] == 0


def test_summarize_empty_walk(mod):
    empty = mod.summarize_walk(mod.WalkForwardResult(windows=()))
    assert empty == {"windows": 0, "mean_delta": None}


def test_mean_delta_property(mod):
    result = mod.walk_forward([3, 3, 3, 9, 9, 9], lambda t: "act", train_size=3, test_size=3)
    assert result.mean_delta == 27.0


def test_deterministic_same_input_same_output(mod):
    def rule(train):
        return "act" if train[-1] > train[0] else "skip"
    first = mod.walk_forward([5, 4, 3, 2, 1, 0], rule, 3, 1)
    second = mod.walk_forward([5, 4, 3, 2, 1, 0], rule, 3, 1)
    assert first == second
