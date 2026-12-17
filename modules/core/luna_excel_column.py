"""luna_excel_column — أعمدة جداول البيانات.

تحويل أسماء الأعمدة والأرقام. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def number_to_letters(value):
    "1 -> A، 27 -> AA."
    value = int(value)
    if value <= 0:
        raise ValueError("column number must be positive")
    out = []
    while value:
        value, remainder = divmod(value - 1, 26)
        out.append(chr(ord("A") + remainder))
    return "".join(reversed(out))


def letters_to_number(letters):
    "A -> 1، AA -> 27."
    letters = str(letters).strip().upper()
    if not letters or not letters.isalpha():
        raise ValueError("bad column letters")
    total = 0
    for char in letters:
        total = total * 26 + (ord(char) - ord("A") + 1)
    return total


def next_column(letters, step=1):
    "العمود التالي بعد خطوات."
    return number_to_letters(letters_to_number(letters) + int(step))


def column_range(start, end):
    "مجلس أعمدة بين اسمين شاملًا."
    start_num = letters_to_number(start)
    end_num = letters_to_number(end)
    if start_num > end_num:
        raise ValueError("start exceeds end")
    return [number_to_letters(n) for n in range(start_num, end_num + 1)]


def cell_address(row, column):
    "عنوان خلية مثل B3."
    row = int(row)
    if row <= 0:
        raise ValueError("row must be positive")
    return number_to_letters(column) + str(row)


def parse_cell(address):
    "يحلل عنوان خلية إلى (صف، رقم عمود)."
    address = str(address).strip().upper()
    letters = ""
    digits = ""
    for char in address:
        if char.isalpha():
            if digits:
                raise ValueError("bad cell address")
            letters += char
        elif char.isdigit():
            digits += char
        else:
            raise ValueError("bad cell address")
    if not letters or not digits:
        raise ValueError("bad cell address")
    return int(digits), letters_to_number(letters)


def is_valid_column(letters):
    "فحص صحة اسم عمود."
    letters = str(letters)
    return bool(letters) and letters.isalpha() and letters.isascii()


__all__ = [
    "number_to_letters", "letters_to_number", "next_column",
    "column_range", "cell_address", "parse_cell", "is_valid_column",
]
