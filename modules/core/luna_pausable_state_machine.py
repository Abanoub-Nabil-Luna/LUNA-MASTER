# -*- coding: utf-8 -*-
"""وحدة LUNA — آلة حالات التشغيل والإيقاف (luna_pausable_state_machine).

جدول انتقالات حرفي بين "playing" و"paused" و"stopped" — منطق
خالص بلا سلاسل مغلقة.

العقد:
- الانتقالات المسموحة: من التشغيل إلى الإيقاف المؤقت أو التوقف؛
  ومن الإيقاف المؤقت إلى التشغيل أو التوقف؛ ومن التوقف إلى
  التشغيل فقط.
- البقاء في الحالة نفسها غير مسموح دائمًا.
- الحالة غير المعروفة (منهًا أو إليه) مرفوضة برسالة عربية تذكر
  الحالات الثلاث.
- offscreen بالكامل: بلا واجهات ولا ملفات.
"""

__all__ = ["StateMachineError", "STATES", "ALLOWED_TRANSITIONS", "can_transition"]


class StateMachineError(ValueError):
    """خطأ آلة الحالات — الرسائل عربية للمستخدم."""


STATES = ("playing", "paused", "stopped")

ALLOWED_TRANSITIONS = {
    "playing": ("paused", "stopped"),
    "paused": ("playing", "stopped"),
    "stopped": ("playing",),
}


def _require_state(state, position: str) -> None:
    """يفرض حالة معروفة."""
    if not isinstance(state, str):
        raise StateMachineError(position + " يجب أن تكون نصًا، ووصل: " + type(state).__name__)
    if state not in STATES:
        raise StateMachineError(
            position + " غير معروفة؛ الحالات المتاحة: playing وpaused وstopped"
        )


def can_transition(from_state: str, to_state: str) -> bool:
    """يفحص سماحية الانتقال بين حالتين معروفتين.

    أمثلة:
    - ("playing", "paused") تعطي True، و("stopped", "paused")
      تعطي False.

    العقد: الجدول حرفي؛ والبقاء في الحالة نفسها مرفوض منطقيًا
    (يعطي False لا خطأ).
    """
    _require_state(from_state, "الحالة المنطلقة")
    _require_state(to_state, "الحالة المنتهية")
    return to_state in ALLOWED_TRANSITIONS[from_state]
