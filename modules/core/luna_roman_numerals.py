"""luna_roman_numerals — تحويل الأعداد الرومانية بالاتجاهين مع تحقق صارم.

يدعم 1..3999 بصيغة قياسية، وكشف الصيغ غير القياسية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

_VALUES = [("M", 1000), ("CM", 900), ("D", 500), ("CD", 400), ("C", 100),
           ("XC", 90), ("L", 50), ("XL", 40), ("X", 10), ("IX", 9),
           ("V", 5), ("IV", 4), ("I", 1)]
_CHAR_VALUES = {"I": 1, "V": 5, "X": 10, "L": 50, "C": 100, "D": 500, "M": 1000}


def to_roman(number):
    "يحوّل عددًا 1..3999 إلى روماني قياسي."
    n = int(number)
    if not 1 <= n <= 3999:
        raise ValueError("out of range 1..3999: " + str(number))
    out = []
    for symbol, value in _VALUES:
        count, n = divmod(n, value)
        out.append(symbol * count)
    return "".join(out)


def from_roman(text):
    "يحوّل رومانيًا صحيحًا إلى عدد؛ يرفع ValueError لأي صيغة غير قياسية."
    data = str(text or "").strip().upper()
    if not data:
        raise ValueError("empty input")
    for ch in data:
        if ch not in _CHAR_VALUES:
            raise ValueError("invalid roman character: " + ch)
    total = 0
    i = 0
    n = len(data)
    while i < n:
        current = _CHAR_VALUES[data[i]]
        if i + 1 < n and _CHAR_VALUES[data[i + 1]] > current:
            pair = data[i:i + 2]
            if pair not in ("IV", "IX", "XL", "XC", "CD", "CM"):
                raise ValueError("invalid subtractive pair: " + pair)
            total += _CHAR_VALUES[data[i + 1]] - current
            i += 2
        else:
            total += current
            i += 1
    if total < 1 or total > 3999:
        raise ValueError("value out of range: " + str(total))
    if to_roman(total) != data:
        raise ValueError("non-canonical roman numeral: " + data)
    return total


def is_valid(text):
    "تحقق غير رافع للخطأ."
    try:
        from_roman(text)
        return True
    except ValueError:
        return False


def decrement(text):
    "العدد السابق بصيغة رومانية."
    return to_roman(from_roman(text) - 1)


def increment(text):
    "العدد التالي بصيغة رومانية."
    return to_roman(from_roman(text) + 1)


def roman_range(start, end):
    "قائمة أعداد رومانية لمدى."
    a = from_roman(start) if isinstance(start, str) else int(start)
    b = from_roman(end) if isinstance(end, str) else int(end)
    if a > b:
        raise ValueError("start after end")
    return [to_roman(n) for n in range(a, b + 1)]


def add(a, b):
    "جمع عددَين رومانيين."
    return to_roman(from_roman(a) + from_roman(b))


def compare(a, b):
    "مقارنة: -1/0/1."
    va, vb = from_roman(a), from_roman(b)
    if va < vb:
        return -1
    if va > vb:
        return 1
    return 0


__all__ = [
    "to_roman", "from_roman", "is_valid", "decrement", "increment",
    "roman_range", "add", "compare",
]
