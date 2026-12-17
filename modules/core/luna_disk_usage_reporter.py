# -*- coding: utf-8 -*-
"""مراسل استخدام القرص (S-ADJ) — تجميع أحجام وحدة مسار.

الأقراص تمتلئ؛ هذا المراسل يجمع قائمة (مسار، حجم، ملفات)
ويعيد تقريرًا: إجمالي، أكبر المساهمين، تجميع بالفروع
المستوى-الأول، ونِسَب — بلا ساعة ولا I/O.

العقد:
- المساهمة: مسار (يجتمع فرعه الأول)، حجم (≥0)، ملفات (≥0).
- التجميع: الفرع الأول = أول جزء بعد الجذر — "usr/local" ⇒ "usr".
- الأكبر: أعلى حجم، تعادل بالمعرف — ترتيب ثابت.
- التالف ⇒ تجاهل مع العد.
"""
from __future__ import annotations

__all__ = ["DiskUsageReporter", "UsageError", "MAX_ENTRIES", "TOP_LIMIT"]


MAX_ENTRIES = 10000
TOP_LIMIT = 10


class UsageError(ValueError):
    """مراسل استخدام تالف — رسائل عربية."""


class DiskUsageReporter:
    """مراسل استخدام قرص: تجميع وتقارير — حتمي."""

    def __init__(self) -> None:
        self._entries: "list" = []
        self._skipped = 0

    @staticmethod
    def _first_branch(path: str) -> str:
        """الفرع الأول للمسار: يهمل الجذر المطلق والنقط."""
        parts = [part for part in path.replace("\\", "/").split("/") if part and part != "."]
        if not parts:
            raise UsageError(f"مسار فارغ: {path!r}")
        if parts[0] == "..":
            parts = parts[1:] or [".."]
        return parts[0]

    def add_entry(self, path: object, size_bytes: object, file_count: object) -> "None":
        """يضيف مساهمة — التالف يُتجاهل مع العد."""
        if len(self._entries) >= MAX_ENTRIES:
            self._skipped += 1
            return
        path_text = path if isinstance(path, str) and path.strip() else None
        size_valid = isinstance(size_bytes, int) and not isinstance(size_bytes, bool) and size_bytes >= 0
        files_valid = isinstance(file_count, int) and not isinstance(file_count, bool) and file_count >= 0
        if path_text is None or not size_valid or not files_valid:
            self._skipped += 1
            return
        try:
            branch = self._first_branch(path_text)
        except UsageError:
            self._skipped += 1
            return
        self._entries.append({"path": path_text, "branch": branch,
                              "size": size_bytes, "files": file_count})

    def report(self, top: object = TOP_LIMIT) -> "dict":
        """تقرير كامل: إجماليات + أكبر N + تجميع الفروع + نسب."""
        if not isinstance(top, int) or isinstance(top, bool) or top < 1:
            raise UsageError(f"عدد الأكبر ≥1: {top!r}")
        total_size = sum(entry["size"] for entry in self._entries)
        total_files = sum(entry["files"] for entry in self._entries)
        largest = sorted(self._entries,
                         key=lambda e: (-e["size"], e["path"]))[:top]
        branches: "dict" = {}
        for entry in self._entries:
            bucket = branches.setdefault(entry["branch"], {"size": 0, "files": 0, "count": 0})
            bucket["size"] += entry["size"]
            bucket["files"] += entry["files"]
            bucket["count"] += 1
        branch_list = [
            {"branch": branch, "size": data["size"], "files": data["files"],
             "count": data["count"],
             "pct": round(data["size"] * 100.0 / total_size, 2) if total_size else 0.0}
            for branch, data in sorted(branches.items(),
                                       key=lambda kv: (-kv[1]["size"], kv[0]))
        ]
        return {"total_size": total_size, "total_files": total_files,
                "entries": len(self._entries), "skipped": self._skipped,
                "largest": largest, "branches": branch_list}

    def count(self) -> int:
        return len(self._entries)
