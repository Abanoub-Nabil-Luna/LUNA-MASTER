"""luna_luhn — خوارزمية Luhn للتحقق من الأرقام البطاقية والمعرفات الرقمية.

تنظيف فواصل، تحقق كامل، حساب رقم فحص ناقص، وإخفاء آمن.
مكتبة قياسية فقط، بلا اعتماديات. جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def digits_only(text):
    """يستخرج الأرقام فقط من نص (يزيل المسافات والشرطات)."""
    return "".join(ch for ch in str(text or "") if ch.isdigit())


def luhn_checksum(number):
    """يحسب مجموع Luhn لسلسلة أرقام كاملة (مع رقم الفحص)."""
    digits = digits_only(number)
    if not digits:
        raise ValueError("no digits provided")
    total = 0
    parity = len(digits) % 2
    for idx, ch in enumerate(digits):
        digit = ord(ch) - 48
        if idx % 2 == parity:
            digit *= 2
            if digit > 9:
                digit -= 9
        total += digit
    return total


def is_valid(number):
    """يتحقق من صحة رقم كامل وفق Luhn."""
    digits = digits_only(number)
    if len(digits) < 2:
        return False
    return luhn_checksum(digits) % 10 == 0


def compute_check_digit(partial):
    """يحسب رقم الفحص الناقص لرقم بدون آخر خانة."""
    digits = digits_only(partial)
    if not digits:
        raise ValueError("no digits provided")
    payload = digits + "0"
    total = luhn_checksum(payload)
    return str((10 - total % 10) % 10)


def complete(partial):
    """يرجع الرقم كاملًا بإضافة رقم الفحص."""
    digits = digits_only(partial)
    return digits + compute_check_digit(digits)


def mask(number, visible_last=4, char="*"):
    """يخفي الرقم مع إظهار آخر N خانة فقط."""
    digits = digits_only(number)
    if visible_last < 0:
        raise ValueError("visible_last must be >= 0")
    if len(digits) <= visible_last:
        return char * len(digits)
    hidden = char * (len(digits) - visible_last)
    return hidden + digits[-visible_last:]


def card_brand(number):
    """يخمّن نوع البطاقة من البادئة (مجموعة شائعة مختصرة)."""
    digits = digits_only(number)
    if digits.startswith("4"):
        return "visa"
    first2 = digits[:2]
    if first2 in {"51", "52", "53", "54", "55"} or (len(digits) >= 4 and 2221 <= int(digits[:4] or 0) <= 2720):
        return "mastercard"
    if digits[:2] in {"34", "37"}:
        return "amex"
    if digits.startswith("6011") or digits.startswith("65") or digits[:3] == "644":
        return "discover"
    if digits.startswith("2200") or digits.startswith("2204"):
        return "mada"
    return "unknown"


def luhn_valid_lengths(number, lengths):
    """يتحقق من Luhn مع طول مسموح محدد (مثل [13, 16, 19] لفيزا)."""
    digits = digits_only(number)
    return len(digits) in lengths and is_valid(digits)


def format_groups(number, size=4, sep=" "):
    """يقسّم الرقم إلى مجموعات مقروءة."""
    digits = digits_only(number)
    if size <= 0:
        raise ValueError("size must be positive")
    groups = [digits[i:i + size] for i in range(0, len(digits), size)]
    return sep.join(groups)


__all__ = [
    "digits_only", "luhn_checksum", "is_valid", "compute_check_digit",
    "complete", "mask", "card_brand", "luhn_valid_lengths", "format_groups",
]
