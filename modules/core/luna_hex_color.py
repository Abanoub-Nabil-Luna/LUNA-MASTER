"""luna_hex_color — ألوان HEX: تحليل وصياغة.

#RGB و#RRGGBB و#RRGGBBAA. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import re as _re

NAMED_COLORS = {
    "black": "000000", "white": "FFFFFF", "red": "FF0000",
    "green": "008000", "lime": "00FF00", "blue": "0000FF",
    "yellow": "FFFF00", "cyan": "00FFFF", "magenta": "FF00FF",
    "gray": "808080", "grey": "808080", "silver": "C0C0C0",
    "orange": "FFA500", "purple": "800080", "brown": "A52A2A",
    "pink": "FFC0CB", "navy": "000080", "teal": "008080",
}


def normalize_hex(color):
    "يوحد صيغة HEX إلى RRGGBB (أو RRGGBBAA)."
    color = str(color or "").strip().lstrip("#")
    if color.lower() in NAMED_COLORS:
        color = NAMED_COLORS[color.lower()]
    if _re.match(r"^[0-9A-Fa-f]{3}$", color):
        color = "".join(ch * 2 for ch in color)
    if _re.match(r"^[0-9A-Fa-f]{4}$", color):
        color = "".join(ch * 2 for ch in color)
    if not _re.match(r"^[0-9A-Fa-f]{6}([0-9A-Fa-f]{2})?$", color):
        raise ValueError("bad hex color: " + str(color))
    return color.upper()


def to_rgb(color):
    "يرجع (r، g، b)."
    color = normalize_hex(color)
    return (int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16))


def to_rgba(color):
    "يرجع (r، g، b، a)."
    color = normalize_hex(color)
    alpha = int(color[6:8], 16) / 255.0 if len(color) == 8 else 1.0
    return to_rgb(color) + (round(alpha, 4),)


def from_rgb(r, g, b):
    "يبني HEX من مكونات."
    for value in (r, g, b):
        value = int(value)
        if value < 0 or value > 255:
            raise ValueError("component out of range: " + str(value))
    return format(int(r), "02X") + format(int(g), "02X") + format(int(b), "02X")


def from_rgba(r, g, b, a):
    "يبني HEX بشفافية."
    a = float(a)
    if a < 0 or a > 1:
        raise ValueError("alpha must be 0..1")
    return from_rgb(r, g, b) + format(int(round(a * 255)), "02X")


def with_hash(color):
    "يضيف # للعرض."
    return "#" + normalize_hex(color)


def shorten_hex(color):
    "يختصر إن أمكن: FFFFFF -> FFF."
    color = normalize_hex(color)
    if len(color) == 6 and color[0] == color[1] and color[2] == color[3] and color[4] == color[5]:
        return color[0] + color[2] + color[4]
    return color


def name_of(color):
    "أقرب اسم معروف أو None."
    color = normalize_hex(color)
    for name, value in NAMED_COLORS.items():
        if value == color:
            return name
    return None


def lighten(color, amount):
    "يفتح اللون بنسبة 0..1."
    amount = float(amount)
    if amount < 0 or amount > 1:
        raise ValueError("amount must be 0..1")
    r, g, b = to_rgb(color)
    blend = lambda v: int(round(v + (255 - v) * amount))
    return from_rgb(blend(r), blend(g), blend(b))


def darken(color, amount):
    "يغمق اللون بنسبة 0..1."
    amount = float(amount)
    if amount < 0 or amount > 1:
        raise ValueError("amount must be 0..1")
    r, g, b = to_rgb(color)
    factor = 1 - amount
    return from_rgb(int(r * factor), int(g * factor), int(b * factor))


def mix(color_a, color_b, weight=0.5):
    "يمزج لونين."
    weight = float(weight)
    if weight < 0 or weight > 1:
        raise ValueError("weight must be 0..1")
    r1, g1, b1 = to_rgb(color_a)
    r2, g2, b2 = to_rgb(color_b)
    mix_channel = lambda a, b: int(round(a * (1 - weight) + b * weight))
    return from_rgb(mix_channel(r1, r2), mix_channel(g1, g2), mix_channel(b1, b2))


def grayscale(color):
    "يحوّل إلى رمادي بمتوسط مرجّح."
    r, g, b = to_rgb(color)
    gray = int(round(0.299 * r + 0.587 * g + 0.114 * b))
    return from_rgb(gray, gray, gray)


def is_dark(color):
    "هل اللون داكن؟"
    r, g, b = to_rgb(color)
    return (0.299 * r + 0.587 * g + 0.114 * b) < 128


def palette_variants(color, count=5):
    "تدرجات من فاتح لغامق."
    count = int(count)
    if count < 2:
        raise ValueError("count must be >= 2")
    out = []
    for index in range(count):
        factor = index / (count - 1)
        out.append(mix("FFFFFF", color, 1 - factor) if factor < 1 else normalize_hex(color))
    return out


__all__ = [
    "NAMED_COLORS", "normalize_hex", "to_rgb", "to_rgba", "from_rgb",
    "from_rgba", "with_hash", "shorten_hex", "name_of", "lighten",
    "darken", "mix", "grayscale", "is_dark", "palette_variants",
]
