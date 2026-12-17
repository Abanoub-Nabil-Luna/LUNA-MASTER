# -*- coding: utf-8 -*-
"""وحدة VEIO — وسم حرارة البطارية (veio_battery_temp_label).

يترجم حرارة البطارية المئوية إلى وسم عربي ثابت، حتميًا.

العقد:
- الأوسمة الأربعة حصرًا: متجمد وطبيعي وساخن وخطر.
- الحدود: أقل من صفر متجمدًا، 0-45 طبيعيًا، 46-60 ساخنًا،
  61-80 خطرًا.
- المدى المقبول من -20 إلى 80 حصرًا؛ وخارجه مرفوض برسالة
  عربية.
- offscreen بالكامل: بلا واجهات ولا مستشعر فعلي.
"""

__all__ = ["BatteryTempError", "BATTERY_TEMP_LABELS", "battery_temp_label"]

BATTERY_TEMP_LABELS = ("متجمد", "طبيعي", "ساخن", "خطر")


class BatteryTempError(ValueError):
    """خطأ وسم الحرارة — الرسائل عربية للمستخدم."""


def battery_temp_label(celsius):
    """يعيد وسم الحرارة العربية لدرجة مئوية.

    أمثلة:
    - -5 تعطي "متجمد"، و30 تعطي "طبيعي"، و50 تعطي "ساخن"،
      و70 تعطي "خطر".

    العقد: النتيجة من الأوسمة الأربعة حصرًا؛ وخارج المدى مرفوض.
    """
    if isinstance(celsius, bool) or not isinstance(celsius, int):
        raise BatteryTempError("الحرارة يجب أن تكون عددًا صحيحًا")
    if celsius < -20 or celsius > 80:
        raise BatteryTempError("الحرارة خارج المدى من -20 إلى 80")
    if celsius < 0:
        return BATTERY_TEMP_LABELS[0]
    if celsius <= 45:
        return BATTERY_TEMP_LABELS[1]
    if celsius <= 60:
        return BATTERY_TEMP_LABELS[2]
    return BATTERY_TEMP_LABELS[3]
