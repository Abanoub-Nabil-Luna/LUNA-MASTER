# -*- coding: utf-8 -*-
"""وحدة VEIO — وسم اتجاه الشاشة (veio_screen_orientation_label).

يصنّف أبعاد شاشة صريحة إلى: أفقي أو رأسي أو مربع — أرقام خالصة
بلا قراءة شاشة.

العقد:
- الأفقية: العرض أكبر من الارتفاع؛ والرأسية: الارتفاع أكبر؛
  والتساوي مربع.
- الأبعاد عددان صحيحان موجبان؛ وغير ذلك مرفوض برسالة عربية.
- النتيجة من الأسماء الثلاثة حصرًا؛ وحتمية كاملة.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا شاشة فعلية.
"""

__all__ = ["OrientationError", "ORIENTATIONS", "orientation_label"]


class OrientationError(ValueError):
    """خطأ وسم الاتجاه — الرسائل عربية للمستخدم."""


ORIENTATIONS = ("أفقي", "رأسي", "مربع")


def _require_positive_int(value, name: str) -> None:
    """يفرض عددًا صحيحًا موجبًا."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise OrientationError(name + " يجب أن يكون عددًا صحيحًا")
    if value <= 0:
        raise OrientationError(name + " يجب أن يكون موجبًا")


def orientation_label(width: int, height: int) -> str:
    """يعيد وسم اتجاه الشاشة من أبعادها.

    أمثلة:
    - (1920, 1080) تعطي "أفقي"، و(1080, 1920) تعطي "رأسي"، و
      (500, 500) تعطي "مربع".

    العقد: التساوي مربع حصرًا؛ والنتيجة من الأسماء الثلاثة.
    """
    _require_positive_int(width, "العرض")
    _require_positive_int(height, "الارتفاع")
    if width > height:
        return "أفقي"
    if height > width:
        return "رأسي"
    return "مربع"
