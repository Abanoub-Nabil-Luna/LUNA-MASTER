"""luna_color_mix — خلط ألوان وتدرجات.

RGB وHEX وخلط خطي. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def hex_to_rgb(color):
        "نص سداسي إلى قنوات."
        text = str(color).strip().lstrip("#")
        if len(text) == 3:
                text = "".join(ch * 2 for ch in text)
        if len(text) != 6 or any(c not in "0123456789abcdefABCDEF" for c in text):
                raise ValueError("bad hex color")
        return (int(text[0:2], 16), int(text[2:4], 16), int(text[4:6], 16))


def rgb_to_hex(rgb):
        "قنوات إلى نص سداسي."
        channels = []
        for value in rgb:
                value = int(round(float(value)))
                if not (0 <= value <= 255):
                        raise ValueError("channel out of range")
                channels.append(value)
        return "#" + "".join(format(c, "02x") for c in channels)


def mix(color_a, color_b, ratio=0.5):
        "خلط خطي بين لونين."
        ratio = min(1.0, max(0.0, float(ratio)))
        rgb_a = hex_to_rgb(color_a)
        rgb_b = hex_to_rgb(color_b)
        blended = tuple(
                round(rgb_a[i] * (1 - ratio) + rgb_b[i] * ratio)
                for i in range(3)
        )
        return rgb_to_hex(blended)


def gradient(color_a, color_b, steps):
        "تدرج بين لونين."
        steps = int(steps)
        if steps < 2:
                raise ValueError("need at least two steps")
        out = []
        for index in range(steps):
                ratio = index / (steps - 1)
                out.append(mix(color_a, color_b, ratio))
        return out


def lighten(color, amount=0.1):
        "تفتيح نحو الأبيض."
        return mix(color, "#ffffff", min(1.0, max(0.0, float(amount))))


def darken(color, amount=0.1):
        "تغميق نحو الأسود."
        return mix(color, "#000000", min(1.0, max(0.0, float(amount))))


def luminance(color):
        "الإضاءة النسبية 0..1."
        r, g, b = (c / 255.0 for c in hex_to_rgb(color))
        return round(0.2126 * r + 0.7152 * g + 0.0722 * b, 4)


def is_dark(color):
        "هل اللون داكن؟"
        return luminance(color) < 0.5


__all__ = [
        "hex_to_rgb", "rgb_to_hex", "mix", "gradient", "lighten",
        "darken", "luminance", "is_dark",
]
