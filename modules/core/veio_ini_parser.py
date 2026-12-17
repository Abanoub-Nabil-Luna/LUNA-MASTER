# -*- coding: utf-8 -*-
"""محلل INI مصغّر (S-ADJ) — قراءة إعدادات نصية بلا مكتبة config.

إعدادات الجهاز القديمة تصل INI؛ هذا المحلل يدعم الأقسام والتعليقات
(; و #) والقيم المسطحة، يمنع التكرار الصامت، ويوفر استعلامًا نقطة
(قسم.مفتاح) — حتمي وبلا I/O.

العقد:
- قسم [name] ثم أسطر key=value — المسافات تُطبع من الطرفين.
- سطر بلا = خارج أي قسم ⇒ خطأ صريح (لا تخمين قسم افتراضي).
- مفتاح مكرر في نفس القسم ⇒ خطأ صريح؛ نفس المفتاح بقسمين مختلفين سليم.
- القيم تبقى نصوصًا — لا تحويل أنواع صامت.
"""
from __future__ import annotations

from typing import Mapping

__all__ = ["IniError", "parse_ini", "query_ini", "MAX_LINES"]

MAX_LINES = 5_000


class IniError(ValueError):
    """INI غير صالح — رسائل عربية صريحة."""


def parse_ini(text: str) -> dict:
    """يحلل نص INI إلى {قسم: {مفتاح: قيمة}} — فشل مبكر وواضح."""
    if not isinstance(text, str):
        raise IniError("النص مطلوب")
    lines = text.replace("\r\n", "\n").split("\n")
    if len(lines) > MAX_LINES:
        raise IniError(f"عدد الأسطر يتجاوز {MAX_LINES}")

    sections: dict = {}
    current: "object" = None
    current_name = ""
    for index, raw in enumerate(lines, start=1):
        line = raw.strip()
        if not line or line.startswith(";") or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]") and len(line) >= 3:
            current_name = line[1:-1].strip()
            if not current_name:
                raise IniError(f"سطر {index}: قسم بلا اسم")
            if current_name in sections:
                raise IniError(f"سطر {index}: قسم مكرر: {current_name}")
            current = sections.setdefault(current_name, {})
            continue
        if "=" not in line:
            raise IniError(f"سطر {index} بلا '=': {line[:30]!r}")
        if current is None:
            raise IniError(f"سطر {index}: مفتاح خارج أي قسم: {line[:30]!r}")
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip()
        if not key:
            raise IniError(f"سطر {index}: مفتاح فارغ")
        if key in current:
            raise IniError(f"سطر {index}: مفتاح مكرر في {current_name}: {key}")
        current[key] = value
    if not sections:
        raise IniError("لا أقسام في النص")
    return sections


def query_ini(sections: Mapping, dotted: str) -> str:
    """يستعلم قيمة قسم.مفتاح — الغائب يرفض برسالة واضحة."""
    if not isinstance(sections, Mapping):
        raise IniError("الأقسام ليست خريطة")
    if not isinstance(dotted, str) or "." not in dotted:
        raise IniError(f"استعلام بصيغة قسم.مفتاح: {dotted!r}")
    section_name, _, key = dotted.partition(".")
    section = sections.get(section_name.strip())
    if not isinstance(section, Mapping):
        raise IniError(f"قسم غير موجود: {section_name!r}")
    key = key.strip()
    if key not in section:
        raise IniError(f"مفتاح غير موجود في {section_name}: {key!r}")
    return str(section[key])


def to_flat(sections: Mapping) -> dict:
    """يفلطح الأقسام إلى مفاتيح قسم.مفتاح — مفروز حتميًا."""
    flat: dict = {}
    for section_name in sorted(sections):
        section = sections[section_name]
        if not isinstance(section, Mapping):
            raise IniError(f"قسم ليس خريطة: {section_name!r}")
        for key in sorted(section):
            flat[f"{section_name}.{key}"] = section[key]
    return flat
