"""Markdown heading outline extractor for Arabic reports (pure, exact).

Extracts a document outline from markdown headings: مستويات صارمة من H1
إلى H6، تجاهل صحيح لكتل الكود المسورة، أرقام أسطر دقيقة، وفحص تسلسل
المستويات (قفزة من H1 إلى H3 تُرصد كتحذير هيكلي). حتمي قابل للاختبار.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

_MAX_TEXT = 200_000
_HEADING_RE = re.compile(r"^(#{1,6})\s+(.*)$")
_FENCE_RE = re.compile(r"^\s*(\x60\x60\x60|~~~)")


class OutlineError(ValueError):
    """خطأ استخراج المخطط: برمز واضح."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class OutlineEntry:
    """مدخل مخطط: مستوى وعنوان ورقم سطر (يبدأ من 1)."""

    level: int
    title: str
    line_number: int


@dataclass(frozen=True)
class Outline:
    """مخطط كامل: مدخلات + مشاكل هيكلية مرصودة."""

    entries: tuple[OutlineEntry, ...]
    issues: tuple[str, ...]

    @property
    def valid(self) -> bool:
        return not self.issues


def extract_outline(text: str) -> Outline:
    """يستخرج عناوين ماركداون مع تجاهل كتل الكود ورصد القفزات."""
    if not isinstance(text, str):
        raise OutlineError("text_invalid", "النص يجب أن يكون نصًا")
    if len(text) > _MAX_TEXT:
        raise OutlineError("text_too_long", "النص أطول من السقف: " + str(_MAX_TEXT))
    entries: list[OutlineEntry] = []
    issues: list[str] = []
    in_fence = False
    fence_marker = ""
    previous_level = 0
    for number, line in enumerate(text.split("\n"), start=1):
        fence_match = _FENCE_RE.match(line)
        if fence_match:
            marker = fence_match.group(1)
            if not in_fence:
                in_fence = True
                fence_marker = marker
            elif marker == fence_marker:
                in_fence = False
                fence_marker = ""
            continue
        if in_fence:
            continue
        heading_match = _HEADING_RE.match(line)
        if not heading_match:
            continue
        level = len(heading_match.group(1))
        title = heading_match.group(2).strip()
        if not title:
            issues.append("empty_heading:{}".format(number))
            continue
        if previous_level and level > previous_level + 1:
            issues.append("level_jump:{}:{}:{}".format(number, previous_level, level))
        entries.append(OutlineEntry(level=level, title=title, line_number=number))
        previous_level = level
    return Outline(entries=tuple(entries), issues=tuple(issues))


def flat_titles(outline: Outline) -> tuple[str, ...]:
    """العناوين فقط بترتيبها — لملخصات سريعة."""
    if not isinstance(outline, Outline):
        raise OutlineError("outline_invalid", "المدخل يتطلب Outline")
    return tuple(entry.title for entry in outline.entries)


def render_outline(outline: Outline) -> str:
    """يرندر المخطط عربيًا بشكل حتمي بمسافات بادئة حسب المستوى."""
    if not isinstance(outline, Outline):
        raise OutlineError("outline_invalid", "المُرندَر يتطلب Outline")
    verdict = "سليم" if outline.valid else "ملاحظات: " + str(len(outline.issues))
    lines = ["المخطط — عناوين: " + str(len(outline.entries)) + " | هيكليًا: " + verdict]
    for entry in outline.entries:
        indent = "  " * (entry.level - 1)
        lines.append(indent + "- " + entry.title + " (س" + str(entry.line_number) + ")")
    for issue in outline.issues:
        lines.append("! " + issue)
    return "\n".join(lines)


__all__ = [
    "OutlineError",
    "OutlineEntry",
    "Outline",
    "extract_outline",
    "flat_titles",
    "render_outline",
]
