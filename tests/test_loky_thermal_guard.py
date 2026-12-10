# -*- coding: utf-8 -*-
"""اختبارات LOKY-059 — الحماية الحرارية."""
from __future__ import annotations
import sys
from pathlib import Path
REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "modules" / "core"
for p in (str(REPO), str(CORE)):
    if p not in sys.path:
        sys.path.insert(0, p)
import loky_thermal_guard as ltg  # noqa: E402


def test_feature_identity():
    assert "LOKY-059" in (ltg.__doc__ or "")


def test_level_mapping():
    assert ltg.level_for(40) == "normal"
    assert ltg.level_for(72) == "warm"
    assert ltg.level_for(90) == "hot"
    assert ltg.level_for(99) == "critical"


def test_escalation_immediate():
    g = ltg.ThermalGuard()
    assert g.evaluate(90)["level"] == "hot"
    assert g.evaluate(97)["level"] == "critical"
    assert "suspend_heavy_work" in g.evaluate(97)["recommended_actions"]


def test_degradation_requires_two_cool_readings():
    g = ltg.ThermalGuard()
    g.evaluate(90)  # hot
    assert g.evaluate(60)["level"] == "hot"   # قراءة باردة واحدة لا تكفي
    assert g.evaluate(60)["level"] == "normal"  # الثانية تقبِل التحسن


def test_actions_empty_when_normal():
    assert ltg.ThermalGuard().evaluate(45)["recommended_actions"] == []
