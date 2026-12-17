# -*- coding: utf-8 -*-
"""اختبارات حصص المرفقات (pytest)."""

import pytest

from modules.core.loky_link_attach_quota import AttachmentQuotaGate


def test_allow_then_deny_on_file_cap():
    gate = AttachmentQuotaGate(daily_files=2, daily_bytes=1024 * 1024)
    ok1, _ = gate.decide("dev1", 100, "2026-02-10")
    ok2, _ = gate.decide("dev1", 100, "2026-02-10")
    ok3, reason = gate.decide("dev1", 100, "2026-02-10")
    assert ok1 and ok2
    assert not ok3
    assert "عدد الملفات" in reason


def test_deny_on_byte_cap():
    gate = AttachmentQuotaGate(daily_files=10, daily_bytes=500)
    ok1, _ = gate.decide("dev1", 400, "2026-02-10")
    ok2, reason = gate.decide("dev1", 200, "2026-02-10")
    assert ok1
    assert not ok2
    assert "حصة الحجم" in reason
    # الحالة لم تتغير عند الرفض
    assert gate.usage("dev1", "2026-02-10") == (1, 400)


def test_file_larger_than_full_day_quota():
    gate = AttachmentQuotaGate(daily_files=10, daily_bytes=100)
    ok, reason = gate.decide("dev1", 150, "2026-02-10")
    assert not ok
    assert "أكبر من حصة" in reason


def test_daily_roll_resets():
    gate = AttachmentQuotaGate(daily_files=1, daily_bytes=1024 * 1024)
    ok1, _ = gate.decide("dev1", 10, "2026-02-10")
    ok2, _ = gate.decide("dev1", 10, "2026-02-10")
    ok3, _ = gate.decide("dev1", 10, "2026-02-11")
    assert ok1 and not ok2 and ok3


def test_invalid_inputs():
    gate = AttachmentQuotaGate()
    ok1, _ = gate.decide("", 10, "2026-02-10")
    ok2, _ = gate.decide("dev1", 0, "2026-02-10")
    ok3, _ = gate.decide("dev1", -5, "2026-02-10")
    assert not ok1 and not ok2 and not ok3


def test_devices_independent():
    gate = AttachmentQuotaGate(daily_files=1, daily_bytes=1024 * 1024)
    ok1, _ = gate.decide("dev1", 10, "d")
    ok2, _ = gate.decide("dev2", 10, "d")
    assert ok1 and ok2


def test_bad_limits_rejected():
    with pytest.raises(ValueError):
        AttachmentQuotaGate(daily_files=0)
    with pytest.raises(ValueError):
        AttachmentQuotaGate(daily_bytes=-1)


def test_reset_device():
    gate = AttachmentQuotaGate(daily_files=1, daily_bytes=1024)
    gate.decide("dev1", 10, "d")
    assert gate.reset_device("dev1") is True
    assert gate.reset_device("dev1") is False
    ok, _ = gate.decide("dev1", 10, "d")
    assert ok
