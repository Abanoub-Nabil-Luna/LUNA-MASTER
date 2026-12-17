# -*- coding: utf-8 -*-
"""وحدة VEIO — مناطق محاذاة النوافذ (veio_window_snap_zones).

يصنف موضع نافذة على شاشة بأبعاد صريحة إلى منطقة محاذاة: يسار أو
يمين أو أعلى أو أسفل أو وسط — حساب صحيح خالص بلا شاشة فعلية.

العقد:
- شريط الحافة EDGE = 20 بكسل من كل جهة.
- الأولوية: الحافة العلوية/السفلية قبل اليسار/اليمين؛ والزوايا
  العلوية إذن تعطي "أعلى".
- الإحداثيات ضمن [0, العرض] و[0, الارتفاع]؛ وخارجها أو الأبعاد
  غير الموجبة مرفوضة برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا شاشة فعلية.
"""

__all__ = ["SnapZoneError", "EDGE", "snap_zone"]


class SnapZoneError(ValueError):
    """خطأ مناطق المحاذاة — الرسائل عربية للمستخدم."""


EDGE = 20


def _require_int(value, name: str) -> None:
    """يفرض عددًا صحيحًا غير منطقي."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise SnapZoneError(name + " يجب أن يكون عددًا صحيحًا")


def snap_zone(x: int, y: int, screen_width: int, screen_height: int) -> str:
    """يعيد منطقة المحاذاة لموضع نافذة على شاشة بأبعاد معطاة.

    أمثلة:
    - (0, 300, 1000, 600) تعطي "يسار"، و(500, 0, ...) تعطي "أعلى"،
      و(500, 300, ...) تعطي "وسط".

    العقد: الحافة العلوية تُفحص قبل اليسار؛ والحدود شاملة عند
    الحرف (x=0 يسار وx=العرض يمين).
    """
    _require_int(x, "x")
    _require_int(y, "y")
    _require_int(screen_width, "عرض الشاشة")
    _require_int(screen_height, "ارتفاع الشاشة")
    if screen_width <= 0 or screen_height <= 0:
        raise SnapZoneError("أبعاد الشاشة يجب أن تكون موجبة")
    if x < 0 or x > screen_width:
        raise SnapZoneError("x خارج حدود الشاشة: " + str(x))
    if y < 0 or y > screen_height:
        raise SnapZoneError("y خارج حدود الشاشة: " + str(y))
    if y <= EDGE:
        return "أعلى"
    if y >= screen_height - EDGE:
        return "أسفل"
    if x <= EDGE:
        return "يسار"
    if x >= screen_width - EDGE:
        return "يمين"
    return "وسط"
