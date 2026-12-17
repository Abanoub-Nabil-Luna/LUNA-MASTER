# -*- coding: utf-8 -*-
"""موسّع متغيرات البيئة (S-ADJ) — استيفاء مراجع البيئة بقواعد آمنة.

ملفات الإعدادات تحيل لمتغيرات بيئة؛ هذا الموسّع يستوفي المراجع
من قاموس بيئة مرّر، يمنع التدوير الذاتي بحد عمق، ويصرّخ عند متغير
غائب بدل تخمين — حتمي وبلا وصول لبيئة النظام الفعلية.

العقد:
- الصيغة: متغير بأقواس معقوفة بعد المحرف الدولار فقط.
- البديل نصي دائمًا؛ القيم غير النصية في قاموس البيئة ⇒ خطأ.
- المتغير الغائب بلا افتراضي ⇒ خطأ صريح؛ الصيغة :-default تقدم افتراضيًا.
- حد عمق 5 للتدوير (أ→ب→أ) ⇒ خطأ صريح.
"""
from __future__ import annotations

import re
from typing import Mapping

__all__ = ["EnvError", "expand", "expand_map", "MAX_DEPTH"]

_PATTERN = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?\}")

_DOLLAR = "\x24"


MAX_DEPTH = 5


class EnvError(ValueError):
    """استيفاء بيئة غير صالح — رسائل عربية."""


def _expand_once(text: str, environ: Mapping, depth: int) -> str:
    if depth > MAX_DEPTH:
        raise EnvError(f"تدوير مراجع يتجاوز العمق {MAX_DEPTH}")
    missing: "list" = []

    def repl(match: "re.Match") -> str:
        name = match.group(1)
        default = match.group(2)
        if name in environ:
            value = environ[name]
            if not isinstance(value, str):
                raise EnvError(f"قيمة بيئة غير نصية لـ {name}: {type(value).__name__}")
            return value
        if default is not None:
            return default
        missing.append(name)
        return match.group(0)

    expanded = _PATTERN.sub(repl, text)
    if missing:
        raise EnvError("متغيرات غائبة: " + "، ".join(sorted(set(missing))))
    return expanded


def expand(text: str, environ: Mapping, depth: int = 0) -> str:
    """يستوفي مراجع بيئة في نص — بالتكرار حتى الاستقرار بحد عمق."""
    if not isinstance(text, str):
        raise EnvError("النص مطلوب")
    if not isinstance(environ, Mapping):
        raise EnvError("البيئة ليست خريطة")
    current = text
    for _ in range(MAX_DEPTH + 1):
        next_value = _expand_once(current, environ, depth)
        if next_value == current:
            return current
        current = next_value
    raise EnvError(f"تدوير مراجع لم يستقر بعد {MAX_DEPTH}")


def expand_map(values: Mapping, environ: Mapping) -> "dict":
    """يستوفي كل قيم خريطة نصية — القيم غير النصية تُرفض."""
    if not isinstance(values, Mapping):
        raise EnvError("القيم ليست خريطة")
    result: "dict" = {}
    for key, value in values.items():
        if not isinstance(value, str):
            raise EnvError(f"قيمة غير نصية للمفتاح {key!r}: {type(value).__name__}")
        result[key] = expand(value, environ)
    return result
