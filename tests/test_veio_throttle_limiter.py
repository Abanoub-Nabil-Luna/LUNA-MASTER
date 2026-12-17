# -*- coding: utf-8 -*-
"""اختبارات مُقيّد الوتيرة — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_throttle_limiter.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_throttle_limiter", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


POLICY_3_60 = lambda: mod.WindowPolicy(window_seconds=60, max_calls=3)


def TS(minute, second=0):
    return f"2026-12-17T10:{minute:02d}:{second:02d}"


def test_first_call_always_allowed(mod):
    decision = mod.evaluate_window([], TS(0), POLICY_3_60())
    assert decision.allowed is True and decision.window_count == 0


def test_counts_only_within_window(mod):
    past = [TS(0), TS(1), TS(2)]  # الآن 10:02:30 — النافذة (10:01:30, 10:02:30]
    decision = mod.evaluate_window(past, TS(2, 30), POLICY_3_60())
    assert decision.window_count == 2 and decision.allowed is True


def test_boundary_left_exclusive_right_inclusive(mod):
    # الآن 10:02:00 والنافذة 60 ثانية ⇒ (10:01:00, 10:02:00]
    assert mod.evaluate_window([TS(1, 0)], TS(2), POLICY_3_60()).window_count == 0
    assert mod.evaluate_window([TS(1, 1)], TS(2), POLICY_3_60()).window_count == 1
    assert mod.evaluate_window([TS(2, 0)], TS(2), POLICY_3_60()).window_count == 1


def test_cap_blocks_fourth_call(mod):
    past = [TS(2, 0), TS(2, 10), TS(2, 20)]
    decision = mod.evaluate_window(past, TS(2, 30), POLICY_3_60())
    assert decision.allowed is False and decision.window_count == 3
    assert decision.oldest_in_window == TS(2, 0)


def test_old_calls_fall_out_of_window(mod):
    past = [TS(0), TS(0, 10), TS(0, 20), TS(2, 0)]
    decision = mod.evaluate_window(past, TS(2, 30), POLICY_3_60())
    assert decision.window_count == 1 and decision.allowed is True


def test_malformed_timestamps_skipped_and_counted(mod):
    past = ["ليس طابعًا", TS(2, 0), "", None]
    decision = mod.evaluate_window(past, TS(2, 30), POLICY_3_60())
    assert decision.window_count == 1 and decision.skipped == 3


def test_invalid_now_rejected(mod):
    with pytest.raises(mod.ThrottleError):
        mod.evaluate_window([], "bad", POLICY_3_60())


def test_policy_validation(mod):
    for bad in ((0, 3), (-5, 3), ("60", 3), (True, 3), (60, 0), (60, -1), (60, "ثلاثة"), (60, 2.0)):
        with pytest.raises(mod.ThrottleError):
            mod.WindowPolicy(*bad)
    with pytest.raises(mod.ThrottleError):
        mod.evaluate_window([], TS(0), {"window_seconds": 60})


def test_decision_dict_shape(mod):
    decision = mod.evaluate_window([TS(2, 0)], TS(2, 30), POLICY_3_60())
    assert set(decision.to_dict()) == {"allowed", "window_count", "oldest_in_window", "skipped"}
