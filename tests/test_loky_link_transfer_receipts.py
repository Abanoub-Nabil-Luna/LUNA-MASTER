# -*- coding: utf-8 -*-
"""اختبارات إيصالات النقل — pytest محلي خالص."""

import pytest

from modules.core.loky_link_transfer_receipts import (
    ReceiptError,
    confirm_progress,
    fail,
    new_receipt,
    retry_advice,
    set_fingerprint,
)


def test_new_receipt_validation():
    r = new_receipt("r1", "صورة.png", 1000, 100)
    assert r["state"] == "pending"
    assert r["confirmed_bytes"] == 0
    with pytest.raises(ReceiptError):
        new_receipt("", "x.png", 10, 1)
    with pytest.raises(ReceiptError):
        new_receipt("r2", "", 10, 1)
    with pytest.raises(ReceiptError):
        new_receipt("r3", "x.png", 0, 1)
    with pytest.raises(ReceiptError):
        new_receipt("r4", "x.png", -5, 1)


def test_fingerprint_strict():
    r = new_receipt("r1", "a.jpg", 10, 1)
    assert set_fingerprint(r, "A" * 64) is True   # تُنظف لصغيرة
    assert set_fingerprint(r, "xyz") is False
    assert set_fingerprint(r, "g" * 64) is False  # غير سداسية
    assert set_fingerprint(r, "") is False


def test_progress_forward_only():
    r = new_receipt("r1", "a.jpg", 1000, 1)
    assert confirm_progress(r, 400) == 400
    assert r["state"] == "transferring"
    with pytest.raises(ReceiptError):
        confirm_progress(r, 300)  # تراجع
    with pytest.raises(ReceiptError):
        confirm_progress(r, 1001)  # فوق الإجمالي
    assert confirm_progress(r, 1000) == 1000
    assert r["state"] == "delivered"
    with pytest.raises(ReceiptError):
        confirm_progress(r, 1000)  # مغلق


def test_fail_and_advice():
    r = new_receipt("r1", "a.jpg", 1000, 1)
    assert fail(r, "انقطاع محلي") == "انقطاع محلي"
    assert r["state"] == "failed"
    assert "من نقطة التوقف" not in retry_advice(r)
    r2 = new_receipt("r2", "b.jpg", 1000, 1)
    confirm_progress(r2, 250)
    fail(r2, "خطأ")
    assert "250" in retry_advice(r2)
    r3 = new_receipt("r3", "c.jpg", 1000, 1)
    confirm_progress(r3, 1000)
    with pytest.raises(ReceiptError):
        fail(r3, "لا")
    assert "لا حاجة" in retry_advice(r3)
    assert "أعد المحاولة من البداية" in retry_advice(new_receipt("r4", "d.jpg", 1, 1))
