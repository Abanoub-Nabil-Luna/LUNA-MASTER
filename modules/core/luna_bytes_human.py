"""luna_bytes_human — تنسيق أحجام البايتات للقراءة البشرية.

وحدات عشرية وثنائية مع تقريب. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

DECIMAL_UNITS = ("B", "KB", "MB", "GB", "TB", "PB")
BINARY_UNITS = ("B", "KiB", "MiB", "GiB", "TiB", "PiB")


def _scaled(size, base, units):
    "يقسم الحجم على الأساس حتى يقل عنه ويرجع (قيمة، فهرس وحدة)."
    size = float(size)
    unit_index = 0
    while size >= base and unit_index < len(units) - 1:
        size /= base
        unit_index += 1
    return size, unit_index


def _render(value, unit_index, precision, units):
    "ينسق قيمة مع وحدتها."
    if unit_index == 0:
        return str(int(value)) + " " + units[0]
    return ("{:." + str(precision) + "f}").format(value) + " " + units[unit_index]


def humanize_dec(size, precision=2):
    "أحجام عشرية (KB=1000)."
    if float(size) < 0:
        raise ValueError("negative size")
    value, index = _scaled(size, 1000, DECIMAL_UNITS)
    return _render(value, index, precision, DECIMAL_UNITS)


def humanize_bin(size, precision=2):
    "أحجام ثنائية (KiB=1024)."
    if float(size) < 0:
        raise ValueError("negative size")
    value, index = _scaled(size, 1024, BINARY_UNITS)
    return _render(value, index, precision, BINARY_UNITS)


def parse_human(text):
    "يقرأ نصًا مثل 1.5 MB ويرجع بايتات (عشري افتراضيًا)."
    text = str(text or "").strip()
    upper = text.upper()
    best_unit = None
    best_base = 1
    for index, name in enumerate(DECIMAL_UNITS):
        if upper.endswith(name) and (best_unit is None or len(name) >= len(best_unit)):
            if index > 0:
                best_unit, best_base = name, 1000 ** index
            elif not upper.endswith(("KB", "MB", "GB", "TB", "PB")):
                best_unit, best_base = name, 1
    for index, name in enumerate(BINARY_UNITS):
        if upper.endswith(name) and len(name) > len(best_unit or ""):
            if index > 0:
                best_unit, best_base = name, 1024 ** index
            elif not upper.endswith(("KIB", "MIB", "GIB", "TIB", "PIB")):
                best_unit, best_base = name, 1
    if best_unit is None:
        if not upper.replace(".", "", 1).isdigit():
            raise ValueError("bad size: " + text)
        return int(float(upper))
    number_part = upper[: -len(best_unit)].strip()
    if not number_part.replace(".", "", 1).replace("-", "", 1).isdigit():
        raise ValueError("bad size: " + text)
    return int(float(number_part) * best_base)


def rate_per_second(size, seconds):
    "معدل نقل نصي بالثانية."
    seconds = float(seconds)
    if seconds <= 0:
        raise ValueError("seconds must be positive")
    return humanize_dec(float(size) / seconds) + "/s"


def pct(used, total):
    "نسبة استخدام نصية."
    total = float(total)
    if total <= 0:
        raise ValueError("total must be positive")
    used = float(used)
    if used < 0:
        raise ValueError("negative used")
    return ("{:.1f}%").format(min(100.0, used / total * 100))


__all__ = [
    "DECIMAL_UNITS", "BINARY_UNITS", "humanize_dec", "humanize_bin",
    "parse_human", "rate_per_second", "pct",
]
