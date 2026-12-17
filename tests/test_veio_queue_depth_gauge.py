# -*- coding: utf-8 -*-
"""اختبارات مقياس عمق الطابور — offscreen بالكامل."""
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "modules" / "core" / "veio_queue_depth_gauge.py"


@pytest.fixture(scope="module")
def mod():
    spec = importlib.util.spec_from_file_location("veio_queue_depth_gauge", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture()
def gauge(mod):
    return mod.QueueDepthGauge(low_threshold=5, high_threshold=10)


def test_normal_below_high(gauge):
    result = gauge.observe(5)
    assert result["state"] == "normal"
    assert result["entered_alert"] is False


def test_alert_above_high(gauge):
    result = gauge.observe(11)
    assert result["state"] == "alert"
    assert result["entered_alert"] is True
    assert "تجاوز" in result["message"]


def test_hysteresis_holds_between_thresholds(gauge):
    gauge.observe(11)
    result = gauge.observe(7)
    assert result["state"] == "alert"


def test_recovery_only_below_low(gauge):
    gauge.observe(11)
    assert gauge.observe(5)["state"] == "alert"
    result = gauge.observe(4)
    assert result["state"] == "normal"
    assert "عاد" in result["message"]


def test_alert_entries_counted_once_per_entry(gauge):
    gauge.observe(15)
    gauge.observe(20)
    gauge.observe(1)
    gauge.observe(15)
    assert gauge.stats()["alert_entries"] == 2


def test_boundary_high_is_exclusive(gauge):
    assert gauge.observe(10)["state"] == "normal"
    assert gauge.observe(11)["state"] == "alert"


def test_boundary_low_recovery_exclusive(gauge):
    gauge.observe(11)
    assert gauge.observe(5)["state"] == "alert"
    assert gauge.observe(4)["state"] == "normal"


def test_zero_low_never_recovers_by_zero(mod):
    gauge = mod.QueueDepthGauge(low_threshold=0, high_threshold=3)
    gauge.observe(10)
    assert gauge.observe(0)["state"] == "alert"  # 0 ليس أقل من 0


def test_init_validation(mod):
    for bad_low in (-1, True, "خمسة", 2.5):
        with pytest.raises(mod.GaugeError):
            mod.QueueDepthGauge(bad_low, 10)
    for bad_high in (0, True, "عشرة"):
        with pytest.raises(mod.GaugeError):
            mod.QueueDepthGauge(5, bad_high)
    with pytest.raises(mod.GaugeError):
        mod.QueueDepthGauge(10, 5)


def test_observe_validation(gauge, mod):
    for bad in (-1, True, "عمق", 3.5):
        with pytest.raises(mod.GaugeError):
            gauge.observe(bad)


def test_stats_shape(gauge):
    gauge.observe(2)
    stats = gauge.stats()
    assert set(stats) == {"low", "high", "alert_entries", "readings", "state"}
    assert stats["readings"] == 1
