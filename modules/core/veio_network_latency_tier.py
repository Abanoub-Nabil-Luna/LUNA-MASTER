# -*- coding: utf-8 -*-
"""وحدة VEIO — فئة زمن الاستجابة الشبكي (veio_network_latency_tier).

يترجم زمن الاستجابة بالمللي ثانية إلى فئة عربية ثابتة، حتميًا.

العقد:
- الفئات الأربع حصرًا: فوري وسريع وعادي وبطيء.
- الحدود: أقل من 20 فوريًا، أقل من 60 سريعًا، أقل من 120
  عاديًا، وما فوق بطيء.
- المدخل عدد صحيح غير سالب؛ وغير ذلك مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا شبكة فعلية.
"""

__all__ = ["LatencyTierError", "LATENCY_TIERS", "network_latency_tier"]

LATENCY_TIERS = ("فوري", "سريع", "عادي", "بطيء")


class LatencyTierError(ValueError):
    """خطأ فئة الاستجابة — الرسائل عربية للمستخدم."""


def network_latency_tier(ms):
    """يعيد فئة الاستجابة العربية لمقدار بالمللي ثانية.

    أمثلة:
    - 10 تعطي "فوري"، و40 تعطي "سريع"، و90 تعطي "عادي"،
      و250 تعطي "بطيء".

    العقد: النتيجة من الفئات الأربع حصرًا؛ والسالب مرفوض.
    """
    if isinstance(ms, bool) or not isinstance(ms, int):
        raise LatencyTierError("الزمن يجب أن يكون عددًا صحيحًا")
    if ms < 0:
        raise LatencyTierError("الزمن يجب أن يكون غير سالب")
    if ms < 20:
        return LATENCY_TIERS[0]
    if ms < 60:
        return LATENCY_TIERS[1]
    if ms < 120:
        return LATENCY_TIERS[2]
    return LATENCY_TIERS[3]
