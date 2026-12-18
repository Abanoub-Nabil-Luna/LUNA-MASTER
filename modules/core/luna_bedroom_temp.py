"""luna_bedroom_temp — حرارة غرفة النوم.

نطاق الحرارة المثالي للنوم. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

IDEAL_MIN = 18.0
IDEAL_MAX = 22.0


def temp_verdict(celsius):
        "حكم حرارة الغرفة."
        celsius = float(celsius)
        if celsius < -50 or celsius > 60:
                raise ValueError("temperature out of range")
        if celsius < IDEAL_MIN:
                return "cold"
        if celsius <= IDEAL_MAX:
                return "ideal"
        return "warm"


def adjust_needed(celsius):
        "كم درجة للتعديل نحو النطاق المثالي."
        celsius = float(celsius)
        if celsius < -50 or celsius > 60:
                raise ValueError("temperature out of range")
        if celsius < IDEAL_MIN:
                return round(IDEAL_MIN - celsius, 1)
        if celsius > IDEAL_MAX:
                return round(celsius - IDEAL_MAX, 1)
        return 0.0


def comfort_index(celsius, humidity_pct):
        "مؤشر راحة مبسط."
        celsius = float(celsius)
        humidity_pct = float(humidity_pct)
        if celsius < -50 or celsius > 60:
                raise ValueError("temperature out of range")
        if not 0 <= humidity_pct <= 100:
                raise ValueError("humidity out of range")
        penalty = 0
        if not IDEAL_MIN <= celsius <= IDEAL_MAX:
            penalty += 30
        if humidity_pct < 30 or humidity_pct > 60:
            penalty += 20
        return 100 - penalty


def bedding_advice(celsius):
        "نصيحة المفروشات."
        celsius = float(celsius)
        if celsius < -50 or celsius > 60:
                raise ValueError("temperature out of range")
        if celsius < IDEAL_MIN:
            return "warm_duvet"
        if celsius <= IDEAL_MAX:
            return "light_blanket"
        return "sheet_only"


def night_variance(readings):
        "مدى تباين حرارة الليل."
        if len(readings) < 2:
                raise ValueError("need at least 2 readings")
        values = [float(value) for value in readings]
        return round(max(values) - min(values), 2)


__all__ = [
    "IDEAL_MIN", "IDEAL_MAX", "temp_verdict",
    "adjust_needed", "comfort_index", "bedding_advice", "night_variance",
]
