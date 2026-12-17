# -*- coding: utf-8 -*-
"""وحدة LUNA — أسماء الشهور الهجرية (luna_hijri_month_names).

يعيد اسم الشهر الهجري من رقمه 1 إلى 12 من جدول ثابت، حتميًا.

العقد:
- اثنا عشر اسمًا حصرًا بترتيبها المعروف.
- خارج المدى أو غير عدد صحيح مرفوض برسالة عربية.
- الأسماء نصوص عربية بلا محارف تحكم.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا تقويم فعلي.
"""

__all__ = ["HijriMonthError", "HIJRI_MONTHS", "hijri_month_name", "HIJRI_MONTHS_COUNT"]

HIJRI_MONTHS_COUNT = 12

HIJRI_MONTHS = (
    "محرم", "صفر", "ربيع الأول", "ربيع الآخر",
    "جمادى الأولى", "جمادى الآخرة", "رجب", "شعبان",
    "رمضان", "شوال", "ذو القعدة", "ذو الحجة",
)


class HijriMonthError(ValueError):
    """خطأ اسم الشهر الهجري — الرسائل عربية للمستخدم."""


def hijri_month_name(month):
    """يعيد اسم الشهر الهجري للرقم من 1 إلى 12.

    أمثلة:
    - 1 تعطي "محرم"، و9 تعطي "رمضان"، و12 تعطي "ذو الحجة".

    العقد: النتيجة من HIJRI_MONTHS حصرًا؛ وخارج المدى مرفوض.
    """
    if isinstance(month, bool) or not isinstance(month, int):
        raise HijriMonthError("رقم الشهر يجب أن يكون عددًا صحيحًا")
    if month < 1 or month > HIJRI_MONTHS_COUNT:
        raise HijriMonthError("رقم الشهر خارج المدى من 1 إلى 12")
    return HIJRI_MONTHS[month - 1]
