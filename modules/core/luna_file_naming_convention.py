# -*- coding: utf-8 -*-
"""قواعد تسمية الملفات (S-ADJ) — تطهير وحجز ويندوز حتمي.

أسماء الملفات تكسر الأنظمة؛ هذه القواعد تطهّر الاسم من
المحارف الممنوعة، تمنع الأسماء المحجوزة في ويندوز، تقطع
النقاط/الفراغات الطرفية، وتقترح لاحقة تصادم حتمية — بلا I/O.

العقد:
- الممنوع: محارف الشرطة المائلة والنقطتين والنجمة وسواها — تُستبدل بـ _ .
- المحجوز (جذر الاسم): CON PRN AUX NUL COM1-9 LPT1-9 ⇒ يُسبق بـ _ .
- الطول: ≤255؛ النقاط/الفراغات الطرفية تُقص.
- التصادم: لاحقة -2، -3 … حتمية مقابل أسماء موجودة مررة.
"""
from __future__ import annotations

__all__ = ["FileNamingConvention", "NamingError", "MAX_NAME_LEN",
           "FORBIDDEN_CHARS", "RESERVED_NAMES"]


MAX_NAME_LEN = 255
FORBIDDEN_CHARS = '\\/:"*?<>|'
RESERVED_NAMES = frozenset(
    ["CON", "PRN", "AUX", "NUL"]
    + [f"COM{i}" for i in range(1, 10)]
    + [f"LPT{i}" for i in range(1, 10)])


class NamingError(ValueError):
    """اسم ملف تالف — رسائل عربية."""


class FileNamingConvention:
    """قواعد تسمية ملفات — حتمية."""

    @staticmethod
    def sanitize(name: object) -> str:
        """يطهّر اسمًا: ممنوع⇒_، أطراف تُقص، محجوز يُسبق، حد 255."""
        if not isinstance(name, str):
            raise NamingError(f"الاسم نص: {name!r}")
        text = name.strip()
        if any(ord(char) < 32 for char in text):
            raise NamingError("الاسم يحمل محارف تحكم")
        cleaned = "".join("_" if char in FORBIDDEN_CHARS else char for char in text)
        cleaned = cleaned.strip(" .")
        if not cleaned:
            raise NamingError(f"الاسم فارغ بعد التطهير: {name!r}")
        stem = cleaned.split(".")[0].upper()
        if stem in RESERVED_NAMES:
            cleaned = "_" + cleaned
        if len(cleaned) > MAX_NAME_LEN:
            cleaned = cleaned[:MAX_NAME_LEN].rstrip(" .")
        return cleaned

    @staticmethod
    def resolve_collision(name: object, existing: object) -> str:
        """يحل تصادمًا: -2 ثم -3 … حتى تفرد — حتمي."""
        sanitized = FileNamingConvention.sanitize(name)
        if not isinstance(existing, (list, tuple, set)):
            raise NamingError("الأسماء الموجودة مجموعة")
        taken = {FileNamingConvention.sanitize(item).lower() for item in existing}
        if sanitized.lower() not in taken:
            return sanitized
        stem, dot, ext = sanitized.rpartition(".")
        counter = 2
        while True:
            if dot:
                proposal = f"{stem}-{counter}.{ext}"
            else:
                proposal = f"{sanitized}-{counter}"
            if proposal.lower() not in taken:
                return proposal
            counter += 1

    @staticmethod
    def split_extension(name: object) -> "dict":
        """يفصل الاسم عن الامتداد الأخير — بلا امتداد ⇒ ext فارغ."""
        sanitized = FileNamingConvention.sanitize(name)
        stem, dot, ext = sanitized.rpartition(".")
        if not dot or not stem:
            return {"stem": sanitized, "ext": ""}
        return {"stem": stem, "ext": ext}
