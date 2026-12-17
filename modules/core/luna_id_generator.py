"""Deterministic ID generator with mod-97 check digits (pure, verifiable).

Issues readable sequential IDs like LUNA-000001-42 that carry their own
integrity check: رقم تحقق mod-97 مرفق بكل معرف، والتحقق يكتشف أي خطأ كتابة
بمنزلة واحدة. التسلسل حتمي من عدّاد داخلي ببادئة مسجلة، والبادئات فريدة
داخل المولد. بلا عشوائية إطلاقًا — قابل لإعادة الإنتاج والفحص.

Design:
- register_prefix: بادئة بنمط صارم، فريدة، بعدّاد يبدأ من 1؛
- next_id(prefix): معرف جديد بصيغة PREFIX-XXXXXX-CC حيث CC تحقق mod-97؛
- verify_id: فحص البنية والبادئة المسجلة والتحقق الرقمي؛
- سقوف صارمة على البادئات والعدادات؛ أخطاء بأكواد واضحة.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

# حدود صارمة.
_MAX_PREFIXES = 50
_MAX_SEQUENCE = 999_999
_PREFIX_RE = re.compile(r"^[A-Z][A-Z0-9]{1,11}$")
_ID_RE = re.compile(r"^([A-Z][A-Z0-9]{1,11})-([0-9]{6})-([0-9]{2})$")


class IdGenError(ValueError):
    """خطأ مولّد المعرفات: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def check_digits(body: str) -> str:
    """رقما تحقق mod-97 لجسم المعرف (بادئة-تسلسل)."""
    if not isinstance(body, str) or not body:
        raise IdGenError("body_invalid", "جسم المعرف نص غير فارغ")
    numeric = ""
    for char in body:
        if char.isdigit():
            numeric += char
        elif char.isalpha():
            numeric += str(ord(char.upper()) - ord("A") + 10)
        else:
            raise IdGenError("body_invalid", "جسم المعرف حروف وأرقام فقط")
    value = int(numeric) * 100
    remainder = value % 97
    check = 98 - remainder
    return "{:02d}".format(check)


@dataclass
class _PrefixState:
    """حالة بادئة: عدّادها الحالي."""

    counter: int = 0


@dataclass
class _GeneratorState:
    """حالة المولد: البادئات المسجلة."""

    prefixes: dict[str, _PrefixState] = field(default_factory=dict)


class DeterministicIdGenerator:
    """مولد معرفات حتمي متسلسل بأرقام تحقق مدمجة."""

    def __init__(self) -> None:
        self._state = _GeneratorState()

    def register_prefix(self, prefix: str) -> None:
        """يسجل بادئة جديدة فريدة بنمط صارم."""
        if not isinstance(prefix, str) or not _PREFIX_RE.match(prefix):
            raise IdGenError("prefix_invalid", "البادئة تطابق النمط " + _PREFIX_RE.pattern)
        if prefix in self._state.prefixes:
            raise IdGenError("prefix_duplicate", "البادئة مسجلة سابقًا: " + prefix)
        if len(self._state.prefixes) >= _MAX_PREFIXES:
            raise IdGenError("capacity_full", "سقف البادئات ممتلئ: " + str(_MAX_PREFIXES))
        self._state.prefixes[prefix] = _PrefixState()

    def next_id(self, prefix: str) -> str:
        """يصدر معرفًا تسلسليًا جديدًا للبادئة بأرقام تحقق."""
        state = self._state.prefixes.get(prefix)
        if state is None:
            raise IdGenError("prefix_unknown", "بادئة غير مسجلة: " + str(prefix))
        if state.counter >= _MAX_SEQUENCE:
            raise IdGenError("sequence_exhausted", "تسلسل البادئة نافد: " + prefix)
        state.counter += 1
        body = prefix + "-" + "{:06d}".format(state.counter)
        return body + "-" + check_digits(body)

    def verify_id(self, candidate: str) -> bool:
        """يتحقق من بنية معرف صادر عن بادئة مسجلة ومن رقم تحقيقه."""
        if not isinstance(candidate, str):
            raise IdGenError("id_invalid", "المعرف نص")
        match = _ID_RE.match(candidate)
        if not match:
            return False
        prefix, _sequence, provided = match.groups()
        if prefix not in self._state.prefixes:
            return False
        body = prefix + "-" + _sequence
        return check_digits(body) == provided

    def current_sequence(self, prefix: str) -> int:
        """آخر تسلسل صادر للبادئة (0 قبل أي إصدار)."""
        state = self._state.prefixes.get(prefix)
        if state is None:
            raise IdGenError("prefix_unknown", "بادئة غير مسجلة: " + str(prefix))
        return state.counter

    def __len__(self) -> int:
        return len(self._state.prefixes)


__all__ = [
    "IdGenError",
    "DeterministicIdGenerator",
    "check_digits",
]
