# -*- coding: utf-8 -*-
"""وحدة LUNA — الرتب الترتيبية بالعربية (luna_number_to_ordinal_rank).

يترجم رقمًا من 1 إلى 20 إلى رتبته الترتيبية العربية، حتميًا.

العقد:
- المدى 1 إلى 20 حصرًا بعشرين رتبة في جدول ثابت.
- خارج المدى أو غير عدد صحيح مرفوض برسالة عربية.
- الرتب نصوص عربية بلا محارف تحكم.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا شبكة.
"""

__all__ = ["OrdinalRankError", "ORDINAL_RANKS", "ordinal_rank", "ORDINAL_MAX"]

ORDINAL_MAX = 20

ORDINAL_RANKS = (
    "الأول", "الثاني", "الثالث", "الرابع", "الخامس",
    "السادس", "السابع", "الثامن", "التاسع", "العاشر",
    "الحادي عشر", "الثاني عشر", "الثالث عشر", "الرابع عشر", "الخامس عشر",
    "السادس عشر", "السابع عشر", "الثامن عشر", "التاسع عشر", "العشرون",
)


class OrdinalRankError(ValueError):
    """خطأ الرتب الترتيبية — الرسائل عربية للمستخدم."""


def ordinal_rank(number):
    """يعيد الرتبة الترتيبية العربية للرقم من 1 إلى 20.

    أمثلة:
    - 1 تعطي "الأول"، و11 تعطي "الحادي عشر"، و20 تعطي "العشرون".

    العقد: النتيجة من ORDINAL_RANKS حصرًا؛ وخارج المدى مرفوض.
    """
    if isinstance(number, bool) or not isinstance(number, int):
        raise OrdinalRankError("الرقم يجب أن يكون عددًا صحيحًا")
    if number < 1 or number > ORDINAL_MAX:
        raise OrdinalRankError("الرقم خارج المدى من 1 إلى 20")
    return ORDINAL_RANKS[number - 1]
