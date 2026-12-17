"""luna_palindrome_number — العدد المتناظر.

فحص متناظرة الأعداد دون نصوص حيث أمكن. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def is_palindrome_number(number):
        "هل العدد يُقرأ من الجهتين مثلًا؟"
        number = int(number)
        if number < 0:
                return False
        if number % 10 == 0 and number != 0:
                return False
        reversed_half = 0
        while number > reversed_half:
                reversed_half = reversed_half * 10 + number % 10
                number //= 10
        return number == reversed_half or number == reversed_half // 10


def is_palindrome_string(number):
        "فحص عبر السلسلة."
        number = int(number)
        text = str(number)
        return text == text[::-1]


def next_palindrome(number):
        "أصغر عدد متناظر أكبر من المعطى."
        number = int(number)
        if number < 0:
                raise ValueError("number must be non-negative")
        candidate = number + 1
        while not is_palindrome_number(candidate):
                candidate += 1
        return candidate


def palindrome_count_digits(digits):
        "عدد المتناظرات بعدد أرقام محدد."
        digits = int(digits)
        if digits <= 0:
                return 0
        half = (digits + 1) // 2
        return 9 * 10 ** (half - 1)


def reverse_number(number):
        "قلب أرقام العدد (السالب يبقى سالبًا)."
        number = int(number)
        sign = -1 if number < 0 else 1
        value = abs(number)
        result = 0
        while value:
                result = result * 10 + value % 10
                value //= 10
        return sign * result


__all__ = [
        "is_palindrome_number", "is_palindrome_string",
        "next_palindrome", "palindrome_count_digits", "reverse_number",
]
