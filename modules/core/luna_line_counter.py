"""luna_line_counter — عداد الأسطر.

إحصاءات نص الأسطر. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def line_stats(text):
        "إحصاءات أسطر النص."
        text = str(text)
        lines = text.splitlines()
        empty = sum(1 for line in lines if not line.strip())
        return {
                "lines": len(lines),
                "empty": empty,
                "non_empty": len(lines) - empty,
                "chars": len(text),
        }


def longest_line(text):
        "أطول سطر، أو فارغ."
        lines = str(text).splitlines()
        if not lines:
                return ""
        return max(lines, key=len)


def blank_line_positions(text):
        "مواضع الأسطر الفارغة (0-مفهرسة)."
        return [i for i, line in enumerate(str(text).splitlines()) if not line.strip()]


def indent_of(text):
        "أقل إزاحة للأسطر غير الفارغة."
        indents = [len(line) - len(line.lstrip())
                   for line in str(text).splitlines() if line.strip()]
        return min(indents) if indents else 0


def strip_common_indent(text):
        "يزيل الإزاحة المشتركة."
        text = str(text)
        indent = indent_of(text)
        if indent == 0:
                return text
        return "\n".join(line[indent:] for line in text.splitlines())


__all__ = [
        "line_stats", "longest_line", "blank_line_positions",
        "indent_of", "strip_common_indent",
]
