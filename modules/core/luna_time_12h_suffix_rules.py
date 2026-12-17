# -*- coding: utf-8 -*-
"""وحدة LUNA — قواعد التحويل لساعة 12 (luna_time_12h_suffix_rules).

تحوّل ساعة 24 إلى صيغة 12 مع اللاحقة العربية الصحيحة (ص/م)،
وتنسّق الدقائق بمyclic رقمين — قواعد عرض خالصة لأعداد ممررة بلا
ساعة حقيقية.

العقد:
- الساعة عدد صحيح 0..23 والدقائق 0..59؛ وما خارجهما أو غير الصحيح
  (بما فيه المنطقية) مرفوض برسالة عربية.
- 0 و12 تعطيان 12 مع "ص" و"م" على الترتيب؛ و13..23 تعطي 1..11 مع "م".
- النص دائمًا "ساعة12:دقيقتان" مع تدوين الدقائق برقمين.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import Dict

__all__ = ["Time12Error", "to_12h"]


class Time12Error(ValueError):
    """خطأ قواعد ساعة 12 — الرسائل عربية للمستخدم."""


def _require_int(value, name: str, low: int, high: int) -> None:
    """يفرض عددًا صحيحًا داخل نطاق."""
    if not isinstance(value, int) or isinstance(value, bool):
        raise Time12Error("قيمة " + name + " يجب أن تكون عددًا صحيحًا")
    if value < low or value > high:
        raise Time12Error("قيمة " + name + " يجب أن تكون بين " + str(low) + " و" + str(high) + "، ووصلت: " + str(value))


def to_12h(hour: int, minute: int = 0) -> Dict[str, object]:
    """يحوّل ساعة 24 إلى مكوّنات ساعة 12 مع اللاحقة العربية.

    أمثلة:
    - (0, 5) تعطي "12:05 ص" و(12, 0) تعطي "12:00 م".
    - (13, 5) تعطي "1:05 م" و(23, 59) تعطي "11:59 م".

    العقد: hour12 دائمًا بين 1 و12؛ واللاحقة "ص" للفترة 0..11 و"م"
    للفترة 12..23؛ والدقائق بمyclic رقمين في النص.
    """
    _require_int(hour, "الساعة", 0, 23)
    _require_int(minute, "الدقائق", 0, 59)
    if hour < 12:
        hour12 = 12 if hour == 0 else hour
        suffix = "ص"
    else:
        hour12 = 12 if hour == 12 else hour - 12
        suffix = "م"
    text = str(hour12) + ":" + format(minute, "02d") + " " + suffix
    return {"hour12": hour12, "suffix": suffix, "text": text}
