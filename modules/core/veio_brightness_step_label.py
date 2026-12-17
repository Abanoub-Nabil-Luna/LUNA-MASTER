# -*- coding: utf-8 -*-
"""وحدة VEIO — وسم درجة السطوع (veio_brightness_step_label).

يترجم نسبة سطوع الشاشة إلى وسم درجة عربي ثابت، حتميًا.

العقد:
- الدرجات الخمس حصرًا: مطفأ وخافت ومعتدل وساطع وأقصى.
- الحدود: صفر مطفأ، 1-25 خافت، 26-50 معتدل، 51-75 ساطع،
  76-100 أقصى.
- خارج المدى أو غير عدد صحيح مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا شاشة فعلية.
"""

__all__ = ["BrightnessStepError", "BRIGHTNESS_STEPS", "brightness_step_label"]

BRIGHTNESS_STEPS = ("مطفأ", "خافت", "معتدل", "ساطع", "أقصى")


class BrightnessStepError(ValueError):
    """خطأ درجة السطوع — الرسائل عربية للمستخدم."""


def brightness_step_label(level):
    """يعيد وسم درجة السطوع لنسبة 0 إلى 100.

    أمثلة:
    - 0 تعطي "مطفأ"، و20 تعطي "خافت"، و40 تعطي "معتدل"،
      و60 تعطي "ساطع"، و90 تعطي "أقصى".

    العقد: النتيجة من الدرجات الخمس حصرًا؛ وخارج المدى مرفوض.
    """
    if isinstance(level, bool) or not isinstance(level, int):
        raise BrightnessStepError("السطوع يجب أن يكون عددًا صحيحًا")
    if level < 0 or level > 100:
        raise BrightnessStepError("السطوع خارج المدى من 0 إلى 100")
    if level == 0:
        return BRIGHTNESS_STEPS[0]
    if level <= 25:
        return BRIGHTNESS_STEPS[1]
    if level <= 50:
        return BRIGHTNESS_STEPS[2]
    if level <= 75:
        return BRIGHTNESS_STEPS[3]
    return BRIGHTNESS_STEPS[4]
