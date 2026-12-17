"""luna_velocity_calc — حساب السرعة.

سرعة الفريق ومسار الإنجاز. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def rolling_average(values, window):
        "متوسط متحرك بنافذة."
        window = int(window)
        if window <= 0:
                raise ValueError("window must be positive")
        if window > len(values):
                return []
        out = []
        current = sum(values[:window])
        out.append(round(current / window, 3))
        for index in range(window, len(values)):
                current += values[index] - values[index - window]
                out.append(round(current / window, 3))
        return out


def forecast_sprints(remaining_points, velocity):
        "عدد السبرنتات المتوقعة."
        remaining_points = float(remaining_points)
        velocity = float(velocity)
        if remaining_points < 0:
                raise ValueError("negative points")
        if velocity <= 0:
                raise ValueError("velocity must be positive")
        import math
        return math.ceil(remaining_points / velocity)


def completion_rate(done, total):
        "نسبة الإنجاز."
        total = int(total)
        done = int(done)
        if total <= 0:
                raise ValueError("total must be positive")
        if not 0 <= done <= total:
                raise ValueError("done out of range")
        return round(done * 100 / total, 2)


def trend_direction(values):
        "اتجاه السلسلة: up/down/flat."
        if len(values) < 2:
                return "flat"
        differences = [values[i + 1] - values[i] for i in range(len(values) - 1)]
        if all(d > 0 for d in differences):
                return "up"
        if all(d < 0 for d in differences):
                return "down"
        return "flat"


__all__ = [
        "rolling_average", "forecast_sprints", "completion_rate", "trend_direction",
]
