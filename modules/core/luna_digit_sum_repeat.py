# -*- coding: utf-8 -*-
"""وحدة LUNA — مجموع الأرقام المتكرر حتى خانة (luna_digit_sum_repeat).

يجمع أرقام العدد ثم يكرر الجمع حتى رقم واحد (الجذر الرقمي) —
أرقام خالصة.

العقد:
- المدخل عدد صحيح غير سالب؛ وغير ذلك مرفوض برسالة عربية.
- الجذر الرقمي: صفر يعطي صفرًا؛ وما فوق يُكرر جمع الأرقام حتى
  خانة واحدة 1..9.
- عدد التكرارات (الخطوات) يعاد معه: صفر خطوات للخانة الواحدة.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["DigitSumError", "digit_sum", "digital_root"]


class DigitSumError(ValueError):
    """خطأ مجموع الأرقام — الرسائل عربية للمستخدم."""


def _require_non_negative_int(value, name: str) -> None:
    """يفرض عددًا صحيحًا غير سالب غير منطقي."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise DigitSumError(name + " يجب أن يكون عددًا صحيحًا")
    if value < 0:
        raise DigitSumError(name + " لا يمكن أن يكون سالبًا")


def digit_sum(value: int) -> int:
    """يجمع أرقام العدد.

    أمثلة:
    - 2026 تعطي 10، و7 تعطي 7، و0 تعطي 0.

    العقد: حتمية كاملة؛ والمدخل غير سالب حصرًا.
    """
    _require_non_negative_int(value, "العدد")
    total = 0
    remaining = value
    while remaining > 0:
        total += remaining % 10
        remaining //= 10
    return total


def digital_root(value: int) -> dict:
    """يعيد الجذر الرقمي وعدد خطوات الجمع.

    أمثلة:
    - 9875 تعطي root=2 وsteps=3 (29 → 11 → 2).

    العقد: الخطوات صفر للخانة الواحدة؛ و0 يعطي root=0 وsteps=0.
    """
    _require_non_negative_int(value, "العدد")
    current = value
    steps = 0
    while current >= 10:
        current = digit_sum(current)
        steps += 1
    return {"root": current, "steps": steps}
