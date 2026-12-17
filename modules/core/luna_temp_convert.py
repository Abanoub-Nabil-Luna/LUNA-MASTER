"""luna_temp_convert — تحويلات درجات الحرارة.

مئوي وفهرنهايت وكلفن. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

UNITS = ("c", "f", "k")


def to_celsius(value, unit):
        "يحول إلى مئوي."
        unit = str(unit).lower()
        value = float(value)
        if unit == "c":
                return value
        if unit == "f":
                return (value - 32.0) * 5.0 / 9.0
        if unit == "k":
                if value < 0:
                        raise ValueError("kelvin cannot be negative")
                return value - 273.15
        raise ValueError("unknown unit: " + str(unit))


def from_celsius(celsius, unit):
        "يحول من مئوي."
        unit = str(unit).lower()
        celsius = float(celsius)
        if unit == "c":
                return celsius
        if unit == "f":
                return celsius * 9.0 / 5.0 + 32.0
        if unit == "k":
                kelvin = celsius + 273.15
                if kelvin < 0:
                        raise ValueError("below absolute zero")
                return kelvin
        raise ValueError("unknown unit: " + str(unit))


def convert(value, from_unit, to_unit):
        "تحويل مباشر بين وحدتين."
        return from_celsius(to_celsius(value, from_unit), to_unit)


def convert_rounded(value, from_unit, to_unit, digits=1):
        "تحويل مقرر."
        return round(convert(value, from_unit, to_unit), int(digits))


def is_below_freezing(value, unit):
        "هل تحت التجمد المائي؟"
        return to_celsius(value, unit) < 0.0


def is_boiling(value, unit):
        "هل عند أو فوق الغليان؟"
        return to_celsius(value, unit) >= 100.0


def comfort_label(celsius):
        "ملصق راحة حرارية مبسط."
        celsius = float(celsius)
        if celsius < 10:
                return "بارد"
        if celsius < 25:
                return "معتدل"
        if celsius < 35:
                return "دافئ"
        return "حار"


__all__ = [
        "to_celsius", "from_celsius", "convert", "convert_rounded",
        "is_below_freezing", "is_boiling", "comfort_label",
]
