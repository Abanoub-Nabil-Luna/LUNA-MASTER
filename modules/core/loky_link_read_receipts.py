# -*- coding: utf-8 -*-
"""إيصالات قراءة محلية — النظام #21 (محلي فقط).

تسجيل من قرأ رسالة ومتى، أول قارئ، عدد القراء بسقف،
وقراءة فريق. معرفات وطوابع محققة. بلا شبكة.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

MAX_READERS_PER_MESSAGE = 50
MAX_MESSAGES = 10_000


class ReadReceiptsError(ValueError):
    """خطأ تحقق في إيصالات القراءة."""


class ReadReceipts:
    """سجل قراءة لكل رسالة بسقف قراء."""

    def __init__(self) -> None:
        self._by_message: Dict[str, Dict[str, int]] = {}

    def _check(self, msg_id: str) -> None:
        if not msg_id or len(msg_id) > 64:
            raise ReadReceiptsError("معرّف رسالة غير صالح")
        if len(self._by_message) >= MAX_MESSAGES and msg_id not in self._by_message:
            raise ReadReceiptsError("بلغ السجل حده الأقصى")

    def mark_read(self, msg_id: str, reader_id: str, ts: int) -> bool:
        """تسجيل قارئ: أول قراءة تُحفظ، المكرر يُحدث الزمن."""
        self._check(msg_id)
        if not reader_id or len(reader_id) > 64:
            raise ReadReceiptsError("معرّف قارئ غير صالح")
        readers = self._by_message.setdefault(msg_id, {})
        if len(readers) >= MAX_READERS_PER_MESSAGE and reader_id not in readers:
            raise ReadReceiptsError("بلغ قراء الرسالة حدهم الأقصى")
        readers[reader_id] = int(ts)
        return True

    def readers(self, msg_id: str) -> List[str]:
        """معرفات القراء بترتيب أول قراءة تقريبًا (إدراج)."""
        return list(self._by_message.get(msg_id, {}).keys())

    def read_by(self, msg_id: str, reader_id: str) -> bool:
        return reader_id in self._by_message.get(msg_id, {})

    def first_reader(self, msg_id: str) -> Optional[str]:
        """أول قارئ (أصغر طابع زمني)."""
        readers = self._by_message.get(msg_id)
        if not readers:
            return None
        return min(readers.items(), key=lambda kv: kv[1])[0]

    def read_at(self, msg_id: str, reader_id: str) -> Optional[int]:
        return self._by_message.get(msg_id, {}).get(reader_id)

    def reader_count(self, msg_id: str) -> int:
        return len(self._by_message.get(msg_id, {}))

    def all_read(self, msg_ids: List[str]) -> bool:
        """هل قرأها شخص واحد على الأقل كلها؟"""
        return all(self.reader_count(m) > 0 for m in msg_ids)
