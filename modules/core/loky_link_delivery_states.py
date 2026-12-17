# -*- coding: utf-8 -*-
"""حالات تسليم رسائل محلية — النظام #21 (محلي فقط).

آلة حالات صارمة لكل رسالة: sent → delivered → read،
مع failed وcancelled، ومنع أي رجوع أو قفز غير قانوني.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

TRANSITIONS = {
    "sent": {"delivered", "failed", "cancelled"},
    "delivered": {"read", "failed"},
    "read": set(),
    "failed": {"sent"},          # إعادة محاولة تُرجع إلى sent
    "cancelled": set(),
}
TERMINAL = {"read", "cancelled"}
MAX_TRACKED = 20_000


class DeliveryError(ValueError):
    """خطأ تحقق في حالة التسليم."""


class DeliveryStates:
    """حالة تسليم لكل معرف رسالة."""

    def __init__(self) -> None:
        self._states: Dict[str, str] = {}

    def _check(self, msg_id: str) -> None:
        if not msg_id or len(msg_id) > 64:
            raise DeliveryError("معرّف رسالة غير صالح")
        if len(self._states) >= MAX_TRACKED and msg_id not in self._states:
            raise DeliveryError("بلغ المتتبع حده الأقصى")

    def mark(self, msg_id: str, new_state: str) -> str:
        """انتقال حالة مع تحقق القواعد؛ يعيد الحالة الجديدة."""
        self._check(msg_id)
        if new_state not in TRANSITIONS:
            raise DeliveryError("حالة غير معروفة: " + str(new_state))
        cur = self._states.get(msg_id)
        if cur is None:
            if new_state != "sent":
                raise DeliveryError("أول حالة يجب أن تكون sent")
        elif cur in TERMINAL:
            raise DeliveryError("حالة نهائية لا تنتقل")
        elif new_state not in TRANSITIONS[cur]:
            raise DeliveryError("انتقال غير قانوني: " + cur + " → " + new_state)
        self._states[msg_id] = new_state
        return new_state

    def state_of(self, msg_id: str) -> Optional[str]:
        return self._states.get(msg_id)

    def is_terminal(self, msg_id: str) -> bool:
        return self._states.get(msg_id) in TERMINAL

    def retry(self, msg_id: str) -> str:
        """إعادة محاولة فاشل: failed → sent."""
        return self.mark(msg_id, "sent")

    def counts(self) -> Dict[str, int]:
        """عدّاد لكل حالة."""
        out = {s: 0 for s in TRANSITIONS}
        for s in self._states.values():
            out[s] += 1
        return out
