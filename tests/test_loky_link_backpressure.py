# -*- coding: utf-8 -*-
"""اختبارات الضغط العكسي (pytest)."""

import pytest

from modules.core.loky_link_backpressure import BackpressureGate


def fill(g: BackpressureGate, n: int, priority: int = 5) -> None:
    for _ in range(n):
        decision, _ = g.admit(priority)
        assert decision == "accept"


def test_levels():
    g = BackpressureGate(capacity=10)
    assert g.level().name == "أخضر"
    fill(g, 6)
    assert g.level().name == "أصفر"
    fill(g, 3)
    assert g.level().name == "أحمر"
    assert g.level().default_decision == "reject"


def test_priority_zero_passes_red():
    g = BackpressureGate(capacity=10)
    fill(g, 10)
    decision, reason = g.admit(priority=0)
    assert decision == "reject" and "ممتلئ تمامًا" in reason
    g.release(1)
    decision, _ = g.admit(priority=0)
    assert decision == "accept"


def test_yellow_defers_low_priority():
    g = BackpressureGate(capacity=10)
    fill(g, 7)
    d1, r1 = g.admit(priority=2)
    assert d1 == "accept" and "كافية" in r1
    d2, r2 = g.admit(priority=8)
    assert d2 == "defer" and "أصفر" in r2


def test_red_defers_high_rejects_low():
    g = BackpressureGate(capacity=10)
    fill(g, 9)
    d1, r1 = g.admit(priority=2)
    assert d1 == "defer" and "أحمر" in r1
    d2, _ = g.admit(priority=6)
    assert d2 == "reject"


def test_release_and_recover():
    g = BackpressureGate(capacity=4)
    fill(g, 4)
    assert g.release(2) == 2
    assert g.level().name == "أصفر"
    g.release(10)  # لا سالب
    assert g.size() == 0
    assert g.level().name == "أخضر"


def test_invalid_inputs():
    with pytest.raises(ValueError):
        BackpressureGate(0)
    g = BackpressureGate(5)
    with pytest.raises(ValueError):
        g.admit(-1)
    with pytest.raises(ValueError):
        g.release(-1)
