# -*- coding: utf-8 -*-
"""وضع التركيز المحلي: يجمّد الإشعارات غير الحاسمة لمدة
محددة أو حتى انتهاء يدوي، مع قائمة استثناءات محصورة
(محادثات مثبتة مثلًا)، وقرارات «هل يُسمح بالتنبيه الآن» —
محلي 127.0.0.1 فقط، بلا شبكة ولا إشعارات فعلية. نظام #21.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import List, Optional, Set


@dataclass
class FocusSession:
    started_at: datetime
    ends_at: Optional[datetime]   # None = يدوي حتى الإيقاف
    allow_pinned: bool


class FocusModeGate:
    """بوابة وضع التركيز: جلسات واستثناءات وقرار التنبيه."""

    PRESETS_MINUTES = {"short": 30, "deep": 90, "long": 240}

    def __init__(self, max_pinned_exceptions: int = 5):
        if max_pinned_exceptions < 0:
            raise ValueError("حد الاستثناءات غير سالب")
        self._max_exc = max_pinned_exceptions
        self._session: Optional[FocusSession] = None
        self._exceptions: Set[str] = set()

    # ——— الجلسات ———

    def start(self, preset: str, now: datetime,
              allow_pinned: bool = False) -> FocusSession:
        """بدء جلسة بمدة محصورة، أو يدويًا بـ preset='manual'."""
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)
        if self._session is not None:
            raise RuntimeError("جلسة تركيز قائمة بالفعل")
        if preset == "manual":
            ends = None
        elif preset in self.PRESETS_MINUTES:
            ends = now + timedelta(minutes=self.PRESETS_MINUTES[preset])
        else:
            raise ValueError("إعداد غير معروف: " + preset)
        self._session = FocusSession(now, ends, allow_pinned)
        return self._session

    def stop(self, now: datetime) -> bool:
        """إيقاف الجلسة يدويًا؛ True إن كانت قائمة."""
        if self._session is None:
            return False
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)
        if self._session.ends_at is not None and self._session.ends_at <= now:
            self._session = None
            return False
        self._session = None
        return True

    def active(self, now: datetime) -> bool:
        """هل الجلسة قائمة وغير منتهية؟ (تنظيف تلقائي للمنتهية)"""
        if self._session is None:
            return False
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)
        if self._session.ends_at is not None and self._session.ends_at <= now:
            self._session = None
            return False
        return True

    def minutes_left(self, now: datetime) -> Optional[int]:
        """الدقائق المتبقية؛ None للجلسة اليدوية أو اللاأوجة."""
        if not self.active(now):
            return None
        if self._session is None or self._session.ends_at is None:
            return None
        return int((self._session.ends_at - now.replace(tzinfo=timezone.utc)
                    ).total_seconds() // 60)

    # ——— الاستثناءات ———

    def add_exception(self, conversation_id: str) -> bool:
        """إضافة محادثة مستثناة (بسقف)."""
        if not conversation_id.strip():
            raise ValueError("معرف مطلوب")
        if len(self._exceptions) >= self._max_exc:
            return False
        self._exceptions.add(conversation_id)
        return True

    def remove_exception(self, conversation_id: str) -> bool:
        if conversation_id in self._exceptions:
            self._exceptions.discard(conversation_id)
            return True
        return False

    # ——— القرار ———

    def allow_notification(self, conversation_id: str, is_pinned: bool,
                           now: datetime) -> str:
        """قرار التنبيه: allowed / deferred / silent."""
        if not self.active(now):
            return "allowed"
        if conversation_id in self._exceptions:
            return "allowed"
        if is_pinned and self._session is not None and self._session.allow_pinned:
            return "allowed"
        return "deferred"
