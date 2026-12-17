# -*- coding: utf-8 -*-
"""وحدة VEIO — وسم أيقونة الصوت (veio_volume_icon_for_level).

يترجم مستوى الصوت 0 إلى 100 إلى وسم أيقونة عربي ثابت، حتميًا.

العقد:
- الأوسمة الأربعة حصرًا: صامت ومنخفض ومتوسط وعالٍ.
- الحدود: صفر صامتًا، 1-33 منخفضًا، 34-66 متوسطًا، 67-100
  عالٍ.
- خارج المدى أو غير عدد صحيح مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا صوت فعلي.
"""

__all__ = ["VolumeIconError", "VOLUME_ICONS", "volume_icon_for_level"]

VOLUME_ICONS = ("صامت", "منخفض", "متوسط", "عالٍ")


class VolumeIconError(ValueError):
    """خطأ وسم الصوت — الرسائل عربية للمستخدم."""


def volume_icon_for_level(level):
    """يعيد وسم الأيقونة العربي لمستوى الصوت من 0 إلى 100.

    أمثلة:
    - 0 تعطي "صامت"، و20 تعطي "منخفض"، و50 تعطي "متوسط"،
      و90 تعطي "عالٍ".

    العقد: النتيجة من الأوسمة الأربعة حصرًا؛ وخارج المدى مرفوض.
    """
    if isinstance(level, bool) or not isinstance(level, int):
        raise VolumeIconError("المستوى يجب أن يكون عددًا صحيحًا")
    if level < 0 or level > 100:
        raise VolumeIconError("المستوى خارج المدى من 0 إلى 100")
    if level == 0:
        return VOLUME_ICONS[0]
    if level <= 33:
        return VOLUME_ICONS[1]
    if level <= 66:
        return VOLUME_ICONS[2]
    return VOLUME_ICONS[3]
