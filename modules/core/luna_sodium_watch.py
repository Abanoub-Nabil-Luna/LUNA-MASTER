"""luna_sodium_watch — مراقبة الصوديوم.

صوديوم الملح وحدوده اليومية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

SODIUM_PER_GRAM_SALT = 400.0
SAFE_DAILY_MG = 2300.0


def salt_to_sodium(salt_grams):
        "تحويل ملح إلى صوديوم (ملليغرام)."
        salt_grams = float(salt_grams)
        if salt_grams < 0:
                raise ValueError("negative grams")
        return round(salt_grams * SODIUM_PER_GRAM_SALT, 1)


def sodium_to_salt(sodium_mg):
        "تحويل صوديوم إلى ملح مكافئ."
        sodium_mg = float(sodium_mg)
        if sodium_mg < 0:
                raise ValueError("negative mg")
        return round(sodium_mg / SODIUM_PER_GRAM_SALT, 3)


def day_total(log):
        "مجموع الصوديوم اليومي [(صنف, ملليغرام), ...]."
        total = 0.0
        for _item, mg in log:
            mg = float(mg)
            if mg < 0:
                raise ValueError("negative mg")
            total += mg
        return round(total, 1)


def verdict(total_mg):
        "حكم على اليوم."
        total_mg = float(total_mg)
        if total_mg < 0:
                raise ValueError("negative mg")
        if total_mg <= 1500:
            return "low"
        if total_mg <= SAFE_DAILY_MG:
            return "ok"
        if total_mg <= 3000:
            return "high"
        return "very_high"


def reduce_plan(total_mg):
        "كم ملحًا يلزم حذفه للوصول للحد الآمن."
        total_mg = float(total_mg)
        if total_mg < 0:
                raise ValueError("negative mg")
        excess = max(total_mg - SAFE_DAILY_MG, 0.0)
        return round(excess / SODIUM_PER_GRAM_SALT, 2)


__all__ = [
    "SODIUM_PER_GRAM_SALT", "SAFE_DAILY_MG", "salt_to_sodium",
    "sodium_to_salt", "day_total", "verdict", "reduce_plan",
]
