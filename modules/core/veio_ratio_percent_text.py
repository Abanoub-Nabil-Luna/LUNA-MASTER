# -*- coding: utf-8 -*-
"""وحدة VEIO — نص النسبة المئوية (veio_ratio_percent_text).

يترجم نسبة بين صفر وواحد إلى نص نسبة مئوية صحيحة بالقص، حتميًا.

العقد:
- الناتج عدد صحيح بالقص نحو الأسفل ثم علامة المئوية.
- المدى المقبول 0.0 إلى 1.0 حصرًا؛ وخارجه مرفوض برسالة عربية.
- القيم الحدية تعطي 0% و100% حصرًا.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا شبكة.
"""

__all__ = ["RatioPercentError", "ratio_percent_text"]


class RatioPercentError(ValueError):
    """خطأ نص النسبة — الرسائل عربية للمستخدم."""


def ratio_percent_text(ratio):
    """يعيد نص النسبة المئوية لنسبة بين صفر وواحد.

    أمثلة:
    - 0.42 تعطي "42%"، و0 تعطي "0%"، و1 تعطي "100%"، و
      0.999 تعطي "99%".

    العقد: الناتج ينتهي بعلامة المئوية حصرًا.
    """
    if isinstance(ratio, bool) or not isinstance(ratio, (int, float)):
        raise RatioPercentError("النسبة يجب أن تكون عددًا")
    if ratio < 0 or ratio > 1:
        raise RatioPercentError("النسبة خارج المدى من 0 إلى 1")
    whole = int(ratio * 100)
    if whole > 100:
        whole = 100
    return str(whole) + "%"
