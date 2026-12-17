"""luna_vector2d — متجهات ثنائية الأبعاد.

عمليات ومسافات وزوايا. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import math


class Vec2:
        "متجه ثنائي الأبعاد غير قابل للتعديل."

        def __init__(self, x, y):
                self.x = float(x)
                self.y = float(y)

        def __add__(self, other):
                return Vec2(self.x + other.x, self.y + other.y)

        def __sub__(self, other):
                return Vec2(self.x - other.x, self.y - other.y)

        def __mul__(self, factor):
                return Vec2(self.x * factor, self.y * factor)

        def __eq__(self, other):
                return isinstance(other, Vec2) and self.x == other.x and self.y == other.y

        def __repr__(self):
                return "Vec2(" + str(self.x) + ", " + str(self.y) + ")"

        def length(self):
                "طول المتجه."
                return math.hypot(self.x, self.y)

        def normalized(self):
                "متجه وحدة."
                length = self.length()
                if length == 0:
                        raise ValueError("cannot normalize zero vector")
                return Vec2(self.x / length, self.y / length)

        def dot(self, other):
                "جداء سلمي."
                return self.x * other.x + self.y * other.y

        def cross(self, other):
                "جداء متقاطع قياسي (z)."
                return self.x * other.y - self.y * other.x

        def angle_to(self, other):
                "الزاوية بالدرجات بين متجهين."
                lengths = self.length() * other.length()
                if lengths == 0:
                        raise ValueError("zero vector has no angle")
                cosine = max(-1.0, min(1.0, self.dot(other) / lengths))
                return math.degrees(math.acos(cosine))

        def rotated(self, degrees):
                "يدور المتجه بعدد درجات."
                radians = math.radians(degrees)
                cosine = math.cos(radians)
                sine = math.sin(radians)
                return Vec2(self.x * cosine - self.y * sine, self.x * sine + self.y * cosine)

        def distance_to(self, other):
                "مسافة إقليدية."
                return (self - other).length()

        def to_tuple(self):
                "كزوج أرقام."
                return (self.x, self.y)


def zero_vector():
        "متجه الصفر."
        return Vec2(0.0, 0.0)


def midpoint(a, b):
        "منتصف القطعة."
        return Vec2((a.x + b.x) / 2.0, (a.y + b.y) / 2.0)


def polygon_perimeter(points):
        "محيط مضلع من نقاط."
        if len(points) < 2:
                raise ValueError("need at least two points")
        total = 0.0
        for index in range(len(points)):
                total += points[index].distance_to(points[(index + 1) % len(points)])
        return round(total, 6)


__all__ = ["Vec2", "zero_vector", "midpoint", "polygon_perimeter"]
