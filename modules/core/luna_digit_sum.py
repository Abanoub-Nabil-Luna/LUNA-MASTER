"""luna_digit_sum — مجاميع الأرقام وخواصها.

جمع خانات، جذور رقمية، سعادة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def digit_sum(number):
    "مجموع خانات عدد صحيح."
    number = abs(int(number))
    return sum(int(d) for d in str(number))


def digital_root(number):
    "الجذر الرقمي (جمع متكرر حتى رقم واحد)."
    number = abs(int(number))
    while number >= 10:
        number = digit_sum(number)
    return number


def digital_root_fast(number):
    "الجذر الرقمي بصيغة مباشرة."
    number = abs(int(number))
    if number == 0:
        return 0
    return 1 + (number - 1) % 9


def is_happy(number):
    "هل العدد سعيد (يصل إلى 1)؟"
    number = abs(int(number))
    seen = set()
    while number != 1 and number not in seen:
        seen.add(number)
        number = sum(int(d) ** 2 for d in str(number))
    return number == 1


def happy_until(limit):
    "كل الأعداد السعيدة حتى حد."
    return [n for n in range(1, int(limit) + 1) if is_happy(n)]


def digit_product(number):
    "حاصل ضرب الخانات."
    number = abs(int(number))
    result = 1
    for d in str(number):
        result *= int(d)
    return result


def digit_sum_persistence(number):
    "عدد خطوات الجمع حتى رقم واحد."
    number = abs(int(number))
    steps = 0
    while number >= 10:
        number = digit_sum(number)
        steps += 1
    return steps


def divisible_by_3(number):
    "هل يقبل القسمة على 3 (بجمع الخانات)؟"
    return digital_root_fast(int(number)) in (0, 3, 6, 9)


def divisible_by_9(number):
    "هل يقبل القسمة على 9؟"
    return digital_root_fast(int(number)) == 9 or int(number) == 0


def digit_histogram(text):
    "عدّ ظهور كل رقم في نص."
    counts = {str(d): 0 for d in range(10)}
    for ch in str(text or ""):
        if ch.isdigit():
            counts[ch] += 1
    return counts


def missing_digit(number):
    "أول رقم 0-9 غير موجود في العدد."
    present = set(str(abs(int(number))))
    for d in "0123456789":
        if d not in present:
            return int(d)
    return None


def number_from_digits(digits):
    "يبني عددًا من قائمة خانات."
    value = 0
    for d in digits:
        d = int(d)
        if d < 0 or d > 9:
            raise ValueError("bad digit: " + str(d))
        value = value * 10 + d
    return value


__all__ = [
    "digit_sum", "digital_root", "digital_root_fast", "is_happy",
    "happy_until", "digit_product", "digit_sum_persistence",
    "divisible_by_3", "divisible_by_9", "digit_histogram", "missing_digit",
    "number_from_digits",
]
