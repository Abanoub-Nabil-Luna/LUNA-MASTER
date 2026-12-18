"""luna_caffeine_log — سجل الكافيين.

تتبع الكافيين وتأثيره على النوم. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

CAFFEINE_MG = {
    "coffee": 95,
    "tea": 45,
    "energy_drink": 80,
    "cola": 30,
}

HALF_LIFE_HOURS = 5.0


def caffeine_mg(drink):
        "كافيين المشروب."
        if drink not in CAFFEINE_MG:
                raise KeyError("unknown drink")
        return CAFFEINE_MG[drink]


def daily_total(drinks):
        "إجمالي الكافيين."
        if not isinstance(drinks, list):
                raise ValueError("drinks must be a list")
        total = 0
        for drink in drinks:
                total += caffeine_mg(drink)
        return total


def daily_limit_ok(total, limit=400):
        "هل ضمن الحد الآمن؟"
        total = int(total)
        limit = int(limit)
        if total < 0 or limit <= 0:
                raise ValueError("bad input")
        return total <= limit


def remaining_after(drink, hours):
        "الكافيين المتبقي."
        hours = float(hours)
        if hours < 0:
                raise ValueError("negative hours")
        mg = caffeine_mg(drink)
        return round(mg * (0.5 ** (hours / HALF_LIFE_HOURS)), 1)


def safe_cutoff(bed_hour, buffer=6):
        "آخر ساعة آمنة للكافيين."
        bed_hour = int(bed_hour)
        buffer = int(buffer)
        if not 0 <= bed_hour < 24 or buffer < 0:
                raise ValueError("bad input")
        return (bed_hour - buffer) % 24


__all__ = [
    "CAFFEINE_MG", "HALF_LIFE_HOURS", "caffeine_mg",
    "daily_total", "daily_limit_ok", "remaining_after", "safe_cutoff",
]
