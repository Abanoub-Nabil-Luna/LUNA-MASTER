"""luna_contrast_ratio — نسب تباين WCAG.

فحص قابلية القراءة بين لونين. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

from modules.core.luna_hex_color import to_rgb


def _channel_luminance(channel):
    "سطوع قناة واحد مقيس."
    channel = channel / 255.0
    if channel <= 0.03928:
        return channel / 12.92
    return ((channel + 0.055) / 1.055) ** 2.4


def relative_luminance(color):
    "السطوع النسبي 0..1."
    r, g, b = to_rgb(color)
    return (0.2126 * _channel_luminance(r)
            + 0.7152 * _channel_luminance(g)
            + 0.0722 * _channel_luminance(b))


def contrast_ratio(color_a, color_b):
    "نسبة التباين 1..21."
    light_a = relative_luminance(color_a)
    light_b = relative_luminance(color_b)
    brighter = max(light_a, light_b)
    darker = min(light_a, light_b)
    return round((brighter + 0.05) / (darker + 0.05), 4)


def wcag_level(ratio, large_text=False):
    "مستوى WCAG: fail/AA/AAA."
    ratio = float(ratio)
    if large_text:
        aa_threshold = 3.0
        aaa_threshold = 4.5
    else:
        aa_threshold = 4.5
        aaa_threshold = 7.0
    if ratio >= aaa_threshold:
        return "AAA"
    if ratio >= aa_threshold:
        return "AA"
    return "fail"


def passes_aa(foreground, background, large_text=False):
    "هل يجتاز AA؟"
    return wcag_level(contrast_ratio(foreground, background), large_text) in ("AA", "AAA")


def passes_aaa(foreground, background, large_text=False):
    "هل يجتاز AAA؟"
    return wcag_level(contrast_ratio(foreground, background), large_text) == "AAA"


def best_text_color(background, candidates=("000000", "FFFFFF")):
    "أفضل لون نص على خلفية."
    candidates = list(candidates)
    if not candidates:
        raise ValueError("no candidates")
    return max(candidates, key=lambda c: contrast_ratio(c, background))


def accessible_pair(base, min_ratio=4.5):
    "يرجع لونًا (أسود أو أبيض) يحقق تباينًا أدنى."
    min_ratio = float(min_ratio)
    for candidate in ("000000", "FFFFFF"):
        if contrast_ratio(candidate, base) >= min_ratio:
            return candidate
    return best_text_color(base)


def contrast_report(foreground, background):
    "تقرير كامل."
    ratio = contrast_ratio(foreground, background)
    return {
        "ratio": ratio,
        "normal_aa": passes_aa(foreground, background, large_text=False),
        "large_aa": passes_aa(foreground, background, large_text=True),
        "normal_aaa": passes_aaa(foreground, background, large_text=False),
        "level": wcag_level(ratio),
    }


def adjust_for_contrast(color, against, target=4.5):
    "يمدد اللون نحو الأبيض أو الأسود لبلوغ تباين."
    target = float(target)
    if contrast_ratio(color, against) >= target:
        return color
    from modules.core.luna_hex_color import darken, lighten
    for step in range(1, 11):
        lighter = lighten(color, step / 10)
        if contrast_ratio(lighter, against) >= target:
            return lighter
        darker = darken(color, step / 10)
        if contrast_ratio(darker, against) >= target:
            return darker
    return color


__all__ = [
    "relative_luminance", "contrast_ratio", "wcag_level", "passes_aa",
    "passes_aaa", "best_text_color", "accessible_pair", "contrast_report",
    "adjust_for_contrast",
]
