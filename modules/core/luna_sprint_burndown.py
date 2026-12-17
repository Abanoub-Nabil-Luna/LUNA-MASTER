"""luna_sprint_burndown — احتراق السبرنت.

تتبع النقاط المتبقية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def ideal_burndown(total_points, days):
        "الخط المثالي للنقاط المتبقية."
        total_points = int(total_points)
        days = int(days)
        if days <= 0:
                raise ValueError("days must be positive")
        if total_points < 0:
                raise ValueError("points must be >= 0")
        step = total_points / days
        return [round(max(total_points - step * d, 0), 2) for d in range(days + 1)]


def burndown_variance(ideal, actual):
        "فرق فعلي عن مثالي لكل يوم."
        if len(ideal) != len(actual):
                raise ValueError("length mismatch")
        return [round(a - i, 2) for i, a in zip(ideal, actual)]


def projected_finish(total_points, burned_by_day):
        "يقدّر اليوم الذي ينتهي فيه العمل."
        total_points = int(total_points)
        remaining = total_points
        for day, burned in enumerate(burned_by_day, start=1):
                burned = float(burned)
                if burned < 0:
                        raise ValueError("negative burn")
                remaining -= burned
                if remaining <= 0:
                        return day
        return None


def velocity_from_sprints(points_per_sprint):
        "متوسط السرعة لآخر السبرنتات."
        if not points_per_sprint:
                return 0.0
        if any(p < 0 for p in points_per_sprint):
                raise ValueError("negative points")
        return round(sum(points_per_sprint) / len(points_per_sprint), 2)


__all__ = [
        "ideal_burndown", "burndown_variance", "projected_finish", "velocity_from_sprints",
]
