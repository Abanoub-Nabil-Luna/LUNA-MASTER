"""luna_camel_snake — تحويلات التسمية.

كامل وسنيك وكباب. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
import re as _re


def _words(text):
        "يستخرج الكلمات من أي تسمية."
        text = str(text).strip()
        if not text:
                return []
        text = text.replace("-", " ").replace("_", " ")
        text = _re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", text)
        return [word.lower() for word in text.split() if word]


def to_snake(text):
        "تحويل إلى snake_case."
        return "_".join(_words(text))


def to_kebab(text):
        "تحويل إلى kebab-case."
        return "-".join(_words(text))


def to_camel(text):
        "تحويل إلى camelCase."
        words = _words(text)
        if not words:
                return ""
        return words[0] + "".join(word.capitalize() for word in words[1:])


def to_pascal(text):
        "تحويل إلى PascalCase."
        return "".join(word.capitalize() for word in _words(text))


def to_constant(text):
        "تحويل إلى CONSTANT_CASE."
        return "_".join(word.upper() for word in _words(text))


def detect_case(text):
        "يكشف نوع التسمية الغالبة."
        text = str(text).strip()
        if not text:
                return "unknown"
        if "-" in text:
                return "kebab"
        if "_" in text:
                return "snake" if text == text.lower() else "constant"
        if text[0].isupper() and any(c.islower() for c in text[1:]):
                return "pascal"
        if any(c.isupper() for c in text):
                return "camel"
        return "lower"


__all__ = [
        "to_snake", "to_kebab", "to_camel", "to_pascal",
        "to_constant", "detect_case",
]
