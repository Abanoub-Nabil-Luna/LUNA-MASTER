# -*- coding: utf-8 -*-
"""وحدة VEIO — طور شحن البطارية (veio_battery_charge_phase).

يصنّف نسبة شحن البطارية إلى طور عربي ثابت، حتميًا.

العقد:
- الأطوار الأربعة حصرًا: منخفض ومتوسط ومرتفع ومكتمل.
- الحدود: حتى 15 منخفضًا، 16-79 متوسطًا، 80-99 مرتفعًا،
  100 مكتملًا.
- خارج المدى أو غير عدد صحيح مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا بطارية فعلية.
"""

__all__ = ["BatteryPhaseError", "BATTERY_PHASES", "battery_charge_phase"]

BATTERY_PHASES = ("منخفض", "متوسط", "مرتفع", "مكتمل")


class BatteryPhaseError(ValueError):
    """خطأ طور الشحن — الرسائل عربية للمستخدم."""


def battery_charge_phase(percent):
    """يعيد طور الشحن العربي لنسبة 0 إلى 100.

    أمثلة:
    - 10 تعطي "منخفض"، و50 تعطي "متوسط"، و90 تعطي "مرتفع"،
      و100 تعطي "مكتمل".

    العقد: النتيجة من الأطوار الأربعة حصرًا؛ وخارج المدى مرفوض.
    """
    if isinstance(percent, bool) or not isinstance(percent, int):
        raise BatteryPhaseError("النسبة يجب أن تكون عددًا صحيحًا")
    if percent < 0 or percent > 100:
        raise BatteryPhaseError("النسبة خارج المدى من 0 إلى 100")
    if percent <= 15:
        return BATTERY_PHASES[0]
    if percent <= 79:
        return BATTERY_PHASES[1]
    if percent <= 99:
        return BATTERY_PHASES[2]
    return BATTERY_PHASES[3]
