"""luna_text_wrap_lite — لف النص.

تقسيم نص لأسطر بعرض محدد. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def wrap_text(text, width):
        "يلف النص لقائمة أسطر."
        width = int(width)
        if width <= 0:
                raise ValueError("width must be positive")
        lines = []
        current = ""
        for word in str(text).split():
                candidate = word if not current else current + " " + word
                if len(candidate) <= width:
                        current = candidate
                else:
                        if current:
                                lines.append(current)
                        if len(word) > width:
                                while len(word) > width:
                                        lines.append(word[:width])
                                        word = word[width:]
                        current = word
        if current:
                lines.append(current)
        return lines


def wrap_to_string(text, width):
        "يلف ويرجع نصًا بأسطر جديدة."
        return "\n".join(wrap_text(text, width))


def longest_word(text):
        "أطول كلمة."
        words = str(text).split()
        if not words:
                return ""
        return max(words, key=len)


def count_wrapped_lines(text, width):
        "عدد الأسطر بعد اللف."
        return len(wrap_text(text, width))


def justify_line(words, width):
        "يضبط سطرًا بتمديد المسافات."
        words = list(words)
        if not words:
                return ""
        if len(words) == 1:
                return words[0]
        text_len = sum(len(word) for word in words)
        gaps = len(words) - 1
        spaces = width - text_len
        if spaces < gaps:
                return " ".join(words)
        base = spaces // gaps
        extra = spaces % gaps
        parts = []
        for i, word in enumerate(words[:-1]):
                parts.append(word)
                parts.append(" " * (base + (1 if i < extra else 0)))
        parts.append(words[-1])
        return "".join(parts)


__all__ = [
        "wrap_text", "wrap_to_string", "longest_word",
        "count_wrapped_lines", "justify_line",
]
