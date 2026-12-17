"""luna_star_rating — تقييمات النجوم.

عرض نصي وحساب متوسطات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

FULL = "\u2605"
HALF = "\u00bd"
EMPTY = "\u2606"


def render_stars(score, max_stars=5):
        "يرسم نجومًا نصية بنصف نجمة."
        score = float(score)
        max_stars = int(max_stars)
        if max_stars <= 0:
                raise ValueError("max_stars must be positive")
        if not (0 <= score <= max_stars):
                raise ValueError("score out of range")
        out = ""
        for index in range(max_stars):
                remaining = score - index
                if remaining >= 0.75:
                        out += FULL
                elif remaining >= 0.25:
                        out += HALF
                else:
                        out += EMPTY
        return out


def clamp_score(score, max_stars=5):
        "يقيد الدرجة في المدى."
        max_stars = int(max_stars)
        return min(max_stars, max(0, float(score)))


def average_rating(scores):
        "متوسط تقييمات مقرب لخُمس."
        scores = list(scores)
        if not scores:
                raise ValueError("no scores")
        average = sum(scores) / len(scores)
        return round(average * 5) / 5


def rating_histogram(scores, max_stars=5):
        "عدد التقييمات لكل نجمة."
        max_stars = int(max_stars)
        histogram = {star: 0 for star in range(1, max_stars + 1)}
        for score in scores:
                rounded = int(round(clamp_score(score, max_stars)))
                if rounded >= 1:
                        histogram[rounded] += 1
        return histogram


def weighted_rating(scores, weights):
        "متوسط مرجح."
        scores = list(scores)
        weights = list(weights)
        if len(scores) != len(weights):
                raise ValueError("length mismatch")
        total_weight = sum(weights)
        if total_weight == 0:
                raise ValueError("zero total weight")
        return round(sum(s * w for s, w in zip(scores, weights)) / total_weight, 4)


def badge_label(score):
        "ملصق تقييم نصي."
        score = float(score)
        if score >= 4.5:
                return "ممتاز"
        if score >= 3.5:
                return "جيد جدًا"
        if score >= 2.5:
                return "جيد"
        if score >= 1.5:
                return "مقبول"
        return "ضعيف"


__all__ = [
        "render_stars", "clamp_score", "average_rating",
        "rating_histogram", "weighted_rating", "badge_label",
]
