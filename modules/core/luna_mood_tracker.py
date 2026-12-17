"""luna_mood_tracker — متتبع المزاج.

مزاجات يومية وملخصات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


class MoodLog:
        "سجل مزاج بمقياس 1-5."

        def __init__(self):
                self.entries = []

        def log(self, score):
                "يسجل مزاج يوم."
                score = int(score)
                if not 1 <= score <= 5:
                        raise ValueError("score must be 1..5")
                self.entries.append(score)

        def average(self):
                "متوسط المزاج."
                if not self.entries:
                        return 0.0
                return round(sum(self.entries) / len(self.entries), 2)

        def trend(self):
                "اتجاه آخر إدخالين."
                if len(self.entries) < 2:
                        return "flat"
                delta = self.entries[-1] - self.entries[-2]
                if delta > 0:
                        return "up"
                if delta < 0:
                        return "down"
                return "flat"

        def best_streak_above(self, threshold):
                "أطول سلسلة فوق عتبة."
                threshold = int(threshold)
                longest = current = 0
                for score in self.entries:
                        if score >= threshold:
                                current += 1
                                longest = max(longest, current)
                        else:
                                current = 0
                return longest


def mood_distribution(scores):
        "توزيع المزاج على المقياس."
        distribution = {score: 0 for score in range(1, 6)}
        for score in scores:
                score = int(score)
                if not 1 <= score <= 5:
                        raise ValueError("score must be 1..5")
                distribution[score] += 1
        return distribution


def mood_variance(scores):
        "تباين المزاج."
        if len(scores) < 2:
                return 0.0
        mean = sum(scores) / len(scores)
        variance = sum((score - mean) ** 2 for score in scores) / len(scores)
        return round(variance, 3)


__all__ = ["MoodLog", "mood_distribution", "mood_variance"]
