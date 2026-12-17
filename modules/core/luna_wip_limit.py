"""luna_wip_limit — حد العمل الجاري.

فحص حدود العمل قيد التنفيذ. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def check_wip(counts, limits):
        "يفحص الأعمدة مقابل الحدود؛ يعيد تجاوزات."
        over = {}
        for column, count in counts.items():
                if column in limits and count > limits[column]:
                        over[column] = count - limits[column]
        return over


def suggest_stop(counts, limits):
        "الأعمدة التي يجب التوقف عن الإضافة إليها."
        return sorted(column for column, count in counts.items()
                      if column in limits and count >= limits[column])


def throughput_estimate(completed_per_day, days=7):
        "تقدير الإنتاجية الأسبوعية."
        days = int(days)
        if days <= 0:
                raise ValueError("days must be positive")
        values = [float(v) for v in completed_per_day]
        if any(v < 0 for v in values):
                raise ValueError("negative completions")
        total = sum(values) / len(values) * days if values else 0.0
        return round(total, 2)


def flow_efficiency(touch_time, total_time):
        "كفاءة التدفق."
        touch_time = float(touch_time)
        total_time = float(total_time)
        if total_time <= 0:
                raise ValueError("total must be positive")
        if touch_time < 0 or touch_time > total_time:
                raise ValueError("bad touch time")
        return round(touch_time * 100 / total_time, 2)


def aging_report(start_days_list):
        "تقرير تقادم العناصر."
        if any(d < 0 for d in start_days_list):
                raise ValueError("negative age")
        ages = sorted(start_days_list, reverse=True)
        if not ages:
                return {"oldest": 0, "average": 0.0}
        return {"oldest": ages[0], "average": round(sum(ages) / len(ages), 2)}


__all__ = [
        "check_wip", "suggest_stop", "throughput_estimate",
        "flow_efficiency", "aging_report",
]
