# -*- coding: utf-8 -*-
"""وحدة VEIO — سماح الدفعة في الخنق (veio_throttle_burst_allowance).

يحسب حجم الدفعة المسموح إرسالها من رصيد نافذة صريح، بسقف دفعة
ثابت — أرقام خالصة بلا ساعة.

العقد:
- المسموح = أصغر (الرصيد المتبقي، سقف الدفعة)؛ والرصيد السالب
  يعامل صفرًا.
- القرار بالمفاتيح: allowed_size وremaining_after وburst_capped
  (هل السقف هو المقيد لا الرصيد).
- الرصيد عدد صحيح غير سالب والسقف موجب؛ وغير ذلك مرفوض برسالة
  عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا ساعة.
"""

__all__ = ["BurstAllowanceError", "burst_allowance"]


class BurstAllowanceError(ValueError):
    """خطأ سماح الدفعة — الرسائل عربية للمستخدم."""


def _require_int(value, name: str) -> None:
    """يفرض عددًا صحيحًا غير منطقي."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise BurstAllowanceError(name + " يجب أن يكون عددًا صحيحًا")


def burst_allowance(remaining: int, burst_cap: int) -> dict:
    """يحسب حجم الدفعة المسموح من رصيد صريح وسقف ثابت.

    أمثلة:
    - (10, 3) تعطي allowed_size=3 مع burst_capped=True، و(2, 5)
      تعطي allowed_size=2 مع burst_capped=False.

    العقد: الصفر رصيد يعني دفعة صفرية؛ والقرار حتمي بالمفاتيح
    الثلاثة.
    """
    _require_int(remaining, "الرصيد")
    _require_int(burst_cap, "سقف الدفعة")
    if remaining < 0:
        raise BurstAllowanceError("الرصيد لا يمكن أن يكون سالبًا")
    if burst_cap <= 0:
        raise BurstAllowanceError("سقف الدفعة يجب أن يكون موجبًا")
    effective_remaining = max(0, remaining)
    allowed = min(effective_remaining, burst_cap)
    return {
        "allowed_size": allowed,
        "remaining_after": effective_remaining - allowed,
        "burst_capped": effective_remaining > burst_cap,
    }
