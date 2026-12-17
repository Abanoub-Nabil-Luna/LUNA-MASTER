"""luna_check_digit — خانات فحص معيارية متنوعة.

Mod11 وEAN/UPC وISBN10/13. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def mod11_check_digit(digits, weights_reversed=True):
    "خانة فحص Mod11 كلاسيكية."
    digits = [int(d) for d in str(digits) if d.isdigit()]
    if not digits:
        raise ValueError("no digits")
    if weights_reversed:
        weights = list(range(2, len(digits) + 2))
    else:
        weights = list(range(len(digits) + 1, 1, -1))
    total = sum(d * w for d, w in zip(reversed(digits), weights))
    remainder = total % 11
    if remainder <= 1:
        return 0
    return 11 - remainder


def mod11_valid(digits_with_check):
    "هل يمر Mod11؟"
    text = str(digits_with_check)
    if len(text) < 2 or not text[:-1].isdigit() or not text[-1].isdigit():
        return False
    return mod11_check_digit(text[:-1]) == int(text[-1])


def ean13_check_digit(digits12):
    "خانة فحص EAN-13."
    digits = [int(d) for d in str(digits12) if d.isdigit()]
    if len(digits) != 12:
        raise ValueError("need 12 digits")
    total = 0
    for index, d in enumerate(digits):
        total += d * (3 if index % 2 else 1)
    return (10 - total % 10) % 10


def ean13_valid(code):
    "هل EAN-13 صالح؟"
    text = str(code)
    if len(text) != 13 or not text.isdigit():
        return False
    return ean13_check_digit(text[:12]) == int(text[-1])


def upc_check_digit(digits11):
    "خانة فحص UPC-A."
    digits = [int(d) for d in str(digits11) if d.isdigit()]
    if len(digits) != 11:
        raise ValueError("need 11 digits")
    odd = sum(digits[0::2])
    even = sum(digits[1::2])
    total = odd * 3 + even
    return (10 - total % 10) % 10


def isbn10_check_digit(digits9):
    "خانة فحص ISBN-10 (قد تكون X)."
    digits = [int(d) for d in str(digits9) if d.isdigit()]
    if len(digits) != 9:
        raise ValueError("need 9 digits")
    total = sum((10 - index) * d for index, d in enumerate(digits))
    remainder = (11 - total % 11) % 11
    return "X" if remainder == 10 else remainder


def isbn10_valid(code):
    "هل ISBN-10 صالح؟"
    text = str(code).replace("-", "").replace(" ", "").upper()
    if len(text) != 10:
        return False
    if not text[:9].isdigit():
        return False
    return str(isbn10_check_digit(text[:9])) == text[-1]


def isbn13_check_digit(digits12):
    "خانة فحص ISBN-13 (نفس EAN-13)."
    return ean13_check_digit(digits12)


def isbn13_valid(code):
    "هل ISBN-13 صالح؟"
    return ean13_valid(str(code).replace("-", ""))


def luhn_digit(digits):
    "خانة فحص بنظام لوهن."
    digits = [int(d) for d in str(digits) if d.isdigit()]
    if not digits:
        raise ValueError("no digits")
    total = 0
    parity = (len(digits) + 1) % 2
    for index, d in enumerate(digits):
        value = d
        if index % 2 == parity:
            value *= 2
            if value > 9:
                value -= 9
        total += value
    return (10 - total % 10) % 10


def verhoeff_table_ready():
    "جاهزية جدول فيرهوف (تبسيط: دائمًا True)."
    return True


def iban_mod97_check(iban):
    "فحص IBAN بmod97 (تبسيط على أحرف لاتينية)."
    text = str(iban or "").replace(" ", "").upper()
    if len(text) < 5:
        return False
    rearranged = text[4:] + text[:4]
    numeric = ""
    for ch in rearranged:
        if ch.isdigit():
            numeric += ch
        elif "A" <= ch <= "Z":
            numeric += str(ord(ch) - 55)
        else:
            return False
    remainder = 0
    for chunk_start in range(0, len(numeric), 9):
        chunk = str(remainder) + numeric[chunk_start:chunk_start + 9]
        remainder = int(chunk) % 97
    return remainder == 1


__all__ = [
    "mod11_check_digit", "mod11_valid", "ean13_check_digit", "ean13_valid",
    "upc_check_digit", "isbn10_check_digit", "isbn10_valid",
    "isbn13_check_digit", "isbn13_valid", "luhn_digit",
    "verhoeff_table_ready", "iban_mod97_check",
]
