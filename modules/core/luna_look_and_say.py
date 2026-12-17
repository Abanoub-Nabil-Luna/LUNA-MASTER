"""luna_look_and_say — متتالية اقرأ وقل.

توليد وصف عددي متتالٍ. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def next_term(term):
    "الحد التالي من المتتالية."
    term = str(term)
    if not term:
        raise ValueError("empty term")
    if not term.isdigit():
        raise ValueError("term must be digits: " + term)
    out = []
    index = 0
    while index < len(term):
        ch = term[index]
        count = 1
        while index + count < len(term) and term[index + count] == ch:
            count += 1
        out.append(str(count) + ch)
        index += count
    return "".join(out)


def sequence(start, count):
    "أول count حدود بدءًا من قيمة."
    count = int(count)
    if count < 0:
        raise ValueError("count must be >= 0")
    term = str(start)
    if not term.isdigit():
        raise ValueError("start must be digits")
    out = [term]
    for _ in range(count - 1):
        out.append(next_term(out[-1]))
    return out if count else []


def classic(count):
    "المتتالية الكلاسيكية من 1."
    return sequence("1", count)


def term_at(index):
    "الحد ذو الفهرس في الكلاسيكية."
    index = int(index)
    if index < 0:
        raise ValueError("index must be >= 0")
    term = "1"
    for _ in range(index):
        term = next_term(term)
    return term


def digit_growth_estimate(count):
    "أطوال الحدود الكلاسيكية."
    return [len(t) for t in classic(count)]


def digits_only_check(term):
    "هل الحد أرقام فقط؟"
    return str(term).isdigit()


def contains_digit(term, digit):
    "هل الرقم موجود في الحد؟"
    digit = str(digit)
    if len(digit) != 1 or not digit.isdigit():
        raise ValueError("digit must be 0-9")
    return digit in str(term)


def count_digit_in_term(term, digit):
    "عدد ظهور رقم في حد."
    digit = str(digit)
    if len(digit) != 1 or not digit.isdigit():
        raise ValueError("digit must be 0-9")
    return str(term).count(digit)


def no_fours_conjecture_check(count):
    "التحقق أن الرقم 4 لا يظهر في الكلاسيكية."
    for term in classic(count):
        if "4" in term:
            return False
    return True


__all__ = [
    "next_term", "sequence", "classic", "term_at", "digit_growth_estimate",
    "digits_only_check", "contains_digit", "count_digit_in_term",
    "no_fours_conjecture_check",
]
