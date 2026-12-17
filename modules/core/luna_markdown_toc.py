"""luna_markdown_toc — فهرس محتويات من مستند Markdown.

عناوين بمستوياتها ومراسي وروابط. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import re as _re

_HEADING = _re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
_FENCE = chr(96) * 3


def headings(text):
    "يستخرج العناوين: قائمة (مستوى، نص)."
    out = []
    in_code = False
    for line in str(text or "").splitlines():
        stripped = line.strip()
        if stripped.startswith(_FENCE):
            in_code = not in_code
            continue
        if in_code:
            continue
        match = _HEADING.match(stripped)
        if match:
            out.append((len(match.group(1)), match.group(2).strip()))
    return out


def slugify(text):
    "مرساة مستقرة من نص عنوان."
    data = str(text or "").strip().lower()
    data = _re.sub(r"[^\w\u0600-\u06FF\s-]", "", data)
    data = _re.sub(r"\s+", "-", data.strip())
    return data or "section"


def build_toc(text, max_level=3, indent="  "):
    "يبني قائمة روابط فهرس."
    max_level = int(max_level)
    if max_level < 1 or max_level > 6:
        raise ValueError("max_level must be 1..6")
    lines = []
    for level, title in headings(text):
        if level > max_level:
            continue
        lines.append(indent * (level - 1) + "- [" + title + "](#" + slugify(title) + ")")
    return "\n".join(lines)


def insert_toc(text, marker="<!-- TOC -->"):
    "يحقن الفهرس مكان علامة."
    data = str(text or "")
    if marker not in data:
        return data
    toc = build_toc(data)
    return data.replace(marker, toc if toc else "")


def renumber_sections(text):
    "يرقّم العناوين تسلسليًا."
    counters = {}
    out = []
    in_code = False
    for line in str(text or "").splitlines():
        if line.strip().startswith(_FENCE):
            in_code = not in_code
            out.append(line)
            continue
        match = _HEADING.match(line.strip()) if not in_code else None
        if not match:
            out.append(line)
            continue
        level = len(match.group(1))
        counters[level] = counters.get(level, 0) + 1
        for deeper in range(level + 1, 7):
            counters.pop(deeper, None)
        number = ".".join(str(counters[l]) for l in sorted(counters) if l <= level)
        out.append("#" * level + " " + number + " " + match.group(2))
    return "\n".join(out)


def heading_stats(text):
    "إحصاء العناوين لكل مستوى."
    counts = {}
    for level, _title in headings(text):
        counts[level] = counts.get(level, 0) + 1
    return counts


def outline_text(text):
    "مخطط شجري نصي."
    lines = []
    for level, title in headings(text):
        lines.append("  " * (level - 1) + "• " + title)
    return "\n".join(lines)


__all__ = [
    "headings", "slugify", "build_toc", "insert_toc",
    "renumber_sections", "heading_stats", "outline_text",
]
