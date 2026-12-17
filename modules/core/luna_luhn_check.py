"""luna_luhn_check — خوارزمية لوهن للأرقام القياسية.

فحص بطاقات وأرقام هوية بحساب مجموع مرجّح. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def digits_only(text):
    "يستخرج الأرقام فقط."
    return "".join(ch for ch in str(text or "") if ch.isdigit())


def luhn_sum(number_text):
    "مجموع لوهن قبل خانة الفحص (لأول n-1 خانة)."
    digits = digits_only(number_text)
    if not digits:
        raise ValueError("no digits")
    total = 0
    parity = len(digits) % 2
    for index, ch in enumerate(digits):
        value = int(ch)
        if index % 2 == parity:
            value *= 2
            if value > 9:
                value -= 9
        total += value
    return total


def luhn_valid(number_text):
    "هل الرقم يمر فحص لوهن؟"
    digits = digits_only(number_text)
    if len(digits) < 2:
        return False
    return luhn_sum(digits) % 10 == 0


def check_digit(number_text):
    "يحسب خانة الفحص اللازمة."
    digits = digits_only(number_text)
    if not digits:
        raise ValueError("no digits")
    total = luhn_sum(digits + "0")
    return (10 - total % 10) % 10


def complete_number(number_text):
    "يكمل الرقم بخانة الفحص."
    return digits_only(number_text) + str(check_digit(number_text))


def mask_number(number_text, visible=4):
    "يخفي الأرقام ما عدا الأخيرة."
    digits = digits_only(number_text)
    visible = int(visible)
    if visible >= len(digits):
        return "*" * len(digits)
    return "*" * (len(digits) - visible) + digits[-visible:]


def brand_of(number_text):
    "يتعرف على نوع البطاقة من البادئة (تقديري)."
    digits = digits_only(number_text)
    if not digits:
        return None
    if digits.startswith("4"):
        return "visa"
    first_two = digits[:2]
    if first_two in ("34", "37"):
        return "amex"
    if first_two in ("51", "52", "53", "54", "55"):
        return "mastercard"
    if digits.startswith("6011") or digits.startswith("65"):
        return "discover"
    if digits.startswith("35"):
        return "jcb"
    if digits.startswith("3") and len(digits) >= 3 and digits[1] in "012345689":
        return "diners"
    return None


def brand_lengths(brand):
    "أطوال متوقعة لنوع البطاقة."
    table = {
        "visa": (13, 16, 19),
        "amex": (15,),
        "mastercard": (16,),
        "discover": (16, 19),
        "jcb": (16, 17, 18, 19),
        "diners": (14,),
    }
    return table.get(str(brand))


def format_grouped(number_text, sizes=(4, 4, 4, 4)):
    "ينسق الرقم بمجموعات."
    digits = digits_only(number_text)
    parts = []
    index = 0
    for size in sizes:
        parts.append(digits[index:index + size])
        index += size
    remainder = digits[index:]
    if remainder:
        parts.append(remainder)
    return "-".join(part for part in parts if part)


def is_test_number(number_text):
    "هل رقم اختباري شائع (4111... / 5500...)؟"
    digits = digits_only(number_text)
    return digits.startswith("4111111111111111") or digits.startswith("5500005555555559")


__all__ = [
    "digits_only", "luhn_sum", "luhn_valid", "check_digit",
    "complete_number", "mask_number", "brand_of", "brand_lengths",
    "format_grouped", "is_test_number",
]
