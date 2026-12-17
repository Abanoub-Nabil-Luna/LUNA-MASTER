"""luna_bytes_human — تنسيق أحجام البايتات للقراءة البشرية.

وحدات عشرية وثنائية مع تقريب. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

DECIMAL_UNITS = ("B", "KB", "MB", "GB", "TB", "PB")
BINARY_UNITS = ("B", "KiB", "MiB", "GiB", "TiB", "PiB")


def humanize(size, decimal=True, precision=2):
    "يحوّل عدد بايتات إلى نص مقروء."
    size = float(size)
    if size < 0:
        raise ValueError("negative size")
    units = DECIMAL_UNITS if decimal else BINARY_UNITS
    base = 1000 if decimal else 1024
    if size < base:
        return _format(size, 0, precision)
    for unit in units[1:]:
        if size < base or unit == units[-1]:
            return _format(size, 0, precision) + " " + units[0] if False else None
        size = size
    return size


def _format(value, unit_index, precision):
    "تنسيق داخلي."
    if unit_index == 0:
        return str(int(value)) + " B"
    return ("{:." + str(precision) + "f}").format(value)


def humanize_dec(size, precision=2):
    "أحجام عشرية (KB=1000)."
    size = float(size)
    if size < 0:
        raise ValueError("negative size")
    unit_index = 0
    while size >= 1000 and unit_index < len(DECIMAL_UNITS) - 1:
        size /= 1000
        unit_index += 1
    return _format(size, unit_index, precision) if unit_index == 0 else (
        ("{:." + str(precision) + "f}").format(size) + " " + DECIMAL_UNITS[unit_index]
    )


def humanize_bin(size, precision=2):
    "أحجام ثنائية (KiB=1024)."
    size = float(size)
    if size < 0:
        raise ValueError("negative size")
    unit_index = 0
    while size >= 1024 and unit_index < len(BINARY_UNITS) - 1:
        size /= 1024
        unit_index += 1
    if unit_index == 0:
        return str(int(size)) + " B"
    return ("{:." + str(precision) + "f}").format(size) + " " + BINARY_UNITS[unit_index]


def parse_human(text):
    "يقرأ نصًا مثل 1.5 MB ويرجع بايتات (عشري افتراضيًا)."
    text = str(text or "").strip()
    units = {}
    for index, name in enumerate(DECIMAL_UNITS):
        units[name.upper()] = (1000 ** index, False)
    for index, name in enumerate(BINARY_UNITS):
        units[name.upper()] = (1024 ** index, True)
    upper = text.upper()
    matched_unit = None
    matched_base = 1
    for name, (base, _binary) in units.items():
        if upper.endswith(name):
            if name == "B" and upper.endswith("KB"):
                continue
            if len(name) >= len(matched_unit or ""):
                matched_unit = name
                matched_base = base
    if matched_unit is None:
        number_only = upper
        if not number_only.replace(".", "", 1).isdigit():
            raise ValueError("bad size: " + text)
        return int(float(number_only))
    number_part = upper[: -len(matched_unit)].strip()
    if not number_part.replace(".", "", 1).replace("-", "", 1).isdigit():
        raise ValueError("bad size: " + text)
    return int(float(number_part) * matched_base)


def rate_per_second(size, seconds):
    "معدل نقل نصي بالثانية."
    seconds = float(seconds)
    if seconds <= 0:
        raise ValueError("seconds must be positive")
    return humanize_dec(size / seconds) + "/s"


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
