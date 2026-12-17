"""luna_card_mask — إخفاء أرقام البطاقات وتحقق Luhn المدمج.

تنسيقات إخفاء متعددة واكتشاف نوع الشبكة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import re as _re


def luhn_valid(number):
    "تحقق خوارزمية Luhn."
    digits = _re.sub(r"\D", "", str(number or ""))
    if len(digits) < 2:
        return False
    total = 0
    for index, ch in enumerate(reversed(digits)):
        d = int(ch)
        if index % 2 == 1:
            d *= 2
            if d > 9:
                d -= 9
        total += d
    return total % 10 == 0


def digits_only(text):
    "الأرقام فقط."
    return _re.sub(r"\D", "", str(text or ""))


def detect_network(number):
    "يكتشف شبكة البطاقة من البادئة."
    digits = digits_only(number)
    if digits.startswith("4"):
        return "visa"
    if _re.match(r"^5[1-5]", digits) or _re.match(r"^2[2-7]", digits):
        return "mastercard"
    if _re.match(r"^3[47]", digits):
        return "amex"
    if digits.startswith("6"):
        return "discover"
    if _re.match(r"^3(0[0-5]|[68])", digits):
        return "diners"
    if _re.match(r"^35", digits):
        return "jcb"
    if digits.startswith("62"):
        return "unionpay"
    return "unknown"


def mask(number, visible_last=4, char="*", keep_groups=False):
    "يخفي رقم بطاقة مع إظهار آخر خانات فقط."
    digits = digits_only(number)
    if not digits:
        return ""
    if visible_last < 0:
        raise ValueError("visible_last must be >= 0")
    if visible_last >= len(digits):
        raise ValueError("visible_last exceeds number length")
    shown = digits[-visible_last:]
    hidden_count = len(digits) - visible_last
    if keep_groups:
        total = hidden_count + len(shown)
        pattern = _group_pattern(len(digits))
        out = ""
        idx = 0
        for ch in pattern:
            if ch == "#":
                out += char if idx < hidden_count else shown[idx - hidden_count]
                idx += 1
            else:
                out += ch
        return out
    return char * hidden_count + shown


def _group_pattern(length):
    if length == 15:
        return "###############"
    if length == 16:
        return "####-####-####-####"
    return "#" * length


def mask_with_brand(number, char="*"):
    "إخفاء بصيغة الشبكة المعروفة (أمريكان إكسبريس 4-6-5)."
    digits = digits_only(number)
    network = detect_network(digits)
    if network == "amex" and len(digits) == 15:
        return char * 5 + "-" + char * 6 + "-" + digits[-5:]
    if network == "visa" and len(digits) == 16:
        return char * 4 + "-" + char * 8 + "-" + digits[-4:]
    return mask(digits, keep_groups=(len(digits) == 16), char=char)


def brand_label(number):
    "وسم الشبكة بالعربية."
    labels = {
        "visa": "فيزا", "mastercard": "ماستركارد", "amex": "أمريكان إكسبريس",
        "discover": "ديسكفر", "diners": "داينرز", "jcb": "جي سي بي",
        "unionpay": "يونيون باي", "unknown": "غير معروفة",
    }
    return labels[detect_network(number)]


def redact_logs(text):
    "يخفي أرقام البطاقات داخل نص سجل."
    data = str(text or "")
    pattern = _re.compile(r"\b(?:\d[ -]?){13,19}\b")
    def _sub(m):
        raw = m.group(0)
        digits = digits_only(raw)
        if len(digits) < 13 or not luhn_valid(digits):
            return raw
        return mask(digits[-4:].rjust(len(digits), "*"), visible_last=4)
    return pattern.sub(_sub, data)


def format_grouped(number, sep="-"):
    "تنسيق مجموعات رباعية."
    digits = digits_only(number)
    groups = [digits[i:i + 4] for i in range(0, len(digits), 4)]
    return sep.join(groups)


__all__ = [
    "luhn_valid", "digits_only", "detect_network", "mask", "mask_with_brand",
    "brand_label", "redact_logs", "format_grouped",
]
