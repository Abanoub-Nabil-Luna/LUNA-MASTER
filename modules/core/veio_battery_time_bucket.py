# -*- coding: utf-8 -*-
"""وحدة VEIO — دلو وقت البطارية (veio_battery_time_bucket).

يترجم الدقائق المتبقية للبطارية إلى وسم مدة عربي ثابت، حتميًا.

العقد:
- الأوسمة الثلاثة حصرًا: قريب من النفاد وأقل من ساعة وساعة
  أو أكثر.
- الحدود: أقل من 10 قريبًا من النفاد، وأقل من 60 أقل من ساعة،
  وما فوق ساعة أو أكثر.
- المدة عدد صحيح غير سالب؛ وغير ذلك مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا بطارية فعلية.
"""

__all__ = ["BatteryTimeError", "BATTERY_TIME_LABELS", "battery_time_bucket"]

BATTERY_TIME_LABELS = ("قريب من النفاد", "أقل من ساعة", "ساعة أو أكثر")


class BatteryTimeError(ValueError):
    """خطأ دلو البطارية — الرسائل عربية للمستخدم."""


def battery_time_bucket(minutes_left):
    """يعيد وسم المدة العربية للدقائق المتبقية.

    أمثلة:
    - 5 تعطي "قريب من النفاد"، و30 تعطي "أقل من ساعة"، و
      90 تعطي "ساعة أو أكثر".

    العقد: النتيجة من الأوسمة الثلاثة حصرًا؛ والسالب مرفوض.
    """
    if isinstance(minutes_left, bool) or not isinstance(minutes_left, int):
        raise BatteryTimeError("المدة يجب أن تكون عددًا صحيحًا")
    if minutes_left < 0:
        raise BatteryTimeError("المدة يجب أن تكون غير سالبة")
    if minutes_left < 10:
        return BATTERY_TIME_LABELS[0]
    if minutes_left < 60:
        return BATTERY_TIME_LABELS[1]
    return BATTERY_TIME_LABELS[2]
