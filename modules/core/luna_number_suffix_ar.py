# -*- coding: utf-8 -*-
"""وحدة LUNA — الأرقام الترتيبية العربية (luna_number_suffix_ar).

جدول حتمي للأرقام الترتيبية العربية من الأول إلى الثاني عشر، مع فحص
الدعم قبل الطلب — بلا توليد صرفي ولا ساعة.

العقد:
- المدعوم 1..12 فقط حرفيًا من الجدول؛ وما خارجه مرفوض برسالة تذكر
  النطاق.
- الاسم يطابق الجدول حرفيًا في كل استدعاء.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import Dict

__all__ = ["OrdinalError", "ORDINALS_AR", "ordinal_ar", "is_supported_ordinal"]


class OrdinalError(ValueError):
    """خطأ الأرقام الترتيبية — الرسائل عربية للمستخدم."""


ORDINALS_AR: Dict[int, str] = {
    1: "الأول",
    2: "الثاني",
    3: "الثالث",
    4: "الرابع",
    5: "الخامس",
    6: "السادس",
    7: "السابع",
    8: "الثامن",
    9: "التاسع",
    10: "العاشر",
    11: "الحادي عشر",
    12: "الثاني عشر",
}


def _require_number(number) -> None:
    """يفرض عددًا صحيحًا دون منطقية."""
    if not isinstance(number, int) or isinstance(number, bool):
        raise OrdinalError("الرقم يجب أن يكون عددًا صحيحًا")


def is_supported_ordinal(number: int) -> bool:
    """يفحص أن الرقم ضمن الجدول المدعوم.

    العقد: النتيجة True تعني أن ordinal_ar سينجح لنفس الرقم.
    """
    _require_number(number)
    return number in ORDINALS_AR


def ordinal_ar(number: int) -> str:
    """يعيد الاسم الترتيبي العربي من الجدول.

    أمثلة:
    - 1 تعطي "الأول" و11 تعطي "الحادي عشر".

    العقد: خارج 1..12 يُرفض الطلب برسالة عربية واضحة.
    """
    _require_number(number)
    if number not in ORDINALS_AR:
        raise OrdinalError("الرقم الترتيبي خارج النطاق المدعوم 1..12، ووصل: " + str(number))
    return ORDINALS_AR[number]
