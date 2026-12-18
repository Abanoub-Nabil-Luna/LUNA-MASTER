"""luna_sleep_debt — دين النوم.

حساب عجز النوم الأسبوعي. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

DEFAULT_TARGET = 8.0


def nightly_debt(slept_hours, target=DEFAULT_TARGET):
        "عجز ليلة واحدة (سالب = دَين)."
        slept_hours = float(slept_hours)
        target = float(target)
        if slept_hours < 0 or target <= 0:
                raise ValueError("invalid values")
        return round(slept_hours - target, 2)


def weekly_debt(nights):
        "مجموع دين الأسبوع من قائمة ساعات."
        return round(sum(nightly_debt(hours) for hours in nights), 2)


def debt_verdict(weekly_debt_value):
        "حكم على الأسبوع."
        weekly_debt_value = float(weekly_debt_value)
        if weekly_debt_value >= -1:
                return "healthy"
        if weekly_debt_value >= -4:
                return "mild_debt"
        if weekly_debt_value >= -8:
                return "moderate_debt"
        return "severe_debt"


def recovery_nights(weekly_debt_value, catch_up_hours=1.0):
        "ليالي التعويض المطلوبة."
        weekly_debt_value = float(weekly_debt_value)
        catch_up_hours = float(catch_up_hours)
        if catch_up_hours <= 0:
                raise ValueError("catch-up must be positive")
        if weekly_debt_value >= 0:
                return 0
        return int(round(-weekly_debt_value / catch_up_hours))


def oversleep_hours(nights, target=DEFAULT_TARGET):
        "ساعات النوم الزائدة عن الهدف."
        extra = 0.0
        for hours in nights:
            difference = nightly_debt(hours, target)
            if difference > 0:
                extra += difference
        return round(extra, 2)


__all__ = [
    "DEFAULT_TARGET", "nightly_debt", "weekly_debt",
    "debt_verdict", "recovery_nights", "oversleep_hours",
]
