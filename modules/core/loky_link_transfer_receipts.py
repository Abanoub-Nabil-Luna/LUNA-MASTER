# -*- coding: utf-8 -*-
"""إيصالات نقل محلية — النظام #21 (محلي فقط).

إيصال نقل مرفق: معرف، حالة، حجم مؤكد، بصمة، وطابع.
تحقق صارم وقرارات إعادة محاولة عربية. بلا شبكة.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

STATES = ("pending", "transferring", "delivered", "failed", "cancelled")


class ReceiptError(ValueError):
    """خطأ تحقق في إيصال النقل."""


def new_receipt(receipt_id: str, att_name: str, total_bytes: int, ts: int) -> Dict[str, Any]:
    """إنشاء إيصال جديد بحالة pending وتحقق كامل."""
    if not receipt_id or len(receipt_id) > 64:
        raise ReceiptError("معرّف إيصال غير صالح")
    if not att_name or len(att_name) > 120:
        raise ReceiptError("اسم مرفق غير صالح")
    if not isinstance(total_bytes, int) or total_bytes <= 0:
        raise ReceiptError("حجم غير صالح")
    return {
        "id": receipt_id,
        "name": att_name,
        "total_bytes": total_bytes,
        "confirmed_bytes": 0,
        "state": "pending",
        "ts": int(ts),
        "fingerprint": "",
    }


def set_fingerprint(receipt: Dict[str, Any], fp: str) -> bool:
    """بصمة سداسية 64 فقط."""
    s = (fp or "").strip().lower()
    if len(s) != 64 or any(c not in "0123456789abcdef" for c in s):
        return False
    receipt["fingerprint"] = s
    return True


def confirm_progress(receipt: Dict[str, Any], confirmed_bytes: int) -> int:
    """تأكيد بايتات منقولة: للأمام فقط حتى الإجمالي.

    عند الاكتمال تتغير الحالة إلى delivered تلقائيًا.
    """
    if receipt["state"] in ("delivered", "cancelled"):
        raise ReceiptError("الإيصال مغلق")
    if not isinstance(confirmed_bytes, int) or confirmed_bytes < 0:
        raise ReceiptError("قيمة تأكيد غير صالحة")
    if confirmed_bytes > receipt["total_bytes"]:
        raise ReceiptError("تأكيد أكبر من الإجمالي")
    if confirmed_bytes < receipt["confirmed_bytes"]:
        raise ReceiptError("التأكيد لا يتراجع")
    receipt["confirmed_bytes"] = confirmed_bytes
    if confirmed_bytes == receipt["total_bytes"]:
        receipt["state"] = "delivered"
    elif receipt["state"] == "pending":
        receipt["state"] = "transferring"
    return receipt["confirmed_bytes"]


def fail(receipt: Dict[str, Any], reason: str) -> str:
    """تعليم فشل بسبب عربي قصير."""
    if receipt["state"] in ("delivered",):
        raise ReceiptError("لا يمكن فشل إيصال مكتمل")
    receipt["state"] = "failed"
    receipt["fail_reason"] = (reason or "سبب غير معروف")[:80]
    return receipt["fail_reason"]


def retry_advice(receipt: Dict[str, Any]) -> str:
    """نصيحة عربية حسب الحالة."""
    s = receipt["state"]
    if s == "delivered":
        return "تم النقل: لا حاجة لإعادة"
    if s == "cancelled":
        return "أُلغي النقل: أنشئ إيصالًا جديدًا"
    if s == "failed":
        done = receipt["confirmed_bytes"]
        if done > 0:
            return "أعد من نقطة التوقف عند " + str(done) + " بايت"
        return "أعد المحاولة من البداية"
    return "النقل جارٍ أو منتظر: انتظر"
