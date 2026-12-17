"""Checksum utilities: positional sum checksum and Luhn validation (pure).

Small honest integrity helpers used across LUNA exports: بصمة مجموعية
موضعية حتمية للنصوص القصيرة، وتحقق Luhn الكامل لأرقام المعرفات الرقمية —
كلاهما بدوال صرفة، حدود صارمة، وأكواد أخطاء واضحة. لا تشفير هنا — هذه
فحوصات سلامة نسخة لا أسرار.

Design:
- positional_checksum: مجموع موزون بمضاعفات موضعية mod 10000، مخرَج ثابت
  الطول؛ مدخل فارغ مرفوض؛
- luhn_valid: خوارزمية Luhn القياسية على أرقام فقط (طول 2..19)؛
- luhn_check_digit: الرقم المكمل لأي جسم رقمي؛
- verify_pair: نص + بصمته → صحيح/خاطئ حتمي.
"""
from __future__ import annotations

# حدود صارمة.
_MAX_TEXT = 10_000
_MAX_DIGITS = 19
_MODULUS = 10_000


class ChecksumError(ValueError):
    """خطأ حساب البصمة أو التحقق: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def positional_checksum(text: str) -> str:
    """بصمة مجموعية موضعية حتمية: مجموع محارف موزونة mod 10000."""
    if not isinstance(text, str):
        raise ChecksumError("text_invalid", "النص يجب أن يكون نصًا")
    if not text.strip():
        raise ChecksumError("empty_text", "لا بصمة لنص فارغ")
    if len(text) > _MAX_TEXT:
        raise ChecksumError("text_too_long", "النص أطول من السقف: " + str(_MAX_TEXT))
    total = 0
    for index, char in enumerate(text):
        total += (ord(char) * (index + 1)) % _MODULUS
    return "{:04d}".format(total % _MODULUS)


def verify_checksum(text: str, checksum: str) -> bool:
    """يتحقق من مطابقة بصمة نص لقيمة معلنة (نص أرقام بطول 4)."""
    if not isinstance(checksum, str) or not checksum.isdigit() or len(checksum) != 4:
        raise ChecksumError("checksum_invalid", "البصمة نص أرقام بطول 4")
    return positional_checksum(text) == checksum


def luhn_check_digit(digits: str) -> int:
    """الرقم المكمل وفق Luhn لجسم رقمي (يُلحق يمينًا)."""
    if not isinstance(digits, str) or not digits.isdigit():
        raise ChecksumError("digits_invalid", "الجسم أرقام فقط")
    if not (1 <= len(digits) <= _MAX_DIGITS - 1):
        raise ChecksumError("length_invalid", "الطول بين 1 و " + str(_MAX_DIGITS - 1))
    total = 0
    doubled = True
    for char in reversed(digits):
        value = int(char)
        if doubled:
            value *= 2
            if value > 9:
                value -= 9
        total += value
        doubled = not doubled
    return (10 - total % 10) % 10


def luhn_valid(number: str) -> bool:
    """هل الرقم الكامل (بما فيه رقم التحقق) صالح وفق Luhn؟"""
    if not isinstance(number, str) or not number.isdigit():
        raise ChecksumError("number_invalid", "الرقم أرقام فقط")
    if not (2 <= len(number) <= _MAX_DIGITS):
        raise ChecksumError("length_invalid", "الطول بين 2 و " + str(_MAX_DIGITS))
    body = number[:-1]
    return int(number[-1]) == luhn_check_digit(body)


def attach_luhn(body: str) -> str:
    """يلحق رقم التحقق بجسم رقمي ويعيد الرقم الكامل."""
    return body + str(luhn_check_digit(body))


__all__ = [
    "ChecksumError",
    "positional_checksum",
    "verify_checksum",
    "luhn_check_digit",
    "luhn_valid",
    "attach_luhn",
]
