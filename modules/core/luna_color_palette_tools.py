# -*- coding: utf-8 -*-
"""أدوات لوحة الألوان (S-ADJ) — تباين WCAG حتمي.

واجهة اللقطة تحتاج تباينًا مقروءًا؛ هذه الأدوات تحلل لونًا
hex، تحسب نسبة التباين (WCAG 2.x)، تختار نصًا أبيض/أسود،
وتولّد تدرجًا بسيطًا — بلا ساعة ولا I/O.

العقد:
- اللون: #RGB أو #RRGGBB — غير ذلك ⇒ خطأ صريح.
- التباين: (L1+0.05)/(L2+0.05) — ترتيب فائق آمن.
- نص تلقائي: الأسود إن كانت النسبة ≥4.5 وإلا الأبيض (والعكس أدق).
- التدرج: خطي بالقناة — خطوات موجبة.
"""
from __future__ import annotations

__all__ = ["ColorPaletteTools", "PaletteError", "AA_RATIO", "AAA_RATIO", "blend_hex"]


AA_RATIO = 4.5
AAA_RATIO = 7.0


class PaletteError(ValueError):
    """لون تالف — رسائل عربية."""


def parse_hex(color: object) -> "tuple":
    """يحلل hex ⇒ (r, g, b) — #RGB و#RRGGBB فقط."""
    if not isinstance(color, str):
        raise PaletteError(f"اللون سلسلة: {color!r}")
    text = color.strip()
    if text.startswith("#"):
        text = text[1:]
    if len(text) == 3:
        if not all(char in "0123456789abcdefABCDEF" for char in text):
            raise PaletteError(f"محارف hex غير صالحة: {color!r}")
        return tuple(int(char * 2, 16) for char in text.lower())
    if len(text) == 6:
        if not all(char in "0123456789abcdefABCDEF" for char in text):
            raise PaletteError(f"محارف hex غير صالحة: {color!r}")
        return (int(text[0:2], 16), int(text[2:4], 16), int(text[4:6], 16))
    raise PaletteError(f"طول hex غير معروف: {color!r}")


def _channel_luminance(channel: int) -> float:
    """سطوع قناة بحساب WCAG (خطي مفصل)."""
    value = channel / 255.0
    if value <= 0.03928:
        return value / 12.92
    return ((value + 0.055) / 1.055) ** 2.4


def relative_luminance(rgb: "tuple") -> float:
    """سطوع نسبي من (r,g,b)."""
    r, g, b = rgb
    return (0.2126 * _channel_luminance(r)
            + 0.7152 * _channel_luminance(g)
            + 0.0722 * _channel_luminance(b))


def contrast_ratio(color_a: object, color_b: object) -> float:
    """نسبة تباين WCAG بين لونين — ≥1.0 دائمًا."""
    lum_a = relative_luminance(parse_hex(color_a))
    lum_b = relative_luminance(parse_hex(color_b))
    lighter, darker = max(lum_a, lum_b), min(lum_a, lum_b)
    return round((lighter + 0.05) / (darker + 0.05), 2)


def blend_hex(color_a: object, color_b: object, steps: object) -> "list":
    """تدرج خطي بين لونين — خطوات ≥2."""
    rgb_a, rgb_b = parse_hex(color_a), parse_hex(color_b)
    if not isinstance(steps, int) or isinstance(steps, bool) or steps < 2:
        raise PaletteError(f"الخطوات ≥2: {steps!r}")
    if steps > 64:
        raise PaletteError(f"الخطوات ≤64: {steps}")
    result = []
    for index in range(steps):
        ratio = index / (steps - 1)
        mixed = tuple(round(rgb_a[i] + (rgb_b[i] - rgb_a[i]) * ratio) for i in range(3))
        result.append("#{:02x}{:02x}{:02x}".format(*mixed))
    return result


class ColorPaletteTools:
    """أدوات لوحة ألوان: تباين ونص تلقائي — حتمية."""

    def text_on(self, background: object, large_text: object = False) -> "dict":
        """يختار لون نص (#000/#fff) بأعلى تباين — مع تقرير."""
        if not isinstance(large_text, bool):
            raise PaletteError("large_text منطقي")
        black_ratio = contrast_ratio(background, "#000000")
        white_ratio = contrast_ratio(background, "#ffffff")
        threshold = 3.0 if large_text else AA_RATIO
        chosen = "#000000" if black_ratio >= white_ratio else "#ffffff"
        achieved = max(black_ratio, white_ratio)
        return {"text": chosen, "ratio": achieved,
                "passes_aa": achieved >= threshold,
                "passes_aaa": achieved >= AAA_RATIO}

    def audit_pair(self, foreground: object, background: object) -> "dict":
        """تدقيق زوج (نص/خلفية) مقابل AA وAAA — نص عادي وكبير."""
        normal = contrast_ratio(foreground, background)
        return {"ratio": normal,
                "normal_aa": normal >= AA_RATIO,
                "normal_aaa": normal >= AAA_RATIO,
                "large_aa": normal >= 3.0,
                "large_aaa": normal >= AAA_RATIO}

    def gradient(self, start: object, end: object, steps: object) -> "list":
        return blend_hex(start, end, steps)
