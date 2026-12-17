"""luna_xor_range — أكس-أور المجالات.

قيم أكس-أور للمدايات بسرعة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def xor_upto(n):
        "أكس-أور 0..n بصيغة مغلقة."
        n = int(n)
        if n < 0:
                raise ValueError("n must be non-negative")
        remainder = n % 4
        if remainder == 0:
                return n
        if remainder == 1:
                return 1
        if remainder == 2:
                return n + 1
        return 0


def xor_range(left, right):
        "أكس-أور للأعداد في [left, right]."
        left = int(left)
        right = int(right)
        if left > right:
                raise ValueError("left exceeds right")
        if left < 0:
                raise ValueError("non-negative only")
        return xor_upto(right) ^ xor_upto(left - 1) if left > 0 else xor_upto(right)


def xor_pairs_bruteforce(values, target):
        "عدد الأزواج التي أكس-أورها يساوي هدفًا."
        values = [int(v) for v in values]
        target = int(target)
        count = 0
        for i in range(len(values)):
                for j in range(i + 1, len(values)):
                        if values[i] ^ values[j] == target:
                                count += 1
        return count


def xor_neighbours(values):
        "أكس-أور الجيران لكل عنصر."
        values = [int(v) for v in values]
        size = len(values)
        out = []
        for index in range(size):
                left = values[index - 1] if index > 0 else 0
                right = values[index + 1] if index < size - 1 else 0
                out.append(left ^ right)
        return out


def xor_mask_range(left, right):
        "قناع مجال بتات من left إلى right."
        left = int(left)
        right = int(right)
        if left < 0 or right < left or right > 62:
                raise ValueError("bad bit range")
        return ((1 << (right - left + 1)) - 1) << left


__all__ = [
        "xor_upto", "xor_range", "xor_pairs_bruteforce",
        "xor_neighbours", "xor_mask_range",
]
