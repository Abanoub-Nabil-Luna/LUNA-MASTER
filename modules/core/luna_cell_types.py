"""luna_cell_types — أنواع الخلايا.

كشف نوع قيمة الخلية النصية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def cell_type(value):
        "نوع قيمة خلية نصية: int/float/bool/empty/text."
        if value is None or str(value).strip() == "":
                return "empty"
        text = str(value).strip()
        lowered = text.lower()
        if lowered in ("true", "false"):
                return "bool"
        if _is_int(text):
                return "int"
        if _is_float(text):
                return "float"
        return "text"


def _is_int(text):
        "هل النص عددًا صحيحًا؟"
        try:
                int(text)
                return True
        except ValueError:
                return False


def _is_float(text):
        "هل النص عددًا عشريًا؟"
        try:
                float(text)
                return True
        except ValueError:
                return False


def coerce_cell(value):
        "يحوّل الخلية لنوعها المناسب."
        kind = cell_type(value)
        if kind == "empty":
                return None
        if kind == "bool":
                return str(value).strip().lower() == "true"
        if kind == "int":
                return int(str(value).strip())
        if kind == "float":
                return float(str(value).strip())
        return str(value)


def coerce_row(cells):
        "يحوّل صف كامل."
        return [coerce_cell(cell) for cell in cells]


def type_map(cells):
        "قائمة أنواع الصف."
        return [cell_type(cell) for cell in cells]


__all__ = [
        "cell_type", "coerce_cell", "coerce_row", "type_map",
        "_is_int", "_is_float",
]
