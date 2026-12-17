"""luna_phone_letters — حروف الهاتف.

مفاتيح وحروفها ومساراتها. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

KEYPAD = {
        "2": "ABC", "3": "DEF", "4": "GHI", "5": "JKL",
        "6": "MNO", "7": "PQRS", "8": "TUV", "9": "WXYZ",
}


def letters_for_digit(digit):
        "حروف مفتاح واحد."
        digit = str(digit)
        if digit not in KEYPAD:
                raise ValueError("no letters for digit: " + digit)
        return KEYPAD[digit]


def word_matches_number(word, number):
        "هل كلمة تطابق رقم هاتف؟"
        word = str(word).upper()
        number = str(number)
        if len(word) != len(number):
                return False
        for letter, digit in zip(word, number):
                if digit not in KEYPAD or letter not in KEYPAD[digit]:
                        return False
        return True


def number_to_candidate_words(number, dictionary):
        "كلمات معجم تطابق الرقم."
        return [word for word in dictionary if word_matches_number(word, number)]


def digit_frequency_in_number(number):
        "تكرار الأرقام في الرقم."
        number = str(number)
        counts = {}
        for digit in number:
                if digit in KEYPAD:
                        counts[digit] = counts.get(digit, 0) + 1
        return counts


def vanity_options(number):
        "أول كلمات حرفية للرقم (توليد جزئي محدود)."
        number = str(number)
        if not number or any(d not in KEYPAD for d in number):
                return []
        options = [""]
        for digit in number:
            next_options = []
            for prefix in options:
                for letter in KEYPAD[digit]:
                    next_options.append(prefix + letter)
                    if len(next_options) >= 64:
                        break
                if len(next_options) >= 64:
                    break
            options = next_options
        return options


__all__ = [
        "KEYPAD", "letters_for_digit", "word_matches_number",
        "number_to_candidate_words", "digit_frequency_in_number",
        "vanity_options",
]
