# -*- coding: utf-8 -*-
"""مسح انتهاء صلاحية الرسائل (جانب الخادم المحلي): قرارات
«ما يجب حذفه الآن» حسب مدد مسجلة، تقسيم الحذف لدفعات بسقف،
وتقرير ما تم — قرارات محلية 127.0.0.1 فقط، الحذف الفعلي في
طبقة التخزين، لا شبكة ولا أسرار. نظام #21.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


PRESETS_SECONDS = {"hour": 3600, "day": 86400, "week": 604800}


@dataclass(frozen=True)
class ExpiryRecord:
    message_id: str
    expires_at_ms: int


class ExpirySweeper:
    """ماسح انتهاء الصلاحية بدفعات محصورة."""

    def __init__(self, batch_cap: int = 50):
        if batch_cap < 1:
            raise ValueError("سقف الدفعة موجب")
        self._cap = batch_cap
        self._records: Dict[str, int] = {}

    def arm(self, message_id: str, preset: str, now_ms: int) -> Optional[int]:
        """تفعيل مدة على رسالة؛ None للإعداد المغلق (off)."""
        if not message_id.strip():
            raise ValueError("معرف الرسالة مطلوب")
        if now_ms < 0:
            raise ValueError("زمن سالب")
        if preset == "off":
            return None
        if preset not in PRESETS_SECONDS:
            raise ValueError("إعداد غير معروف: " + preset)
        at = now_ms + PRESETS_SECONDS[preset] * 1000
        self._records[message_id] = at
        return at

    def expired_now(self, now_ms: int) -> List[str]:
        """معرفات المنتهية الآن (تُنظف من السجل)."""
        if now_ms < 0:
            raise ValueError("زمن سالب")
        done = [mid for mid, at in self._records.items() if now_ms >= at]
        for mid in done:
            del self._records[mid]
        return done

    def sweep_batches(self, now_ms: int) -> List[List[str]]:
        """تقسيم المنتهية إلى دفعات بسقف — للتنفيذ التدريجي."""
        done = self.expired_now(now_ms)
        return [done[i:i + self._cap] for i in range(0, len(done), self._cap)]

    def seconds_left(self, message_id: str, now_ms: int) -> Optional[int]:
        """الثواني المتبقية؛ None إن لم تُسجَّل."""
        at = self._records.get(message_id)
        if at is None:
            return None
        return max(0, (at - now_ms) // 1000)

    def disarm(self, message_id: str) -> bool:
        return self._records.pop(message_id, None) is not None

    def armed_count(self) -> int:
        return len(self._records)

    def report(self, now_ms: int) -> Tuple[int, int]:
        """(الممسوحة الآن، المتبقية مسلحة)."""
        swept = len(self.expired_now(now_ms))
        return (swept, self.armed_count())
