# -*- coding: utf-8 -*-
"""أعلام رسائل محلية — النظام #21 (محلي فقط).

أعلام لكل رسالة: نجمة، تثبيت، معدّلة، مع قواعد انتقال
وحصر وعدّادات. بلا قرص ولا شبكة.
"""

from __future__ import annotations

from typing import Any, Dict, List

MAX_FLAGS = 5_000


class MessageFlagsError(ValueError):
    """خطأ تحقق في أعلام الرسائل."""


class MessageFlags:
    """أعلام رسائل بمعرفات حصرية."""

    def __init__(self) -> None:
        self._flags: Dict[str, Dict[str, bool]] = {}

    def _check(self, msg_id: str) -> None:
        if not msg_id or len(msg_id) > 64:
            raise MessageFlagsError("معرّف رسالة غير صالح")
        if len(self._flags) >= MAX_FLAGS and msg_id not in self._flags:
            raise MessageFlagsError("بلغ السجل حده الأقصى")

    def _entry(self, msg_id: str) -> Dict[str, bool]:
        self._check(msg_id)
        return self._flags.setdefault(msg_id, {
            "starred": False, "pinned": False, "edited": False,
        })

    def set(self, msg_id: str, flag: str, value: bool) -> bool:
        """تعديل علم معروف بقيمة منطقية فقط."""
        if flag not in ("starred", "pinned", "edited"):
            return False
        self._entry(msg_id)[flag] = bool(value)
        return True

    def get(self, msg_id: str, flag: str) -> bool:
        """قراءة علم (رسالة غير معروفة = افتراضي مطفأ)."""
        if flag not in ("starred", "pinned", "edited"):
            raise MessageFlagsError("علم غير معروف: " + str(flag))
        return self._flags.get(msg_id, {}).get(flag, False)

    def starred_ids(self) -> List[str]:
        """المعرفات المميزة بنجمة بترتيب الإدراج."""
        return [k for k, v in self._flags.items() if v.get("starred")]

    def pinned_ids(self) -> List[str]:
        return [k for k, v in self._flags.items() if v.get("pinned")]

    def edited_count(self) -> int:
        return sum(1 for v in self._flags.values() if v.get("edited"))

    def clear_all(self, msg_id: str) -> bool:
        """تصفير أعلام رسالة؛ يعيد True إن كانت لها أعلام."""
        if msg_id in self._flags:
            self._flags[msg_id] = {"starred": False, "pinned": False, "edited": False}
            return True
        return False
