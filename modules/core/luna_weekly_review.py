"""luna_weekly_review — المراجعة الأسبوعية.

ملخص إنجازات أسبوع. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def weekly_score(day_scores):
        "درجة الأسبوع من درجات أيام."
        if not day_scores:
                return 0.0
        if any(not 0 <= s <= 100 for s in day_scores):
                raise ValueError("scores must be 0..100")
        return round(sum(day_scores) / len(day_scores), 2)


def best_and_worst(day_scores):
        "أفضل وأسوأ يوم (مؤشرات)."
        if not day_scores:
                return None, None
        best = max(range(len(day_scores)), key=lambda i: day_scores[i])
        worst = min(range(len(day_scores)), key=lambda i: day_scores[i])
        return best, worst


def consistent_days(day_scores, threshold):
        "عدد الأيام فوق عتبة."
        threshold = float(threshold)
        if not 0 <= threshold <= 100:
                raise ValueError("threshold must be 0..100")
        return sum(1 for score in day_scores if score >= threshold)


def week_over_week(this_week, last_week):
        "التغير الأسبوعي."
        if not this_week or not last_week:
                return 0.0
        delta = weekly_score(this_week) - weekly_score(last_week)
        return round(delta, 2)


def review_notes(day_scores):
        "ملاحظات مراجعة تلقائية."
        if not day_scores:
                return ["no data"]
        average = weekly_score(day_scores)
        notes = []
        if average >= 80:
                notes.append("excellent")
        elif average >= 60:
                notes.append("good")
        else:
                notes.append("needs improvement")
        best, worst = best_and_worst(day_scores)
        notes.append("best day " + str(best))
        notes.append("worst day " + str(worst))
        return notes


__all__ = [
        "weekly_score", "best_and_worst", "consistent_days",
        "week_over_week", "review_notes",
]
