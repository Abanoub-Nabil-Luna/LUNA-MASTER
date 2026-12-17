# -*- coding: utf-8 -*-
"""اختبارات تهدئة الإشعارات — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "luna_notification_cooldown.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("luna_notification_cooldown", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


T0 = "2026-12-17T10:00:00"
T1 = "2026-12-17T10:02:00"
T2 = "2026-12-17T10:06:00"


def test_first_notification_allowed(mod):
    decision = mod.decide_notification("sync-failed", T0)
    assert decision["allowed"] is True and "أول إشعار" in decision["reason"]


def test_within_cooldown_suppressed(mod):
    first = mod.decide_notification("k", T0, cooldown_seconds=300)
    assert first["allowed"] is True
    second = mod.decide_notification("k", T1, last_allowed_iso=T0, cooldown_seconds=300)
    assert second["allowed"] is False
    assert "داخل فترة" in second["reason"] and "reset" in second


def test_after_cooldown_allowed(mod):
    decision = mod.decide_notification("k", T2, last_allowed_iso=T0, cooldown_seconds=300)
    assert decision["allowed"] is True and "مضى" in decision["reason"]


def test_boundary_exactly_cooldown(mod):
    decision = mod.decide_notification("k", "2026-12-17T10:05:00", last_allowed_iso=T0, cooldown_seconds=300)
    assert decision["allowed"] is True  # مضى 300 ⇒ سماح


def test_bypass_always_allowed_and_resets(mod):
    decision = mod.decide_notification("k", T1, last_allowed_iso=T0, cooldown_seconds=3600, bypass=True)
    assert decision["allowed"] is True and decision["reset"] is True


def test_keys_independent(mod):
    # مفتاح آخر له طابع آخر خاص به — الوحدة نقية فلا حالة مشتركة أصلًا
    decision = mod.decide_notification("k2", T1, last_allowed_iso="", cooldown_seconds=300)
    assert decision["allowed"] is True


def test_validation(mod):
    for bad in ("", "   ", 42, None):
        with pytest.raises(mod.CooldownError):
            mod.decide_notification(bad, T0)
    with pytest.raises(mod.CooldownError):
        mod.decide_notification("k", "تالف")
    with pytest.raises(mod.CooldownError):
        mod.decide_notification("k", T0, last_allowed_iso="تالف")
    for bad_cooldown in (0, 4, -5, "دقائق", True, 2.5):
        with pytest.raises(mod.CooldownError):
            mod.decide_notification("k", T0, cooldown_seconds=bad_cooldown)


def test_min_cooldown_constant(mod):
    assert mod.MIN_COOLDOWN == 5
    decision = mod.decide_notification("k", T0, cooldown_seconds=5)
    assert decision["allowed"] is True


def test_summarize_decisions(mod):
    decisions = [
        {"allowed": True, "key": "a"},
        {"allowed": False, "key": "b"},
        {"allowed": False, "key": "b"},
        {"allowed": False, "key": "c"},
        {"allowed": True, "key": "d"},
    ]
    report = mod.summarize_decisions(decisions)
    assert report == {"allowed": 2, "suppressed": 3, "suppressed_keys": ["b", "c"]}


def test_summarize_rejects_garbage(mod):
    with pytest.raises(mod.CooldownError):
        mod.summarize_decisions(["ليس قرارًا"])
    with pytest.raises(mod.CooldownError):
        mod.summarize_decisions([{"key": "بلا allowed"}])
