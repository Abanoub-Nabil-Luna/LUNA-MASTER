"""luna_josephus — مسألة يوسفوس.

حذف دوري وترتيب الإخراج. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def josephus_survivor(count, step):
        "موضع الناجي في دائرة يوسفوس (فهرس من 0)."
        count = int(count)
        step = int(step)
        if count <= 0 or step <= 0:
                raise ValueError("count and step must be positive")
        survivor = 0
        for size in range(2, count + 1):
                survivor = (survivor + step) % size
        return survivor


def josephus_order(count, step):
        "ترتيب إخراج الجميع."
        count = int(count)
        step = int(step)
        if count <= 0 or step <= 0:
                raise ValueError("count and step must be positive")
        people = list(range(count))
        order = []
        index = 0
        while people:
                index = (index + step - 1) % len(people)
                order.append(people.pop(index))
        return order


def circular_remain(count, step, keep):
        "أعضاء البقاء بعد حذف عدد محدد."
        count = int(count)
        step = int(step)
        keep = int(keep)
        if count <= 0 or step <= 0:
                raise ValueError("count and step must be positive")
        keep = max(0, min(keep, count))
        people = list(range(count))
        index = 0
        while len(people) > keep:
                index = (index + step - 1) % len(people)
                people.pop(index)
        return people


def hot_potato(names, step):
        "لعبة البطاطا الساخنة على أسماء."
        names = [str(n) for n in names]
        step = int(step)
        if step <= 0:
                raise ValueError("step must be positive")
        queue = list(names)
        while len(queue) > 1:
                for _ in range(step - 1):
                        queue.append(queue.pop(0))
                queue.pop(0)
        return queue[0] if queue else None


__all__ = [
        "josephus_survivor", "josephus_order",
        "circular_remain", "hot_potato",
]
