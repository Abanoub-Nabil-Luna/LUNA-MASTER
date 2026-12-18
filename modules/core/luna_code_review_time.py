"""luna_code_review_time — وقت مراجعة الكود.

تقدير زمن مراجعة طلبات الدمج. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

MIN_PER_HUNDRED_LINES = 5


def review_minutes(lines):
        "دقائق المراجعة."
        lines = int(lines)
        if lines < 0:
                raise ValueError("negative lines")
        blocks = lines / 100.0
        return round(blocks * MIN_PER_HUNDRED_LINES, 1)


def reviewers_needed(lines, deadline_hours):
        "عدد المراجعين."
        lines = int(lines)
        deadline_hours = float(deadline_hours)
        if lines < 0 or deadline_hours <= 0:
                raise ValueError("bad input")
        needed = review_minutes(lines) / 60.0 / deadline_hours
        import math
        return max(int(math.ceil(needed)), 1)


def size_label(lines):
        "تصنيف حجم التغيير."
        lines = int(lines)
        if lines < 0:
                raise ValueError("negative lines")
        if lines <= 100:
            return "small"
        if lines <= 500:
            return "medium"
        if lines <= 1000:
            return "large"
        return "huge"


def review_cost(lines, hourly_rate):
        "تكلفة المراجعة."
        lines = int(lines)
        hourly_rate = float(hourly_rate)
        if lines < 0 or hourly_rate < 0:
                raise ValueError("bad input")
        return round(review_minutes(lines) / 60.0 * hourly_rate, 2)


def split_review(lines, reviewers):
        "تقسيم المراجعة."
        lines = int(lines)
        reviewers = int(reviewers)
        if lines < 0 or reviewers <= 0:
                raise ValueError("bad input")
        base = lines // reviewers
        remainder = lines % reviewers
        shares = [base + (1 if i < remainder else 0) for i in range(reviewers)]
        return shares


__all__ = [
    "MIN_PER_HUNDRED_LINES", "review_minutes", "reviewers_needed",
    "size_label", "review_cost", "split_review",
]
