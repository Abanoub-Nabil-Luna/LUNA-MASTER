"""luna_roman_to_int — تحويل الروماني.

قراءة الأرقام الرومانية بقواعد الطرح. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

ROMAN_VALUES = {
    "I": 1, "V": 5, "X": 10, "L": 50,
    "C": 100, "D": 500, "M": 1000,
}


def roman_to_int(roman):
        "يحوّل رقمًا رومانيًا صالحًا إلى عدد."
        roman = str(roman).strip().upper()
        if not roman:
                raise ValueError("empty roman numeral")
        for char in roman:
                if char not in ROMAN_VALUES:
                        raise ValueError("invalid symbol: " + char)
        total = 0
        for index, char in enumerate(roman):
                value = ROMAN_VALUES[char]
                if index + 1 < len(roman) and ROMAN_VALUES[roman[index + 1]] > value:
                        total -= value
                else:
                        total += value
        return total


def is_valid_roman(roman):
        "فحص شكل الرقم الروماني بقواعد التكرار."
        roman = str(roman).strip().upper()
        if not roman or any(ch not in ROMAN_VALUES for ch in roman):
                return False
        for invalid in ("IIII", "VV", "XXXX", "LL", "CCCC", "DD", "MMMM"):
                if invalid in roman:
                        return False
        return True


def roman_digit_value(char):
        "قيمة رمز واحد."
        char = str(char).upper()
        if char not in ROMAN_VALUES:
                raise ValueError("invalid symbol: " + char)
        return ROMAN_VALUES[char]


def roman_subtractive_pairs():
        "الأزواج الطارحة القياسية."
        return {"IV": 4, "IX": 9, "XL": 40, "XC": 90, "CD": 400, "CM": 900}


def roman_length_info(roman):
        "معلومات: الطول والقيمة وصلاحية الشكل."
        roman = str(roman).strip().upper()
        return {
                "length": len(roman),
                "value": roman_to_int(roman),
                "valid_shape": is_valid_roman(roman),
        }


__all__ = [
        "roman_to_int", "is_valid_roman", "roman_digit_value",
        "roman_subtractive_pairs", "roman_length_info", "ROMAN_VALUES",
]
