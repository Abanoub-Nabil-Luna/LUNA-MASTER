# -*- coding: utf-8 -*-
"""تسمية الجلسات (S-ADJ) — أسماء جلسات حتمية قصيرة معرفة.

الجلسات تحتاج أسماء قصيرة معرفة (سجل، مراجعة، تجربة-1)؛ هذه
الوحدة تولّد اسمًا من نوع+عدّاد مرّر، تتحقق من الأسماء اليدوية،
وتمنع التكرار داخل مجموعة — حتمية بلا I/O.

العقد:
- الأنواع: log/review/experiment/misc — بأسماء عربية معلنة.
- الاسم المولد: {اسم-النوع}-{عداد:02d} — العداد من الخارج (لا ساعة).
- الاسم اليدوي: حرفان على الأقل، ≤ 40، بلا محارف تحكم.
- التكرار داخل مجموعة أسماء ⇒ رفض صريح مع التقرير.
"""
from __future__ import annotations

import re

__all__ = ["SessionNamingError", "TYPE_NAMES", "generate_session_name", "validate_manual_name",
           "ensure_unique"]

TYPE_NAMES = {"log": "سجل", "review": "مراجعة", "experiment": "تجربة", "misc": "متنوع"}
_TYPE_RE = re.compile(r"^[a-z]{3,10}$")
_CONTROL_RE = re.compile(r"[\u0000-\u001f\u007f]")


class SessionNamingError(ValueError):
    """اسم جلسة غير صالح — رسائل عربية."""


def generate_session_name(session_type: object, counter: object) -> str:
    """يولّد اسمًا من نوع وعداد — نوع أو عدّاد تالف يرفض."""
    type_text = str(session_type).strip() if isinstance(session_type, str) else ""
    if type_text not in TYPE_NAMES:
        raise SessionNamingError(f"نوع جلسة غير معروف: {session_type!r}")
    if not isinstance(counter, int) or isinstance(counter, bool) or not (1 <= counter <= 99):
        raise SessionNamingError(f"العداد بين 1 و99: {counter!r}")
    return f"{TYPE_NAMES[type_text]}-{counter:02d}"


def validate_manual_name(name: object) -> str:
    """يتحقق من اسم يدوي — يعيد النص المطبّع أو يرفض بأسباب."""
    text = str(name) if isinstance(name, str) else ""
    normalized = " ".join(text.split())
    if not normalized:
        raise SessionNamingError("الاسم فارغ")
    if _CONTROL_RE.search(normalized):
        raise SessionNamingError("الاسم يحمل محارف تحكم")
    if len(normalized) < 2:
        raise SessionNamingError(f"الاسم قصير جدًا: {normalized!r}")
    if len(normalized) > 40:
        raise SessionNamingError(f"الاسم أطول من 40: {len(normalized)}")
    return normalized


def ensure_unique(names: "list", candidate: object) -> str:
    """يضمن تفرد اسم ضمن مجموعة — المكرر يلاحق بـ -2, -3 حتميًا."""
    validated = validate_manual_name(candidate)
    if not isinstance(names, (list, tuple)):
        raise SessionNamingError("الأسماء ليست قائمة")
    existing = {validate_manual_name(name).lower() for name in names}
    if validated.lower() not in existing:
        return validated
    counter = 2
    while f"{validated}-{counter}".lower() in existing:
        counter += 1
    return f"{validated}-{counter}"
