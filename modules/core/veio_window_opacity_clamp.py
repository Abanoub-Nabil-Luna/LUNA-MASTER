# -*- coding: utf-8 -*-
"""وحدة VEIO — مشبك شفافية النافذة (veio_window_opacity_clamp).

يقبل قيمة شفافية بالنسبة المئوية ويحولها إلى قيمة 0..255 مشبوكة
بحد أدنى للرؤية — أرقام خالصة.

العقد:
- المئوية عدد صحيح ضمن 0..100؛ وخارجها مرفوض برسالة تذكر النطاق.
- التحويل: المئوية × 255 ÷ 100 مقرّبًا لأقرب عدد صحيح.
- حد الرؤية MIN_ALPHA = 38 (15%): الناتج الأقل منه يُمشك إليه
  حتى لا تختفي النافذة تمامًا — والصفر استثناء يبقى 0 (إخفاء
  صريح مقصود).
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["OpacityClampError", "MIN_ALPHA", "opacity_alpha"]


class OpacityClampError(ValueError):
    """خطأ مشبك الشفافية — الرسائل عربية للمستخدم."""


MIN_ALPHA = 38


def opacity_alpha(percent: int) -> int:
    """يحوّل مئوية شفافية إلى قيمة ألفا مشبوكة.

    أمثلة:
    - 100 تعطي 255، و50 تعطي 128، و0 تعطي 0، و5 تعطي 38 (حد
      الرؤية).

    العقد: الصفر إخفاء مقصود؛ وما دون حد الرؤية يُمشك إليه.
    """
    if isinstance(percent, bool) or not isinstance(percent, int):
        raise OpacityClampError("النسبة يجب أن تكون عددًا صحيحًا")
    if percent < 0 or percent > 100:
        raise OpacityClampError("النسبة يجب أن تكون بين 0 و100، ووصل: " + str(percent))
    alpha = round(percent * 255 / 100)
    if percent == 0:
        return 0
    if alpha < MIN_ALPHA:
        return MIN_ALPHA
    return alpha
