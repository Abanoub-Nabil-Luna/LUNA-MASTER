# -*- coding: utf-8 -*-
"""بيان رفع مرفقات محلي — النظام #21 (محلي فقط).

محاسبة قطع رفع لكل ملف: عدد القطع، المكتمل، الناقص،
ونسبة تقدم. أرقام ممررة فقط، بلا قرص ولا شبكة.
"""

from __future__ import annotations

from typing import Any, Dict, List

MAX_FILE_BYTES = 50 * 1024 * 1024
MIN_CHUNK = 1024
MAX_CHUNK = 1024 * 1024


class UploadManifestError(ValueError):
    """خطأ تحقق في بيان الرفع."""


def chunk_count(total_bytes: int, chunk_bytes: int) -> int:
    """عدد القطع لتغطية الحجم كاملًا (سقف آخر قطعة أصغر)."""
    if not isinstance(total_bytes, int) or not 1 <= total_bytes <= MAX_FILE_BYTES:
        raise UploadManifestError("حجم ملف خارج 1..50MB")
    if not isinstance(chunk_bytes, int) or not MIN_CHUNK <= chunk_bytes <= MAX_CHUNK:
        raise UploadManifestError("حجم قطعة خارج 1KB..1MB")
    return (total_bytes + chunk_bytes - 1) // chunk_bytes


def chunk_offsets(total_bytes: int, chunk_bytes: int) -> List[int]:
    """إزاحات بداية القطع بالترتيب."""
    n = chunk_count(total_bytes, chunk_bytes)
    return [i * chunk_bytes for i in range(n)]


class UploadManifest:
    """تتبع قطع ملف واحد قيد الرفع."""

    def __init__(self, name: str, total_bytes: int, chunk_bytes: int):
        if not name or len(name) > 120:
            raise UploadManifestError("اسم ملف فارغ أو طويل")
        self.name = name
        self.total = total_bytes
        self.chunk_bytes = chunk_bytes
        self.count = chunk_count(total_bytes, chunk_bytes)
        self._done = set()

    def mark(self, index: int) -> bool:
        """تسجيل قطعة مكتملة؛ خارج النطاق يرفض."""
        if not isinstance(index, int) or not 0 <= index < self.count:
            return False
        self._done.add(index)
        return True

    def done_count(self) -> int:
        return len(self._done)

    def missing(self) -> List[int]:
        return [i for i in range(self.count) if i not in self._done]

    def percent(self) -> int:
        return (len(self._done) * 100) // self.count

    def is_complete(self) -> bool:
        return len(self._done) == self.count

    def summary(self) -> Dict[str, Any]:
        """ملخص عربي قصير للحالة."""
        return {
            "name": self.name,
            "chunks": self.count,
            "done": len(self._done),
            "percent": self.percent(),
            "complete": self.is_complete(),
        }
