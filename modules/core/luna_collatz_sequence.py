"""luna_collatz_sequence — متتالية كولاتز.

القاعدة 3ن+1 وقياساتها. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def collatz_sequence(start, limit=10000):
        "متتالية كولاتز من بداية حتى الوصول إلى 1."
        start = int(start)
        if start <= 0:
                raise ValueError("start must be positive")
        sequence = [start]
        value = start
        while value != 1:
                if len(sequence) > limit:
                        raise RuntimeError("limit exceeded")
                if value % 2 == 0:
                        value //= 2
                else:
                        value = 3 * value + 1
                sequence.append(value)
        return sequence


def collatz_length(start):
        "طول المتتالية حتى 1 (عدد الخطوات)."
        return len(collatz_sequence(start)) - 1


def collatz_max(start):
        "أعلى قيمة تمر بها المتتالية."
        return max(collatz_sequence(start))


def longest_collatz_below(bound):
        "البداية ذات أطول متتالية تحت حد معين."
        bound = int(bound)
        if bound <= 1:
                raise ValueError("bound must exceed 1")
        best_start = 1
        best_length = 0
        cache = {1: 0}
        for start in range(1, bound):
                value = start
                steps = 0
                trail = []
                while value not in cache:
                        trail.append(value)
                        if value % 2 == 0:
                                value //= 2
                        else:
                                value = 3 * value + 1
                        steps += 1
                total = steps + cache[value]
                for offset, seen in enumerate(trail):
                        cache[seen] = total - offset
                if total > best_length:
                        best_length = total
                        best_start = start
        return best_start, best_length


def collatz_steps_to_power_of_two(start):
        "عدد الخطوات حتى أقرب قوة اثنين أو 1."
        sequence = collatz_sequence(start)
        for index, value in enumerate(sequence):
                if value & (value - 1) == 0:
                        return index
        return -1


__all__ = [
        "collatz_sequence", "collatz_length", "collatz_max",
        "longest_collatz_below", "collatz_steps_to_power_of_two",
]
