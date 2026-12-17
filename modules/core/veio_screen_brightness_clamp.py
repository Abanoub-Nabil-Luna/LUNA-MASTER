# -*- coding: utf-8 -*-
"""وحدة VEIO — تقييد سطوع الشاشة (veio_screen_brightness_clamp).

يقيد نسبة سطوع الشاشة داخل 0 إلى 100 ويوثق التغيير، حتميًا.

العقد:
- الحدود 0 إلى 100 حصرًا؛ والناتج دائمًا داخلها.
- القيمة الصالحة تعود كما هي وchanged زائفة.
- الناتج قاموس ثابت: value وchanged.
- المدخل عدد صحيح؛ وغير ذلك مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا شاشة فعلية.
"""

__all__ = ["BrightnessClampError", "clamp_brightness"]


class BrightnessClampError(ValueError):
    """خطأ تقييد السطوع — الرسائل عربية للمستخدم."""


def clamp_brightness(level):
    """يقيد السطوع داخل [0, 100] ويعيد الناتج وعلامة التغيير.

    أمثلة:
    - 70 تعطي {"value": 70, "changed": False}، و-5 تعطي
      {"value": 0, "changed": True}، و150 تعطي
      {"value": 100, "changed": True}.

    العقد: value داخل الحدود حصرًا؛ وchanged تصادق الحركة.
    """
    if isinstance(level, bool) or not isinstance(level, int):
        raise BrightnessClampError("السطوع يجب أن يكون عددًا صحيحًا")
    if level < 0:
        return {"value": 0, "changed": True}
    if level > 100:
        return {"value": 100, "changed": True}
    return {"value": level, "changed": False}
