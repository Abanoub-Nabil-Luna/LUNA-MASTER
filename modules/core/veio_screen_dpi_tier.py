# -*- coding: utf-8 -*-
"""وحدة VEIO — فئة كثافة الشاشة (veio_screen_dpi_tier).

يترجم كثافة الشاشة بالنقاط للبوصة إلى فئة عربية ثابتة، حتميًا.

العقد:
- الفئات الأربع حصرًا: منخفض وقياسي وعالٍ وفائق.
- الحدود: أقل من 120 منخفضًا، أقل من 200 قياسيًا، أقل من 300
  عاليًا، وما فوق فائق.
- الكثافة عدد صحيح موجب؛ وغير ذلك مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا شاشة فعلية.
"""

__all__ = ["DpiTierError", "DPI_TIERS", "screen_dpi_tier"]

DPI_TIERS = ("منخفض", "قياسي", "عالٍ", "فائق")


class DpiTierError(ValueError):
    """خطأ فئة الكثافة — الرسائل عربية للمستخدم."""


def screen_dpi_tier(dpi):
    """يعيد فئة الكثافة العربية لقيمة DPI.

    أمثلة:
    - 96 تعطي "منخفض"، و144 تعطي "قياسي"، و240 تعطي "عالٍ"،
      و480 تعطي "فائق".

    العقد: النتيجة من الفئات الأربع حصرًا؛ والصفر والسالب مرفوضان.
    """
    if isinstance(dpi, bool) or not isinstance(dpi, int) or dpi <= 0:
        raise DpiTierError("الكثافة يجب أن تكون عددًا صحيحًا موجبًا")
    if dpi < 120:
        return DPI_TIERS[0]
    if dpi < 200:
        return DPI_TIERS[1]
    if dpi < 300:
        return DPI_TIERS[2]
    return DPI_TIERS[3]
