"""luna_phone_e164 — تطبيع وتحقق أرقام الهاتف بصيغة E.164 مع دعم مصر.

يعالج الرموز الدولية، الأصفار البادئة، والفواصل. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import re as _re

DIAL_CODES = {
    "EG": "20", "SA": "966", "AE": "971", "JO": "962", "KW": "965",
    "QA": "974", "BH": "973", "OM": "968", "US": "1", "GB": "44",
    "DE": "49", "FR": "33", "TR": "90", "MA": "212", "DZ": "213",
}

_NATIONAL_LENGTHS = {
    "EG": 10, "SA": 9, "AE": 9, "JO": 9, "KW": 8, "QA": 8,
    "BH": 8, "OM": 8, "US": 10, "GB": 10, "DE": 11, "FR": 9,
    "TR": 10, "MA": 9, "DZ": 9,
}


def digits_only(text):
    "يستخرج الأرقام فقط."
    return _re.sub(r"\D", "", str(text or ""))


def normalize(raw, country="EG"):
    "يطبّع رقمًا إلى E.164 مثل +201001234567."
    if country not in DIAL_CODES:
        raise ValueError("unknown country: " + str(country))
    digits = digits_only(raw)
    if not digits:
        raise ValueError("no digits in input")
    code = DIAL_CODES[country]
    if raw.strip().startswith("+"):
        if not digits.startswith(code):
            raise ValueError("international number does not match country code")
        national = digits[len(code):]
    elif digits.startswith("00"):
        rest = digits[2:]
        if not rest.startswith(code):
            raise ValueError("international number does not match country code")
        national = rest[len(code):]
    elif digits.startswith(code) and len(digits) > _NATIONAL_LENGTHS[country]:
        national = digits[len(code):]
    else:
        national = digits.lstrip("0")
    expected = _NATIONAL_LENGTHS[country]
    if len(national) != expected:
        raise ValueError("national length " + str(len(national)) + " != " + str(expected) + " for " + country)
    if not national.isdigit():
        raise ValueError("non-digit characters remain")
    return "+" + code + national


def is_valid(raw, country="EG"):
    "تحقق غير رافع للخطأ."
    try:
        normalize(raw, country)
        return True
    except ValueError:
        return False


def country_of(e164):
    "يخمّن الدولة من رقم E.164 بجدول الرموز."
    digits = digits_only(e164)
    if not digits:
        return None
    matches = [c for c, code in DIAL_CODES.items() if digits.startswith(code)]
    if not matches:
        return None
    matches.sort(key=lambda c: -len(DIAL_CODES[c]))
    return matches[0]


def national_part(e164, country=None):
    "الجزء الوطني من رقم E.164."
    digits = digits_only(e164)
    c = country or country_of(e164)
    if c is None:
        raise ValueError("cannot determine country")
    code = DIAL_CODES[c]
    if not digits.startswith(code):
        raise ValueError("not a " + c + " number")
    return digits[len(code):]


def format_local(e164, country=None, sep=" "):
    "تنسيق محلي مجموعات."
    national = national_part(e164, country)
    groups = [national[i:i + 2] for i in range(0, len(national), 2)]
    return sep.join(groups)


def mask(e164, visible=4, char="*"):
    "إخفاء الرقم مع إظهار آخر خانات."
    if visible < 0:
        raise ValueError("visible must be >= 0")
    shown = e164[-visible:] if visible else ""
    hidden = char * max(len(e164) - visible, 0)
    return hidden + shown


def compare(a, b):
    "هل رقمان يمثلان نفس الرقم بعد التطبيع؟"
    return digits_only(a).lstrip("0") == digits_only(b).lstrip("0")


__all__ = [
    "DIAL_CODES", "digits_only", "normalize", "is_valid", "country_of",
    "national_part", "format_local", "mask", "compare",
]
