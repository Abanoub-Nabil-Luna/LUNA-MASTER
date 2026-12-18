"""luna_salt_intake — تناول الملح.

مراقبة الصوديوم اليومي. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

DAILY_LIMIT_MG = 2300.0
SALT_TO_SODIUM = 0.393


def sodium_from_salt(salt_grams):
        "الصوديوم من الملح."
        salt_grams = float(salt_grams)
        if salt_grams < 0:
                raise ValueError("negative salt")
        return round(salt_grams * 1000 * SALT_TO_SODIUM, 1)


def salt_from_sodium(sodium_mg):
        "الملح من الصوديوم."
        sodium_mg = float(sodium_mg)
        if sodium_mg < 0:
                raise ValueError("negative sodium")
        return round(sodium_mg / SALT_TO_SODIUM / 1000, 2)


def daily_status(sodium_mg):
        "حالة اليوم."
        sodium_mg = float(sodium_mg)
        if sodium_mg < 0:
                raise ValueError("negative sodium")
        pct = round(sodium_mg / DAILY_LIMIT_MG * 100.0, 1)
        if sodium_mg <= DAILY_LIMIT_MG:
            status = "ok"
        elif sodium_mg <= DAILY_LIMIT_MG * 1.5:
            status = "high"
        else:
            status = "very_high"
        return {"mg": sodium_mg, "pct": pct, "status": status}


def sodium_sources(items):
        "أعلى المصادر."
        if not isinstance(items, dict) or not items:
                raise ValueError("items must be non-empty dict")
        ranked = sorted(items.items(), key=lambda pair: (-pair[1], pair[0]))
        return [name for name, _ in ranked]


def reduce_tip(sodium_mg):
        "نصيحة التقليل."
        sodium_mg = float(sodium_mg)
        if sodium_mg < 0:
                raise ValueError("negative sodium")
        excess = sodium_mg - DAILY_LIMIT_MG
        if excess <= 0:
            return "keep_going"
        return "cut_" + str(round(salt_from_sodium(excess), 1)) + "g_salt"


__all__ = [
    "DAILY_LIMIT_MG", "SALT_TO_SODIUM", "sodium_from_salt",
    "salt_from_sodium", "daily_status", "sodium_sources", "reduce_tip",
]
