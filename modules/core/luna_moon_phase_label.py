# -*- coding: utf-8 -*-
"""وحدة LUNA — وسم طور القمر (luna_moon_phase_label).

يعيد اسم الطور القمري من رقمه من صفر إلى سبعة من جدول ثابت،
حتميًا.

العقد:
- ثمانية أطوار حصرًا بترتيبها المعروف من المحاق إلى الهلال
  المتناقص.
- خارج المدى أو غير عدد صحيح مرفوض برسالة عربية.
- الأسماء نصوص عربية بلا محارف تحكم.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا فلك فعلي.
"""

__all__ = ["MoonPhaseError", "MOON_PHASES", "moon_phase_label", "MOON_PHASES_COUNT"]

MOON_PHASES_COUNT = 8

MOON_PHASES = (
    "محاق", "هلال متزايد", "تربيع أول", "أحدب متزايد",
    "بدر", "أحدب متناقص", "تربيع أخير", "هلال متناقص",
)


class MoonPhaseError(ValueError):
    """خطأ وسم الطور القمري — الرسائل عربية للمستخدم."""


def moon_phase_label(phase):
    """يعيد اسم الطور القمري للرقم من صفر إلى سبعة.

    أمثلة:
    - 0 تعطي "محاق"، و4 تعطي "بدر"، و7 تعطي "هلال متناقص".

    العقد: النتيجة من MOON_PHASES حصرًا؛ وخارج المدى مرفوض.
    """
    if isinstance(phase, bool) or not isinstance(phase, int):
        raise MoonPhaseError("الطور يجب أن يكون عددًا صحيحًا")
    if phase < 0 or phase >= MOON_PHASES_COUNT:
        raise MoonPhaseError("الطور خارج المدى من صفر إلى سبعة")
    return MOON_PHASES[phase]
