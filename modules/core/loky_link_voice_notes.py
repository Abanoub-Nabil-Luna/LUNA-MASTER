# -*- coding: utf-8 -*-
"""بيانات وصفية للرسائل الصوتية — النظام #21 (محلي فقط).

لا يعالج صوتًا فعليًا: يتحقق من صيغة المدة والسرعة، يحسب
الحجم التقديري من معدل البت، ويصيغ عنوان عرض عربي.
"""

from __future__ import annotations

from typing import Any, Dict

SUPPORTED_FORMATS = {"ogg", "mp3", "wav", "m4a"}
BITRATES = {"ogg": 24_000, "mp3": 64_000, "wav": 256_000, "m4a": 48_000}


class VoiceNoteError(ValueError):
    """خطأ تحقق في بيانات الرسالة الصوتية."""


def validate_duration(seconds: Any) -> int:
    """مدة بالثواني بين 1 و600؛ غير صالحة يرفع خطأ."""
    try:
        s = int(seconds)
    except (TypeError, ValueError):
        raise VoiceNoteError("مدة غير رقمية")
    if s < 1 or s > 600:
        raise VoiceNoteError("المدة خارج النطاق المسموح")
    return s


def validate_format(fmt: str) -> str:
    """صيغة مدعومة وإلا رفع خطأ."""
    f = (fmt or "").lower()
    if f not in SUPPORTED_FORMATS:
        raise VoiceNoteError("صيغة غير مدعومة: " + f)
    return f


def estimate_size(seconds: int, fmt: str) -> int:
    """حجم تقديري بالبايت = معدل بت الصيغة × المدة ÷ 8."""
    s = validate_duration(seconds)
    f = validate_format(fmt)
    return BITRATES[f] * s // 8


def display_title(seconds: int, fmt: str) -> str:
    """عنوان عربي مثل: رسالة صوتية، 1:05 (ogg)."""
    s = validate_duration(seconds)
    f = validate_format(fmt)
    return "رسالة صوتية، " + str(s // 60) + ":" + str(s % 60).zfill(2) + " (" + f + ")"


def playback_plan(seconds: int, speed: float = 1.0) -> Dict[str, Any]:
    """خطة تشغيل: مدة فعالة حسب السرعة المسموحة 0.5-2.0."""
    s = validate_duration(seconds)
    if speed < 0.5 or speed > 2.0:
        raise VoiceNoteError("سرعة تشغيل غير مسموحة")
    effective = int(round(s / speed))
    return {"duration_s": s, "speed": speed, "effective_s": effective,
            "supports_resume": True}
