"""luna_heart_rate_zones — مناطق النبض.

حساب مناطق معدل النبض. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def max_heart_rate(age):
        "أقصى نبض تقديري بالعمر."
        age = int(age)
        if age <= 0 or age > 120:
                raise ValueError("bad age")
        return 220 - age


def heart_rate_zones(age, resting=60):
        "مناطق النبض الخمس."
        max_rate = max_heart_rate(age)
        resting = int(resting)
        if resting < 0 or resting >= max_rate:
                raise ValueError("bad resting rate")
        reserve = max_rate - resting
        zones = {}
        bounds = [(0.50, 0.60), (0.60, 0.70), (0.70, 0.80), (0.80, 0.90), (0.90, 1.00)]
        for index, (low, high) in enumerate(bounds, start=1):
                zones["zone" + str(index)] = (
                        round(resting + reserve * low),
                        round(resting + reserve * high),
                )
        return zones


def zone_for_rate(rate, zones):
        "المنطقة التي يقع فيها النبض."
        rate = int(rate)
        for name in sorted(zones):
                low, high = zones[name]
                if low <= rate <= high:
                        return name
        return None


def karvonen_target(age, resting, intensity):
        "نبض مستهدف بمعادلة كارفونين."
        intensity = float(intensity)
        if not 0 < intensity <= 1:
                raise ValueError("intensity must be 0..1")
        max_rate = max_heart_rate(age)
        resting = int(resting)
        if resting < 0 or resting >= max_rate:
                raise ValueError("bad resting rate")
        return round(resting + (max_rate - resting) * intensity)


def minutes_in_zones(samples, zones):
        "دقائق لكل منطقة من عينات."
        minutes = {}
        for sample in samples:
                zone = zone_for_rate(sample, zones)
                if zone is not None:
                        minutes[zone] = minutes.get(zone, 0) + 1
        return minutes


__all__ = [
    "max_heart_rate", "heart_rate_zones", "zone_for_rate",
    "karvonen_target", "minutes_in_zones",
]
