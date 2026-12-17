"""luna_story_points — نقاط القصة.

تقدير نقاط وقائمة مهام. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

FIBONACCI_SCALE = (1, 2, 3, 5, 8, 13, 21)


def nearest_point(estimate):
        "أقرب نقطة في سلم فيبوناتشي."
        estimate = float(estimate)
        if estimate < 0:
                raise ValueError("negative estimate")
        return min(FIBONACCI_SCALE, key=lambda point: (abs(point - estimate), point))


def total_points(items):
        "مجموع النقاط؛ items: [(اسم, نقاط), ...]."
        total = 0
        for _, points in items:
                points = int(points)
                if points < 0:
                        raise ValueError("negative points")
                total += points
        return total


def biggest_item(items):
        "أكبر عنصر بالنقاط."
        if not items:
                return None
        return max(items, key=lambda pair: pair[1])


def split_backlog(items, capacity):
        "يقسم الأعمال على سبرنتات بسعة."
        capacity = int(capacity)
        if capacity <= 0:
                raise ValueError("capacity must be positive")
        sprints = []
        current = []
        load = 0
        for item in sorted(items, key=lambda pair: -pair[1]):
                points = int(item[1])
                if points > capacity:
                        raise ValueError("item exceeds capacity")
                if load + points > capacity and current:
                        sprints.append(current)
                        current = []
                        load = 0
                current.append(item)
                load += points
        if current:
                sprints.append(current)
        return sprints


def points_histogram(items):
        "عدد العناصر لكل قيمة نقاط."
        histogram = {}
        for _, points in items:
                points = int(points)
                histogram[points] = histogram.get(points, 0) + 1
        return histogram


__all__ = [
        "FIBONACCI_SCALE", "nearest_point", "total_points", "biggest_item",
        "split_backlog", "points_histogram",
]
