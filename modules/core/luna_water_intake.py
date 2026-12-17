"""luna_water_intake — متتبع شرب الماء.

حصص الماء اليومية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

GLASS_ML = 250


class WaterLog:
        "سجل كؤوس الماء."

        def __init__(self, goal_glasses=8):
                goal_glasses = int(goal_glasses)
                if goal_glasses <= 0:
                        raise ValueError("goal must be positive")
                self.goal = goal_glasses
                self.glasses = 0

        def drink(self, count=1):
                "يسجل كؤوسًا شربها."
                count = int(count)
                if count <= 0:
                        raise ValueError("count must be positive")
                self.glasses += count

        def remaining(self):
                "الكؤوس المتبقية للهدف."
                return max(0, self.goal - self.glasses)

        def goal_met(self):
                "هل تحقق الهدف؟"
                return self.glasses >= self.goal

        def total_ml(self):
                "إجمالي الملليلترات."
                return self.glasses * GLASS_ML


def hydration_reminder(last_drink_minutes_ago, interval=60):
        "هل حان وقت التذكير؟"
        last_drink_minutes_ago = int(last_drink_minutes_ago)
        interval = int(interval)
        if interval <= 0 or last_drink_minutes_ago < 0:
                raise ValueError("bad inputs")
        return last_drink_minutes_ago >= interval


def daily_progress(glasses, goal):
        "نسبة التقدم."
        glasses = int(glasses)
        goal = int(goal)
        if goal <= 0 or glasses < 0:
                raise ValueError("bad inputs")
        return round(min(glasses * 100 / goal, 100), 2)


def weekly_average(daily_glasses):
        "متوسط أسبوعي للكؤوس."
        if not daily_glasses:
                return 0.0
        if any(g < 0 for g in daily_glasses):
                raise ValueError("negative glasses")
        return round(sum(daily_glasses) / len(daily_glasses), 2)


__all__ = [
    "GLASS_ML", "WaterLog", "hydration_reminder",
    "daily_progress", "weekly_average",
]
