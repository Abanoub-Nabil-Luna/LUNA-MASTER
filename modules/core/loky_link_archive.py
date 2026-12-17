# -*- coding: utf-8 -*-
"""أرشفة سجلات مزامنة قديمة (محلي صرف).

قاعدة عمر صريحة: السطور الأقدم من N يومًا تنتقل لأرشيف
محصور الحجم، والبقية تبقى. الأرشيف الممتلئ يُقص من الأقدم.
بلا حذف نهائي صامت — كل قرار بعدّ معروف.
"""

from __future__ import annotations

from dataclasses import dataclass

_ARCHIVE_MAX_LINES = 20_000


@dataclass
class ArchiveOutcome:
    """نتيجة أرشفة: ما انتقل وما بقي وما قُصّ من الأرشيف."""

    archived_lines: list[str]
    kept_lines: list[str]
    trimmed_from_archive: int

    @property
    def archived_count(self) -> int:
        return len(self.archived_lines)


def parse_line_date(line: str) -> str | None:
    """استخراج تاريخ YYYY-MM-DD من أول جزء بسطر 'date|...'."""
    if not line or "|" not in line:
        return None
    head = line.split("|", 1)[0].strip()
    if len(head) != 10 or head[4] != "-" or head[7] != "-":
        return None
    y, m, d = head[:4], head[5:7], head[8:10]
    if not (y.isdigit() and m.isdigit() and d.isdigit()):
        return None
    if not (1 <= int(m) <= 12 and 1 <= int(d) <= 31):
        return None
    return head


def days_between(date_a: str, date_b: str) -> int:
    """فرق أيام تقريبي بالتقويم (بلا مكتبات): سنة*372 + شهر*31 + يوم."""
    def ord_days(s: str) -> int:
        y, m, d = int(s[:4]), int(s[5:7]), int(s[8:10])
        return y * 372 + m * 31 + d
    return ord_days(date_b) - ord_days(date_a)


def archive_old(lines: list[str], today: str, keep_days: int, existing_archive: list[str] | None = None) -> ArchiveOutcome:
    """أرشفة الأسطر الأقدم من keep_days أيام عن تاريخ اليوم.

    الأسطر بلا تاريخ صالح تبقى (لا حذف صامت). الأرشيف الممتلئ
    يُقص من أقدمه حتى الرجوع للسقف.
    """
    if keep_days < 0:
        raise ValueError("عمر الاحتفاظ سالب")
    if len(lines) > 100_000:
        raise ValueError("عدد سطور كبير جدًا")
    archive = list(existing_archive or [])
    kept: list[str] = []
    moved: list[str] = []
    for line in lines:
        d = parse_line_date(line)
        if d is None:
            kept.append(line)
            continue
        if days_between(d, today) > keep_days:
            moved.append(line)
        else:
            kept.append(line)
    archive.extend(moved)
    trimmed = 0
    while len(archive) > _ARCHIVE_MAX_LINES:
        archive.pop(0)
        trimmed += 1
    return ArchiveOutcome(moved, kept, trimmed)
