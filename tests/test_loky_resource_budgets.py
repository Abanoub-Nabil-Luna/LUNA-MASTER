# -*- coding: utf-8 -*-
"""اختبارات LOKY-060 — مدير الموارد."""
from __future__ import annotations
import sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for p in (str(REPO), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import loky_resource_budgets as lrb  # noqa: E402


def test_feature_identity():
    assert "LOKY-060" in (lrb.__doc__ or "")


def test_missing_metrics_is_honest_error():
    out = lrb.ResourceBudgetManager().evaluate({"cpu_percent": 10})
    assert out["status"] == "error_missing_metrics" and out["missing"] == ["ram_percent"]


def test_ok_when_within_budgets():
    out = lrb.ResourceBudgetManager().evaluate({"cpu_percent": 40, "ram_percent": 50})
    assert out["level"] == "ok" and out["recommended_actions"] == []


def test_warn_near_budget():
    out = lrb.ResourceBudgetManager().evaluate({"cpu_percent": 80, "ram_percent": 50})
    assert out["level"] == "warn" and "warn:cpu_percent" in out["breached"]


def test_exceeded_over_budget():
    out = lrb.ResourceBudgetManager().evaluate({"cpu_percent": 95, "ram_percent": 50})
    assert out["level"] == "exceeded"
    assert "pause_background_tasks" in out["recommended_actions"]


def test_custom_budgets_respected():
    m = lrb.ResourceBudgetManager(budgets={"cpu_percent": 50})
    out = m.evaluate({"cpu_percent": 60, "ram_percent": 10})
    assert out["level"] == "exceeded"
