"""luna_unit_convert — تحويلات وحدات: طول، كتلة، حرارة، مساحة، حجم، سرعة.

جداول عوامل للوحدات المتناسبة ودوال خاصة للحرارة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

LENGTH_M = {
    "mm": 0.001, "cm": 0.01, "m": 1.0, "km": 1000.0,
    "in": 0.0254, "ft": 0.3048, "yd": 0.9144, "mi": 1609.344,
}

MASS_KG = {
    "mg": 1e-6, "g": 0.001, "kg": 1.0, "t": 1000.0,
    "oz": 0.028349523125, "lb": 0.45359237,
}

AREA_M2 = {
    "mm2": 1e-6, "cm2": 1e-4, "m2": 1.0, "ha": 1e4, "km2": 1e6,
    "ft2": 0.09290304, "acre": 4046.8564224,
}

VOLUME_L = {
    "ml": 0.001, "l": 1.0, "m3": 1000.0,
    "gal_us": 3.785411784, "pt_us": 0.473176473,
}

SPEED_MS = {
    "m/s": 1.0, "km/h": 1.0 / 3.6, "mph": 0.44704, "knot": 0.514444,
}


def _convert(value, from_unit, to_unit, table, family):
    if from_unit not in table:
        raise ValueError("unknown " + family + " unit: " + str(from_unit))
    if to_unit not in table:
        raise ValueError("unknown " + family + " unit: " + str(to_unit))
    return value * table[from_unit] / table[to_unit]


def length(value, from_unit, to_unit):
    "تحويل طول."
    return _convert(value, from_unit, to_unit, LENGTH_M, "length")


def mass(value, from_unit, to_unit):
    "تحويل كتلة."
    return _convert(value, from_unit, to_unit, MASS_KG, "mass")


def area(value, from_unit, to_unit):
    "تحويل مساحة."
    return _convert(value, from_unit, to_unit, AREA_M2, "area")


def volume(value, from_unit, to_unit):
    "تحويل حجم."
    return _convert(value, from_unit, to_unit, VOLUME_L, "volume")


def speed(value, from_unit, to_unit):
    "تحويل سرعة."
    return _convert(value, from_unit, to_unit, SPEED_MS, "speed")


def temperature(value, from_unit, to_unit):
    "تحويل حرارة بين C وF وK."
    f = from_unit.lower()
    t = to_unit.lower()
    if f == "c":
        celsius = value
    elif f == "f":
        celsius = (value - 32.0) * 5.0 / 9.0
    elif f == "k":
        celsius = value - 273.15
    else:
        raise ValueError("unknown temperature unit: " + str(from_unit))
    if t == "c":
        return celsius
    if t == "f":
        return celsius * 9.0 / 5.0 + 32.0
    if t == "k":
        return celsius + 273.15
    raise ValueError("unknown temperature unit: " + str(to_unit))


def data_size(value, from_unit, to_unit, binary=True):
    "تحويل حجم بيانات (وحدات ثنائية 1024 أو عشرية 1000)."
    binary_table = {"B": 1, "KB": 1024, "MB": 1024 ** 2, "GB": 1024 ** 3, "TB": 1024 ** 4}
    decimal_table = {"B": 1, "KB": 1000, "MB": 1000 ** 2, "GB": 1000 ** 3, "TB": 1000 ** 4}
    table = binary_table if binary else decimal_table
    return _convert(value, from_unit, to_unit, table, "data size")


def time_units(value, from_unit, to_unit):
    "تحويل زمن بين ثانية/دقيقة/ساعة/يوم/أسبوع."
    table = {"s": 1.0, "min": 60.0, "h": 3600.0, "d": 86400.0, "w": 604800.0}
    return _convert(value, from_unit, to_unit, table, "time")


def units_of(family):
    "قائمة الوحدات المتاحة لعائلة."
    tables = {
        "length": LENGTH_M, "mass": MASS_KG, "area": AREA_M2,
        "volume": VOLUME_L, "speed": SPEED_MS,
    }
    if family not in tables:
        raise ValueError("unknown family: " + family)
    return sorted(tables[family])


__all__ = [
    "length", "mass", "area", "volume", "speed", "temperature",
    "data_size", "time_units", "units_of",
]
