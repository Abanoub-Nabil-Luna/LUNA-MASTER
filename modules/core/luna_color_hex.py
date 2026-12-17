"""luna_color_hex — تحويلات الألوان بين HEX وRGB وHSL.

مدخلات مرنة (3/6 خانات، نسب) ومخرجات منسقة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import re as _re


def parse_hex(text):
    "يحلل لونًا سداسيًا إلى (r, g, b)."
    data = str(text or "").strip().lstrip("#")
    if _re.match(r"^[0-9a-fA-F]{3}$", data):
        data = "".join(c * 2 for c in data)
    if not _re.match(r"^[0-9a-fA-F]{6}$", data):
        raise ValueError("invalid hex color: " + str(text))
    return (
        int(data[0:2], 16),
        int(data[2:4], 16),
        int(data[4:6], 16),
    )


def to_hex(r, g, b):
    "يحول RGB إلى #RRGGBB."
    for name, value in (("r", r), ("g", g), ("b", b)):
        if not 0 <= int(value) <= 255:
            raise ValueError(name + " out of range: " + str(value))
    return "#{:02X}{:02X}{:02X}".format(int(r), int(g), int(b))


def clamp(value, low=0, high=255):
    "يقصّ قيمة داخل النطاق."
    return max(low, min(high, int(value)))


def mix(hex_a, hex_b, weight=0.5):
    "يمزج لونين بوزن من 0 إلى 1."
    if not 0 <= weight <= 1:
        raise ValueError("weight must be in [0, 1]")
    a = parse_hex(hex_a)
    b = parse_hex(hex_b)
    out = tuple(
        round(a[i] * (1 - weight) + b[i] * weight) for i in range(3)
    )
    return to_hex(*out)


def rgb_to_hsl(r, g, b):
    "RGB إلى HSL (قيم h 0-360، s وl 0-100)."
    rf, gf, bf = r / 255.0, g / 255.0, b / 255.0
    high = max(rf, gf, bf)
    low = min(rf, gf, bf)
    delta = high - low
    lightness = (high + low) / 2.0
    if delta == 0:
        hue = 0.0
        saturation = 0.0
    else:
        if high == rf:
            hue = ((gf - bf) / delta) % 6
        elif high == gf:
            hue = (bf - rf) / delta + 2
        else:
            hue = (rf - gf) / delta + 4
        hue *= 60
        if lightness <= 0.5:
            saturation = delta / (2 * lightness)
        else:
            saturation = delta / (2 - 2 * lightness)
    return round(hue, 1), round(saturation * 100, 1), round(lightness * 100, 1)


def hsl_to_rgb(h, s, l):
    "HSL إلى RGB."
    if not 0 <= s <= 100 or not 0 <= l <= 100:
        raise ValueError("s and l must be in [0, 100]")
    sf, lf = s / 100.0, l / 100.0

    def channel(n):
        k = (n + h / 30.0) % 12
        a = sf * min(lf, 1 - lf)
        return round(255 * (lf - a * max(-1, min(k - 3, 9 - k, 1))))

    return channel(0), channel(8), channel(4)


def hex_to_hsl(text):
    "HEX إلى HSL."
    r, g, b = parse_hex(text)
    return rgb_to_hsl(r, g, b)


def hsl_to_hex(h, s, l):
    "HSL إلى HEX."
    r, g, b = hsl_to_rgb(h, s, l)
    return to_hex(r, g, b)


def luminance(text):
    "الإضاءة النسبية (WCAG)."
    r, g, b = parse_hex(text)

    def channel(c):
        c = c / 255.0
        if c <= 0.03928:
            return c / 12.92
        return ((c + 0.055) / 1.055) ** 2.4

    return round(0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b), 4)


def contrast_ratio(hex_a, hex_b):
    "نسبة التباين WCAG بين لونين."
    la = luminance(hex_a)
    lb = luminance(hex_b)
    lighter = max(la, lb)
    darker = min(la, lb)
    return round((lighter + 0.05) / (darker + 0.05), 2)


def is_dark(text):
    "هل اللون داكن؟"
    return luminance(text) < 0.2


def readable_text_color(bg):
    "يرجع لون نص مقروء فوق الخلفية."
    return "#FFFFFF" if is_dark(bg) else "#1A1A1A"


__all__ = [
    "parse_hex", "to_hex", "clamp", "mix", "rgb_to_hsl", "hsl_to_rgb",
    "hex_to_hsl", "hsl_to_hex", "luminance", "contrast_ratio", "is_dark",
    "readable_text_color",
]
