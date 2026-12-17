"""luna_credit_card — أدوات بطاقات: صياغة وفحص نوع وطول.

طبقة أعلى من luhn مع تحقق كامل. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def normalize(number_text):
    "أرقام فقط."
    return "".join(ch for ch in str(number_text or "") if ch.isdigit())


def card_type(number_text):
    "نوع البطاقة من البادئة والطول."
    digits = normalize(number_text)
    if not digits:
        raise ValueError("empty card number")
    if digits.startswith("4") and len(digits) in (13, 16, 19):
        return "visa"
    if digits[:2] in ("34", "37") and len(digits) == 15:
        return "amex"
    if digits[:2] in ("51", "52", "53", "54", "55") and len(digits) == 16:
        return "mastercard"
    if (digits.startswith("6011") or digits.startswith("65")) and len(digits) in (16, 19):
        return "discover"
    if digits.startswith("35") and 16 <= len(digits) <= 19:
        return "jcb"
    if digits.startswith("3") and len(digits) == 14:
        return "diners"
    return "unknown"


def validate_card(number_text):
    "فحص شامل: نوع وطول ولوهن. يرجع (صالح، نوع، سبب)."
    digits = normalize(number_text)
    if len(digits) < 12:
        return False, "unknown", "too short"
    kind = card_type(digits)
    if kind == "unknown":
        return False, kind, "unknown pattern"
    total = 0
    parity = len(digits) % 2
    for index, ch in enumerate(digits):
        value = int(ch)
        if index % 2 == parity:
            value *= 2
            if value > 9:
                value -= 9
        total += value
    if total % 10 != 0:
        return False, kind, "failed luhn"
    return True, kind, "ok"


def expiry_valid(month, year, current_year=2024, current_month=1):
    "هل تاريخ انتهاء مستقبلي؟"
    month = int(month)
    year = int(year)
    if month < 1 or month > 12:
        return False
    if year < 100:
        year += 2000
    if year != current_year:
        return year > current_year
    return month >= current_month


def cvv_length(card_type_name):
    "طول CVV المتوقع."
    table = {"visa": 3, "mastercard": 3, "amex": 4,
             "discover": 3, "jcb": 3, "diners": 3}
    return table.get(str(card_type_name))


def bin_of(number_text):
    "أول 6 أرقام (BIN)."
    digits = normalize(number_text)
    if len(digits) < 6:
        raise ValueError("too short for BIN")
    return digits[:6]


def issuer_hint(bin_text):
    "تلميح مصدر تقريبي من BIN (تعليمي)."
    digits = normalize(bin_text)[:6]
    if len(digits) < 6:
        return None
    if digits.startswith("4"):
        return "visa-network"
    if digits.startswith("51") or digits.startswith("55"):
        return "mastercard-network"
    return "other"


def pretty_card(number_text):
    "ينسق البطاقة حسب نوعها."
    digits = normalize(number_text)
    kind = card_type(digits) if len(digits) >= 12 else "unknown"
    if kind == "amex":
        return "-".join([digits[:4], digits[4:10], digits[10:15]])
    return "-".join(digits[i:i + 4] for i in range(0, len(digits), 4))


def anonymize(number_text):
    "يجهّل البطاقة للعرض."
    digits = normalize(number_text)
    if len(digits) < 8:
        return "*" * len(digits)
    return digits[:4] + "*" * (len(digits) - 8) + digits[-4:]


__all__ = [
    "normalize", "card_type", "validate_card", "expiry_valid", "cvv_length",
    "bin_of", "issuer_hint", "pretty_card", "anonymize",
]
