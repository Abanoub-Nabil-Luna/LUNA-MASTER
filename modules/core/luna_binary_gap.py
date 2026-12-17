"""luna_binary_gap — فجوات الثنائي.

مسافات الأصفار بين الآحاد. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def binary_gap(number):
        "أطول فجوة أصفار بين آحاد متتالية."
        number = int(number)
        if number <= 0:
                return 0
        text = bin(number)[2:]
        gaps = []
        current = 0
        seen_one = False
        for char in text:
                if char == "1":
                        if seen_one:
                                gaps.append(current)
                        seen_one = True
                        current = 0
                else:
                        current += 1
        return max(gaps) if gaps else 0


def binary_gaps_all(number):
        "كل الفجوات بالترتيب."
        number = int(number)
        if number <= 0:
                return []
        text = bin(number)[2:]
        gaps = []
        current = 0
        seen_one = False
        for char in text:
                if char == "1":
                        if seen_one:
                                gaps.append(current)
                        seen_one = True
                        current = 0
                else:
                        current += 1
        return gaps


def trailing_zeros(number):
        "عدد أصفار نهاية التمثيل الثنائي."
        number = int(number)
        if number <= 0:
                return 0
        count = 0
        while number % 2 == 0:
                number //= 2
                count += 1
        return count


def leading_zeros_bits(number, width):
        "عدد أصفار البداية في عرض ثابت."
        number = int(number)
        width = int(width)
        if number < 0 or width <= 0:
                raise ValueError("bad input")
        if number >= (1 << width):
                return 0
        text = bin(number)[2:].zfill(width)
        return len(text) - len(text.lstrip("0"))


def bit_length_of(number):
        "طول التمثيل الثنائي."
        number = int(number)
        if number <= 0:
                return 0
        return number.bit_length()


__all__ = [
        "binary_gap", "binary_gaps_all", "trailing_zeros",
        "leading_zeros_bits", "bit_length_of",
]
