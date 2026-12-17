# -*- coding: utf-8 -*-
"""اختبارات تصفير الحصص — pytest محلي خالص."""

import pytest

from modules.core.loky_link_quota_reset import QuotaResetError, QuotaResetSchedule

DAY = 86_400_000


def test_daily_reset():
    q = QuotaResetSchedule()
    assert q.period_ms("daily") == DAY
    assert q.maybe_reset("daily", 0) is True
    assert q.maybe_reset("daily", DAY // 2) is False  # نفس الفترة
    assert q.maybe_reset("daily", DAY + 1) is True
    assert q.last_reset("daily") == DAY + 1


def test_weekly_reset():
    q = QuotaResetSchedule()
    assert q.period_ms("weekly") == 7 * DAY
    assert q.maybe_reset("weekly", 0) is True
    assert q.maybe_reset("weekly", 3 * DAY) is False
    assert q.maybe_reset("weekly", 7 * DAY + 5) is True


def test_due_and_remaining():
    q = QuotaResetSchedule()
    assert q.due("daily", 0) is False      # last=0, used=0
    assert q.due("daily", DAY) is True
    q.force_reset("daily", 1_000)
    assert q.next_reset_in("daily", 1_000) == DAY
    assert q.next_reset_in("daily", 1_000 + DAY // 2) == DAY // 2
    assert q.next_reset_in("daily", 1_000 + 2 * DAY) == 0


def test_validation():
    q = QuotaResetSchedule()
    with pytest.raises(QuotaResetError):
        q.maybe_reset("hourly", 0)
    with pytest.raises(QuotaResetError):
        q.due("bogus", 0)
    with pytest.raises(QuotaResetError):
        q.next_reset_in("", 0)
    with pytest.raises(QuotaResetError):
        q.force_reset("monthly", 0)
    with pytest.raises(QuotaResetError):
        q.period_ms("yearly")
