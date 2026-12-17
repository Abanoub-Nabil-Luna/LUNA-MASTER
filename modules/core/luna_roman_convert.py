"""luna_roman_convert — تحويل بين الأرقام الرومانية والأرقام العربية.

ترميز وفكّ مع تحقق صارم من الصيغة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

VALUES = ((1000, "M"), (900, "CM"), (500, "D"), (400, "CD"),
          (100, "C"), (90, "XC"), (50, "L"), (40, "XL"),
          (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"))

VALID_PATTERN_SYMBOLS = set("IVXLCDM")


def to_roman(number):
    "يحوّل عددًا صحيحًا (1..3999) إلى روماني."
    number = int(number)
    if number < 1 or number > 3999:
        raise ValueError("out of range 1..3999: " + str(number))
    out = []
    for value, symbol in VALUES:
        while number >= value:
            out.append(symbol)
            number -= value
    return "".join(out)


def from_roman(text):
    "يحوّل رقمًا رومانيًا صالحًا إلى عدد صحيح."
    text = str(text or "").strip().upper()
    if not text:
        raise ValueError("empty roman numeral")
    if any(ch not in VALID_PATTERN_SYMBOLS for ch in text):
        raise ValueError("invalid symbol in: " + text)
    total = 0
    index = 0
    values = {sym: val for val, sym in VALUES}
    while index < len(text):
        current = values[text[index]]
        if index + 1 < len(text):
            nxt = values[text[index + 1]]
            if nxt > current:
                if text[index:index + 2] not in ("IV", "IX", "XL", "XC", "CD", "CM"):
                    raise ValueError("invalid pair: " + text[index:index + 2])
                total += nxt - current
                index += 2
                continue
        total += current
        index += 1
    if to_roman(total) != text:
        raise ValueError("malformed roman numeral: " + text)
    return total


def is_valid_roman(text):
    "هل الرقم الروماني صحيح الصيغة؟"
    try:
        from_roman(text)
        return True
    except ValueError:
        return False


def add(a, b):
    "يجمع رقمين رومانيين."
    return to_roman(from_roman(a) + from_roman(b))


def subtract(a, b):
    "يطرح رقمين رومانيين (يجب ألا يقل الناتج عن 1)."
    result = from_roman(a) - from_roman(b)
    if result < 1:
        raise ValueError("roman result below 1")
    return to_roman(result)


def range_roman(start, end):
    "قائمة أرقام رومانية لمدى شامل."
    start = int(start)
    end = int(end)
    if end < start:
        raise ValueError("end before start")
    return [to_roman(n) for n in range(start, end + 1)]


def to_subtractive_hint(text):
    "يشرح الترميز: قائمة (قيمة، رمز)."
    text = str(text or "").strip().upper()
    values = {sym: val for val, sym in VALUES}
    hints = []
    index = 0
    while index < len(text):
        if index + 1 < len(text) and text[index:index + 2] in ("IV", "IX", "XL", "XC", "CD", "CM"):
            hints.append((values[text[index + 1]] - values[text[index]], text[index:index + 2]))
            index += 2
        else:
            hints.append((values[text[index]], text[index]))
            index += 1
    return hints


__all__ = [
    "VALUES", "to_roman", "from_roman", "is_valid_roman",
    "add", "subtract", "range_roman", "to_subtractive_hint",
]
