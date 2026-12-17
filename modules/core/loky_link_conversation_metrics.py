# -*- coding: utf-8 -*-
"""مقاييس محادثات محلية — النظام #21 (محلي فقط).

مقاييس لكل محادثة: عدد الرسائل، المرفقات، متوسط طول،
آخر نشاط، وترتيب الأكثر نشاطًا. أرقام ممررة فقط.
"""

from __future__ import annotations

from typing import Any, Dict, List

MAX_CONVS = 2_000


class ConversationMetricsError(ValueError):
    """خطأ تحقق في مقاييس المحادثات."""


class ConversationMetrics:
    """مقاييس تراكمية لكل محادثة."""

    def __init__(self) -> None:
        self._stats: Dict[str, Dict[str, Any]] = {}

    def _entry(self, conv_id: str) -> Dict[str, Any]:
        if not conv_id or len(conv_id) > 64:
            raise ConversationMetricsError("معرّف محادثة غير صالح")
        if len(self._stats) >= MAX_CONVS and conv_id not in self._stats:
            raise ConversationMetricsError("بلغ المتتبع حده الأقصى")
        return self._stats.setdefault(conv_id, {
            "messages": 0, "attachments": 0, "chars": 0, "last_ts": 0,
        })

    def record_message(self, conv_id: str, text_len: int, ts: int) -> bool:
        """تسجيل رسالة بطول نص وزمن."""
        e = self._entry(conv_id)
        if not isinstance(text_len, int) or text_len < 0:
            raise ConversationMetricsError("طول نص غير صالح")
        e["messages"] += 1
        e["chars"] += text_len
        e["last_ts"] = max(e["last_ts"], int(ts))
        return True

    def record_attachment(self, conv_id: str, ts: int) -> bool:
        e = self._entry(conv_id)
        e["attachments"] += 1
        e["last_ts"] = max(e["last_ts"], int(ts))
        return True

    def snapshot(self, conv_id: str) -> Dict[str, Any]:
        """نسخة من المقاييس: متوسط الطول محسوب."""
        e = self._entry(conv_id)
        msgs = e["messages"]
        return {
            "messages": msgs,
            "attachments": e["attachments"],
            "last_ts": e["last_ts"],
            "avg_len": (e["chars"] // msgs) if msgs else 0,
        }

    def most_active(self, limit: int = 5) -> List[str]:
        """أعلى المحادثات نشاطًا (رسائل ثم مرفقات)."""
        if limit <= 0:
            return []
        ordered = sorted(self._stats.items(),
                         key=lambda kv: (-kv[1]["messages"], -kv[1]["attachments"]))
        return [c for c, _ in ordered[:limit]]

    def count(self) -> int:
        return len(self._stats)

    def reset(self, conv_id: str) -> bool:
        """تصفير مقاييس محادثة."""
        if conv_id in self._stats:
            del self._stats[conv_id]
            return True
        return False
