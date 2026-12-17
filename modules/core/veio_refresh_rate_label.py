# -*- coding: utf-8 -*-
"""وحدة VEIO — وسم معدل التحديث (veio_refresh_rate_label).

يترجم معدل تحديث الشاشة بالهرتز إلى وسم عربي ثابت، حتميًا.

العقد:
- 60 قياسيًا، 75 و90 سلسًا، 120 و144 فائقًا، وسائر القيم
  "غير شائع".
- المدخل عدد صحيح موجب؛ وغير ذلك مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا شاشة فعلية.
"""

__all__ = ["RefreshRateError", "refresh_rate_label", "KNOWN_REFRESH_LABELS"]


class RefreshRateError(ValueError):
    """خطأ وسم معدل التحديث — الرسائل عربية للمستخدم."""


def refresh_rate_label(hz):
    """يعيد وسم معدل التحديث العربية لقيمة بالهرتز.

    أمثلة:
    - 60 تعطي "قياسي"، و90 تعطي "سلس"، و144 تعطي "فائق"،
      و77 تعطي "غير شائع".

    العقد: النتيجة من الأوسمة الأربعة حصرًا.
    """
    if isinstance(hz, bool) or not isinstance(hz, int) or hz <= 0:
        raise RefreshRateError("المعدل يجب أن يكون عددًا صحيحًا موجبًا")
    if hz == 60:
        return "قياسي"
    if hz in (75, 90):
        return "سلس"
    if hz in (120, 144):
        return "فائق"
    return "غير شائع"
