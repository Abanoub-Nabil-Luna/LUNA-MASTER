# -*- coding: utf-8 -*-
"""وحدة VEIO — فئة ضجيج المراوح (veio_fan_noise_tier).

يترجم نسبة ضجيج المراوح إلى فئة عربية ثابتة، حتميًا.

العقد:
- الفئات الأربع حصرًا: صامت وهادئ وملحوظ ومرتفع.
- الحدود: أقل من 25 صامتًا، أقل من 50 هادئًا، أقل من 75
  ملحوظًا، وما فوق مرتفع.
- خارج المدى أو غير عدد صحيح مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا مراوح فعلية.
"""

__all__ = ["FanNoiseError", "FAN_NOISE_TIERS", "fan_noise_tier"]

FAN_NOISE_TIERS = ("صامت", "هادئ", "ملحوظ", "مرتفع")


class FanNoiseError(ValueError):
    """خطأ فئة الضجيج — الرسائل عربية للمستخدم."""


def fan_noise_tier(percent):
    """يعيد فئة الضجيج العربية لنسبة من 0 إلى 100.

    أمثلة:
    - 10 تعطي "صامت"، و35 تعطي "هادئ"، و60 تعطي "ملحوظ"،
      و90 تعطي "مرتفع".

    العقد: النتيجة من الفئات الأربع حصرًا؛ وخارج المدى مرفوض.
    """
    if isinstance(percent, bool) or not isinstance(percent, int):
        raise FanNoiseError("النسبة يجب أن تكون عددًا صحيحًا")
    if percent < 0 or percent > 100:
        raise FanNoiseError("النسبة خارج المدى من 0 إلى 100")
    if percent < 25:
        return FAN_NOISE_TIERS[0]
    if percent < 50:
        return FAN_NOISE_TIERS[1]
    if percent < 75:
        return FAN_NOISE_TIERS[2]
    return FAN_NOISE_TIERS[3]
