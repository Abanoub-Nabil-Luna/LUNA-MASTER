# -*- coding: utf-8 -*-
"""وحدة VEIO — عدّاد نافذة الخنق (veio_throttle_window_counter).

قرار خنق حتمي بلا ساعة: نافذة ثابتة بعدّ صريح مُمرَّر، وتجزئة
فهرس إلى سلال نوافذ بحجم ثابت — أرقام خالصة.

العقد:
- قرار النافذة: مستخدم < الحد يعني مسموح؛ والمتبقي = الحد ناقص
  المستخدم مصححًا إلى صفر كحد أدنى.
- التجزئة: رقم السلة = الفهرس ÷ حجم النافذة (مقام لأسفل).
- الحد موجب، والمستخدم غير سالب، وحجم النافذة موجب؛ وغير ذلك
  مرفوض برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات ولا ساعة.
"""

__all__ = ["ThrottleError", "window_verdict", "window_bucket"]


class ThrottleError(ValueError):
    """خطأ عدّاد الخنق — الرسائل عربية للمستخدم."""


def _require_int(value, name: str) -> None:
    """يفرض عددًا صحيحًا غير منطقي."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise ThrottleError(name + " يجب أن يكون عددًا صحيحًا")


def window_verdict(used: int, limit: int) -> dict:
    """يصدر قرار نافذة خنق من عدّاد صريح.

    أمثلة:
    - (3, 5) تعطي allowed=True وremaining=2، و(5, 5) تعطي
      allowed=False وremaining=0.

    العقد: المفاتيح الثلاثة حتمية: used وallowed وremaining.
    """
    _require_int(used, "المستخدم")
    _require_int(limit, "الحد")
    if used < 0:
        raise ThrottleError("المستخدم لا يمكن أن يكون سالبًا")
    if limit <= 0:
        raise ThrottleError("الحد يجب أن يكون موجبًا")
    return {
        "used": used,
        "allowed": used < limit,
        "remaining": max(0, limit - used),
    }


def window_bucket(index: int, window_size: int) -> int:
    """يعيد رقم سلة النافذة الثابتة لفهرس صريح.

    أمثلة:
    - (0, 5) تعطي 0 و(4, 5) تعطي 0 و(5, 5) تعطي 1 و(11, 5) تعطي 2.

    العقد: التجزئة مقام لأسفل؛ وحجم النافذة موجب حصرًا.
    """
    _require_int(index, "الفهرس")
    _require_int(window_size, "حجم النافذة")
    if index < 0:
        raise ThrottleError("الفهرس لا يمكن أن يكون سالبًا")
    if window_size <= 0:
        raise ThrottleError("حجم النافذة يجب أن يكون موجبًا")
    return index // window_size
