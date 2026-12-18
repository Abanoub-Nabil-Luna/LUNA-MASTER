"""luna_craving_log — سجل الرغبات.

تتبع رغبات الأكل وإدارتها. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def log_craving(log, food, intensity):
        "تسجيل رغبة."
        if not isinstance(log, dict):
                raise ValueError("log must be dict")
        intensity = int(intensity)
        if not 1 <= intensity <= 10:
                raise ValueError("intensity must be 1..10")
        if not food:
                raise ValueError("food required")
        log[food] = max(log.get(food, 0), intensity)
        return log[food]


def top_craving(log):
        "أقوى رغبة."
        if not isinstance(log, dict) or not log:
                raise ValueError("log must be non-empty dict")
        return max(log.items(), key=lambda pair: pair[1])[0]


def strong_cravings(log, threshold=7):
        "الرغبات القوية."
        threshold = int(threshold)
        if not 1 <= threshold <= 10:
                raise ValueError("threshold must be 1..10")
        return sorted(food for food, level in log.items() if level >= threshold)


def delay_strategy(intensity):
        "استراتيجية التأجيل."
        intensity = int(intensity)
        if not 1 <= intensity <= 10:
                raise ValueError("intensity must be 1..10")
        if intensity <= 3:
            return "ignore"
        if intensity <= 6:
            return "drink_water"
        if intensity <= 8:
            return "healthy_snack"
        return "small_portion"


def weekly_pattern(daily_counts):
        "نمط أسبوعي."
        if not isinstance(daily_counts, list) or not daily_counts:
                raise ValueError("daily_counts must be non-empty list")
        return {
            "total": sum(daily_counts),
            "average": round(sum(daily_counts) / len(daily_counts), 1),
            "peak_day": daily_counts.index(max(daily_counts)) + 1,
        }


__all__ = [
    "log_craving", "top_craving", "strong_cravings",
    "delay_strategy", "weekly_pattern",
]
