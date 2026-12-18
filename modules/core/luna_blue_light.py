"""luna_blue_light — الضوء الأزرق.

تأثير الشاشات على النوم. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

CURFEW_HOUR = 21.0


def screen_curfew(bedtime_hour):
        "ساعة حظر الشاشات (ساعة قبل النوم)."
        bedtime_hour = float(bedtime_hour)
        if not 0 <= bedtime_hour <= 24:
                raise ValueError("hour out of range")
        return round((bedtime_hour - 1) % 24, 1)


def melatonin_suppression(minutes_screen, brightness=1.0):
        "قمع الميلاتونين التقديري (دقائق)."
        minutes_screen = float(minutes_screen)
        brightness = float(brightness)
        if minutes_screen < 0 or brightness < 0:
                raise ValueError("negative values")
        if brightness == 0:
                return 0.0
        return round(minutes_screen * 0.5 * brightness, 1)


def night_mode_effectiveness(brightness):
        "فعالية الوضع الليلي."
        brightness = float(brightness)
        if not 0 <= brightness <= 1:
                raise ValueError("brightness out of range")
        return int(round((1 - brightness) * 100))


def screen_free_minutes(now_hour, curfew_hour=CURFEW_HOUR):
        "دقائق حتى حظر الشاشات."
        now_hour = float(now_hour)
        curfew_hour = float(curfew_hour)
        if not 0 <= now_hour <= 24 or not 0 <= curfew_hour <= 24:
                raise ValueError("hour out of range")
        if now_hour >= curfew_hour:
                return 0
        return int(round((curfew_hour - now_hour) * 60))


def exposure_score(screens_before_bed, minutes):
        "درجة التعرض."
        screens_before_bed = int(screens_before_bed)
        minutes = float(minutes)
        if screens_before_bed < 0 or minutes < 0:
                raise ValueError("negative values")
        return int(round(min(screens_before_bed * 15 + minutes * 0.2, 100.0)))


__all__ = [
    "CURFEW_HOUR", "screen_curfew", "melatonin_suppression",
    "night_mode_effectiveness", "screen_free_minutes", "exposure_score",
]
