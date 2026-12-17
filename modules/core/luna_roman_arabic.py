"""luna_roman_arabic — أرقام رومانية مزدوجة.

ترميز وفك مع تحقق. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

VALUES = [
        (1000, "M"), (900, "CM"), (500, "D"), (400, "CD"),
        (100, "C"), (90, "XC"), (50, "L"), (40, "XL"),
        (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"),
]

REVERSE = {symbol: value for value, symbol in VALUES}


def to_roman(number):
        "عدد 1..3999 إلى روماني."
        number = int(number)
        if not (1 <= number <= 3999):
                raise ValueError("out of range 1..3999")
        out = []
        for value, symbol in VALUES:
                count, number = divmod(number, value)
                out.append(symbol * count)
        return "".join(out)


def from_roman(text):
        "روماني إلى عدد مع تحقق صارم."
        text = str(text).strip().upper()
        if not text:
                raise ValueError("empty roman numeral")
        total = 0
        index = 0
        while index < len(text):
                if index + 1 < len(text) and text[index:index + 2] in REVERSE:
                        total += REVERSE[text[index:index + 2]]
                        index += 2
                elif text[index] in REVERSE:
                        total += REVERSE[text[index]]
                        index += 1
                else:
                        raise ValueError("invalid roman symbol: " + text[index])
        if to_roman(total) != text:
                raise ValueError("malformed roman numeral")
        return total


def is_valid_roman(text):
        "فحص صيغة رومانية."
        try:
                from_roman(text)
                return True
        except ValueError:
                return False


def roman_add(a, b):
        "يجمع رقمين رومانيين."
        return to_roman(from_roman(a) + from_roman(b))


def roman_subtract(a, b):
        "يطرح رومانيًا من روماني."
        difference = from_roman(a) - from_roman(b)
        if difference < 1:
                raise ValueError("result below one")
        return to_roman(difference)


__all__ = ["to_roman", "from_roman", "is_valid_roman", "roman_add", "roman_subtract"]
