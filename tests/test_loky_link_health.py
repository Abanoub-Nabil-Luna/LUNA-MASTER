# -*- coding: utf-8 -*-
"""اختبارات فحص الصحة (pytest)."""

import pytest

from modules.core.loky_link_health import HealthHistory, HealthInput, health_code, health_summary


def test_ok_when_all_good():
    h = HealthInput(endpoint_responds=True, free_bytes=1024**3, last_sync_age_seconds=60.0)
    assert health_code(h) == "ok"
    assert health_summary(h) == ["الخادم المحلي: سليم"]


def test_down_when_no_response():
    h = HealthInput(endpoint_responds=False, free_bytes=1024**3)
    assert health_code(h) == "down"


def test_degraded_low_space():
    h = HealthInput(endpoint_responds=True, free_bytes=1024)
    assert health_code(h) == "degraded"
    assert any("مساحة" in l for l in health_summary(h))


def test_degraded_stale_sync():
    h = HealthInput(endpoint_responds=True, free_bytes=1024**3, last_sync_age_seconds=7200.0)
    assert health_code(h) == "degraded"


def test_degraded_errors():
    h = HealthInput(endpoint_responds=True, free_bytes=1024**3, recent_errors=15)
    assert health_code(h) == "degraded"


def test_stale_sync_none_is_fine():
    h = HealthInput(endpoint_responds=True, free_bytes=1024**3, last_sync_age_seconds=None)
    assert health_code(h) == "ok"


def test_invalid_inputs():
    with pytest.raises(ValueError):
        health_code(HealthInput(True, -1))
    with pytest.raises(ValueError):
        health_code(HealthInput(True, 100, recent_errors=-5))


def test_history_uptime():
    hist = HealthHistory(max_entries=10)
    for i, code in enumerate(["ok", "ok", "down", "ok"]):
        hist.record(code, float(i))
    assert hist.uptime_percent(0.0) == 75
    assert hist.uptime_percent(2.0) == 50  # down, ok فقط
    assert hist.last_code() == "ok"
    assert hist.size() == 4


def test_history_cap_and_validation():
    hist = HealthHistory(max_entries=2)
    hist.record("ok", 0.0)
    hist.record("down", 1.0)
    hist.record("ok", 2.0)
    assert hist.size() == 2
    assert hist.last_code() == "ok"
    with pytest.raises(ValueError):
        hist.record("weird", 3.0)
    assert hist.uptime_percent(999.0) == 0
