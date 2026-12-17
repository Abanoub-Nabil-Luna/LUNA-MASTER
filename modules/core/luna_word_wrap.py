"""Greedy word-wrap for Arabic/English text with declared bounds (pure).

Wraps text to an exact display width by breaking only at spaces — لا قطع
في منتصف كلمة أبدًا — مع كلمة أطول من العرض تُرفض صراحةً بدل كسرها صامتة،
وتطبيع مسافات قبل اللف، وحدود صارمة. الحتمية كاملة: نفس المدخل يخرج نفس
الأسطر.

Design:
- wrap_text(text, width): أسطر بعرض لا يتجاوز الحد (محارف، حد موثق)؛
- كلمة وحيدة أطول من العرض ترفع خطأ word_exceeds_width — القرار للمستدعي؛
- الأسطر الفارغة المتتالية تُحفظ كسطر واحد فارغ (تطبيع موثق)؛
- wrapped_stats: عدد الأسطر وأطولها وعدد الكلمات الكلي.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

# حدود صارمة.
_MAX_TEXT = 50_000
_MAX_WIDTH = 200
_WHITESPACE_RE = re.compile(r"[ \t]+")


class WrapError(ValueError):
    """خطأ لفّ النصوص: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def _normalize_line(line: str) -> str:
    return _WHITESPACE_RE.sub(" ", line).strip()


def wrap_text(text: str, width: int) -> tuple[str, ...]:
    """يلف نصًا إلى أسطر بعرض محدد بقطع عند المسافات فقط."""
    if not isinstance(text, str):
        raise WrapError("text_invalid", "النص يجب أن يكون نصًا")
    if len(text) > _MAX_TEXT:
        raise WrapError("text_too_long", "النص أطول من السقف: " + str(_MAX_TEXT))
    if not isinstance(width, int) or isinstance(width, bool) or width < 4 or width > _MAX_WIDTH:
        raise WrapError("width_invalid", "العرض عدد صحيح بين 4 و " + str(_MAX_WIDTH))
    lines: list[str] = []
    for raw_line in text.split("\n"):
        normalized = _normalize_line(raw_line)
        if not normalized:
            lines.append("")
            continue
        words = normalized.split(" ")
        for word in words:
            if len(word) > width:
                raise WrapError("word_exceeds_width", "كلمة أطول من العرض: " + word[:20])
        current = ""
        for word in words:
            if not current:
                current = word
                continue
            if len(current) + 1 + len(word) <= width:
                current += " " + word
            else:
                lines.append(current)
                current = word
        if current:
            lines.append(current)
    return tuple(lines)


@dataclass(frozen=True)
class WrapStats:
    """إحصاء اللف: أسطر، أطول سطر، وكلمات كليًا."""

    lines: int
    longest: int
    words: int


def wrapped_stats(lines: tuple[str, ...]) -> WrapStats:
    """يحسب إحصاء أسطر ملفوفة بدقة."""
    if not isinstance(lines, tuple):
        raise WrapError("lines_invalid", "المدخل مجموعة أسطر")
    for line in lines:
        if not isinstance(line, str):
            raise WrapError("line_invalid", "كل سطر نص")
    longest = max((len(line) for line in lines), default=0)
    words = sum(len(line.split()) for line in lines)
    return WrapStats(lines=len(lines), longest=longest, words=words)


def wrap_report(text: str, width: int) -> str:
    """يلف ويُصدر تقريرًا عربيًا حتميًا مع الأسطر."""
    lines = wrap_text(text, width)
    stats = wrapped_stats(lines)
    head = (
        "لفّ النص — أسطر: " + str(stats.lines)
        + " | أطول: " + str(stats.longest)
        + " | كلمات: " + str(stats.words)
        + " | العرض: " + str(width)
    )
    return "\n".join([head] + ["| " + line for line in lines])


__all__ = [
    "WrapError",
    "WrapStats",
    "wrap_text",
    "wrapped_stats",
    "wrap_report",
]
