# -*- coding: utf-8 -*-
"""اختبارات دفتر الحصة — pytest محلي خالص."""

import pytest

from modules.core.loky_link_quota_ledger import QuotaLedger, QuotaLedgerError

DAY = 86_400
NOW = 1_000_000


def test_basic_limit():
    led = QuotaLedger({"upload": 3})
    ok1, n1 = led.record("upload", NOW)
    ok2, n2 = led.record("upload", NOW + 1)
    ok3, n3 = led.record("upload", NOW + 2)
    assert (ok1, ok2, ok3) == (True, True, True)
    assert n3 == 3
    ok4, n4 = led.record("upload", NOW + 3)
    assert ok4 is False
    assert n4 == 3  # لم يزيد


def test_window_slides():
    led = QuotaLedger({"sync": 2})
    led.record("sync", NOW - 8 * DAY)   # خارج الأسبوع
    ok1, _ = led.record("sync", NOW - DAY)
    ok2, _ = led.record("sync", NOW - DAY + 1)
    ok3, _ = led.record("sync", NOW)
    assert (ok1, ok2) == (True, True)
    assert ok3 is False
    # بعد مرور أسبوع عن أول حدث: يتحرر مقعد
    ok4, _ = led.record("sync", NOW - DAY + 1 + 7 * DAY)
    assert ok4 is True


def test_unknown_operations():
    led = QuotaLedger({"upload": 5})
    with pytest.raises(QuotaLedgerError):
        led.record("hack", NOW)
    with pytest.raises(QuotaLedgerError):
        QuotaLedger({"hack": 5})
    with pytest.raises(QuotaLedgerError):
        QuotaLedger({"upload": -1})


def test_unlimited_and_summary():
    led = QuotaLedger({"export": 1})  # sync/upload بلا حد
    u = led.usage("upload", NOW)
    assert u["limit"] is None and u["remaining"] is None
    led.record("upload", NOW)
    u2 = led.usage("upload", NOW + 1)
    assert u2["used"] == 1
    s = led.summary(NOW)
    assert any("الرفع: 1 من بلا حد" in line for line in s)
    assert any("المزامنة: 0 من بلا حد" in line for line in s)
    assert any("التصدير: 0 من 1" in line for line in s)
