# -*- coding: utf-8 -*-
"""سياسة مزامنة محدودة بالبطارية — النظام #21 (محلي فقط).

قرار مزامنة بناءً على: مستوى البطارية، شحن جارٍ، وضع
توفير الطاقة، وحجم الدفعة. قواعد آمنة بلا شبكة.
"""

from __future__ import annotations

from typing import Any, Dict

LOW_BATTERY_PCT = 20
SAVER_BLOCK = True
MAX_BATCH_ON_BATTERY = 50
MAX_BATCH_CHARGING = 500


class BatteryPolicyError(ValueError):
    """خطأ تحقق في مدخلات سياسة البطارية."""


def sync_decision(battery_pct: Any, charging: Any, saver_mode: Any,
                  batch_size: int) -> Dict[str, Any]:
    """قرار المزامنة: مسموح/مؤجل/مرفوض مع سبب عربي.

    - وضع توفير الطاقة + سياسة الحجب → رفض.
    - بطارية أقل من 20% وغير شاحن → تأجيل.
    - حجم دفعة حسب الحالة: 50 على البطارية، 500 أثناء الشحن.
    """
    try:
        pct = int(battery_pct)
    except (TypeError, ValueError):
        raise BatteryPolicyError("نسبة بطارية غير رقمية")
    if pct < 0 or pct > 100:
        raise BatteryPolicyError("نسبة بطارية خارج 0..100")
    if not isinstance(batch_size, int) or batch_size < 1:
        raise BatteryPolicyError("حجم دفعة غير صالح")
    is_charging = bool(charging)
    is_saver = bool(saver_mode)

    if is_saver and SAVER_BLOCK:
        return {"allowed": False, "deferred": False,
                "reason": "وضع توفير الطاقة يعطل المزامنة"}
    if pct < LOW_BATTERY_PCT and not is_charging:
        return {"allowed": False, "deferred": True,
                "reason": "بطارية منخفضة: تُؤجل المزامنة حتى الشحن"}
    cap = MAX_BATCH_CHARGING if is_charging else MAX_BATCH_ON_BATTERY
    if batch_size > cap:
        return {"allowed": False, "deferred": True,
                "reason": "الدفعة أكبر من الحد المسموح (" + str(cap) + ")"}
    return {"allowed": True, "deferred": False,
            "reason": "مسموح", "batch_cap": cap}


def batch_cap(battery_pct: int, charging: bool) -> int:
    """حد الدفعة الأقصى للحالة الحالية."""
    d = sync_decision(battery_pct, charging, False, 1)
    return d.get("batch_cap", 0)


def should_skip_reports(battery_pct: int, charging: bool) -> bool:
    """هل نؤجل تقارير التشخيص غير العاجلة؟ (بطارية منخفضة وغير شاحن)."""
    if battery_pct < 0 or battery_pct > 100:
        raise BatteryPolicyError("نسبة بطارية خارج 0..100")
    return battery_pct < LOW_BATTERY_PCT and not charging
