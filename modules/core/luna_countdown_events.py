"""luna_countdown_events — عدادات الأحداث.

أحداث وأعداد تكرار. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations
from collections import Counter


class EventCounter:
        "عدّاد أحداث بسيط."

        def __init__(self):
                self.counts = Counter()

        def record(self, event):
                "يسجل حدثًا."
                self.counts[str(event)] += 1

        def count_of(self, event):
                "عدد مرات حدث."
                return self.counts[str(event)]

        def most_common(self, k=None):
                "الأكثر تكرارًا."
                return self.counts.most_common(k)

        def distinct(self):
                "عدد الأحداث المميزة."
                return len(self.counts)

        def total(self):
                "إجمالي السجلات."
                return sum(self.counts.values())


def countdown_steps(n):
        "قائمة تنازلية من n إلى 1 ثم إطلاق."
        n = int(n)
        if n < 0:
                raise ValueError("negative n")
        return list(range(n, 0, -1)) + ["LIFT OFF"]


def tick_ladder(start, stop, step=1):
        "سلسلة عد باتجاه محدد."
        start = int(start)
        stop = int(stop)
        step = int(step)
        if step == 0:
                raise ValueError("step must not be zero")
        if step > 0:
                return list(range(start, stop + 1, step))
        return list(range(start, stop - 1, step))


def frequency_map(values):
        "خريطة التكرار."
        return dict(Counter(values))


def unique_ordered(values):
        "القيم المميزة بترتيب الظهور."
        seen = set()
        out = []
        for value in values:
                if value not in seen:
                        seen.add(value)
                        out.append(value)
        return out


def first_repeated(values):
        "أول قيمة مكررة، أو None."
        seen = set()
        for value in values:
                if value in seen:
                        return value
                seen.add(value)
        return None


__all__ = [
        "EventCounter", "countdown_steps", "tick_ladder", "frequency_map",
        "unique_ordered", "first_repeated",
]
