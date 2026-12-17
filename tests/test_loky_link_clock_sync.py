# -*- coding: utf-8 -*-
"""اختبارات مزامنة الساعة — pytest محلي خالص."""

import pytest

from modules.core.loky_link_clock_sync import (
    ClockSyncError,
    correct_ts,
    estimate_drift,
    median_drift,
    quality_of,
)


def test_estimate():
    assert estimate_drift(1_000, 900) == 100   # جهاز متقدم
    assert estimate_drift(500, 1_000) == -500  # متأخر
    assert estimate_drift("1000", 1000) == 0
    with pytest.raises(ClockSyncError):
        estimate_drift("abc", 1)
    with pytest.raises(ClockSyncError):
        estimate_drift(None, 1)
    with pytest.raises(ClockSyncError):
        estimate_drift(10 ** 12, 0)  # فرق > يوم


def test_correct():
    assert correct_ts(2_000, 300) == 1_700
    assert correct_ts(2_000, -300) == 2_300
    assert correct_ts(0, 0) == 0
    with pytest.raises(ClockSyncError):
        correct_ts(-1, 0)
    with pytest.raises(ClockSyncError):
        correct_ts(100, 10 ** 12)


def test_median():
    samples = [(1005, 1000), (1007, 1000), (1003, 1000), (1100, 1000)]
    assert median_drift(samples) == 5  # وسيط [3,5,7,100]
    assert median_drift([(1001, 1000), (1002, 1000), (1003, 1000)]) == 2
    with pytest.raises(ClockSyncError):
        median_drift([])
    with pytest.raises(ClockSyncError):
        median_drift([(1000, 1000)])  # عينة واحدة
    with pytest.raises(ClockSyncError):
        median_drift("ليست قائمة")


def test_quality():
    assert quality_of(500)["label"] == "دقيقة"
    assert quality_of(500)["needs_fix"] is False
    assert quality_of(30_000)["label"] == "مقبولة"
    q = quality_of(-120_000)
    assert q["label"] == "منحرفة — يلزم تصحيح"
    assert q["needs_fix"] is True
