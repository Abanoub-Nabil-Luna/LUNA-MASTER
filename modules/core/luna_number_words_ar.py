"""luna_number_words_ar — كتابة الأعداد بالعربية تحريرًا.

من -999,999,999 إلى كلمات عربية سليمة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

_ONES = {
    0: "", 1: "واحد", 2: "اثنان", 3: "ثلاثة", 4: "أربعة",
    5: "خمسة", 6: "ستة", 7: "سبعة", 8: "ثمانية", 9: "تسعة",
    10: "عشرة", 11: "أحد عشر", 12: "اثنا عشر", 13: "ثلاثة عشر",
    14: "أربعة عشر", 15: "خمسة عشر", 16: "ستة عشر",
    17: "سبعة عشر", 18: "ثمانية عشر", 19: "تسعة عشر",
}
_TENS = {
    2: "عشرون", 3: "ثلاثون", 4: "أربعون", 5: "خمسون",
    6: "ستون", 7: "سبعون", 8: "ثمانون", 9: "تسعون",
}
_HUNDREDS = {
    1: "مائة", 2: "مائتان", 3: "ثلاثمائة", 4: "أربعمائة",
    5: "خمسمائة", 6: "ستمائة", 7: "سبعمائة", 8: "ثمانمائة",
    9: "تسعمائة",
}
_SCALES = [(1_000_000_000, "مليار"), (1_000_000, "مليون"), (1000, "ألف")]


def _under_100(n):
    if n in _ONES:
        return _ONES[n]
    tens = n // 10
    ones = n % 10
    if ones == 0:
        return _TENS[tens]
    return _ONES[ones] + " و" + _TENS[tens]


def _under_1000(n):
    if n < 100:
        return _under_100(n)
    hundreds = n // 100
    rest = n % 100
    if rest == 0:
        return _HUNDREDS[hundreds]
    return _HUNDREDS[hundreds] + " و" + _under_100(rest)


def to_arabic_words(number):
    "يحوّل عددًا صحيحًا إلى كلمات عربية."
    number = int(number)
    if number == 0:
        return "صفر"
    sign = "سالب " if number < 0 else ""
    number = abs(number)
    parts = []
    for scale_value, scale_word in _SCALES:
        if number >= scale_value:
            count = number // scale_value
            number %= scale_value
            parts.append(_scale_phrase(count, scale_word))
    if number > 0:
        parts.append(_under_1000(number))
    return sign + " و".join(parts)


def _scale_phrase(count, scale_word):
    if scale_word == "ألف":
        if count == 1:
            return "ألف"
        if count == 2:
            return "ألفان"
        if 3 <= count <= 10:
            return _under_1000(count) + " آلاف"
        return _under_1000(count) + " ألفًا"
    if scale_word == "مليون":
        if count == 1:
            return "مليون"
        if count == 2:
            return "مليونان"
        if 3 <= count <= 10:
            return _under_1000(count) + " ملايين"
        return _under_1000(count) + " مليونًا"
    if scale_word == "مليار":
        if count == 1:
            return "مليار"
        if count == 2:
            return "ملياران"
        return _under_1000(count) + " مليار"
    return _under_1000(count) + " " + scale_word


def to_arabic_ordinal(number):
    "ترتيبي حتى 20 تقريبًا."
    ordinals = {
        1: "الأول", 2: "الثاني", 3: "الثالث", 4: "الرابع",
        5: "الخامس", 6: "السادس", 7: "السابع", 8: "الثامن",
        9: "التاسع", 10: "العاشر", 11: "الحادي عشر",
        12: "الثاني عشر", 20: "العشرون",
    }
    number = int(number)
    if number not in ordinals:
        raise ValueError("ordinal unsupported for: " + str(number))
    return ordinals[number]


def digits_to_arabic_numerals(number):
    "يحوّل الأرقام إلى رموز عربية شرقية."
    eastern = str(int(number))
    table = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")
    return eastern.translate(table)


def arabic_numerals_to_digits(text):
    "العكس: من شرقية إلى غربية."
    table = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
    return str(text or "").translate(table)


def word_count_estimate(number):
    "عدد كلمات التمثيل النصي."
    return len(to_arabic_words(number).split())


__all__ = [
    "to_arabic_words", "to_arabic_ordinal", "digits_to_arabic_numerals",
    "arabic_numerals_to_digits", "word_count_estimate",
]
