# -*- coding: utf-8 -*-
"""وحدة LUNA — تجميع المدد بالعربية (luna_duration_bucket_ar).

يصنّف المدة بالثواني إلى سلة عربية محددة: ثوانٍ أو دقائق أو ساعات
أو أيام، مع قيمة مقرّبة لأسفل — حتمي وبلا ساعة.

العقد:
- الحدود الحرفية: أقل من 60 "ثوانٍ"، وأقل من 3600 "دقائق"، وأقل
  من 86400 "ساعات"، وما عدا ذلك "أيام".
- القيمة = المقام الصحيح لأسفل داخل السلة (60 ثانية تعطي دقيقة
  واحدة بقيمة 1).
- الثواني عدد صحيح غير سالب؛ وغير ذلك مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import Dict

__all__ = ["DurationBucketError", "BUCKETS", "bucket_for", "describe_duration"]


class DurationBucketError(ValueError):
    """خطأ تجميع المدد — الرسائل عربية للمستخدم."""


BUCKETS = ("ثوانٍ", "دقائق", "ساعات", "أيام")


def _require_seconds(seconds) -> None:
    """يفرض عددًا صحيحًا غير سالب."""
    if isinstance(seconds, bool) or not isinstance(seconds, int):
        raise DurationBucketError("الثواني يجب أن يكون عددًا صحيحًا")
    if seconds < 0:
        raise DurationBucketError("الثواني لا يمكن أن تكون سالبة")


def bucket_for(seconds: int) -> str:
    """يعيد اسم السلة العربية للمدة.

    أمثلة:
    - 59 تعطي "ثوانٍ" و60 تعطي "دقائق" و86400 تعطي "أيام".

    العقد: الحدود حرفية كما في العقد؛ والنتيجة من أسماء السلال
    الأربعة حصرًا.
    """
    _require_seconds(seconds)
    if seconds < 60:
        return "ثوانٍ"
    if seconds < 3600:
        return "دقائق"
    if seconds < 86400:
        return "ساعات"
    return "أيام"


def describe_duration(seconds: int) -> Dict[str, object]:
    """يعيد السلة والقيمة المقرّبة لأسفل داخلها.

    أمثلة:
    - 90 تعطي {"bucket": "دقائق", "value": 1}.

    العقد: القيمة مقام صحيح لأسفل؛ والصفر يعطي قيمة 0 في سلة
    الثواني.
    """
    _require_seconds(seconds)
    name = bucket_for(seconds)
    if seconds < 60:
        value = seconds
    elif seconds < 3600:
        value = seconds // 60
    elif seconds < 86400:
        value = seconds // 3600
    else:
        value = seconds // 86400
    return {"bucket": name, "value": value}
