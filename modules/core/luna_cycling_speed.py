"""luna_cycling_speed — سرعة الدراجة.

سرعات ومسافات ركوب. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def speed_kmh(distance_km, minutes):
        "السرعة المتوسطة."
        distance_km = float(distance_km)
        minutes = float(minutes)
        if distance_km < 0 or minutes <= 0:
                raise ValueError("invalid values")
        return round(distance_km / minutes * 60, 2)


def cadence_gearing(chainring, cog, cadence_rpm, wheel_circ_m):
        "السرعة من نسبة التروس (كم/ساعة)."
        chainring = float(chainring)
        cog = float(cog)
        cadence_rpm = float(cadence_rpm)
        wheel_circ_m = float(wheel_circ_m)
        if cog <= 0 or cadence_rpm < 0 or wheel_circ_m <= 0 or chainring <= 0:
                raise ValueError("invalid values")
        meters_per_min = cadence_rpm * (chainring / cog) * wheel_circ_m
        return round(meters_per_min * 60 / 1000, 2)


def distance_from_speed(speed_kmh, minutes):
        "المسافة من السرعة."
        speed_kmh = float(speed_kmh)
        minutes = float(minutes)
        if speed_kmh < 0 or minutes < 0:
                raise ValueError("negative values")
        return round(speed_kmh * minutes / 60, 2)


def climb_grade(rise_m, run_m):
        "نسبة ميل التسلّق."
        rise_m = float(rise_m)
        run_m = float(run_m)
        if run_m <= 0:
                raise ValueError("run must be positive")
        return round(rise_m / run_m * 100, 2)


def vam(meters_gained, minutes):
        "سرعة الارتفاع (م/ساعة)."
        meters_gained = float(meters_gained)
        minutes = float(minutes)
        if meters_gained < 0 or minutes <= 0:
                raise ValueError("invalid values")
        return round(meters_gained / minutes * 60, 1)


__all__ = [
    "speed_kmh", "cadence_gearing", "distance_from_speed",
    "climb_grade", "vam",
]
