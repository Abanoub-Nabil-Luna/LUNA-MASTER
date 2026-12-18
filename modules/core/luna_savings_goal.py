"""luna_savings_goal — هدف التوفير.

تخطيط الادخار لهدف مالي. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def monthly_need(target, months, saved=0.0):
        "المطلوب شهريًا."
        target = float(target)
        months = int(months)
        saved = float(saved)
        if target < 0 or months <= 0 or saved < 0:
                raise ValueError("bad input")
        if saved >= target:
                return 0.0
        return round((target - saved) / months, 2)


def months_needed(target, monthly, saved=0.0):
        "الأشهر المطلوبة."
        target = float(target)
        monthly = float(monthly)
        saved = float(saved)
        if target < 0 or saved < 0 or monthly <= 0:
                raise ValueError("bad input")
        remaining = target - saved
        if remaining <= 0:
                return 0
        import math
        return int(math.ceil(remaining / monthly))


def progress_pct(target, saved):
        "نسبة التقدم."
        target = float(target)
        saved = float(saved)
        if target <= 0 or saved < 0:
                raise ValueError("bad input")
        return round(min(saved / target * 100.0, 100.0), 1)


def interest_growth(saved, annual_rate, years):
        "نمو بمعدل فائدة سنوي بسيط."
        saved = float(saved)
        annual_rate = float(annual_rate)
        years = int(years)
        if saved < 0 or annual_rate < 0 or years < 0:
                raise ValueError("bad input")
        return round(saved * (1 + annual_rate * years), 2)


def goal_status(target, saved, months_left, monthly):
        "حالة الهدف."
        pct = progress_pct(target, saved)
        need = monthly_need(target, months_left, saved) if months_left > 0 else 0.0
        on_track = monthly >= need
        return {"pct": pct, "monthly_need": need, "on_track": on_track}


__all__ = [
    "monthly_need", "months_needed", "progress_pct",
    "interest_growth", "goal_status",
]
