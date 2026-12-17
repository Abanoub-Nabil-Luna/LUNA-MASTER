# -*- coding: utf-8 -*-
"""وحدة VEIO — وسم نمط الطاقة (veio_power_mode_label).

يترجم رمز نمط الطاقة إلى وسم عربي ثابت، حتميًا.

العقد:
- الأنماط الثلاثة حصرًا: performance وbalanced وsaver.
- الرمز غير المعروف مرفوض برسالة عربية لا وسم افتراضي.
- المدخل نص حصرًا؛ وغير النص مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا بطارية فعلية.
"""

__all__ = ["PowerModeError", "POWER_MODES", "power_mode_label"]

POWER_MODES = {
    "performance": "أداء",
    "balanced": "متوازن",
    "saver": "موفر",
}


class PowerModeError(ValueError):
    """خطأ وسم نمط الطاقة — الرسائل عربية للمستخدم."""


def power_mode_label(mode):
    """يعيد الوسم العربي لنمط الطاقة.

    أمثلة:
    - "saver" تعطي "موفر"، و"balanced" تعطي "متوازن".

    العقد: النتيجة من قيم POWER_MODES حصرًا؛ والمجهول مرفوض.
    """
    if not isinstance(mode, str):
        raise PowerModeError("رمز النمط يجب أن يكون نصًا")
    if mode not in POWER_MODES:
        raise PowerModeError("نمط غير معروف: " + mode)
    return POWER_MODES[mode]
