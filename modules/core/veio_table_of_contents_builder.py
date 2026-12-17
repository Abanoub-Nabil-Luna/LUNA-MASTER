# -*- coding: utf-8 -*-
"""باني جدول المحتويات (S-ADJ) — عناوين من نص ماركداون حتمي.

المستندات الطويلة تحتاج جدول محتويات؛ هذا الباني يستخرج
العناوين من أسطر ماركداون (# … ######)، يعين أرقامًا، ويصيغ
الروابط المرسّاة — بلا ساعة ولا I/O.

العقد:
- المستوى من عدد #؛ خارج 1-6 ⇒ تجاهل السطر مع عدّه في المُهمل.
- الأرقام: 1 / 1.1 / 1.1.1 — تصفّر عند ارتداد المستوى.
- الرابط المرسّأ: نص مُنظّف (أحرف/أرقام/شرطات، مسافات⇒شرطة).
- الإدخال تالف ⇒ خطأ صريح.
"""
from __future__ import annotations

import re

__all__ = ["TableOfContentsBuilder", "TOCEntry", "TOCError", "MAX_LEVEL", "anchor_slug"]

MAX_LEVEL = 6
_HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
_INVALID_SLUG_RE = re.compile(r"[^\w\-\u0600-\u06ff]+", re.UNICODE)


class TOCError(ValueError):
    """إدخال جدول محتويات تالف — رسائل عربية."""


def anchor_slug(text: object) -> str:
    """يصوغ نص مرسّأ: أحرف/أرقام/شرطات، مسافات⇒شرطة، صغير الحالة."""
    raw = str(text) if isinstance(text, str) else ""
    if not raw.strip():
        raise TOCError("نص العنوان فارغ")
    cleaned = []
    last_dash = False
    for char in raw.strip().lower():
        if char.isspace():
            if not last_dash and cleaned:
                cleaned.append("-")
                last_dash = True
        elif char.isalnum() or char in "-_" or "\u0600" <= char <= "\u06ff":
            cleaned.append(char)
            last_dash = False
    slug = "".join(cleaned).strip("-")
    if not slug:
        raise TOCError("العنوان بلا محارف صالحة للمرسّأ")
    return slug


@dataclass(frozen=True)
class TOCEntry:
    """عنوان في الجدول: مستوى، نص، رقم، مرسّأ."""

    level: int
    title: str
    number: str
    anchor: str

    def to_dict(self) -> "dict":
        return {"level": self.level, "title": self.title,
                "number": self.number, "anchor": self.anchor}


class TableOfContentsBuilder:
    """باني جدول محتويات: تغذية أسطر ثم تصيير — حتمي."""

    def __init__(self) -> None:
        self._entries: "list" = []
        self._counters = [0] * MAX_LEVEL
        self._skipped = 0
        self._in_code_fence = False

    def feed(self, line: object) -> "None":
        """يستهلك سطرًا — في سياق ماركداون (code fences محمية)."""
        if not isinstance(line, str):
            self._skipped += 1
            return
        stripped = line.strip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            self._in_code_fence = not self._in_code_fence
            return
        if self._in_code_fence:
            return
        match = _HEADING_RE.match(stripped)
        if not match:
            return
        level = len(match.group(1))
        title = match.group(2).strip()
        if not title:
            self._skipped += 1
            return
        # العدّادات: تصفير المستويات الأعمق ثم زيادة هذا المستوى
        self._counters[level - 1] += 1
        for deeper in range(level, MAX_LEVEL):
            self._counters[deeper] = 0
        number = ".".join(str(self._counters[i]) for i in range(level))
        self._entries.append(TOCEntry(
            level=level, title=title, number=number,
            anchor=anchor_slug(title)))

    def entries(self) -> "list":
        return [entry.to_dict() for entry in self._entries]

    def skipped(self) -> int:
        return self._skipped

    def render_markdown(self, indent: str = "  ") -> str:
        """يصيّر قائمة ماركداون متداخلة بروابط مرسّأة."""
        lines = []
        for entry in self._entries:
            lines.append(f"{indent * (entry.level - 1)}- {entry.number} "
                         f"[{entry.title}](#{entry.anchor})")
        return "\n".join(lines)


from dataclasses import dataclass  # noqa: E402  (تأخير مقصود لتركيز التعريفات أعلاه)
