# -*- coding: utf-8 -*-
"""وحدة VEIO — تحذير قص الحدود (veio_clip_limit_warning).

يقص قيمة داخل حدود ويرفع وصفًا عربيًا لموقعها من الحدود، حتميًا.

العقد:
- الحدان عددان والسفلي أقل من العلوي حصرًا؛ وإلا رفض.
- القص يعيد القيمة مقيدة بالحدود دون تغيير ما داخلها.
- الوصف ثلاثي: خارج الحد أو قريب من الحد أو داخل الحد.
- هامش القرب 5% من مدى الحدود.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا شبكة.
"""

__all__ = ["ClipLimitError", "clamp_value", "clip_warning"]

_NEAR_MARGIN_RATIO = 0.05


class ClipLimitError(ValueError):
    """خطأ قص الحدود — الرسائل عربية للمستخدم."""


def _require_number(value, name):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ClipLimitError(name + " يجب أن يكون عددًا")
    return value


def _require_bounds(lo, hi):
    _require_number(lo, "الحد السفلي")
    _require_number(hi, "الحد العلوي")
    if not lo < hi:
        raise ClipLimitError("الحد السفلي يجب أن يكون أقل من العلوي")


def clamp_value(value, lo, hi):
    """يقيد القيمة داخل الحدود ويعيدها.

    أمثلة:
    - (7, 0, 5) تعطي 5، و(-1, 0, 5) تعطي 0، و(3, 0, 5) تعطي 3.

    العقد: النتيجة داخل [lo, hi] حصرًا.
    """
    _require_number(value, "القيمة")
    _require_bounds(lo, hi)
    if value < lo:
        return lo
    if value > hi:
        return hi
    return value


def clip_warning(value, lo, hi):
    """يعيد وصف موقع القيمة من الحدود.

    أمثلة:
    - (3, 0, 100) تعطي "داخل الحد"، و(2, 0, 100) تعطي
      "قريب من الحد"، و(150, 0, 100) تعطي "خارج الحد".

    العقد: القرب هامشه 5% من المدى؛ وخارج الحد أولوية الوصف.
    """
    _require_number(value, "القيمة")
    _require_bounds(lo, hi)
    if value < lo or value > hi:
        return "خارج الحد"
    margin = (hi - lo) * _NEAR_MARGIN_RATIO
    if (value - lo) <= margin or (hi - value) <= margin:
        return "قريب من الحد"
    return "داخل الحد"
