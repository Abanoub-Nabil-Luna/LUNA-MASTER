# -*- coding: utf-8 -*-
"""هضم سجل الربط: ملخص يومي مُجزّأ لسجلات مزامنة الرفيق.

يحول سطور سجل خام (طابع زمني، حدث، تفاصيل) إلى ملخص محصور
قابل للمقارنة بين يومين، بلا أي بيانات حساسة في المخرجات.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

EVENT_TYPES = frozenset({"sync_start", "sync_ok", "sync_fail", "attachment_upload", "pair", "unpair"})
_MAX_LINES = 10_000


@dataclass(frozen=True)
class DigestEntry:
    """بند هضم: يوم، عدّادات لكل حدث، بصمة السطر الخام."""

    date: str
    counts: dict[str, int]

    @property
    def total(self) -> int:
        return sum(self.counts.values())


class LinkDigestBuilder:
    """يبني هضمًا يوميًا من سطور سجل خام."""

    def __init__(self, max_lines: int = _MAX_LINES) -> None:
        if max_lines <= 0:
            raise ValueError("سقف السطور يجب أن يكون موجبًا")
        self._max = max_lines

    def build(self, raw_lines: list[str]) -> dict[str, DigestEntry]:
        """سطر متوقع: YYYY-MM-DD|event|rest. غير المطابق يُهمل وعدّه."""
        if len(raw_lines) > self._max:
            raise ValueError("عدد السطور يتجاوز السقف")
        digests: dict[str, dict[str, int]] = {}
        skipped = 0
        for line in raw_lines:
            parts = line.split("|", 2)
            if len(parts) < 2:
                skipped += 1
                continue
            date, event = parts[0].strip(), parts[1].strip()
            if not self._valid_date(date) or event not in EVENT_TYPES:
                skipped += 1
                continue
            counts = digests.setdefault(date, {})
            counts[event] = counts.get(event, 0) + 1
        return {d: DigestEntry(d, c) for d, c in digests.items()}

    @staticmethod
    def _valid_date(date: str) -> bool:
        if len(date) != 10 or date[4] != "-" or date[7] != "-":
            return False
        y, m, d = date[:4], date[5:7], date[8:10]
        return y.isdigit() and m.isdigit() and d.isdigit() and 1 <= int(m) <= 12 and 1 <= int(d) <= 31

    @staticmethod
    def compare(entry_a: DigestEntry, entry_b: DigestEntry) -> dict[str, int]:
        """فرق العدّادات بين يومين (ب ناقص أ)."""
        keys = set(entry_a.counts) | set(entry_b.counts)
        return {k: entry_b.counts.get(k, 0) - entry_a.counts.get(k, 0) for k in sorted(keys)}

    @staticmethod
    def line_fingerprint(line: str) -> str:
        """بصمة قصيرة لسطر خام (للمطابقة دون تخزين المحتوى)."""
        return hashlib.sha256(line.encode("utf-8")).hexdigest()[:12]

    @staticmethod
    def to_text(entries: dict[str, DigestEntry]) -> str:
        """نص ملخص مرتب بالتاريخ، بلا تفاصيل خام."""
        if not entries:
            return "لا بنود"
        lines = []
        for date in sorted(entries):
            e = entries[date]
            parts = ["%s=%d" % (k, v) for k, v in sorted(e.counts.items())]
            lines.append(date + ": " + " ".join(parts))
        return "\n".join(lines)
