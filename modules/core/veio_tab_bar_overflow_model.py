# -*- coding: utf-8 -*-
"""وحدة VEIO — نموذج فيض شريط التبويبات (veio_tab_bar_overflow_model).

يحسب التبويبات المرئية والمخفية بسعة صريحة، ويصوغ تسمية فيض
بمحرف القطع — حساب خالص بلا واجهات.

العقد:
- السعة = عرض الشريط ÷ عرض التبويب (مقام لأسفل)؛ والعرضان
  عددان صحيحان موجبان.
- visible = أصغر (العدد، السعة)؛ وhidden = الباقي؛ والترتيب
  الأصلي محفوظ للمرئي.
- تسمية الفيض: إن تجاوز العدد السعة تُعرض (السعة - 1) تبويبًا ثم
  "…"؛ والسعة 1 تعطي "…" وحدها، والسعة 0 قائمة فارغة.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import List

__all__ = ["TabOverflowError", "ELLIPSIS", "visible_counts", "overflow_label"]


class TabOverflowError(ValueError):
    """خطأ نموذج الفيض — الرسائل عربية للمستخدم."""


ELLIPSIS = "…"


def _require_positive_int(value, name: str) -> None:
    """يفرض عددًا صحيحًا موجبًا."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise TabOverflowError(name + " يجب أن يكون عددًا صحيحًا")
    if value <= 0:
        raise TabOverflowError(name + " يجب أن يكون موجبًا")


def _require_titles(titles) -> None:
    """يفرض قائمة نصوص."""
    if not isinstance(titles, (list, tuple)):
        raise TabOverflowError("العناوين يجب أن تكون قائمة")
    for title in titles:
        if not isinstance(title, str):
            raise TabOverflowError("كل عنوان يجب أن يكون نصًا، ووصل: " + type(title).__name__)


def visible_counts(titles: List[str], bar_width: int, tab_width: int) -> dict:
    """يحسب أعداد التبويبات المرئية والمخفية.

    أمثلة:
    - (5 عناوين, عرض 300, تبويب 100) تعطي visible=3 وhidden=2.

    العقد: المفاتيح الثلاثة: visible وhidden وcapacity؛ وحتمية
    كاملة.
    """
    _require_titles(titles)
    _require_positive_int(bar_width, "عرض الشريط")
    _require_positive_int(tab_width, "عرض التبويب")
    capacity = bar_width // tab_width
    visible = min(len(titles), capacity)
    return {"visible": visible, "hidden": len(titles) - visible, "capacity": capacity}


def overflow_label(titles: List[str], capacity: int) -> List[str]:
    """يصوغ قائمة العرض مع محرف القطع عند الفيض.

    أمثلة:
    - (["أ", "ب", "ج", "د"], 3) تعطي ["أ", "ب", "…"].

    العقد: السعة 0 تعطي قائمة فارغة؛ ولا فيض يعيد العناوين كما
    هي بترتيبها.
    """
    _require_titles(titles)
    if isinstance(capacity, bool) or not isinstance(capacity, int):
        raise TabOverflowError("السعة يجب أن تكون عددًا صحيحًا")
    if capacity < 0:
        raise TabOverflowError("السعة لا يمكن أن تكون سالبة")
    if capacity == 0:
        return []
    if len(titles) <= capacity:
        return list(titles)
    return list(titles[:capacity - 1]) + [ELLIPSIS]
