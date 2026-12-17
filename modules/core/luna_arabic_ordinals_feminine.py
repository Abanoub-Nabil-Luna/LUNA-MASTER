# -*- coding: utf-8 -*-
"""وحدة LUNA — الرتب الترتيبية المؤنثة (luna_arabic_ordinals_feminine).

يعيد الرتبة الترتيبية المؤنثة للرقم من 1 إلى 10 من جدول ثابت،
حتميًا.

العقد:
- عشر رتب حصرًا من "الأولى" إلى "العاشرة".
- خارج المدى أو غير عدد صحيح مرفوض برسالة عربية.
- الرتب نصوص عربية فريدة بلا محارف تحكم.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا شبكة.
"""

__all__ = ["FeminineOrdinalError", "FEMININE_ORDINALS", "feminine_ordinal", "FEMININE_MAX"]

FEMININE_MAX = 10

FEMININE_ORDINALS = (
    "الأولى", "الثانية", "الثالثة", "الرابعة", "الخامسة",
    "السادسة", "السابعة", "الثامنة", "التاسعة", "العاشرة",
)


class FeminineOrdinalError(ValueError):
    """خطأ الرتب المؤنثة — الرسائل عربية للمستخدم."""


def feminine_ordinal(number):
    """يعيد الرتبة المؤنثة للرقم من 1 إلى 10.

    أمثلة:
    - 1 تعطي "الأولى"، و10 تعطي "العاشرة".

    العقد: النتيجة من FEMININE_ORDINALS حصرًا؛ وخارج المدى مرفوض.
    """
    if isinstance(number, bool) or not isinstance(number, int):
        raise FeminineOrdinalError("الرقم يجب أن يكون عددًا صحيحًا")
    if number < 1 or number > FEMININE_MAX:
        raise FeminineOrdinalError("الرقم خارج المدى من 1 إلى 10")
    return FEMININE_ORDINALS[number - 1]
