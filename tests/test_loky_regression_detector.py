# -*- coding: utf-8 -*-
"""اختبارات LOKY-145 — كاشف التراجع."""
from __future__ import annotations
import sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for p in (str(REPO), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import loky_regression_detector as lrd  # noqa: E402


def test_feature_identity():
    assert "LOKY-145" in (lrd.__doc__ or "")


def test_insufficient_history_is_honest():
    out = lrd.detect_regressions([{"run_id": "r1", "date": "2026-12-01", "metrics": {"accuracy": 0.6}}])
    assert out["status"] == "error_insufficient_history"


def test_detects_drop_beyond_threshold():
    history = [
        {"run_id": "r1", "date": "2026-12-01", "metrics": {"accuracy": 0.8}},
        {"run_id": "r2", "date": "2026-12-05", "metrics": {"accuracy": 0.7}},
    ]
    out = lrd.detect_regressions(history, threshold=0.05)
    assert out["status"] == "ok"
    assert out["regressions"][0]["metric"] == "accuracy"
    assert out["regressions"][0]["drop"] == 0.1


def test_small_fluctuation_is_not_regression():
    history = [
        {"run_id": "r1", "date": "2026-12-01", "metrics": {"accuracy": 0.8}},
        {"run_id": "r2", "date": "2026-12-05", "metrics": {"accuracy": 0.76}},
    ]
    out = lrd.detect_regressions(history, threshold=0.05)
    assert out["regressions"] == []


def test_best_previous_not_last_previous():
    history = [
        {"run_id": "r1", "date": "2026-12-01", "metrics": {"accuracy": 0.9}},
        {"run_id": "r2", "date": "2026-12-03", "metrics": {"accuracy": 0.7}},
        {"run_id": "r3", "date": "2026-12-05", "metrics": {"accuracy": 0.8}},
    ]
    out = lrd.detect_regressions(history, threshold=0.05)
    assert out["regressions"][0]["previous_best"] == 0.9


def test_improvements_reported():
    history = [
        {"run_id": "r1", "date": "2026-12-01", "metrics": {"accuracy": 0.6}},
        {"run_id": "r2", "date": "2026-12-05", "metrics": {"accuracy": 0.9}},
    ]
    out = lrd.detect_regressions(history)
    assert out["regressions"] == [] and out["improvements"][0]["metric"] == "accuracy"
