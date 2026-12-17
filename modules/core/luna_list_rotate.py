"""luna_list_rotate — دوران القوائم بأمان.

يدر يسارًا ويمينًا وقطعًا. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def rotate_left(values, steps=1):
        "يدور يسارًا."
        values = list(values)
        if not values:
                return []
        steps = int(steps) % len(values)
        return values[steps:] + values[:steps]


def rotate_right(values, steps=1):
        "يدور يمينًا."
        values = list(values)
        if not values:
                return []
        steps = int(steps) % len(values)
        return values[-steps:] + values[:-steps] if steps else values


def split_at(values, index):
        "يقسم إلى قسمين عند فهرس."
        values = list(values)
        if not (0 <= index <= len(values)):
                raise IndexError("bad split index")
        return values[:index], values[index:]


def rotate_to_front(values, target):
        "يدور حتى يصبح هدف أولًا أو None."
        values = list(values)
        if target not in values:
                return None
        index = values.index(target)
        return rotate_left(values, index)


def interleave_halves(values):
        "يشابك نصفين بعد القسمة."
        values = list(values)
        middle = len(values) // 2
        first, second = split_at(values, middle)
        out = []
        for index in range(max(len(first), len(second))):
                if index < len(first):
                        out.append(first[index])
                if index < len(second):
                        out.append(second[index])
        return out


def rotate_matrix_rows(matrix, steps=1):
        "يدور كل صف على حدة."
        return [rotate_right(row, steps) for row in matrix]


def cycle_start(values):
        "أصغر فهرس يعيد الترتيب الأصلي."
        values = list(values)
        size = len(values)
        if size == 0:
                return 0
        for steps in range(size):
                if rotate_left(values, steps) == values:
                        return steps
        return 0


__all__ = [
        "rotate_left", "rotate_right", "split_at", "rotate_to_front",
        "interleave_halves", "rotate_matrix_rows", "cycle_start",
]
