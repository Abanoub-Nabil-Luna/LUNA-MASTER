# -*- coding: utf-8 -*-
"""فهرس ألقاب جهات الاتصال (جانب الخادم المحلي): لقب معروف
لكل معرف، قواعد لقب (2..30)، بحث جزئي، وسقف — محلي
127.0.0.1 فقط، لا شبكة ولا أسرار. نظام #21.
"""
from __future__ import annotations

from typing import Dict, List, Optional


class NicknameIndex:
    """فهرس ألقاب محلي."""

    def __init__(self, max_nicknames: int = 200):
        if not (10 <= max_nicknames <= 5_000):
            raise ValueError("سقف معقول")
        self._max = max_nicknames
        self._nicks: Dict[str, str] = {}

    def set_nickname(self, contact_id: str, nickname: str) -> bool:
        """تعيين لقب؛ False لقواعد مخالفة أو امتلاء."""
        if not contact_id or not contact_id.strip():
            raise ValueError("معرف جهة الاتصال مطلوب")
        n = nickname.strip()
        if not (2 <= len(n) <= 30):
            return False
        if contact_id not in self._nicks and len(self._nicks) >= self._max:
            return False
        self._nicks[contact_id] = n
        return True

    def display_name(self, contact_id: str, original: str) -> str:
        """اللقب إن وُجد وإلا الأصلي."""
        return self._nicks.get(contact_id, original)

    def clear_nickname(self, contact_id: str) -> bool:
        if contact_id in self._nicks:
            del self._nicks[contact_id]
            return True
        return False

    def find(self, query: str) -> List[str]:
        """معرفات لقبها يحوي الاستعلام (غير حساس للحالة اللاتينية)."""
        q = query.strip().lower()
        if not q:
            return []
        return [cid for cid, nick in self._nicks.items() if q in nick.lower()]

    def nickname_of(self, contact_id: str) -> Optional[str]:
        return self._nicks.get(contact_id)

    def count(self) -> int:
        return len(self._nicks)

    def clear_all(self) -> int:
        n = len(self._nicks)
        self._nicks.clear()
        return n
