# -*- coding: utf-8 -*-
"""وحدة LUNA — دلو «منذ متى» (luna_time_ago_bucket).

يصنّف الزمن المنقضي بالثواني إلى وسم عربي ثابت، حتميًا.

العقد:
- الأوسمة الأربعة حصرًا: الآن ودقائق مضت وساعات مضت وأيام
  مضت.
- الحدود: أقل من 60 الآن، أقل من 3600 دقائق، أقل من 86400
  ساعات، وما فوق أيام.
- الزمن عدد صحيح غير سالب؛ وغير ذلك مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا ساعة نظام.
"""

__all__ = ["TimeAgoError", "TIME_AGO_BUCKETS", "time_ago_bucket"]

TIME_AGO_BUCKETS = ("الآن", "دقائق مضت", "ساعات مضت", "أيام مضت")


class TimeAgoError(ValueError):
    """خطأ دلو الزمن — الرسائل عربية للمستخدم."""


def time_ago_bucket(seconds_ago):
    """يعيد وسم الزمن المنقضي لعدد ثوانٍ.

    أمثلة:
    - 30 تعطي "الآن"، و600 تعطي "دقائق مضت"، و7200 تعطي
      "ساعات مضت"، و172800 تعطي "أيام مضت".

    العقد: النتيجة من الأوسمة الأربعة حصرًا؛ والسالب مرفوض.
    """
    if isinstance(seconds_ago, bool) or not isinstance(seconds_ago, int):
        raise TimeAgoError("الزمن يجب أن يكون عددًا صحيحًا")
    if seconds_ago < 0:
        raise TimeAgoError("الزمن يجب أن يكون غير سالب")
    if seconds_ago < 60:
        return TIME_AGO_BUCKETS[0]
    if seconds_ago < 3600:
        return TIME_AGO_BUCKETS[1]
    if seconds_ago < 86400:
        return TIME_AGO_BUCKETS[2]
    return TIME_AGO_BUCKETS[3]
