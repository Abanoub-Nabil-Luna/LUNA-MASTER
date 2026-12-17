# -*- coding: utf-8 -*-
"""وحدة LUNA — مسافة التحرير بسقف (luna_edit_distance_capped).

تحسب مسافة ليفنشتاين بين نصين (إدراج/حذف/استبدال) بسقف صريح: ما
تجاوز السقف يرفض الطلب بدل الحساب الطويل — خوارزمية برمجة ديناميكية
خالصة بلا مكتبات.

العقد:
- السقف عدد صحيح بين 0 و64؛ وما فوقه أو غير الصحيح مرفوض.
- المسافة تُحسب كاملة ثم تفحص ضد السقف؛ وتجاوزه يرفع DistanceError
  برسالة تذكر السقف.
- النصان الفارغان مسافتهما صفر؛ والفراغ مقابل نص طوله n مسافته n.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["DistanceError", "MAX_CAP", "edit_distance", "is_within_distance"]


class DistanceError(ValueError):
    """خطأ مسافة التحرير — الرسائل عربية للمستخدم."""


MAX_CAP = 64


def _require_text(value, name: str) -> None:
    """يرفض أي نوع غير نصي برسالة عربية تحدد النوع الواصل."""
    if not isinstance(value, str):
        raise DistanceError("النص " + name + " يجب أن يكون من نوع str، ووصل: " + type(value).__name__)


def _require_cap(cap) -> None:
    """يفرض سقفًا صحيحًا بين 0 و64."""
    if not isinstance(cap, int) or isinstance(cap, bool):
        raise DistanceError("السقف يجب أن يكون عددًا صحيحًا")
    if cap < 0 or cap > MAX_CAP:
        raise DistanceError("السقف يجب أن يكون بين 0 و" + str(MAX_CAP) + "، ووصل: " + str(cap))


def edit_distance(a: str, b: str, cap: int = 8) -> int:
    """يحسب مسافة ليفنشتاين أو يرفض تجاوز السقف.

    أمثلة:
    - "سلام" و"سلم" مسافتهما 1.
    - "kitten" و"sitting" مسافتهما 3.

    العقد: التماثل التام يعطي صفرًا؛ والترتيب لا يغير المسافة؛
    وتجاوز السقف مرفوض برسالة عربية.
    """
    _require_text(a, "الأول")
    _require_text(b, "الثاني")
    _require_cap(cap)
    len_a = len(a)
    len_b = len(b)
    previous = list(range(len_b + 1))
    for i in range(1, len_a + 1):
        current = [i] + [0] * len_b
        for j in range(1, len_b + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            current[j] = min(previous[j] + 1, current[j - 1] + 1, previous[j - 1] + cost)
        previous = current
    distance = previous[len_b]
    if distance > cap:
        raise DistanceError("المسافة " + str(distance) + " تجاوزت السقف " + str(cap))
    return distance


def is_within_distance(a: str, b: str, cap: int = 8) -> bool:
    """يفحص أن المسافة داخل السقف دون رفع خطأ للتجاوز.

    العقد: النتيجة True تعني أن edit_distance سينجح بنفس السقف.
    """
    _require_text(a, "الأول")
    _require_text(b, "الثاني")
    _require_cap(cap)
    try:
        edit_distance(a, b, cap)
        return True
    except DistanceError:
        return False
