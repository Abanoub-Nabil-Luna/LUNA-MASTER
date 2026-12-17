"""luna_color_convert — تحويل بين أنظمة الألوان.

RGB وHSL وHSV يدويًا. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def rgb_to_hsl(r, g, b):
    "يحوّل 0..255 إلى HSL (H بالدرجات، S وL 0..1)."
    r, g, b = int(r) / 255, int(g) / 255, int(b) / 255
    high = max(r, g, b)
    low = min(r, g, b)
    lightness = (high + low) / 2
    if high == low:
        return (0.0, 0.0, round(lightness, 4))
    delta = high - low
    saturation = delta / (2 - high - low) if lightness > 0.5 else delta / (high + low)
    if high == r:
        hue = ((g - b) / delta) % 6
    elif high == g:
        hue = (b - r) / delta + 2
    else:
        hue = (r - g) / delta + 4
    hue *= 60
    return (round(hue, 2), round(saturation, 4), round(lightness, 4))


def hsl_to_rgb(h, s, l):
    "يحوّل HSL إلى RGB 0..255."
    h = float(h) % 360
    s = float(s)
    l = float(l)
    if not 0 <= s <= 1 or not 0 <= l <= 1:
        raise ValueError("s and l must be 0..1")
    c = (1 - abs(2 * l - 1)) * s
    x = c * (1 - abs((h / 60) % 2 - 1))
    m = l - c / 2
    if h < 60:
        r1, g1, b1 = c, x, 0
    elif h < 120:
        r1, g1, b1 = x, c, 0
    elif h < 180:
        r1, g1, b1 = 0, c, x
    elif h < 240:
        r1, g1, b1 = 0, x, c
    elif h < 300:
        r1, g1, b1 = x, 0, c
    else:
        r1, g1, b1 = c, 0, x
    return (int(round((r1 + m) * 255)), int(round((g1 + m) * 255)),
            int(round((b1 + m) * 255)))


def rgb_to_hsv(r, g, b):
    "يحوّل إلى HSV."
    r, g, b = int(r) / 255, int(g) / 255, int(b) / 255
    high = max(r, g, b)
    low = min(r, g, b)
    delta = high - low
    value = high
    saturation = 0 if high == 0 else delta / high
    if delta == 0:
        hue = 0.0
    elif high == r:
        hue = ((g - b) / delta) % 6
    elif high == g:
        hue = (b - r) / delta + 2
    else:
        hue = (r - g) / delta + 4
    return (round(hue * 60, 2), round(saturation, 4), round(value, 4))


def hsv_to_rgb(h, s, v):
    "يحوّل HSV إلى RGB."
    h = float(h) % 360
    s = float(s)
    v = float(v)
    if not 0 <= s <= 1 or not 0 <= v <= 1:
        raise ValueError("s and v must be 0..1")
    c = v * s
    x = c * (1 - abs((h / 60) % 2 - 1))
    m = v - c
    if h < 60:
        r1, g1, b1 = c, x, 0
    elif h < 120:
        r1, g1, b1 = x, c, 0
    elif h < 180:
        r1, g1, b1 = 0, c, x
    elif h < 240:
        r1, g1, b1 = 0, x, c
    elif h < 300:
        r1, g1, b1 = x, 0, c
    else:
        r1, g1, b1 = c, 0, x
    return (int(round((r1 + m) * 255)), int(round((g1 + m) * 255)),
            int(round((b1 + m) * 255)))


def rgb_to_cmyk(r, g, b):
    "يحوّل إلى CMYK."
    r, g, b = int(r) / 255, int(g) / 255, int(b) / 255
    key = 1 - max(r, g, b)
    if key == 1:
        return (0.0, 0.0, 0.0, 1.0)
    cyan = (1 - r - key) / (1 - key)
    magenta = (1 - g - key) / (1 - key)
    yellow = (1 - b - key) / (1 - key)
    return (round(cyan, 4), round(magenta, 4), round(yellow, 4), round(key, 4))


def cmyk_to_rgb(c, m, y, k):
    "يحوّل CMYK إلى RGB."
    c, m, y, k = float(c), float(m), float(y), float(k)
    if not all(0 <= v <= 1 for v in (c, m, y, k)):
        raise ValueError("cmyk components must be 0..1")
    return (int(round(255 * (1 - c) * (1 - k))),
            int(round(255 * (1 - m) * (1 - k))),
            int(round(255 * (1 - y) * (1 - k))))


def rgb_to_gray(r, g, b):
    "رمادي مرجّح."
    gray = 0.299 * int(r) + 0.587 * int(g) + 0.114 * int(b)
    return int(round(gray))


def complement_rgb(r, g, b):
    "اللون المتمم في HSL."
    hue, s, l = rgb_to_hsl(r, g, b)
    return hsl_to_rgb((hue + 180) % 360, s, l)


def rotate_hue(r, g, b, degrees):
    "يدور الطيف."
    hue, s, l = rgb_to_hsl(r, g, b)
    return hsl_to_rgb((hue + degrees) % 360, s, l)


def rgb_to_int(r, g, b):
    "عدد صحيح مركب."
    return (int(r) << 16) | (int(g) << 8) | int(b)


def int_to_rgb(value):
    "يفك عددًا مركبًا."
    value = int(value)
    if value < 0 or value > 0xFFFFFF:
        raise ValueError("out of 24-bit range")
    return ((value >> 16) & 255, (value >> 8) & 255, value & 255)


__all__ = [
    "rgb_to_hsl", "hsl_to_rgb", "rgb_to_hsv", "hsv_to_rgb",
    "rgb_to_cmyk", "cmyk_to_rgb", "rgb_to_gray", "complement_rgb",
    "rotate_hue", "rgb_to_int", "int_to_rgb",
]
