"""luna_number_bases — تحويل القواعد الرقمية.

ثنائي وثماني وسداسي عشر وقواعد مخصصة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

DIGITS = "0123456789abcdefghijklmnopqrstuvwxyz"


def to_base(value, base):
    "يحول عددًا صحيحًا إلى نص في قاعدة معينة."
    base = int(base)
    value = int(value)
    if not (2 <= base <= 36):
        raise ValueError("base must be 2..36")
    if value == 0:
        return "0"
    negative = value < 0
    value = abs(value)
    digits = []
    while value:
        value, remainder = divmod(value, base)
        digits.append(DIGITS[remainder])
    text = "".join(reversed(digits))
    return "-" + text if negative else text


def from_base(text, base):
    "يحول نصًا في قاعدة معينة إلى عدد صحيح."
    base = int(base)
    if not (2 <= base <= 36):
        raise ValueError("base must be 2..36")
    text = str(text).strip()
    if not text:
        raise ValueError("empty number text")
    negative = text.startswith("-")
    if negative:
        text = text[1:]
    total = 0
    for char in text.lower():
        if char not in DIGITS[:base]:
            raise ValueError("bad digit for base")
        total = total * base + DIGITS.index(char)
    return -total if negative else total


def convert(text, from_base_, to_base_):
    "تحويل مباشر بين قاعدتين."
    return to_base(from_base(text, from_base_), to_base_)


def to_binary(value):
    "ثنائي مضبوط البتات."
    return to_base(value, 2)


def to_hex(value, width=0):
    "سداسي عشر بحشو أصفار اختياري."
    text = to_base(value, 16)
    if width and len(text) < width:
        text = text.zfill(width)
    return text


def bits_needed(value):
    "عدد البتات اللازمة لقيمة موجبة."
    value = int(value)
    if value < 0:
        raise ValueError("value must be non-negative")
    if value == 0:
        return 1
    return value.bit_length()


def is_palindrome_in_base(value, base):
    "هل العدد متناظر في قاعدة ما؟"
    text = to_base(value, base)
    return text == text[::-1]


def gray_encode(value):
    "ترميز غراي."
    value = int(value)
    if value < 0:
        raise ValueError("value must be non-negative")
    return value ^ (value >> 1)


def gray_decode(value):
    "فك ترميز غراي."
    value = int(value)
    result = value
    shift = 1
    while (value >> shift) > 0:
        result ^= value >> shift
        shift += 1
    return result


__all__ = [
    "to_base", "from_base", "convert", "to_binary", "to_hex",
    "bits_needed", "is_palindrome_in_base", "gray_encode", "gray_decode",
]
