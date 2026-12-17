"""luna_deadline_checker — فاحص المواعيد.

مواعيد وتأخيرات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def is_overdue(due, done_at):
        "هل اكتمل العمل بعد الموعد؟"
        return done_at > due


def delay_days(due, done_at):
        "أيام التأخير (صفر إن لم يتأخر)."
        return max(0, done_at - due)


def days_remaining(today, due):
        "الأيام المتبقية حتى الموعد."
        return due - today


def urgency_label(today, due):
        "تصنيف الإلحاح."
        remaining = days_remaining(today, due)
        if remaining < 0:
                return "overdue"
        if remaining == 0:
                return "today"
        if remaining <= 3:
                return "soon"
        return "later"


def sort_by_deadline(tasks):
        "يرتب المهام بالموعد؛ tasks: [(اسم, موعد), ...]."
        return sorted(tasks, key=lambda pair: (pair[1], pair[0]))


def miss_count(tasks, actuals):
        "عدد المهام المتأخرة؛ actuals: {اسم: إنجاز}."
        missed = 0
        for name, due in tasks:
                if name not in actuals:
                        raise KeyError("missing actual for " + str(name))
                if is_overdue(due, actuals[name]):
                        missed += 1
        return missed


def total_delay(tasks, actuals):
        "إجمالي أيام التأخير."
        return sum(delay_days(due, actuals[name]) for name, due in tasks)


__all__ = [
        "is_overdue", "delay_days", "days_remaining", "urgency_label",
        "sort_by_deadline", "miss_count", "total_delay",
]
