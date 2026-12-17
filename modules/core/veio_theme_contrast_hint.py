# -*- coding: utf-8 -*-
"""وحدة VEIO — تلميح تباين الثيم (veio_theme_contrast_hint).

يصنّف تباين لونَين من نسبة صريحة محسوبة سابقًا إلى تلميح نصي —
أرقام خالصة بلا حساب لوني.

العقد:
- النسبة عدد حقيقي ≥ 1؛ وأقل من ذلك مرفوض برسالة تذكر الحد.
- الحدود الحرفية: ≥ 7 "ممتاز"، و≥ 4.5 "جيد"، و≥ 3 "مقبول"،
  وما دون "ضعيف".
- النتيجة نص عربي من الأربعة حصرًا؛ والقرار حتمي.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["ContrastHintError", "CONTRAST_LEVELS", "contrast_hint"]


class ContrastHintError(ValueError):
    """خطأ تلميح التباين — الرسائل عربية للمستخدم."""


CONTRAST_LEVELS = ("ممتاز", "جيد", "مقبول", "ضعيف")


def contrast_hint(ratio: float) -> str:
    """يعيد تلميح التباين من نسبة صريحة.

    أمثلة:
    - 8.5 تعطي "ممتاز"، و4.5 تعطي "جيد"، و2.0 تعطي "ضعيف".

    العقد: الحدود شاملة من الأسفل لكل مستوى؛ والنسبة ≥ 1 حصرًا.
    """
    if isinstance(ratio, bool) or not isinstance(ratio, (int, float)):
        raise ContrastHintError("النسبة يجب أن تكون عددًا")
    if ratio < 1:
        raise ContrastHintError("نسبة التباين لا تقل عن 1، ووصل: " + str(ratio))
    if ratio >= 7:
        return "ممتاز"
    if ratio >= 4.5:
        return "جيد"
    if ratio >= 3:
        return "مقبول"
    return "ضعيف"
