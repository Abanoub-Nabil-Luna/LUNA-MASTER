"""luna_task_priority — أولويات المهام.

ترتيب المهام بالأهمية والاستعجال. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def priority_score(importance, urgency):
        "درجة الأولوية."
        importance = int(importance)
        urgency = int(urgency)
        if not (1 <= importance <= 5) or not (1 <= urgency <= 5):
                raise ValueError("importance and urgency must be 1..5")
        return importance * 2 + urgency


def quadrant(importance, urgency):
        "مصفوفة أيزنهاور."
        importance = int(importance)
        urgency = int(urgency)
        if not (1 <= importance <= 5) or not (1 <= urgency <= 5):
                raise ValueError("importance and urgency must be 1..5")
        if importance >= 3 and urgency >= 3:
            return "do_now"
        if importance >= 3:
            return "schedule"
        if urgency >= 3:
            return "delegate"
        return "drop"


def rank_tasks(tasks):
        "ترتيب المهام تنازليًا."
        if not isinstance(tasks, dict):
                raise ValueError("tasks must be dict")
        scored = []
        for name, pair in tasks.items():
                score = priority_score(pair[0], pair[1])
                scored.append((name, score))
        scored.sort(key=lambda p: (-p[1], p[0]))
        return scored


def top_tasks(tasks, n=3):
        "أهم المهام."
        n = int(n)
        if n <= 0:
                raise ValueError("n must be positive")
        return [name for name, _ in rank_tasks(tasks)[:n]]


def drop_list(tasks):
        "المهام المهملة."
        if not isinstance(tasks, dict):
                raise ValueError("tasks must be dict")
        return sorted(name for name, pair in tasks.items() if quadrant(pair[0], pair[1]) == "drop")


__all__ = [
    "priority_score", "quadrant", "rank_tasks",
    "top_tasks", "drop_list",
]
