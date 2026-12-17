# -*- coding: utf-8 -*-
"""تنسيق الأرقام للعربية (S-ADJ) — أرقام ونِسب ومدد بصيغة عربية حتمية.

الواجهة العربية تعرض أرقامًا بأشكال مختلفة؛ هذه الوحدة تنسّق
(فواصل آلاف، نسب، مدد زمنية، أحجام بايت) بقواعد معلنة ودون أي
تحويل ترميز غامض — حتمية كاملة وبلا I/O.

العقد:
- فواصل الآلاف: كل 3 خانات؛ الأرقام السالبة بعلامة سالب عادية.
- النسب: من 0 إلى 1 (نقطة عائمة) تُعرض بنسبة مئوية بخانة واحدة.
- المدد: ثوانٍ ⇒ "س د ص" بأجزاء صريحة — القيم السالبة مرفوضة.
- الأحجام: بايت ⇒ وحدات ثنائية (KiB/MiB) بحد أدنى عرض.
"""
from __future__ import annotations

__all__ = ["FormatError", "group_thousands", "format_percent", "format_duration", "format_bytes"]


class FormatError(ValueError):
    """قيمة غير قابلة للتنسيق — رسائل عربية."""


def group_thousands(value: object) -> str:
    """يفصل آلاف عدد صحيح — القيم غير الصحيحة مرفوضة."""
    if isinstance(value, bool) or not isinstance(value, int):
        raise FormatError(f"مطلوب عدد صحيح: {value!r}")
    sign = "-" if value < 0 else ""
    digits = str(abs(value))
    groups: "list" = []
    while digits:
        groups.append(digits[-3:])
        digits = digits[:-3]
    return sign + ",".join(reversed(groups))


def format_percent(ratio: object, decimals: int = 1) -> str:
    """نسبة 0..1 ⇒ نص مئوي — خارج المدى رفض صريح."""
    if isinstance(ratio, bool) or not isinstance(ratio, (int, float)):
        raise FormatError(f"النسبة عدد: {ratio!r}")
    if not (0.0 <= float(ratio) <= 1.0):
        raise FormatError(f"النسبة خارج [0,1]: {ratio!r}")
    if not isinstance(decimals, int) or isinstance(decimals, bool) or not (0 <= decimals <= 3):
        raise FormatError(f"عدد الخانات بين 0 و3: {decimals!r}")
    percent = float(ratio) * 100
    return f"{percent:.{decimals}f}%"


def format_duration(seconds: object) -> str:
    """ثوانٍ ⇒ مدة عربية مقروءة: س، د، ص — الصفر 'صفر ثوانٍ'."""
    if isinstance(seconds, bool) or not isinstance(seconds, (int, float)):
        raise FormatError(f"المدة عدد: {seconds!r}")
    if seconds < 0:
        raise FormatError("المدة لا تكون سالبة")
    total = int(seconds)
    hours = total // 3600
    minutes = (total % 3600) // 60
    secs = total % 60
    parts: "list" = []
    if hours:
        parts.append(f"{hours} ساعة" if hours != 1 or True else "ساعة")
    if minutes:
        parts.append(f"{minutes} دقيقة")
    if secs or not parts:
        parts.append(f"{secs} ثانية")
    return " و".join(parts)


def format_bytes(size: object) -> str:
    """بايت ⇒ حجم مقروء بوحدات ثنائية — حتى TiB."""
    if isinstance(size, bool) or not isinstance(size, int) or size < 0:
        raise FormatError(f"الحجم عدد صحيح غير سالب: {size!r}")
    units = ("B", "KiB", "MiB", "GiB", "TiB")
    value = float(size)
    unit_index = 0
    while value >= 1024 and unit_index < len(units) - 1:
        value /= 1024
        unit_index += 1
    if unit_index == 0:
        return f"{int(value)} B"
    return f"{value:.1f} {units[unit_index]}"
