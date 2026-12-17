"""luna_gray_code — شيفرة جراي.

توليد شيفرة جراي وتحويلاتها. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def gray_code(n):
        "شيفرة جراي بطول n بت."
        n = int(n)
        if n < 0 or n > 20:
                raise ValueError("n must be 0..20")
        size = 1 << n
        return [value ^ (value >> 1) for value in range(size)]


def binary_to_gray(value):
        "تحويل ثنائي إلى جراي."
        value = int(value)
        if value < 0:
                raise ValueError("value must be non-negative")
        return value ^ (value >> 1)


def gray_to_binary(gray):
        "تحويل جراي إلى ثنائي."
        gray = int(gray)
        if gray < 0:
                raise ValueError("value must be non-negative")
        value = gray
        shift = 1
        while gray >> shift:
                value ^= gray >> shift
                shift += 1
        return value


def gray_sequence_diffs(codes):
        "عدد البتات المتغيرة بين عنصرين متتاليين."
        codes = list(codes)
        diffs = []
        for index in range(1, len(codes)):
            diffs.append(bin(codes[index] ^ codes[index - 1]).count("1"))
        return diffs


def is_gray_sequence(codes, n):
        "هل التسلسل شيفرة جراي كاملة صحيحة؟"
        codes = list(codes)
        expected_len = 1 << int(n)
        if len(codes) != expected_len:
                return False
        if len(set(codes)) != expected_len:
                return False
        diffs = gray_sequence_diffs(codes) + [bin(codes[0] ^ codes[-1]).count("1")]
        return all(diff == 1 for diff in diffs)


__all__ = [
        "gray_code", "binary_to_gray",
        "gray_to_binary", "gray_sequence_diffs", "is_gray_sequence",
]
