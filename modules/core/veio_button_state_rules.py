# -*- coding: utf-8 -*-
"""وحدة VEIO — قواعد تفعيل الأزرار (veio_button_state_rules).

قرار تفعيل زر حتمي: كل الشروط المطلوبة يجب أن تكون True صريحًا —
منطق خالص بلا واجهات.

العقد:
- التفعيل: كل مفتاح في "المطلوب" يجب أن تكون قيمته في "الأعلام"
  True بالضبط (لا 1 ولا "نعم").
- المطلوب الفارغ يعني زرًا مفعّلًا دائمًا بالاصطلاح الموثق.
- الأعلام قاموس والمطلوب قائمة نصوص؛ وغير ذلك مرفوض برسالة
  عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import Dict, List

__all__ = ["ButtonStateError", "button_enabled"]


class ButtonStateError(ValueError):
    """خطأ قواعد الأزرار — الرسائل عربية للمستخدم."""


def _require_flags(flags) -> None:
    """يفرض قاموس أعلام."""
    if not isinstance(flags, dict):
        raise ButtonStateError("الأعلام يجب أن تكون قاموسًا، ووصل: " + type(flags).__name__)


def _require_required(required) -> None:
    """يفرض قائمة مفاتيح نصية."""
    if not isinstance(required, (list, tuple)):
        raise ButtonStateError("المطلوب يجب أن يكون قائمة")
    for key in required:
        if not isinstance(key, str) or key == "":
            raise ButtonStateError("كل شرط مطلوب يجب أن يكون نصًا غير فارغ")


def button_enabled(flags: Dict[str, object], required: List[str]) -> bool:
    """يقرر تفعيل الزر حسب الشروط المطلوبة.

    أمثلة:
    - ({"ملف": True, "صلاحية": True}, ["ملف", "صلاحية"]) تعطي True.
    - ({"ملف": True}, ["ملف", "صلاحية"]) تعطي False (شرط غائب).

    العقد: True الصريح وحده يكفي؛ وكل قيمة أخرى تُعد شرطًا غير
    محقق.
    """
    _require_flags(flags)
    _require_required(required)
    for key in required:
        if flags.get(key) is not True:
            return False
    return True
