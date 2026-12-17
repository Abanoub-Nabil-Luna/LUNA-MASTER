"""luna_line_wrap — لف الأسطر النصية.

تلف بالكلمات والأحرف. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def wrap_words(text, width):
    "يلف نصًا عند حدود الكلمات."
    width = int(width)
    if width <= 0:
        raise ValueError("width must be positive")
    out = []
    for paragraph in str(text).split("\n"):
        words = paragraph.split()
        if not words:
            out.append("")
            continue
        line = words[0]
        for word in words[1:]:
            if len(line) + 1 + len(word) <= width:
                line = line + " " + word
            else:
                out.append(line)
                line = word
        out.append(line)
    return "\n".join(out)


def wrap_chars(text, width):
    "يلف نصًا عند عدد أحرف ثابت."
    width = int(width)
    if width <= 0:
        raise ValueError("width must be positive")
    text = str(text)
    return "\n".join(text[index:index + width] for index in range(0, len(text), width))


def wrap_list(text, width):
    "أسطر كقائمة."
    return wrap_words(text, width).split("\n")


def fill(text, width):
    "نص ملفوف كامل."
    return wrap_words(text, width)


def truncate_lines(text, max_lines, suffix="…"):
    "يقتطع عدد أسطر مع لواحق."
    max_lines = int(max_lines)
    if max_lines <= 0:
        raise ValueError("max_lines must be positive")
    lines = str(text).split("\n")
    if len(lines) <= max_lines:
        return text
    kept = lines[:max_lines]
    kept[-1] = kept[-1] + suffix
    return "\n".join(kept)


def line_lengths(text):
    "أطوال الأسطر."
    return [len(line) for line in str(text).split("\n")]


def justify_line(line, width):
    "يبرر سطرًا بتباعد الكلمات."
    width = int(width)
    words = line.split()
    if width <= 0:
        raise ValueError("width must be positive")
    if not words:
        return " " * width
    if len(words) == 1:
        return words[0] + " " * (width - len(words[0]))
    total_chars = sum(len(word) for word in words)
    gaps = len(words) - 1
    spaces = width - total_chars
    if spaces < gaps:
        return " ".join(words)
    base = spaces // gaps
    extra = spaces % gaps
    pieces = []
    for index, word in enumerate(words[:-1]):
        pieces.append(word)
        pieces.append(" " * (base + (1 if index < extra else 0)))
    pieces.append(words[-1])
    return "".join(pieces)


__all__ = [
    "wrap_words", "wrap_chars", "wrap_list", "fill", "truncate_lines",
    "line_lengths", "justify_line",
]
