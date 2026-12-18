"""luna_metric_prefix — بادئات النظام المتري.

التعامل مع كيلو وملي وميكرو. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

PREFIXES = {
    "kilo": 1e3,
    "hecto": 1e2,
    "deca": 1e1,
    "base": 1.0,
    "deci": 1e-1,
    "centi": 1e-2,
    "milli": 1e-3,
    "micro": 1e-6,
}


def prefix_factor(prefix):
        "معامل البادئة."
        if prefix not in PREFIXES:
                raise KeyError("unknown prefix")
        return PREFIXES[prefix]


def convert(value, source, target):
        "تحويل بين بادئتين."
        if source not in PREFIXES or target not in PREFIXES:
                raise KeyError("unknown prefix")
        value = float(value)
        return value * PREFIXES[source] / PREFIXES[target]


def human_readable(value):
        "عرض مبسط باقرب بادئة."
        value = float(value)
        if value == 0:
                return (0.0, "base")
        for prefix in ["kilo", "base", "milli", "micro"]:
                if abs(value) >= PREFIXES[prefix]:
                        return (round(value / PREFIXES[prefix], 3), prefix)
        return (round(value / PREFIXES["micro"], 6), "micro")


def label_with_prefix(value, unit):
        "تسمية مع البادئة."
        magnitude, prefix = human_readable(value)
        suffix = "" if prefix == "base" else prefix[0]
        return str(magnitude) + " " + suffix + unit


__all__ = [
    "PREFIXES", "prefix_factor", "convert",
    "human_readable", "label_with_prefix",
]
