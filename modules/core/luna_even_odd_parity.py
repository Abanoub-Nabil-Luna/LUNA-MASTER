# -*- coding: utf-8 -*-
"""وحدة LUNA — زوجية العدد (luna_even_odd_parity).

يصنّف عددًا صحيحًا غير سالب إلى زوجي أو فردي، حتميًا.

العقد:
- وسميان حصرًا: زوجي وفردي.
- الصفر زوجي بقاعدة الرياضيات.
- المدخل عدد صحيح غير سالب؛ والسالب وغير الصحيح مرفوضان
  برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا شبكة.
"""

__all__ = ["ParityError", "PARITY_LABELS", "parity_label"]

PARITY_LABELS = ("زوجي", "فردي")


class ParityError(ValueError):
    """خطأ الزوجية — الرسائل عربية للمستخدم."""


def parity_label(number):
    """يعيد "زوجي" أو "فردي" للعدد غير السالب.

    أمثلة:
    - 0 تعطي "زوجي"، و7 تعطي "فردي"، و100 تعطي "زوجي".

    العقد: النتيجة من الوسمين حصرًا؛ والسالب مرفوض.
    """
    if isinstance(number, bool) or not isinstance(number, int):
        raise ParityError("العدد يجب أن يكون عددًا صحيحًا")
    if number < 0:
        raise ParityError("العدد يجب أن يكون غير سالب")
    if number % 2 == 0:
        return PARITY_LABELS[0]
    return PARITY_LABELS[1]
