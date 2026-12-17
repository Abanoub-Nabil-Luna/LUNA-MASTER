# -*- coding: utf-8 -*-
"""تسمية أجهزة محلية — النظام #21 (محلي فقط).

توليد اسم عرض آمن لجهاز من طرازه، حصر الطول والحروف،
منع التكرار ضمن قائمة، واقتراح بدائل مرقمة.
"""

from __future__ import annotations

from typing import Any, List, Optional

MAX_NAME = 40


class DeviceNamingError(ValueError):
    """خطأ تحقق في تسمية الأجهزة."""


def clean_model_name(raw: Any) -> str:
    """تنظيف اسم طراز: حروف/أرقام/مسافات فقط، بحد طول."""
    if raw is None:
        return ""
    s = " ".join(str(raw).split())
    s = "".join(c for c in s if c.isalnum() or c in " -_").strip()
    return s[:MAX_NAME]


def suggest_name(base_name: str, taken: List[str]) -> str:
    """اقتراح اسم غير مستخدم: أساسي ثم لاحقات -2، -3…"""
    base = clean_model_name(base_name)
    if not base:
        raise DeviceNamingError("اسم أساس فارغ بعد التنظيف")
    if base not in taken:
        return base
    n = 2
    while True:
        candidate = base + " - " + str(n)
        if candidate not in taken and len(candidate) <= MAX_NAME:
            return candidate
        n += 1
        if n > 999:
            raise DeviceNamingError("تعذر توليد اسم فريد")


def is_valid_display_name(name: Any) -> bool:
    """اسم عرض صالح: 2..40 حرفًا بعد التنظيف، ليس أرقامًا فقط."""
    if not isinstance(name, str):
        return False
    s = clean_model_name(name)
    if not 2 <= len(s) <= MAX_NAME:
        return False
    return not s.isdigit()


def unique_names(names: List[str]) -> Optional[str]:
    """أول تكرار في قائمة أسماء، أو None إن فريدة."""
    seen = set()
    for n in names:
        key = clean_model_name(n).lower()
        if key in seen:
            return n
        seen.add(key)
    return None
