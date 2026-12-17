# -*- coding: utf-8 -*-
"""الملخص اليومي المحلي: يجمع نشاط يوم واحد (رسائل مرسلة/
واردة، مرفقات، وقت تفاعل) وينتج نصًا موجزًا عربيًا وبنودًا
قابلة للعرض — محلي 127.0.0.1، لا شبكة ولا أسرار. نظام #21.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from typing import Dict, List, Tuple


@dataclass
class DailyActivity:
    """حصاد يوم واحد لكل محادثة."""
    day: date
    sent: int = 0
    received: int = 0
    attachments: int = 0
    voice_seconds: float = 0.0
    per_conversation: Dict[str, int] = field(default_factory=dict)

    def bump(self, conversation_id: str, direction: str, attachments: int = 0,
             voice_seconds: float = 0.0) -> None:
        """إضافة حدث رسالة واحد."""
        if direction == "sent":
            self.sent += 1
        elif direction == "received":
            self.received += 1
        else:
            raise ValueError("الاتجاه إما sent أو received")
        if attachments < 0 or voice_seconds < 0:
            raise ValueError("قيم غير سالبة")
        self.attachments += attachments
        self.voice_seconds += voice_seconds
        self.per_conversation[conversation_id] = \
            self.per_conversation.get(conversation_id, 0) + 1


class DailyDigestBuilder:
    """يبني الملخص اليومي من نشاط متراكم."""

    def __init__(self, max_lines: int = 5):
        if max_lines < 1:
            raise ValueError("حد الأسطر موجب")
        self._max = max_lines

    def total_messages(self, act: DailyActivity) -> int:
        return act.sent + act.received

    def busiest_conversation(self, act: DailyActivity) -> Tuple[str, int]:
        """أكثر محادثة نشاطًا؛ (", 0) إن كان اليوم خاليًا."""
        if not act.per_conversation:
            return ("", 0)
        cid = max(act.per_conversation.items(), key=lambda kv: kv[1])[0]
        return (cid, act.per_conversation[cid])

    def headline(self, act: DailyActivity) -> str:
        """سطر العنوان: «يوم نشط: 24 رسالة (10 مرسلة، 14 واردة)»."""
        t = self.total_messages(act)
        tone = "يوم نشط" if t >= 20 else ("يوم عادي" if t > 0 else "يوم هادئ")
        if t == 0:
            return tone + " — لا رسائل"
        return tone + ": " + str(t) + " رسالة (" + str(act.sent) + \
            " مرسلة، " + str(act.received) + " واردة)"

    def bullets(self, act: DailyActivity) -> List[str]:
        """بنود قصيرة للمرفقات والصوت وأكبر محادثة، بسقف أسطر."""
        out: List[str] = []
        if act.attachments:
            out.append("مرفقات: " + str(act.attachments))
        if act.voice_seconds >= 1:
            minutes = int(act.voice_seconds // 60)
            seconds = int(act.voice_seconds % 60)
            out.append("صوت: " + str(minutes) + "د " + str(seconds) + "ث")
        cid, n = self.busiest_conversation(act)
        if cid:
            out.append("أكثر محادثة: " + cid + " (" + str(n) + ")")
        return out[: self._max]

    def build_text(self, act: DailyActivity) -> str:
        """النص النهائي المعروض في بطاقة الملخص."""
        lines = [self.headline(act)] + self.bullets(act)
        return "\n".join(lines)
