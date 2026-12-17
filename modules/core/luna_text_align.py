"""luna_text_align — محاذاة النصوص.

يسار ويمين ووسط وعادل. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def align_left(text, width, pad=" "):
        "محاذاة يسار."
        width = int(width)
        if width < 0:
                raise ValueError("width cannot be negative")
        text = str(text)
        if len(text) >= width:
                return text[:width]
        return text + str(pad)[0] * (width - len(text))


def align_right(text, width, pad=" "):
        "محاذاة يمين."
        width = int(width)
        if width < 0:
                raise ValueError("width cannot be negative")
        text = str(text)
        if len(text) >= width:
                return text[:width]
        return str(pad)[0] * (width - len(text)) + text


def align_center(text, width, pad=" "):
        "محاذاة وسط."
        width = int(width)
        if width < 0:
                raise ValueError("width cannot be negative")
        text = str(text)
        if len(text) >= width:
                return text[:width]
        total = width - len(text)
        left = total // 2
        right = total - left
        return str(pad)[0] * left + text + str(pad)[0] * right


def align_justify(text, width):
        "يبرر سطرًا واحدًا."
        width = int(width)
        words = str(text).split()
        if width <= 0:
                raise ValueError("width must be positive")
        if len(words) <= 1:
                return align_left(" ".join(words), width)
        total_chars = sum(len(w) for w in words)
        gaps = len(words) - 1
        spaces = width - total_chars
        if spaces < gaps:
                return align_left(" ".join(words), width)
        base, extra = divmod(spaces, gaps)
        out = []
        for index, word in enumerate(words[:-1]):
                out.append(word)
                out.append(" " * (base + (1 if index < extra else 0)))
        out.append(words[-1])
        return "".join(out)


def align_block(lines, width, mode="left"):
        "يمحا قائمة أسطر بأسلوب واحد."
        modes = {
                "left": align_left,
                "right": align_right,
                "center": align_center,
        }
        if mode not in modes:
                raise ValueError("unknown mode: " + str(mode))
        return [modes[mode](line, width) for line in lines]


def pad_number(value, width):
        "يرقم محاذى يمينًا بأصفار."
        return align_right(str(int(value)), int(width), "0")


__all__ = [
        "align_left", "align_right", "align_center", "align_justify",
        "align_block", "pad_number",
]
