# -*- coding: utf-8 -*-
"""وحدة LUNA — مدقق النطاق العددي (luna_number_range_validator).

يفحص وقوع عدد داخل مجال شامل الحدين، ويعيد قرارًا مفصلًا —
أرقام خالصة.

العقد:
- المجال: قاع وسقف عددان حقيقيان غير منطقيين والقاع ≤ السقف؛
  وغير ذلك مرفوض برسالة عربية.
- الانتماء شامل الحدين: القاع والسقف نفسهما داخل المجال.
- القرار بالمفاتيح: value وwithin وdistance_to_bounds (زوج
  المسافتين إلى القاع والسقف).
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["RangeValidatorError", "range_verdict"]


class RangeValidatorError(ValueError):
    """خطأ مدقق النطاق — الرسائل عربية للمستخدم."""


def _require_number(value, name: str) -> None:
    """يفرض عددًا حقيقيًا غير منطقي."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise RangeValidatorError(name + " يجب أن يكون عددًا، ووصل: " + type(value).__name__)


def range_verdict(value, minimum, maximum) -> dict:
    """يصدر قرار انتماء عدد إلى مجال شامل الحدين.

    أمثلة:
    - (5, 1, 10) تعطي within=True و(0, 1, 10) تعطي within=False
      وdistance_to_bounds=(1, 10).

    العقد: الحساب على القيم الخام دون تقييد القيمة للمجال.
    """
    _require_number(value, "القيمة")
    _require_number(minimum, "القاع")
    _require_number(maximum, "السقف")
    if minimum > maximum:
        raise RangeValidatorError(
            "القاع يجب ألا يتجاوز السقف، ووصل: " + str(minimum) + " > " + str(maximum)
        )
    within = minimum <= value <= maximum
    return {
        "value": value,
        "within": within,
        "distance_to_bounds": (value - minimum, maximum - value),
    }
