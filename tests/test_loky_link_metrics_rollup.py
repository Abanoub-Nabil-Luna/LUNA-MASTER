# -*- coding: utf-8 -*-
"""اختبارات لفّ المقاييس (pytest)."""

import pytest

from modules.core.loky_link_metrics_rollup import MetricsRollup


def test_record_and_hourly():
    r = MetricsRollup()
    r.record(0, "msg", 3)
    r.record(1, "msg", 2)
    r.record(65, "att", 1)   # الساعة 1
    assert r.hourly(0) == {"msg": 5}
    assert r.hourly(1) == {"att": 1}
    assert r.known_hours() == [0, 1]
    assert r.grand_total() == 6


def test_same_minute_accumulates():
    r = MetricsRollup()
    r.record(10, "msg")
    r.record(10, "msg")
    r.record(10, "err", 4)
    assert r.hourly(0) == {"msg": 2, "err": 4}
    assert r.peak_of(0) == 6


def test_peak_is_max_minute():
    r = MetricsRollup()
    r.record(0, "msg", 1)
    r.record(1, "msg", 9)
    r.record(2, "msg", 2)
    assert r.peak_of(0) == 9


def test_out_of_order_rejected():
    r = MetricsRollup()
    r.record(10, "msg")
    with pytest.raises(ValueError):
        r.record(5, "msg")


def test_invalid_inputs():
    r = MetricsRollup()
    with pytest.raises(ValueError):
        r.record(-1, "msg")
    with pytest.raises(ValueError):
        r.record(0, "")


def test_last_minutes_window():
    r = MetricsRollup()
    for i in range(10):
        r.record(i, "msg", 1)
    last3 = r.last_minutes(3)
    assert [b.minute for b in last3] == [7, 8, 9]
    assert r.last_minutes(0) == []


def test_reset():
    r = MetricsRollup()
    r.record(0, "msg")
    r.reset()
    assert r.grand_total() == 0
    assert r.known_hours() == []


def test_negative_count_rejected():
    r = MetricsRollup()
    with pytest.raises(ValueError):
        r.record(0, "msg", -2)
