# -*- coding: utf-8 -*-
"""تفريغ تشخيصي محلي — النظام #21 (محلي فقط).

بناء تفريغ نصي من حالات ممررة مع إزالة أي حقول حساسة
(رموز، مفاتيح، مسارات مستخدم)، وترتيب مستقر وقابل للنسخ.
"""

from __future__ import annotations

from typing import Any, Dict, List

SENSITIVE_KEYS = {"token", "password", "api_key", "secret", "auth"}
REDACTED = "[محجوب]"


def scrub_mapping(data: Dict[str, Any]) -> Dict[str, Any]:
    """نسخة من القاموس مع حجب الحقول الحساسة (مقارنة صغيرة)."""
    out: Dict[str, Any] = {}
    for k, v in data.items():
        if str(k).lower() in SENSITIVE_KEYS:
            out[k] = REDACTED
        else:
            out[k] = v
    return out


def scrub_path(value: str) -> str:
    """إخفاء اسم مستخدم في مسارات ويندوز/يونكس."""
    s = value or ""
    if "\\" in s:
        parts = s.split("\\")
    elif "/" in s:
        parts = s.split("/")
    else:
        return s
    # المسار المنزلي: .../Users/<user>/...
    for i, p in enumerate(parts):
        if i >= 2 and parts[i - 2].lower() in ("users", "home"):
            parts[i] = "<user>"
    return "\\".join(parts) if "\\" in s else "/".join(parts)


def build_dump(sections: List[Dict[str, Any]]) -> str:
    """بناء نص التفريغ: [اسم القسم] ثم أزواج مفتاح=قيمة مرتبة.

    الحقول الحساسة تُحجب أولًا. الأقسام الفارغة تُهمَل.
    """
    lines: List[str] = []
    for sec in sections:
        name = sec.get("name") or "قسم"
        data = sec.get("data") or {}
        if not isinstance(data, dict) or not data:
            continue
        lines.append("[" + str(name) + "]")
        clean = scrub_mapping(data)
        for k in sorted(clean.keys(), key=str):
            v = clean[k]
            if isinstance(v, str):
                v = scrub_path(v)
            lines.append(str(k) + "=" + str(v))
    return "\n".join(lines)


def dump_size_ok(dump_text: str, max_chars: int = 20_000) -> bool:
    """هل التفريغ ضمن الحد المسموح للنسخ إلى الحافظة؟"""
    return 0 < len(dump_text) <= max_chars
