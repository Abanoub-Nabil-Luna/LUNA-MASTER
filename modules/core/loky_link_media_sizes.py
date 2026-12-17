# -*- coding: utf-8 -*-
"""أحجام وسائط محلية — النظام #21 (محلي فقط).

تحويل بايتات إلى وحدات مقروءة، حدود قصوى لكل نوع وسائط،
وقرار قابلية الرفع بحسب النوع والحجم. حتمي بلا شبكة.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

TYPE_LIMITS: Dict[str, int] = {
    "image": 10 * 1024 * 1024,
    "audio": 20 * 1024 * 1024,
    "video": 50 * 1024 * 1024,
    "file": 10 * 1024 * 1024,
}


class MediaSizesError(ValueError):
    """خطأ تحقق في أحجام الوسائط."""


def limit_for(media_type: str) -> Optional[int]:
    """الحد الأقصى لنوع وسائط، أو None لغير معروف."""
    return TYPE_LIMITS.get((media_type or "").lower())


def is_uploadable(media_type: str, size_bytes: Any) -> bool:
    """قرار رفع: نوع معروف وحجم ضمن الحد."""
    lim = limit_for(media_type)
    if lim is None:
        return False
    if not isinstance(size_bytes, int) or isinstance(size_bytes, bool):
        return False
    return 0 < size_bytes <= lim


def reject_reason(media_type: str, size_bytes: int) -> Optional[str]:
    """سبب رفض عربي أو None إن مسموح."""
    if limit_for(media_type) is None:
        return "نوع وسائط غير معروف: " + str(media_type)
    if not isinstance(size_bytes, int) or size_bytes <= 0:
        return "حجم غير صالح"
    lim = TYPE_LIMITS[media_type.lower()]
    if size_bytes > lim:
        return "الحجم يتجاوز حد " + media_type + " (" + str(lim) + " بايت)"
    return None


def to_unit(size_bytes: int, unit: str) -> float:
    """تحويل إلى KB/MB/GB بقسمة 1024 متكررة."""
    u = (unit or "").lower()
    if u not in ("kb", "mb", "gb"):
        raise MediaSizesError("وحدة غير معروفة: " + str(unit))
    v = float(size_bytes)
    for _ in {"kb": 1, "mb": 2, "gb": 3}[u]:
        v /= 1024.0
    return round(v, 2)


def limits_summary() -> Dict[str, str]:
    """ملخص حدود عربي لكل نوع."""
    labels = {"image": "صور", "audio": "صوت", "video": "فيديو", "file": "ملفات"}
    return {labels[k]: str(to_unit(v, "mb")) + " ميغابايت"
            for k, v in TYPE_LIMITS.items()}
