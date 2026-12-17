# -*- coding: utf-8 -*-
"""اختبارات قياس زمن الاستجابة (pytest)."""

import pytest

from modules.core.loky_link_latency import LatencyMeter


def test_record_and_summary():
    m = LatencyMeter()
    for x in [100, 200, 300]:
        m.record(x)
    s = m.summary()
    assert s.count == 3 and s.avg_ms == 200 and s.min_ms == 100 and s.max_ms == 300
    assert s.slow_percent == 0


def test_negative_rejected():
    m = LatencyMeter()
    assert m.record(-1) is False
    assert m.size() == 0


def test_window_keeps_recent():
    m = LatencyMeter(max_samples=3)
    for x in [10, 20, 30, 40, 50]:
        m.record(x)
    s = m.summary()
    assert s.count == 3
    assert s.min_ms == 30  # الأقدم سقط


def test_slow_percent_and_degraded():
    m = LatencyMeter(slow_ms=500)
    m.record(100)
    assert not m.is_degraded()
    m2 = LatencyMeter(slow_ms=500)
    m2.record(600)
    m2.record(700)
    m2.record(100)
    s = m2.summary()
    assert s.slow_percent == 66
    assert m2.is_degraded()


def test_avg_over_threshold_degrades():
    m = LatencyMeter(slow_ms=100)
    m.record(150)
    assert m.is_degraded()


def test_empty_summary_zeroes():
    s = LatencyMeter().summary()
    assert (s.count, s.avg_ms, s.slow_percent) == (0, 0, 0)
    assert not LatencyMeter().is_degraded()


def test_clear():
    m = LatencyMeter()
    m.record(5)
    m.clear()
    assert m.size() == 0


def test_bad_config():
    with pytest.raises(ValueError):
        LatencyMeter(slow_ms=0)
    with pytest.raises(ValueError):
        LatencyMeter(max_samples=-1)
