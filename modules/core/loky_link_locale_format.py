# -*- coding: utf-8 -*-
"""تنسيق محلي عربي — النظام #21 (محلي فقط).

تنسيق أرقام بفواصل، مدد زمنية مقروءة، وأحجام بايت،
بحتمية كاملة (بلا اعتماد على إعدادات النظام).
"""

from __future__ import annotations

from typing import Any


def group_thousands(value: Any) -> str:
    """فصل الآلاف بفاصلة: 1234567 → 1,234,567. يدعم السالب."""
    try:
        n = int(value)
    except (TypeError, ValueError):
        return ""
    sign = "-" if n < 0 else ""
    digits = str(abs(n))
    groups = []
    while len(digits) > 3:
        groups.insert(0, digits[-3:])
        digits = digits[:-3]
    groups.insert(0, digits)
    return sign + ",".join(groups)


def humanize_duration(seconds: Any) -> str:
    """مدة عربية مقروءة: ثوانٍ/دقائق/ساعات/أيام."""
    try:
        s = int(seconds)
    except (TypeError, ValueError):
        return "مدة غير صالحة"
    if s < 0:
        return "مدة غير صالحة"
    if s < 60:
        return str(s) + " ثانية"
    m = s // 60
    if m < 60:
        rest = s % 60
        base = str(m) + " دقيقة"
        return base + (" و" + str(rest) + " ثانية" if rest else "")
    h = m // 60
    if h < 24:
        rest = m % 60
        base = str(h) + " ساعة"
        return base + (" و" + str(rest) + " دقيقة" if rest else "")
    d = h // 24
    rest = h % 24
    base = str(d) + " يوم"
    return base + (" و" + str(rest) + " ساعة" if rest else "")


def humanize_bytes(value: Any) -> str:
    """حجم عربي مقروء بحدود وحدات ثابتة 1024."""
    try:
        b = int(value)
    except (TypeError, ValueError):
        return "حجم غير صالح"
    if b < 0:
        return "حجم غير صالح"
    if b < 1024:
        return str(b) + " بايت"
    units = [("كيلوبايت", 1), ("ميغابايت", 2), ("غيغابايت", 3)]
    v = float(b)
    for name, _ in units:
        v /= 1024.0
        if v < 1024 or name == "غيغابايت":
            return str(round(v, 1)) + " " + name
    return str(round(v, 1)) + " غيغابايت"


def relative_time(ts_seconds: Any, now_ts: Any) -> str:
    """زمن نسبي عربي: الآن/قبل X دقيقة/ساعة/يوم. حتمي من طابعين."""
    try:
        ts = int(ts_seconds)
        now = int(now_ts)
    except (TypeError, ValueError):
        return "زمن غير صالح"
    diff = now - ts
    if diff < 0:
        return "في المستقبل"
    if diff < 60:
        return "الآن"
    if diff < 3600:
        return "قبل " + str(diff // 60) + " دقيقة"
    if diff < 86_400:
        return "قبل " + str(diff // 3600) + " ساعة"
    return "قبل " + str(diff // 86_400) + " يوم"
