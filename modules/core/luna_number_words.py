"""luna_number_words — كتابة الأعداد بالحروف.

إنجليزي حتى مليار. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

ONES = ["", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine"]
TEENS = ["ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]
SCALES = ["", " thousand", " million", " billion"]


def three_digits_to_words(number):
        "يحوّل 0..999 إلى كلمات."
        number = int(number)
        if not (0 <= number <= 999):
                raise ValueError("out of range")
        parts = []
        hundreds = number // 100
        remainder = number % 100
        if hundreds:
                parts.append(ONES[hundreds] + " hundred")
        if remainder >= 10 and remainder < 20:
                parts.append(TEENS[remainder - 10])
        else:
                tens = remainder // 10
                ones = remainder % 10
                if tens:
                        text = TENS[tens]
                        if ones:
                                text += "-" + ONES[ones]
                        parts.append(text)
                elif ones:
                        parts.append(ONES[ones])
        return " ".join(parts)


def number_to_words(number):
        "عدد صحيح إلى كلمات إنجليزية."
        number = int(number)
        if number == 0:
                return "zero"
        negative = number < 0
        number = abs(number)
        if number >= 10 ** 12:
                raise ValueError("too large")
        groups = []
        while number:
                groups.append(number % 1000)
                number //= 1000
        parts = []
        for index in range(len(groups) - 1, -1, -1):
                if groups[index]:
                        parts.append(three_digits_to_words(groups[index]).strip() + SCALES[index])
        text = " ".join(part.strip() for part in parts)
        return ("minus " + text) if negative else text


def words_to_number_ones_only(text):
        "يقرأ كلمات بسيطة (ones فقط) إلى رقم."
        mapping = {word: index for index, word in enumerate(ONES) if word}
        mapping.update({word: 10 + index for index, word in enumerate(TEENS)})
        total = 0
        for token in str(text).lower().split():
                if token not in mapping:
                        raise ValueError("unknown word: " + token)
                total = mapping[token]
        return total


def ordinal_english(number):
        "ترتيبي إنجليزي من العدد."
        number = int(number)
        words = number_to_words(number)
        if number % 100 in (11, 12, 13):
                return words + "th"
        last_digit = number % 10
        endings = {1: "st", 2: "nd", 3: "rd"}
        return words + endings.get(last_digit, "th")


__all__ = ["three_digits_to_words", "number_to_words", "words_to_number_ones_only", "ordinal_english"]
