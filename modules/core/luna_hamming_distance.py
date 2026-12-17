"""luna_hamming_distance — مسافة هامنغ ومقارنات متساوية الطول.

مقارنة نصوص وأرقام بمسافة هامنغ مع تطبيقات عملية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def hamming(a, b):
    "مسافة هامنغ بين نصين متساويي الطول."
    a = str(a or "")
    b = str(b or "")
    if len(a) != len(b):
        raise ValueError("lengths differ: " + str(len(a)) + " vs " + str(len(b)))
    return sum(1 for x, y in zip(a, b) if x != y)


def hamming_bits(a, b):
    "مسافة هامنغ بين تمثيلين ثنائيين."
    a = str(a or "")
    b = str(b or "")
    if a and not set(a) <= {"0", "1"}:
        raise ValueError("inputs must be binary strings")
    if b and not set(b) <= {"0", "1"}:
        raise ValueError("inputs must be binary strings")
    return hamming(a, b)


def int_hamming(x, y):
    "مسافة هامنغ بين عددين (XOR popcount)."
    x, y = int(x), int(y)
    if x < 0 or y < 0:
        raise ValueError("values must be non-negative")
    value = x ^ y
    count = 0
    while value:
        value &= value - 1
        count += 1
    return count


def parity_bit(binary_string):
    "بت التكافؤ الزوجي لسلسلة ثنائية."
    data = str(binary_string or "")
    if not data or not set(data) <= {"0", "1"}:
        raise ValueError("need a non-empty binary string")
    ones = sum(1 for ch in data if ch == "1")
    return 0 if ones % 2 == 0 else 1


def with_parity(binary_string):
    "يلحق بت تكافؤ زوجي."
    return str(binary_string) + str(parity_bit(binary_string))


def check_parity(binary_string):
    "يتحقق من صحة بت التكافؤ الأخير."
    data = str(binary_string or "")
    if len(data) < 2 or not set(data) <= {"0", "1"}:
        raise ValueError("need binary string with parity bit")
    payload, parity = data[:-1], data[-1]
    return parity_bit(payload) == int(parity)


def corrected_errors(received, expected):
    "عدد المواضع الخاطئة بين إرسال واستقبال متساويي الطول."
    return hamming(received, expected)


def can_detect(errors):
    "هل يكشف الكود عدد أخطاء معين؟ (d = errors+1)"
    if errors < 1:
        raise ValueError("errors must be >= 1")
    return errors + 1


def can_correct(errors):
    "هل يصحح عدد أخطاء؟ (d = 2*errors+1)"
    if errors < 0:
        raise ValueError("errors must be >= 0")
    return 2 * errors + 1


def compare_fixed_width(a, b, width):
    "مقارنة بعرض ثابت مع حشوة أصفار."
    a = str(a or "").zfill(width)
    b = str(b or "").zfill(width)
    return hamming(a, b)


__all__ = [
    "hamming", "hamming_bits", "int_hamming", "parity_bit",
    "with_parity", "check_parity", "corrected_errors", "can_detect",
    "can_correct", "compare_fixed_width",
]
