# -*- coding: utf-8 -*-
"""وحدة VEIO — مستوى تحذير الصوت (veio_volume_warning_level).

يترجم نسبة مستوى الصوت إلى مستوى تحذير عربي ثابت، حتميًا.

العقد:
- المستويات الثلاثة حصرًا: طبيعي ومرتفع وخطر على السمع.
- الحدود: أقل من 50 طبيعيًا، أقل من 80 مرتفعًا، وما فوق
  خطرًا على السمع.
- خارج المدى أو غير عدد صحيح مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا صوت فعلي.
"""

__all__ = ["VolumeWarningError", "VOLUME_WARNING_LEVELS", "volume_warning_level"]

VOLUME_WARNING_LEVELS = ("طبيعي", "مرتفع", "خطر على السمع")


class VolumeWarningError(ValueError):
    """خطأ مستوى التحذير — الرسائل عربية للمستخدم."""


def volume_warning_level(percent):
    """يعيد مستوى التحذير لنسبة صوت من 0 إلى 100.

    أمثلة:
    - 30 تعطي "طبيعي"، و60 تعطي "مرتفع"، و95 تعطي "خطر على
      السمع".

    العقد: النتيجة من المستويات الثلاثة حصرًا؛ وخارج المدى مرفوض.
    """
    if isinstance(percent, bool) or not isinstance(percent, int):
        raise VolumeWarningError("النسبة يجب أن تكون عددًا صحيحًا")
    if percent < 0 or percent > 100:
        raise VolumeWarningError("النسبة خارج المدى من 0 إلى 100")
    if percent < 50:
        return VOLUME_WARNING_LEVELS[0]
    if percent < 80:
        return VOLUME_WARNING_LEVELS[1]
    return VOLUME_WARNING_LEVELS[2]
