"""luna_milestone_plan — خطة المحطات.

تقسيم الهدف إلى محطات زمنية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def build_milestones(goal_units, count):
        "بناء محطات متساوية."
        goal_units = float(goal_units)
        count = int(count)
        if goal_units <= 0 or count <= 0:
                raise ValueError("bad input")
        step = goal_units / count
        return [round(step * (i + 1), 2) for i in range(count)]


def next_milestone(current, milestones):
        "المحطة التالية."
        current = float(current)
        for m in milestones:
                if current < float(m):
                        return m
        return None


def pct_to_next(current, milestones):
        "النسبة للمحطة القادمة."
        nxt = next_milestone(current, milestones)
        if nxt is None:
                return 100.0
        current = float(current)
        nxt = float(nxt)
        if nxt <= 0:
                raise ValueError("milestone must be positive")
        return round(min(current / nxt * 100.0, 100.0), 1)


def milestone_status(current, milestone):
        "حالة محطة."
        current = float(current)
        milestone = float(milestone)
        if milestone <= 0:
                raise ValueError("milestone must be positive")
        if current >= milestone:
            return "done"
        if current >= milestone * 0.5:
            return "halfway"
        return "early"


def plan_summary(current, milestones):
        "ملخص الخطة."
        if not isinstance(milestones, list) or not milestones:
                raise ValueError("milestones must be non-empty list")
        done = sum(1 for m in milestones if current >= float(m))
        return {
            "done": done,
            "total": len(milestones),
            "pct": round(done / len(milestones) * 100.0, 1),
        }


__all__ = [
    "build_milestones", "next_milestone", "pct_to_next",
    "milestone_status", "plan_summary",
]
