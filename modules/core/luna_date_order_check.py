# -*- coding: utf-8 -*-
"""وحدة LUNA — فحص ترتيب تاريخين (luna_date_order_check).

يتحقق أن تاريخًا ميلاديًا لا يتأخر عن آخر، حتميًا.

العقد:
- المقارنة بالسنة ثم الشهر ثم اليوم؛ والتساوي مقبول.
- الشهر 1 إلى 12 واليوم 1 إلى 31 حصرًا لكل تاريخ.
- المدخلات أعداد صحيحة حصرًا؛ وغير ذلك مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا تقويم فعلي.
"""

__all__ = ["DateOrderError", "date_not_later"]


class DateOrderError(ValueError):
    """خطأ فحص الترتيب — الرسائل عربية للمستخدم."""


def _require_ymd(year, month, day):
    for name, num in (("السنة", year), ("الشهر", month), ("اليوم", day)):
        if isinstance(num, bool) or not isinstance(num, int):
            raise DateOrderError(name + " يجب أن يكون عددًا صحيحًا")
    if month < 1 or month > 12:
        raise DateOrderError("الشهر خارج المدى من 1 إلى 12")
    if day < 1 or day > 31:
        raise DateOrderError("اليوم خارج المدى من 1 إلى 31")


def date_not_later(y1, m1, d1, y2, m2, d2):
    """يعيد true إن كان التاريخ الأول لا يتأخر عن الثاني.

    أمثلة:
    - (2024, 1, 1) و(2024, 12, 31) تعطي true.
    - (2025, 1, 1) و(2024, 12, 31) تعطي false.

    العقد: التساوي مقبول؛ والتواريخ غير الصالحة مرفوضة.
    """
    _require_ymd(y1, m1, d1)
    _require_ymd(y2, m2, d2)
    return (y1, m1, d1) <= (y2, m2, d2)
