# -*- coding: utf-8 -*-
"""سياسة تدوير النسخ الاحتياطية (S-ADJ) — أقدم النسخ تُقترح للحذف.

النسخ الاحتياطية تكبر؛ هذه السياسة تحفظ أحدث N نسخة مع
حد عمر بالأيام يمرر المؤشر (كل الوحدات أيام/أعداد مررة)،
وتعيد قائمة حذف مقترحة حتمية — بلا ساعة ولا I/O.

العقد:
- النسخة: معرف، أقدمها (عدد أيام)، حجم (بايت ≥0).
- الحذف المقترح: كل ما بعد آخر نسخة ضمن الاحتفاظ (N) أو
  أقدم من الحد العمري — أيّهما أبعد.
- الترتيب: من الأقدم للأحدث؛ النسخة الأخيرة أبدًا لا تُقترح للحذف.
- إدخال تالف ⇒ تجاهل مع عدّه في المُهمل.
"""
from __future__ import annotations

from dataclasses import dataclass

__all__ = ["BackupRotationPolicy", "BackupCopy", "RotationError", "MIN_KEEP", "DEFAULT_MAX_AGE_DAYS"]

MIN_KEEP = 1
DEFAULT_MAX_AGE_DAYS = 30


class RotationError(ValueError):
    """سياسة تدوير تالفة — رسائل عربية."""


@dataclass(frozen=True)
class BackupCopy:
    """نسخة احتياطية: معرف وعمر وأحجام."""

    backup_id: str
    age_days: int
    size_bytes: int

    def to_dict(self) -> "dict":
        return {"id": self.backup_id, "age_days": self.age_days,
                "size_bytes": self.size_bytes}


class BackupRotationPolicy:
    """سياسة تدوير: احتفاظ بعدد وحد عمري — حتمية."""

    def __init__(self, keep: object = 5, max_age_days: object = DEFAULT_MAX_AGE_DAYS) -> None:
        if not isinstance(keep, int) or isinstance(keep, bool) or keep < MIN_KEEP:
            raise RotationError(f"الاحتفاظ عدد ≥{MIN_KEEP}: {keep!r}")
        if not isinstance(max_age_days, int) or isinstance(max_age_days, bool) or max_age_days < 1:
            raise RotationError(f"الحد العمري يوم ≥1: {max_age_days!r}")
        self._keep = keep
        self._max_age_days = max_age_days
        self._backups: "list" = []
        self._skipped = 0

    @property
    def keep(self) -> int:
        return self._keep

    @property
    def max_age_days(self) -> int:
        return self._max_age_days

    def add_backup(self, backup_id: object, age_days: object, size_bytes: object) -> "None":
        """يضيف نسخة — التالف يُتجاهل مع العد (سجلات إدخال متسامحة)."""
        backup_id_text = backup_id if isinstance(backup_id, str) and backup_id.strip() else None
        age_valid = isinstance(age_days, int) and not isinstance(age_days, bool) and age_days >= 0
        size_valid = isinstance(size_bytes, int) and not isinstance(size_bytes, bool) and size_bytes >= 0
        if backup_id_text is None or not age_valid or not size_valid:
            self._skipped += 1
            return
        if any(backup.backup_id == backup_id_text for backup in self._backups):
            self._skipped += 1
            return
        self._backups.append(BackupCopy(backup_id_text, age_days, size_bytes))

    def plan(self) -> "dict":
        """يصوغ خطة تدوير: قائمة حذف ومحفوظ ومحرر مساحة — حتمية."""
        ordered = sorted(self._backups, key=lambda b: (-b.age_days, b.backup_id))
        deletion: "list" = []
        protected_count = 0
        freed_bytes = 0
        for index, backup in enumerate(ordered):
            is_last = index == len(ordered) - 1
            beyond_keep = protected_count >= self._keep
            too_old = backup.age_days > self._max_age_days
            if is_last:
                protected_count += 1
                continue
            if beyond_keep or too_old:
                deletion.append(backup.backup_id)
                freed_bytes += backup.size_bytes
            else:
                protected_count += 1
        return {"delete": deletion, "kept": protected_count,
                "freed_bytes": freed_bytes, "skipped": self._skipped}

    def total_size(self) -> int:
        return sum(backup.size_bytes for backup in self._backups)

    def count(self) -> int:
        return len(self._backups)
