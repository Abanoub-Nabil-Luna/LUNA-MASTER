"""luna_josephus_general — مسألة جوزيفوس.

حذف كل k في دائرة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def josephus_survivor(n, k):
        "موقع الناجي بصيغة تكرارية (0-مفهرسة)."
        n = int(n)
        k = int(k)
        if n <= 0 or k <= 0:
                raise ValueError("n and k must be positive")
        survivor = 0
        for size in range(2, n + 1):
                survivor = (survivor + k) % size
        return survivor


def josephus_order(n, k):
        "ترتيب الإقصاء كاملًا بالأسماء 1-مفهرسة."
        n = int(n)
        k = int(k)
        if n <= 0 or k <= 0:
                raise ValueError("n and k must be positive")
        people = list(range(1, n + 1))
        order = []
        index = 0
        while people:
                index = (index + k - 1) % len(people)
                order.append(people.pop(index))
        return order


def last_two_survivors(n, k):
        "آخر ناجيين."
        order = josephus_order(n, k)
        return order[-2:]


def josephus_step_count(n, k, target):
        "في أي خطوة يُقصى الشخص target (1-مفهرسة)؟"
        n = int(n)
        k = int(k)
        target = int(target)
        if n <= 0 or k <= 0 or not 1 <= target <= n:
                raise ValueError("bad input")
        order = josephus_order(n, k)
        return order.index(target) + 1


def circle_split(n, k):
        "أزواج الإقصاء [(المقصى, التالي يبدأ منه), ...] مبسطة."
        order = josephus_order(n, k)
        return [(person, order[(position + 1) % len(order)]) for position, person in enumerate(order)]


__all__ = [
        "josephus_survivor", "josephus_order", "last_two_survivors",
        "josephus_step_count", "circle_split",
]
