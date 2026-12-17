"""luna_iban_check — تحقق وتنسيق أرقام IBAN بخوارزمية MOD-97-10.

دعم أطوال الدول الشائعة مع التحقق البنيوي. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import re as _re

LENGTHS = {
    "EG": 29, "SA": 24, "AE": 23, "JO": 30, "KW": 30, "QA": 29,
    "GB": 22, "DE": 22, "FR": 27, "IT": 27, "ES": 24, "NL": 18,
    "BE": 16, "CH": 21, "TR": 26, "PK": 24, "TN": 24, "MA": 28,
}


def strip_format(text):
    "يزيل الفراغات والشرطات ويكبّر الحروف."
    return _re.sub(r"[\s-]", "", str(text or "")).upper()


def validate_structure(iban):
    "تحقق بنيوي: حروف الدولة، رقم تحقق، وطول دولة معروف."
    data = strip_format(iban)
    if not _re.match(r"^[A-Z]{2}[0-9]{2}[A-Z0-9]+$", data):
        return False
    country = data[:2]
    if country not in LENGTHS:
        return False
    return len(data) == LENGTHS[country]


def _char_to_value(ch):
    if ch.isdigit():
        return int(ch)
    return ord(ch) - ord("A") + 10


def mod97_check(iban):
    "تحقق MOD-97-10 (ISO 7064)."
    data = strip_format(iban)
    if not validate_structure(data):
        return False
    rearranged = data[4:] + data[:2] + "00"
    total = 0
    for ch in rearranged:
        total = (total * 10 + _char_to_value(ch)) % 97
    check = 98 - total
    expected = data[2:4]
    return "{:02d}".format(check) == expected


def generate_check_digits(country, bban):
    "يولّد رقمي التحقق لـ BBAN."
    country = str(country or "").upper()
    if country not in LENGTHS:
        raise ValueError("unknown country: " + country)
    bban = _re.sub(r"\s", "", str(bban or "")).upper()
    rearranged = bban + country + "00"
    total = 0
    for ch in rearranged:
        total = (total * 10 + _char_to_value(ch)) % 97
    check = 98 - total
    return "{:02d}".format(check)


def build(country, bban):
    "يبني IBAN كاملًا."
    country = str(country or "").upper()
    if country not in LENGTHS:
        raise ValueError("unknown country: " + country)
    clean = _re.sub(r"[\s-]", "", str(bban or "")).upper()
    if not _re.match(r"^[A-Z0-9]+$", clean):
        raise ValueError("BBAN has invalid characters")
    full = country + generate_check_digits(country, clean) + clean
    if not mod97_check(full):
        raise ValueError("built IBAN failed mod97 check")
    return full


def country_of(iban):
    "رمز الدولة أو None."
    data = strip_format(iban)
    if _re.match(r"^[A-Z]{2}", data):
        return data[:2]
    return None


def validate(iban):
    "تحقق غير رافع للخطأ."
    try:
        return mod97_check(iban)
    except Exception:
        return False


def format_groups(iban, group=4):
    "تنسيق بمجموعات أربع."
    data = strip_format(iban)
    if not data:
        return ""
    groups = [data[i:i + group] for i in range(0, len(data), group)]
    return " ".join(groups)


def mask(iban, visible_last=4, char="*"):
    "إخفاء IBAN."
    data = strip_format(iban)
    if visible_last < 0:
        raise ValueError("visible_last must be >= 0")
    if not data or visible_last >= len(data):
        raise ValueError("cannot mask: too short")
    return char * (len(data) - visible_last) + data[-visible_last:]


__all__ = [
    "LENGTHS", "strip_format", "validate_structure", "mod97_check",
    "generate_check_digits", "build", "country_of", "validate",
    "format_groups", "mask",
]
