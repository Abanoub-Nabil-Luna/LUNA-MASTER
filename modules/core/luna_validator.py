"""luna_validator — قواعد تحقق نصية مركبة.

مطلوب، طول، نمط، مدى، وقواعد مخصصة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import re as _re


class Field:
    "وصف حقل وقواعده."

    def __init__(self, name):
        self.name = str(name or "").strip()
        if not self.name:
            raise ValueError("field needs a name")
        self.rules = []

    def required(self):
        "إلزامي."
        self.rules.append(("required", None))
        return self

    def min_length(self, value):
        "طول أدنى."
        self.rules.append(("min_length", int(value)))
        return self

    def max_length(self, value):
        "طول أقصى."
        self.rules.append(("max_length", int(value)))
        return self

    def pattern(self, regex):
        "نمط تعبير منتظم."
        self.rules.append(("pattern", regex))
        return self

    def one_of(self, options):
        "من قائمة قيم."
        self.rules.append(("one_of", list(options)))
        return self

    def custom(self, func):
        "دالة تحقق ترجع True/False."
        self.rules.append(("custom", func))
        return self

    def check(self, value):
        "يفحص قيمة ويرجع قائمة أخطاء (فارغة = سليم)."
        errors = []
        text = "" if value is None else str(value)
        for kind, arg in self.rules:
            if kind == "required":
                if not text.strip():
                    errors.append(self.name + ": مطلوب")
            elif kind == "min_length":
                if len(text) < arg:
                    errors.append(self.name + ": أقصر من " + str(arg))
            elif kind == "max_length":
                if len(text) > arg:
                    errors.append(self.name + ": أطول من " + str(arg))
            elif kind == "pattern":
                if text and not _re.match(arg, text):
                    errors.append(self.name + ": لا يطابق النمط")
            elif kind == "one_of":
                if text and text not in arg:
                    errors.append(self.name + ": قيمة غير مسموحة")
            elif kind == "custom":
                if text and not arg(text):
                    errors.append(self.name + ": فشل التحقق المخصص")
        return errors


class Schema:
    "مجموعة حقول تفحص قاموسًا كاملًا."

    def __init__(self):
        self.fields = []

    def add(self, field):
        "يضيف حقلًا."
        if not isinstance(field, Field):
            raise ValueError("expected Field")
        self.fields.append(field)
        return self

    def validate(self, data):
        "يفحص قاموسًا؛ يرجع (سليم، أخطاء)."
        data = data or {}
        errors = []
        for field in self.fields:
            errors.extend(field.check(data.get(field.name)))
        return (not errors), errors


EMAIL_RE = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


def is_email(text):
    "بريد تقريبي."
    return bool(_re.match(EMAIL_RE, str(text or "")))


def is_digits(text, exact=None):
    "أرقام فقط بطول اختياري."
    text = str(text or "")
    if not text.isdigit():
        return False
    return exact is None or len(text) == int(exact)


def is_alnum(text):
    "أحرف وأرقام فقط."
    return str(text or "").isalnum()


def no_spaces(text):
    "بلا مسافات."
    return " " not in str(text or "")


__all__ = [
    "Field", "Schema", "EMAIL_RE", "is_email", "is_digits",
    "is_alnum", "no_spaces",
]
