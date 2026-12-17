# -*- coding: utf-8 -*-
"""اختبارات pytest النقية لدفتر استخدام التطبيق."""
import pytest
from datetime import date, datetime, timedelta, timezone

from modules.core.loky_link_app_usage import AppUsageLedger

NOW = datetime(2025, 7, 1, 12, 0, tzinfo=timezone.utc)


def test_session_roundtrip():
    l = AppUsageLedger()
    l.start_session(NOW)
    assert l.has_open_session()
    m = l.end_session(NOW + timedelta(minutes=45))
    assert m == 45
    assert not l.has_open_session()
    assert l.day_minutes(NOW.date()) == 45


def test_double_start_and_end_rejected():
    l = AppUsageLedger()
    l.start_session(NOW)
    with pytest.raises(RuntimeError):
        l.start_session(NOW + timedelta(minutes=1))
    l.end_session(NOW + timedelta(minutes=2))
    with pytest.raises(RuntimeError):
        l.end_session(NOW + timedelta(minutes=3))


def test_session_cap_applied():
    l = AppUsageLedger(session_cap_minutes=60)
    l.start_session(NOW)
    m = l.end_session(NOW + timedelta(minutes=500))
    assert m == 60


def test_end_before_start_rejected():
    l = AppUsageLedger()
    l.start_session(NOW)
    with pytest.raises(ValueError):
        l.end_session(NOW - timedelta(minutes=5))


def test_week_report_and_total():
    l = AppUsageLedger()
    for i in (1, 2):
        d0 = NOW - timedelta(days=i)
        l.start_session(d0)
        l.end_session(d0 + timedelta(minutes=10 * i))
    end = NOW.date()
    rep = l.week_report(end)
    assert len(rep) == 7
    assert rep[-1] == (end, 0)
    assert l.week_total(end) == 30


def test_warning_threshold():
    l = AppUsageLedger(daily_warn_minutes=100)
    d0 = NOW - timedelta(days=1)
    l.start_session(d0)
    l.end_session(d0 + timedelta(minutes=120))
    assert l.over_warning(d0.date()) is True
    assert l.over_warning(NOW.date()) is False


def test_no_warning_configured():
    l = AppUsageLedger()
    l.start_session(NOW)
    l.end_session(NOW + timedelta(minutes=300))
    assert l.over_warning(NOW.date()) is False


def test_busiest_and_describe():
    l = AppUsageLedger()
    d0 = NOW - timedelta(days=3)
    l.start_session(d0)
    l.end_session(d0 + timedelta(minutes=90))
    b = l.busiest_day(NOW.date())
    assert b is not None and b[1] == 90
    assert "أسبوعيًا: 90 دقيقة" in l.describe(NOW.date())
    empty = AppUsageLedger()
    assert empty.busiest_day(NOW.date()) is None
    assert "لا استخدام" in empty.describe(NOW.date())


def test_validation():
    with pytest.raises(ValueError):
        AppUsageLedger(session_cap_minutes=0)
    with pytest.raises(ValueError):
        AppUsageLedger(daily_warn_minutes=0)
