# -*- coding: utf-8 -*-
"""اختبارات سياسة وضع الطاقة — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_power_mode_policy.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_power_mode_policy", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_ac_full_by_default(mod):
    decision = mod.decide_power_mode("ac", 80)
    assert decision.level == "full" and "على التيار" in decision.reasons[0]


def test_battery_reduced(mod):
    decision = mod.decide_power_mode("battery", 60)
    assert decision.level == "reduced"
    assert any("البطارية" in reason for reason in decision.reasons)


def test_critical_battery_forces_minimal(mod):
    decision = mod.decide_power_mode("battery", 15)
    assert decision.level == "minimal"
    assert any("حرجة" in reason for reason in decision.reasons)
    # الحد نفسه ليس حرجًا
    assert mod.decide_power_mode("battery", 20).level == "reduced"


def test_force_saver_beats_battery_performance(mod):
    decision = mod.decide_power_mode("battery", 50, user_mode="performance", force_saver=True)
    assert decision.level == "minimal"
    assert decision.reasons[0].startswith("المستخدم فرض")


def test_user_saver_minimal_even_on_ac(mod):
    decision = mod.decide_power_mode("ac", 100, user_mode="saver")
    assert decision.level == "minimal"


def test_performance_on_ac_full(mod):
    decision = mod.decide_power_mode("ac", 90, user_mode="performance")
    assert decision.level == "full"


def test_critical_beats_force_saver_ordering(mod):
    # كلاهما minimal لكن السبب الحرج أولًا
    decision = mod.decide_power_mode("battery", 10, force_saver=True)
    assert decision.reasons[0].startswith("بطارية حرجة")


def test_validation(mod):
    for source in ("usb", "", "AC/DC"):
        with pytest.raises(mod.PowerError):
            mod.decide_power_mode(source, 50)
    for percent in (-1, 101, "نصف", True, 50.5):
        with pytest.raises(mod.PowerError):
            mod.decide_power_mode("ac", percent)
    for mode in ("turbo", "", "PERFORMANCE!"):
        with pytest.raises(mod.PowerError):
            mod.decide_power_mode("ac", 50, user_mode=mode)


def test_allowed_tasks_map(mod):
    assert mod.describe_allowed_tasks("full") == ("sync", "indexing", "analysis", "uploads")
    assert mod.describe_allowed_tasks("minimal") == ("sync",)
    with pytest.raises(mod.PowerError):
        mod.describe_allowed_tasks("hyper")


def test_decision_dict_shape(mod):
    payload = mod.decide_power_mode("ac", 100).to_dict()
    assert set(payload) == {"level", "reasons"}
