# -*- coding: utf-8 -*-
"""وحدة VEIO — رصيد محاولات الإعادة (veio_retry_budget_remaining).

يحسب محاولات الإعادة المتبقية من ميزانية صريحة بعد استهلاك معلوم —
أرقام خالصة بلا ساعة.

العقد:
- الميزانية عدد صحيح موجب؛ والمستهلك عدد صحيح غير سالب.
- المتبقي = الميزانية ناقص المستهلك مصححًا إلى صفر (لا سالب)؛
  والقرار exhausted عند صفر.
- القرار بالمفاتيح: remaining وexhausted.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا ساعة.
"""

__all__ = ["RetryBudgetError", "retry_budget_remaining"]


class RetryBudgetError(ValueError):
    """خطأ رصيد الإعادة — الرسائل عربية للمستخدم."""


def _require_int(value, name: str) -> None:
    """يفرض عددًا صحيحًا غير منطقي."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise RetryBudgetError(name + " يجب أن يكون عددًا صحيحًا")


def retry_budget_remaining(budget: int, consumed: int) -> dict:
    """يحسب رصيد محاولات الإعادة من ميزانية صريحة.

    أمثلة:
    - (5, 2) تعطي remaining=3 مع exhausted=False، و(3, 5) تعطي
      remaining=0 مع exhausted=True.

    العقد: الرصيد لا يُسالب أبدًا؛ والقرار حتمي بالمفتاحين.
    """
    _require_int(budget, "الميزانية")
    _require_int(consumed, "المستهلك")
    if budget <= 0:
        raise RetryBudgetError("الميزانية يجب أن تكون موجبة")
    if consumed < 0:
        raise RetryBudgetError("المستهلك لا يمكن أن يكون سالبًا")
    remaining = max(0, budget - consumed)
    return {"remaining": remaining, "exhausted": remaining == 0}
