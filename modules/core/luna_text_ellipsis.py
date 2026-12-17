"""luna_text_ellipsis — اقتصاص بنقاط ونهايات مخصصة.

أنماط اقتصاص متعددة. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def ellipsis_end(text, width, suffix="…"):
        "اقتصاص من النهاية."
        width = int(width)
        if width <= 0:
                raise ValueError("width must be positive")
        text = str(text)
        if len(text) <= width:
                return text
        suffix = str(suffix)
        keep = width - len(suffix)
        if keep <= 0:
                return text[:width]
        return text[:keep] + suffix


def ellipsis_start(text, width, prefix="…"):
        "اقتصاص من البداية."
        width = int(width)
        if width <= 0:
                raise ValueError("width must be positive")
        text = str(text)
        if len(text) <= width:
                return text
        prefix = str(prefix)
        keep = width - len(prefix)
        if keep <= 0:
                return text[-width:]
        return prefix + text[-keep:]


def ellipsis_middle(text, width, middle="…"):
        "اقتصاص من الوسط."
        width = int(width)
        if width <= 0:
                raise ValueError("width must be positive")
        text = str(text)
        if len(text) <= width:
                return text
        middle = str(middle)
        keep = width - len(middle)
        if keep <= 0:
                return text[:width]
        head = keep // 2
        tail = keep - head
        return text[:head] + middle + (text[-tail:] if tail else "")


def ellipsis_words(text, max_words, suffix="…"):
        "اقتصاص بعدد كلمات."
        max_words = int(max_words)
        if max_words <= 0:
                raise ValueError("max_words must be positive")
        words = str(text).split()
        if len(words) <= max_words:
                return str(text)
        return " ".join(words[:max_words]) + str(suffix)


def dot_leader(text, width, leader="."):
        "يملأ بنقاط حتى العمود."
        width = int(width)
        leader = str(leader)[0] if str(leader) else "."
        text = str(text)
        if len(text) >= width:
                return text[:width]
        return text + leader * (width - len(text))


def needs_ellipsis(text, width):
        "هل يحتاج اقتصاصًا؟"
        return len(str(text)) > int(width)


__all__ = [
        "ellipsis_end", "ellipsis_start", "ellipsis_middle",
        "ellipsis_words", "dot_leader", "needs_ellipsis",
]
