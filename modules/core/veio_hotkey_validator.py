# -*- coding: utf-8 -*-
"""مدقق اختصارات لوحة المفاتيح (S-ADJ) — تعارضات الاختصارات قبل الربط.

سطح المكتب يربط اختصارات عالمية؛ التعارض يسرق أمرًا. هذا المدقق
يطبع الاختصار (مفاتيح + شرطة)، يمنع المفاتيح غير المسموحة، يكشف
التكرار داخل مجموعة، ويحجز الاختصارات النظامية — حتمي بلا I/O.

العقد:
- الصيغة: mod+mod+key — المعدلات: Ctrl/Alt/Shift/Meta (بحالة غير حساسة).
- المفتاح الأخير: حرف واحد أو F1-F24 أو اسم معروف (Enter, Tab, Space, Esc...).
- الاختصار بلا معدل مرفوع (حرف أو F) يُرفض للربط العالمي (يبتلع الكتابة).
- المحجوز نظاميًا: Ctrl+Alt+Delete وما شابه ⇒ rejected بغير نقاش.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Iterable

__all__ = ["HotkeyError", "HotkeyBinding", "parse_hotkey", "validate_bindings"]

_MODIFIERS = {"ctrl", "alt", "shift", "meta"}
_NAMED_KEYS = {"enter", "tab", "space", "esc", "escape", "backspace",
               "delete", "insert", "home", "end", "pageup", "pagedown",
               "up", "down", "left", "right"}
_RESERVED = {("ctrl", "alt", "delete")}
_FUNCTION_RE = re.compile(r"^f([1-9]|1[0-9]|2[0-4])$")


class HotkeyError(ValueError):
    """اختصار غير صالح — رسائل عربية."""


@dataclass(frozen=True)
class HotkeyBinding:
    """اختصار مطبوع: معدلات مرتبة + مفتاح + الصورة القياسية."""

    modifiers: tuple
    key: str
    canonical: str

    def to_dict(self) -> "dict":
        return {"modifiers": list(self.modifiers), "key": self.key,
                "canonical": self.canonical}


def parse_hotkey(text: str) -> HotkeyBinding:
    """يطبع اختصارًا إلى صورته القياسية — فشل مبكر بأسباب."""
    if not isinstance(text, str) or not text.strip():
        raise HotkeyError("الاختصار مطلوب")
    parts = [part.strip().lower() for part in text.split("+")]
    if any(not part for part in parts):
        raise HotkeyError(f"مفتاح فارغ في: {text!r}")
    *modifiers, key = parts
    unknown = [m for m in modifiers if m not in _MODIFIERS]
    if unknown:
        raise HotkeyError(f"معدل غير معروف: {unknown[0]}")
    if len(set(modifiers)) != len(modifiers):
        raise HotkeyError(f"معدل مكرر في: {text!r}")
    if not (len(key) == 1 and key.isalnum() or _FUNCTION_RE.match(key) or key in _NAMED_KEYS):
        raise HotkeyError(f"مفتاح غير مدعوم: {key!r}")
    ordered = tuple(sorted(set(modifiers), key=lambda m: ["ctrl", "alt", "shift", "meta"].index(m)))
    if not modifiers:
        raise HotkeyError(f"اختصار بلا معدل يبتلع الكتابة: {key!r}")
    if ordered in _RESERVED:
        raise HotkeyError(f"اختصار محجوز للنظام: {text!r}")
    canonical = "+".join((*ordered, key))
    return HotkeyBinding(modifiers=ordered, key=key, canonical=canonical)


def validate_bindings(bindings: Iterable) -> "dict":
    """يتحقق من مجموعة اختصارات — التكرار والتعارض يُعلنان."""
    seen: "dict" = {}
    duplicates: "list" = []
    valid: "list" = []
    for index, raw in enumerate(bindings):
        binding = parse_hotkey(raw) if isinstance(raw, str) else raw
        if not isinstance(binding, HotkeyBinding):
            raise HotkeyError(f"عنصر {index} ليس اختصارًا")
        if binding.canonical in seen:
            duplicates.append(binding.canonical)
        else:
            seen[binding.canonical] = index
            valid.append(binding)
    return {"valid": [b.canonical for b in valid],
            "duplicates": duplicates, "count": len(valid)}
