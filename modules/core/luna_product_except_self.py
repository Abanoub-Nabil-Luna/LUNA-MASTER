"""luna_product_except_self — الحاصل بلا الذات.

ضرب كل العناصر عدا الموضع. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def product_except_self(values):
        "حاصل ضرب الجميع عدا كل موضع (بلا قسمة)."
        values = [int(v) for v in values]
        size = len(values)
        out = [1] * size
        left = 1
        for index in range(size):
                out[index] = left
                left *= values[index]
        right = 1
        for index in range(size - 1, -1, -1):
                out[index] *= right
                right *= values[index]
        return out


def product_except_self_with_zero(values):
        "نفس النتيجة عبر حساب الأصفار (للتحقق)."
        values = [int(v) for v in values]
        size = len(values)
        zero_count = values.count(0)
        if zero_count > 1:
                return [0] * size
        total = 1
        for value in values:
                if value != 0:
                        total *= value
        if zero_count == 1:
                return [total if value == 0 else 0 for value in values]
        return [total // value if value else 0 for value in values]


def left_products(values):
        "حاصل ضرب ما قبل كل موضع."
        out = []
        running = 1
        for value in values:
                out.append(running)
                running *= int(value)
        return out


def right_products(values):
        "حاصل ضرب ما بعد كل موضع."
        values = [int(v) for v in values]
        out = [1] * len(values)
        running = 1
        for index in range(len(values) - 1, -1, -1):
                out[index] = running
                running *= values[index]
        return out


def prefix_products(values):
        "حاصل ضرب البادئات الشامل."
        out = []
        running = 1
        for value in values:
                running *= int(value)
                out.append(running)
        return out


__all__ = [
        "product_except_self", "product_except_self_with_zero",
        "left_products", "right_products", "prefix_products",
]
