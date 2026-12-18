"""luna_cardio_zones — مناطق الكارديو.

مناطق النبض بمعادلة كارفونن. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

INTENSITIES = (0.5, 0.6, 0.7, 0.8, 0.9)


def _validate(max_hr, resting_hr):
        max_hr = int(max_hr)
        resting_hr = int(resting_hr)
        if max_hr <= 0 or resting_hr <= 0:
                raise ValueError("rates must be positive")
        if resting_hr >= max_hr:
                raise ValueError("resting must be below max")
        return max_hr, resting_hr


def zones(max_hr, resting_hr):
        "حدود المناطق الخمس تصاعديًا."
        max_hr, resting_hr = _validate(max_hr, resting_hr)
        span = max_hr - resting_hr
        return [int(round(resting_hr + span * intensity)) for intensity in INTENSITIES]


def zone_for_hr(max_hr, resting_hr, hr):
        "رقم المنطقة (1-5) أو 0 إذا تحت المنطقة الأولى."
        bounds = zones(max_hr, resting_hr)
        hr = int(hr)
        for index, upper in enumerate(bounds, start=1):
                if hr <= upper:
                        return index
        return 5


def max_hr_estimate(age):
        "تقدير النبض الأقصى (تاناكا)."
        age = int(age)
        if age <= 0 or age > 120:
                raise ValueError("age out of range")
        return int(round(208 - 0.7 * age))


def target_hr(max_hr, resting_hr, intensity):
        "نبض هدف لشدّة محددة (0-1)."
        max_hr, resting_hr = _validate(max_hr, resting_hr)
        intensity = float(intensity)
        if not 0 <= intensity <= 1:
                raise ValueError("intensity out of range")
        return int(round(resting_hr + (max_hr - resting_hr) * intensity))


def hr_trend(readings):
        "اتجاه النبض: مقارنة النصف الثاني بالأول."
        readings = [float(reading) for reading in readings]
        if len(readings) < 2:
                raise ValueError("need at least 2 readings")
        half = len(readings) // 2
        first = sum(readings[:half]) / half
        second = sum(readings[half:]) / (len(readings) - half)
        if second - first > 2:
                return "up"
        if first - second > 2:
                return "down"
        return "steady"


__all__ = [
    "INTENSITIES", "zones", "zone_for_hr", "max_hr_estimate",
    "target_hr", "hr_trend",
]
