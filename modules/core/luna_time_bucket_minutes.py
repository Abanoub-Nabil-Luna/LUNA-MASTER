# -*- coding: utf-8 -*-
"""وحدة LUNA — دلو المدة الزمنية (luna_time_bucket_minutes).

يصنّف مدة بالدقائق إلى وسم مدة عربي ثابت، حتميًا.

العقد:
- الأوسمة الأربعة حصرًا: لحظات وربع ساعة وأقل من ساعة وساعة
  أو أكثر.
- الحدود: أقل من 5 لحظات، أقل من 15 ربع ساعة، أقل من 60 أقل
  من ساعة، وما فوق ساعة أو أكثر.
- المدة عدد صحيح غير سالب؛ وغير ذلك مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا ساعة نظام.
"""

__all__ = ["TimeBucketError", "TIME_BUCKETS", "time_bucket"]

TIME_BUCKETS = ("لحظات", "ربع ساعة", "أقل من ساعة", "ساعة أو أكثر")


class TimeBucketError(ValueError):
    """خطأ دلو المدة — الرسائل عربية للمستخدم."""


def time_bucket(minutes):
    """يعيد وسم المدة العربية لعدد دقائق.

    أمثلة:
    - 3 تعطي "لحظات"، و10 تعطي "ربع ساعة"، و45 تعطي "أقل من
      ساعة"، و90 تعطي "ساعة أو أكثر".

    العقد: النتيجة من الأوسمة الأربعة حصرًا؛ والسالب مرفوض.
    """
    if isinstance(minutes, bool) or not isinstance(minutes, int):
        raise TimeBucketError("المدة يجب أن تكون عددًا صحيحًا")
    if minutes < 0:
        raise TimeBucketError("المدة يجب أن تكون غير سالبة")
    if minutes < 5:
        return TIME_BUCKETS[0]
    if minutes < 15:
        return TIME_BUCKETS[1]
    if minutes < 60:
        return TIME_BUCKETS[2]
    return TIME_BUCKETS[3]
