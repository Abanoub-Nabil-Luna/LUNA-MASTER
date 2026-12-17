# -*- coding: utf-8 -*-
"""وحدة VEIO — سقف عدّاد الشارة (veio_badge_count_cap).

ينسّق عدّاد شارة إشعارات: العدد الصغير يظهر كما هو، والعدد الذي
يتجاوز السقف يظهر "السقف+"، والصفر يعني بلا شارة — مع مستوى شدة
للألوان وفق عتبات صريحة.

العقد:
- العدد عدد صحيح ≥ 0؛ والسقف عدد صحيح ≥ 1؛ والمنطقية مرفوضة.
- العدد 0 يعطي نصًا فارغًا (لا شارة)؛ وكل ما > السقف يعطي "سقف+".
- المستويات بالترتيب: none للصفر، info دون عتبة التحذير، warn دون
  عتبة الخطأ، error من عتبة الخطأ فأعلى؛ وعتبة الخطأ يجب أن تتجاوز
  عتبة التحذير.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["BadgeCapError", "DEFAULT_CAP", "format_badge", "badge_level"]


class BadgeCapError(ValueError):
    """خطأ سقف الشارة — الرسائل عربية للمستخدم."""


DEFAULT_CAP = 99


def _require_count(count) -> None:
    """يفرض عددًا صحيحًا غير سالب دون منطقية."""
    if not isinstance(count, int) or isinstance(count, bool):
        raise BadgeCapError("العدد يجب أن يكون عددًا صحيحًا")
    if count < 0:
        raise BadgeCapError("العدد لا يمكن أن يكون سالبًا، ووصل: " + str(count))


def _require_cap(cap) -> None:
    """يفرض سقفًا صحيحًا 1 على الأقل."""
    if not isinstance(cap, int) or isinstance(cap, bool):
        raise BadgeCapError("السقف يجب أن يكون عددًا صحيحًا")
    if cap < 1:
        raise BadgeCapError("السقف يجب أن يكون 1 على الأقل، ووصل: " + str(cap))


def format_badge(count: int, cap: int = DEFAULT_CAP) -> str:
    """ينسّق نص الشارة مع سقف العرض.

    أمثلة:
    - 0 تعطي "" و5 تعطي "5" و100 بسقف 99 تعطي "99+".

    العقد: نص فارغ للصفر فقط؛ وما دون السقف أو مساويًا له يظهر كما
    هو؛ وما فوقه يظهر "سقف+".
    """
    _require_count(count)
    _require_cap(cap)
    if count == 0:
        return ""
    if count > cap:
        return str(cap) + "+"
    return str(count)


def badge_level(count: int, warn_at: int = 10, error_at: int = 50) -> str:
    """يعيد مستوى شدة الشارة وفق العتبات.

    العقد: none للصفر؛ info ما دون warn_at؛ warn ما بين العتبتين؛
    error ما بلغ error_at؛ وwarn_at ≥ 1 وerror_at > warn_at إلزامي.
    """
    _require_count(count)
    if not isinstance(warn_at, int) or isinstance(warn_at, bool) or warn_at < 1:
        raise BadgeCapError("عتبة التحذير يجب أن تكون عددًا صحيحًا 1 على الأقل")
    if not isinstance(error_at, int) or isinstance(error_at, bool):
        raise BadgeCapError("عتبة الخطأ يجب أن تكون عددًا صحيحًا")
    if error_at <= warn_at:
        raise BadgeCapError("عتبة الخطأ يجب أن تتجاوز عتبة التحذير")
    if count == 0:
        return "none"
    if count < warn_at:
        return "info"
    if count < error_at:
        return "warn"
    return "error"
