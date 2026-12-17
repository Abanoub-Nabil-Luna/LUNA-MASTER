"""luna_sleep_schedule — جدول النوم.

حسابات مواعيد النوم. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

CYCLES_MINUTES = 90
FALL_ASLEEP_MINUTES = 15


def wake_times(bed_time_minutes, cycles=6):
        "أوقات استيقاظ محتملة بعد دورات."
        cycles = int(cycles)
        if cycles <= 0:
                raise ValueError("cycles must be positive")
        base = int(bed_time_minutes) + FALL_ASLEEP_MINUTES
        return [base + CYCLES_MINUTES * c for c in range(1, cycles + 1)]


def minutes_to_clock(minutes):
        "يحول دقائق إلى صيغة ساعة:دقيقة."
        minutes = int(minutes) % (24 * 60)
        return "%02d:%02d" % (minutes // 60, minutes % 60)


def sleep_duration(bed, wake):
        "مدة النوم بالدقائق (مع عبور منتصف الليل)."
        bed = int(bed) % (24 * 60)
        wake = int(wake) % (24 * 60)
        duration = wake - bed
        if duration <= 0:
                duration += 24 * 60
        return duration


def cycle_count(duration):
        "عدد دورات كاملة في المدة."
        duration = int(duration)
        if duration < 0:
                raise ValueError("negative duration")
        return duration // CYCLES_MINUTES


def sleep_debt(target_per_night, actual_nights):
        "عجز النوم التراكمي."
        if any(v < 0 for v in actual_nights):
                raise ValueError("negative sleep")
        target_total = target_per_night * len(actual_nights)
        actual_total = sum(actual_nights)
        return max(0, target_total - actual_total)


__all__ = [
        "CYCLES_MINUTES", "FALL_ASLEEP_MINUTES", "wake_times",
        "minutes_to_clock", "sleep_duration", "cycle_count", "sleep_debt",
]
