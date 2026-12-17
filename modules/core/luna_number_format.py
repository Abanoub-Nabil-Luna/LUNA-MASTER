"""luna_number_format — تنسيق أرقام بمجموعات آلاف وفواصل عربية/لاتينية.

تنسيق صحيح وعشري، نسب مئوية، أرقام مبلطة، وتحليل معاكس متسامح.
مكتبة قياسية فقط، بلا اعتماديات. جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

_ARABIC_INDICATORS = "٠١٢٣٤٥٦٧٨٩"
_ARABIC_MAP = {ch: str(idx) for idx, ch in enumerate(_ARABIC_INDICATORS)}


def group_thousands(text, sep=",", size=3):
    "يقسم جزء العدد الصحيح إلى مجموعات."
    if size <= 0:
        raise ValueError("size must be positive")
    if not text:
        return text
    sign = ""
    body = text
    if body[0] in "+-":
        sign = body[0]
        body = body[1:]
    parts = []
    while len(body) > size:
        parts.append(body[-size:])
        body = body[:-size]
    parts.append(body)
    return sign + sep.join(reversed(parts))


def format_number(value, decimals=0, sep=",", decimal_point="."):
    "ينسّق عددًا بمجموعات آلاف وعدد خانات عشرية محدد."
    if decimals < 0:
        raise ValueError("decimals must be >= 0")
    quantized = round(float(value), decimals)
    text = ("{:." + str(decimals) + "f}").format(abs(quantized))
    int_part, _, frac_part = text.partition(".")
    grouped = group_thousands(int_part, sep)
    sign = "-" if quantized < 0 else ""
    if decimals:
        return sign + grouped + decimal_point + frac_part
    return sign + grouped


def format_percent(value, decimals=1, sep=","):
    "ينسّق نسبة مئوية من كسر (0.125 -> 12.5%)."
    return format_number(float(value) * 100, decimals, sep) + "%"


def format_bytes(size, decimals=1):
    "ينسّق حجم بايتات بوحدات مقروءة حتى TB."
    units = ["B", "KB", "MB", "GB", "TB"]
    value = float(size)
    idx = 0
    while value >= 1024 and idx < len(units) - 1:
        value /= 1024
        idx += 1
    if idx == 0:
        return str(int(value)) + " " + units[idx]
    return format_number(value, decimals) + " " + units[idx]


def to_arabic_indicators(text):
    "يحوّل الأرقام اللاتينية إلى هندية-عربية."
    return "".join(_ARABIC_MAP.get(ch, ch) for ch in str(text or ""))


def from_arabic_indicators(text):
    "يحوّل الأرقام الهندية-عربية إلى لاتينية."
    reverse = {value: key for key, value in _ARABIC_MAP.items()}
    return "".join(reverse.get(ch, ch) for ch in str(text or ""))


def parse_number(text):
    "يحلل نص عدد متسامح (فواصل، مسافات، أرقام عربية) إلى float؛ يرفع عند الفشل."
    cleaned = from_arabic_indicators(str(text or "")).strip()
    cleaned = cleaned.replace(" ", "").replace("\u00a0", "")
    cleaned = cleaned.replace(",", "")
    cleaned = cleaned.replace("٪", "").replace("%", "")
    if not cleaned:
        raise ValueError("empty number: " + str(text))
    return float(cleaned)


def parse_int(text, default=None):
    "يحلل عددًا صحيحًا؛ يرجع الافتراضي عند الفشل إذا قُدّم."
    try:
        return int(parse_number(text))
    except (ValueError, OverflowError):
        if default is not None:
            return default
        raise


def ordinal_suffix(n):
    "لواحق الترتيب الإنجليزية البسيطة (1st, 2nd, 3rd, 4th)."
    n = int(n)
    if 11 <= n % 100 <= 13:
        return str(n) + "th"
    last = n % 10
    suffix = {1: "st", 2: "nd", 3: "rd"}.get(last, "th")
    return str(n) + suffix


def clamp(value, low, high):
    "يقيّد قيمة بين حدين."
    if low > high:
        raise ValueError("low must be <= high")
    return max(low, min(high, value))


__all__ = [
    "group_thousands", "format_number", "format_percent", "format_bytes",
    "to_arabic_indicators", "from_arabic_indicators", "parse_number",
    "parse_int", "ordinal_suffix", "clamp",
]
