"""luna_case_convert — تحويل أنماط تسمية المعرفات.

camel/snake/kebab/pascal/const مع كشف تلقائي. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import re as _re


def detect_case(identifier):
    "يكشف نمط المعرف: camel/pascal/snake/kebab/upper/unknown."
    data = str(identifier or "")
    if not data:
        return "unknown"
    if "-" in data and data == data.lower():
        return "kebab"
    if "_" in data:
        if data == data.upper() and not data[0].isdigit():
            return "upper"
        return "snake"
    if data[0].isupper() and any(c.islower() for c in data):
        return "pascal"
    if data[0].islower() and any(c.isupper() for c in data):
        return "camel"
    if data == data.upper():
        return "upper"
    return "unknown"


def to_words(identifier):
    "يفكك أي نمط إلى كلمات."
    data = str(identifier or "").strip()
    if not data:
        return []
    data = data.replace("-", "_")
    parts = data.split("_")
    words = []
    for part in parts:
        if not part:
            continue
        words.extend(_re.findall(r"[A-Z]+(?=[A-Z][a-z])|[A-Z]?[a-z]+|[A-Z]+|\d+", part))
    return [w.lower() for w in words]


def to_camel(identifier):
    "إلى camelCase."
    words = to_words(identifier)
    if not words:
        return ""
    return words[0] + "".join(w.capitalize() for w in words[1:])


def to_pascal(identifier):
    "إلى PascalCase."
    return "".join(w.capitalize() for w in to_words(identifier))


def to_snake(identifier):
    "إلى snake_case."
    return "_".join(to_words(identifier))


def to_kebab(identifier):
    "إلى kebab-case."
    return "-".join(to_words(identifier))


def to_constant(identifier):
    "إلى CONSTANT_CASE."
    return "_".join(w.upper() for w in to_words(identifier))


def to_dot(identifier):
    "إلى dot.case."
    return ".".join(to_words(identifier))


def convert(identifier, target):
    "تحويل عام لأي نمط مدعوم."
    converters = {
        "camel": to_camel,
        "pascal": to_pascal,
        "snake": to_snake,
        "kebab": to_kebab,
        "constant": to_constant,
        "dot": to_dot,
    }
    if target not in converters:
        raise ValueError("unknown target: " + str(target))
    return converters[target](identifier)


def batch_convert(identifiers, target):
    "تحويل قائمة."
    return [convert(x, target) for x in identifiers]


def is_camel(identifier):
    "فحص camel."
    return detect_case(identifier) == "camel"


def is_snake(identifier):
    "فحص snake."
    return detect_case(identifier) == "snake"


__all__ = [
    "detect_case", "to_words", "to_camel", "to_pascal", "to_snake",
    "to_kebab", "to_constant", "to_dot", "convert", "batch_convert",
    "is_camel", "is_snake",
]
