# -*- coding: utf-8 -*-
"""ملخص فروق الملفات (S-ADJ) — تلخيص يونيفورد ديف خالص.

قبل فتح طلب سحب يجب تلخيص الديف للمراجع: ملفات متغيرة، مضاف/محذوف
لكل ملف، ملفات جديدة، وأكبر التغييرات — هذا الملخص يحلل نص يونيفورد
ديف ويعيد تقريرًا حتميًا بلا I/O وبلا git.

العقد:
- يفهم رؤوس "diff --git a/x b/x" و"hunks" بإحصاء + / − ضمن الأسطر.
- الملفات تُرتَّب: جديدة أولًا ثم الأكبر تخفيضًا/إضافةً ثم الاسم.
- أسطر "---"/"+++" و"+++"/"---" داخل hunks لا تُحسب محتوى.
- نص غير ديف ⇒ خطأ صريح (لا تلخيص فارغ صامت).
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

__all__ = ["DiffSummaryError", "FileDiff", "summarize_diff"]


class DiffSummaryError(ValueError):
    """ديف غير قابل للتحليل — رسائل عربية."""


@dataclass
class FileDiff:
    """ملف متغير: مسار + إحصاءات + حالته."""

    path: str
    added: int = 0
    removed: int = 0
    is_new: bool = False
    is_deleted: bool = False
    hunk_count: int = 0

    @property
    def churn(self) -> int:
        return self.added + self.removed

    def to_dict(self) -> dict:
        return {"path": self.path, "added": self.added, "removed": self.removed,
                "is_new": self.is_new, "is_deleted": self.is_deleted,
                "hunk_count": self.hunk_count, "churn": self.churn}


_HEADER = "diff --git a/"


def summarize_diff(diff_text: str) -> dict:
    """يحلل نص ديف موحد ويعيد ملخصًا حتميًا مرتبًا."""
    if not isinstance(diff_text, str) or _HEADER not in diff_text:
        raise DiffSummaryError("النص لا يبدو ديفًا موحدًا (diff --git مفقود)")
    files: dict = {}
    current: object = None
    for line in diff_text.split("\n"):
        if line.startswith(_HEADER):
            body = line[len(_HEADER):]
            path = body.split(" b/", 1)[0] if " b/" in body else body
            current = files.setdefault(path, FileDiff(path=path))
            continue
        if current is None:
            continue
        if line.startswith("new file mode"):
            current.is_new = True
        elif line.startswith("deleted file mode"):
            current.is_deleted = True
        elif line.startswith("@@"):
            current.hunk_count += 1
        elif line.startswith("+++") or line.startswith("---"):
            continue
        elif line.startswith("+"):
            current.added += 1
        elif line.startswith("-"):
            current.removed += 1

    if not files:
        raise DiffSummaryError("ديف بلا ملفات")

    ordered = sorted(
        files.values(),
        key=lambda fd: (not fd.is_new, -fd.churn, fd.path),
    )
    total_added = sum(fd.added for fd in ordered)
    total_removed = sum(fd.removed for fd in ordered)
    return {
        "files": [fd.to_dict() for fd in ordered],
        "file_count": len(ordered),
        "total_added": total_added,
        "total_removed": total_removed,
        "new_files": [fd.path for fd in ordered if fd.is_new],
        "deleted_files": [fd.path for fd in ordered if fd.is_deleted],
        "noisy_files": [fd.path for fd in ordered if fd.churn > 100],
    }
