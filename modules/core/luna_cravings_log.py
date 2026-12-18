"""luna_cravings_log — سجل الرغبات.

تتبع رغبات الأكل ومحفزاتها. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

TRIGGERS = ("boredom", "stress", "hunger", "habit", "social")


def log_entry(time_minutes, trigger, intensity):
        "تسجيل رغبة."
        if trigger not in TRIGGERS:
                raise KeyError("unknown trigger")
        time_minutes = float(time_minutes)
        intensity = int(intensity)
        if time_minutes < 0:
                raise ValueError("negative time")
        if not 1 <= intensity <= 10:
                raise ValueError("intensity out of range")
        return {"time": time_minutes, "trigger": trigger, "intensity": intensity}


def top_trigger(log):
        "المحفز الأكثر تكرارًا أو None."
        if not log:
                return None
        counts = {}
        for entry in log:
                trigger = entry["trigger"]
                counts[trigger] = counts.get(trigger, 0) + 1
        return max(counts, key=lambda trigger: (counts[trigger], trigger))


def average_intensity(log):
        "متوسط الشدة."
        if not log:
                return 0.0
        return round(sum(int(entry["intensity"]) for entry in log) / len(log), 1)


def stress_share(log):
        "نسبة رغبات التوتر."
        if not log:
                return 0.0
        stress = sum(1 for entry in log if entry["trigger"] == "stress")
        return round(stress / len(log) * 100, 1)


def intensity_trend(log):
        "اتجاه الشدة عبر السجل."
        if len(log) < 2:
                raise ValueError("need at least 2 entries")
        values = [int(entry["intensity"]) for entry in log]
        half = len(values) // 2
        first = sum(values[:half]) / half
        second = sum(values[half:]) / (len(values) - half)
        if second - first > 0.5:
                return "up"
        if first - second > 0.5:
                return "down"
        return "steady"


__all__ = [
    "TRIGGERS", "log_entry", "top_trigger",
    "average_intensity", "stress_share", "intensity_trend",
]
