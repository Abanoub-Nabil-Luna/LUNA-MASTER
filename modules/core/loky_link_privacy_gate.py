# -*- coding: utf-8 -*-
"""بوابة الخصوصية: ماذا يُشارك مع الخادم المحلي وماذا يبقى.

المبدأ من سجل التدقيق: إشعارات Push اختيارية بإذن المستخدم،
والخصوصية أولًا. هذه البوابة تدير موافقات صريحة منفصلة
(إشعارات، محتوى رسائل، تحليلات محلية)، وتصم أي شيء بلا
موافقة. لا شبكة ولا تسجيل — قرار محلي صرف.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

CONSENT_KEYS = frozenset({"push_notifications", "message_content", "local_analytics", "attachment_thumbs"})


class ConsentDecision(Enum):
    GRANTED = "ممنوح"
    DENIED = "مرفوض"
    MISSING = "غير مسؤول"


@dataclass
class ConsentRecord:
    """سجل موافقة: مفتاح، قرار، طابع زمني."""

    key: str
    decision: ConsentDecision
    at: float


class PrivacyGate:
    """بوابة موافقات منفصلة: كل استخدم يتطلب موافقته الخاصة."""

    def __init__(self, require_reask_on_change: bool = True) -> None:
        self._records: dict[str, ConsentRecord] = {}
        self._reask = require_reask_on_change

    def ask(self, key: str, granted: bool, at: float) -> ConsentRecord:
        """تسجيل رد صريح من المستخدم."""
        if key not in CONSENT_KEYS:
            raise ValueError("مفتاح موافقة غير معروف: " + key)
        decision = ConsentDecision.GRANTED if granted else ConsentDecision.DENIED
        record = ConsentRecord(key, decision, at)
        self._records[key] = record
        return record

    def decide(self, key: str) -> ConsentDecision:
        """قرار الاستخدام الآن: بلا سجل = غير مسؤول (الافتراضي: رفض فعل)."""
        r = self._records.get(key)
        if r is None:
            return ConsentDecision.MISSING
        return r.decision

    def allowed(self, key: str) -> bool:
        return self.decide(key) == ConsentDecision.GRANTED

    def revoke(self, key: str) -> bool:
        """سحب الموافقة في أي وقت."""
        if key not in CONSENT_KEYS:
            raise ValueError("مفتاح موافقة غير معروف: " + key)
        return self._records.pop(key, None) is not None

    def should_reask(self, key: str) -> bool:
        """هل يجب إعادة السؤال؟ (بلا سجل، أو مفعّل إعادة السؤال بعد الرفض)."""
        if key not in CONSENT_KEYS:
            raise ValueError("مفتاح موافقة غير معروف: " + key)
        r = self._records.get(key)
        if r is None:
            return True
        return self._reask and r.decision == ConsentDecision.DENIED

    def snapshot(self) -> dict[str, str]:
        """لقطة نصية للموافقات (للعرض في الإعدادات)."""
        return {k: self.decide(k).value for k in sorted(CONSENT_KEYS)}


def redact_for_display(text: str, keep_chars: int = 2) -> str:
    """تمويه نص لعرضه في واجهة الرفيق: أول حرفين فقط ثم نقاط.

    لا يُستخدم للأسرار الطويلة — للعناوين القصيرة فقط.
    """
    if keep_chars < 0:
        raise ValueError("عدد الأحرف المحفوظة سالب")
    if not text:
        return ""
    if len(text) <= keep_chars:
        return text
    return text[:keep_chars] + "•" * min(len(text) - keep_chars, 6)
