"""luna_text_truncate — اقتصاص النصوص.

بكلمات وأحرف ولواحق. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def truncate_chars(text, width, suffix="…"):
        "يقتطع بعدد أحرف مع لواحق داخل الحد."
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


def truncate_words(text, max_words, suffix="…"):
        "يقتطع بعدد كلمات."
        max_words = int(max_words)
        if max_words <= 0:
                raise ValueError("max_words must be positive")
        words = str(text).split()
        if len(words) <= max_words:
                return str(text)
        return " ".join(words[:max_words]) + str(suffix)


def truncate_sentences(text, max_sentences, suffix="…"):
        "يقتطع بعدد جمل بسيط."
        max_sentences = int(max_sentences)
        if max_sentences <= 0:
                raise ValueError("max_sentences must be positive")
        text = str(text)
        sentences = []
        current = []
        for char in text:
                current.append(char)
                if char in ".!?\u061f\u062f" and char != "\u062f":
                        sentences.append("".join(current))
                        current = []
        if current:
                sentences.append("".join(current))
        if len(sentences) <= max_sentences:
                return text
        return "".join(sentences[:max_sentences]).strip() + str(suffix)


def truncate_middle(text, width, suffix="…"):
        "يحفظ البداية والنهاية ويختصر الوسط."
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
        head = keep // 2
        tail = keep - head
        return text[:head] + suffix + text[-tail:] if tail else text[:head] + suffix


def hard_clip(text, width):
        "قص صارم بلا لواحق."
        width = int(width)
        if width <= 0:
                raise ValueError("width must be positive")
        return str(text)[:width]


def fits(text, width):
        "هل النص داخل الحد؟"
        return len(str(text)) <= int(width)


def overflow_amount(text, width):
        "عدد الأحرف الزائدة عن الحد."
        return max(0, len(str(text)) - int(width))


__all__ = [
        "truncate_chars", "truncate_words", "truncate_sentences",
        "truncate_middle", "hard_clip", "fits", "overflow_amount",
]
