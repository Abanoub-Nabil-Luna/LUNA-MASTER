# -*- coding: utf-8 -*-
"""وحدة VEIO — فئة حمل المعالج (veio_cpu_load_tier).

يترجم نسبة حمل المعالج إلى فئة عربية ثابتة، حتميًا.

العقد:
- الفئات الأربع حصرًا: هادئ ومعتدل ومرتفع ومشبع.
- الحدود: أقل من 30 هادئًا، أقل من 60 معتدلًا، أقل من 85
  مرتفعًا، وما فوق مشبع.
- خارج المدى أو غير عدد صحيح مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا معالج فعلي.
"""

__all__ = ["CpuLoadError", "CPU_LOAD_TIERS", "cpu_load_tier"]

CPU_LOAD_TIERS = ("هادئ", "معتدل", "مرتفع", "مشبع")


class CpuLoadError(ValueError):
    """خطأ فئة الحمل — الرسائل عربية للمستخدم."""


def cpu_load_tier(percent):
    """يعيد فئة الحمل العربية لنسبة من 0 إلى 100.

    أمثلة:
    - 15 تعطي "هادئ"، و45 تعطي "معتدل"، و70 تعطي "مرتفع"،
      و95 تعطي "مشبع".

    العقد: النتيجة من الفئات الأربع حصرًا؛ وخارج المدى مرفوض.
    """
    if isinstance(percent, bool) or not isinstance(percent, int):
        raise CpuLoadError("النسبة يجب أن تكون عددًا صحيحًا")
    if percent < 0 or percent > 100:
        raise CpuLoadError("النسبة خارج المدى من 0 إلى 100")
    if percent < 30:
        return CPU_LOAD_TIERS[0]
    if percent < 60:
        return CPU_LOAD_TIERS[1]
    if percent < 85:
        return CPU_LOAD_TIERS[2]
    return CPU_LOAD_TIERS[3]
