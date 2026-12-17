# -*- coding: utf-8 -*-
"""وحدة VEIO — وسم اتجاه درجة الحرارة (veio_temperature_trend_label).

يترجم تغير درجة الحرارة إلى وسم اتجاه عربي ثابت، حتميًا.

العقد:
- الأوسمة الثلاثة حصرًا: ارتفاع وانخفاض وثابت.
- الموجب ارتفاع والسالب انخفاض والصفر ثابت.
- التغير عدد صحيح؛ وغير ذلك مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا مستشعر فعلي.
"""

__all__ = ["TrendLabelError", "TREND_LABELS", "temperature_trend_label"]

TREND_LABELS = ("ارتفاع", "انخفاض", "ثابت")


class TrendLabelError(ValueError):
    """خطأ وسم الاتجاه — الرسائل عربية للمستخدم."""


def temperature_trend_label(delta_c):
    """يعيد وسم اتجاه التغير بالدرجات المئوية.

    أمثلة:
    - 3 تعطي "ارتفاع"، و-2 تعطي "انخفاض"، و0 تعطي "ثابت".

    العقد: النتيجة من الأوسمة الثلاثة حصرًا.
    """
    if isinstance(delta_c, bool) or not isinstance(delta_c, int):
        raise TrendLabelError("التغير يجب أن يكون عددًا صحيحًا")
    if delta_c > 0:
        return TREND_LABELS[0]
    if delta_c < 0:
        return TREND_LABELS[1]
    return TREND_LABELS[2]
