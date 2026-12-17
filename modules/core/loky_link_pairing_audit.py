# -*- coding: utf-8 -*-
"""سجل تدقيق إقران محلي — النظام #21 (محلي فقط).

تسجيل أحداث إقران/إبطال بأفعال معروفة فقط، حد أقصى
للسجل، وقراءة مقلوبة (الأحدث أولًا). بلا شبكة ولا أسرار.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

ACTIONS = {"pair_start", "pair_success", "pair_failed", "revoke", "expire"}
MAX_LOG = 200


class PairingAuditError(ValueError):
    """خطأ تحقق في سجل تدقيق الإقران."""


class PairingAuditLog:
    """سجل أحداث بإجراء معروف وحد أقصى."""

    def __init__(self, capacity: int = MAX_LOG):
        if not isinstance(capacity, int) or not 10 <= capacity <= 1000:
            raise PairingAuditError("السعة 10..1000")
        self.capacity = capacity
        self._events: List[Dict[str, Any]] = []

    def record(self, action: str, device_id: str, ts: int,
               detail: Optional[str] = None) -> Dict[str, Any]:
        """تسجيل حدث؛ فعل غير معروف أو معرف فارغ يرفض."""
        if action not in ACTIONS:
            raise PairingAuditError("فعل غير معروف: " + str(action))
        if not device_id or len(device_id) > 64:
            raise PairingAuditError("معرّف جهاز غير صالح")
        ev = {
            "action": action,
            "device_id": device_id,
            "ts": int(ts),
            "detail": (detail or "")[:100],
        }
        self._events.append(ev)
        if len(self._events) > self.capacity:
            self._events.pop(0)  # إسقاط الأقدم
        return dict(ev)

    def latest_first(self, limit: int = 20) -> List[Dict[str, Any]]:
        """قراءة الأحدث أولًا بحد."""
        if limit <= 0:
            return []
        out = list(reversed(self._events))
        return [dict(e) for e in out[:limit]]

    def for_device(self, device_id: str) -> List[Dict[str, Any]]:
        """أحداث جهاز بعينه (الأحدث أولًا)."""
        return [dict(e) for e in reversed(self._events)
                if e["device_id"] == device_id]

    def count_action(self, action: str) -> int:
        """عد أحداث فعل معين."""
        if action not in ACTIONS:
            raise PairingAuditError("فعل غير معروف: " + str(action))
        return sum(1 for e in self._events if e["action"] == action)

    def size(self) -> int:
        return len(self._events)
