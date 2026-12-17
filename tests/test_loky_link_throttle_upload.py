# -*- coding: utf-8 -*-
"""اختبارات تنظيم سرعة الرفع (pytest)."""

import pytest

from modules.core.loky_link_throttle_upload import UploadThrottle


def test_rate_limit_basic():
    t = UploadThrottle(bytes_per_second=1000)
    ok, granted = t.allow(0.0, 600)
    assert ok and granted == 600
    ok, granted = t.allow(0.1, 600)  # نفس النافذة
    assert ok and granted == 400
    ok, granted = t.allow(0.2, 100)
    assert not ok and granted == 0


def test_new_window_resets():
    t = UploadThrottle(bytes_per_second=1000)
    t.allow(0.0, 1000)
    ok, granted = t.allow(1.5, 500)
    assert ok and granted == 500


def test_burst_carries_leftover():
    t = UploadThrottle(bytes_per_second=1000, burst_bytes=500)
    t.allow(0.0, 0)          # نافذة بلا استخدام
    ok, granted = t.allow(1.2, 1500)  # 1000 + رصيد 500
    assert ok and granted == 1500


def test_burst_cap_enforced():
    t = UploadThrottle(bytes_per_second=1000, burst_bytes=200)
    t.allow(0.0, 0)
    ok, granted = t.allow(1.2, 1500)
    assert ok and granted == 1200  # 1000 + 200 فقط


def test_partial_grant_on_request_over_budget():
    t = UploadThrottle(bytes_per_second=500)
    ok, granted = t.allow(0.0, 900)
    assert ok and granted == 500


def test_zero_request_ok():
    t = UploadThrottle(bytes_per_second=100)
    ok, granted = t.allow(0.0, 0)
    assert ok and granted == 0


def test_negative_rejected():
    t = UploadThrottle(bytes_per_second=100)
    with pytest.raises(ValueError):
        t.allow(0.0, -1)
    with pytest.raises(ValueError):
        UploadThrottle(bytes_per_second=0)
    with pytest.raises(ValueError):
        UploadThrottle(bytes_per_second=100, burst_bytes=-1)


def test_remaining():
    t = UploadThrottle(bytes_per_second=100)
    assert t.effective_remaining() == 100
    t.allow(0.0, 40)
    assert t.effective_remaining() == 60
