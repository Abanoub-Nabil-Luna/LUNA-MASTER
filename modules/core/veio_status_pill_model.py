# -*- coding: utf-8 -*-
"""وحدة VEIO — نموذج شارة الحالة (veio_status_pill_model).

يبني بيانات شارة حالة صغيرة (pill) من اسم حالة وعدد اختياري: ملصق
عربي ولون نبرة ثابتان لكل حالة، ونص جاهز للعرض — بيانات خالصة بلا
واجهة ولا ساعة.

العقد:
- الحالات المسموحة خمس فقط في STATE_TABLE؛ وغيرها مرفوض برسالة
  تذكر المسموح.
- العدد اختياري: None يعني بلا أقواس؛ والعدد الصحيح ≥ 0 يظهر بين
  قوسين في نهاية الملصق.
- النبرة نص ثابت لكل حالة لا يتغير أبدًا.
- أي إدخال غير صحيح يرفع StatusPillError برسالة عربية.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

from typing import Dict, Optional

__all__ = ["StatusPillError", "STATE_TABLE", "build_pill", "tone_for_state", "sorted_states"]


class StatusPillError(ValueError):
    """خطأ نموذج الشارة — الرسائل عربية للمستخدم."""


STATE_TABLE: Dict[str, Dict[str, str]] = {
    "ok": {"label": "سليم", "tone": "green"},
    "warn": {"label": "تحذير", "tone": "amber"},
    "error": {"label": "خطأ", "tone": "red"},
    "info": {"label": "معلومة", "tone": "blue"},
    "idle": {"label": "خامل", "tone": "gray"},
}


def _require_state(state) -> str:
    """يفرض حالة معروفة ويبعث ملصقها."""
    if not isinstance(state, str):
        raise StatusPillError("الحالة يجب أن تكون نصًا، ووصل: " + type(state).__name__)
    if state not in STATE_TABLE:
        allowed = "، ".join(sorted(STATE_TABLE.keys()))
        raise StatusPillError("حالة غير معروفة: " + state + " — المسموح: " + allowed)
    return state


def _require_count(count) -> None:
    """يفرض عددًا صحيحًا غير سالب أو غيابًا تامًا (None)."""
    if count is None:
        return
    if not isinstance(count, int) or isinstance(count, bool):
        raise StatusPillError("العدد يجب أن يكون عددًا صحيحًا أو غائبًا")
    if count < 0:
        raise StatusPillError("العدد لا يمكن أن يكون سالبًا، ووصل: " + str(count))


def build_pill(state: str, count: Optional[int] = None) -> Dict[str, object]:
    """يبني بيانات الشارة: الحالة والملصق والنبرة والنص الجاهز.

    أمثلة:
    - ("ok", None) تعطي نص "سليم".
    - ("warn", 3) تعطي نص "تحذير (3)".

    العقد: الملصق والنبرة يأتيان من STATE_TABLE حرفيًا؛ والنص =
    الملصق أو الملصق + " (عدد)".
    """
    _require_state(state)
    _require_count(count)
    entry = STATE_TABLE[state]
    label = entry["label"]
    if count is None:
        text = label
    else:
        text = label + " (" + str(count) + ")"
    return {"state": state, "label": label, "tone": entry["tone"], "text": text}


def tone_for_state(state: str) -> str:
    """يعيد نبرة اللون الثابت للحالة.

    العقد: النبرة تساوي قيمة tone في STATE_TABLE لنفس الحالة.
    """
    _require_state(state)
    return STATE_TABLE[state]["tone"]


def sorted_states() -> list:
    """يعرض أسماء الحالات مرتبة أبجديًا.

    العقد: القائمة ثابتة الحجم (5) والترتيب حتمي في كل استدعاء.
    """
    return sorted(STATE_TABLE.keys())
