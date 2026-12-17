"""luna_int_to_roman — توليد الروماني.

بناء الأرقام الرومانية القياسية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

VALUE_SYMBOLS = [
    (1000, "M"), (900, "CM"), (500, "D"), (400, "CD"),
    (100, "C"), (90, "XC"), (50, "L"), (40, "XL"),
    (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I"),
]


def int_to_roman(number):
        "يحوّل عددًا من 1 إلى 3999 إلى روماني قياسي."
        number = int(number)
        if not (1 <= number <= 3999):
                raise ValueError("number must be 1..3999")
        out = []
        for value, symbol in VALUE_SYMBOLS:
                while number >= value:
                        out.append(symbol)
                        number -= value
        return "".join(out)


def roman_length(number):
        "طول التمثيل الروماني."
        return len(int_to_roman(number))


def biggest_representable():
        "أكبر عدد قابل للتمثيل القياسي."
        return 3999


def roman_digit_count(number, symbol):
        "عدد ظهور رمز في التمثيل."
        symbol = str(symbol).upper()
        if symbol not in {s for _, s in VALUE_SYMBOLS}:
                raise ValueError("unknown symbol")
        return int_to_roman(number).count(symbol)


def is_canonical(roman):
        "هل التمثيل مطابق للصيغة القياسية؟"
        from modules.core.luna_roman_to_int import is_valid_roman, roman_to_int
        roman = str(roman).strip().upper()
        if not is_valid_roman(roman):
                return False
        try:
                return int_to_roman(roman_to_int(roman)) == roman
        except ValueError:
                return False


def roman_range(start, end):
        "قائمة تمثيلات لمجال أعداد."
        start = int(start)
        end = int(end)
        if start > end:
                raise ValueError("start exceeds end")
        return [int_to_roman(n) for n in range(start, end + 1)]


__all__ = [
        "int_to_roman", "roman_length", "biggest_representable",
        "roman_digit_count", "is_canonical", "roman_range", "VALUE_SYMBOLS",
]
