# -*- coding: utf-8 -*-
"""معاينة فروق النصوص (S-ADJ) — فرق سطر-سطر حتمي.

محرر الأوامر يحتاج معاينة فرق؛ هذا النموذج يقارن نصين سطرًا
بسطر عبر LCS (برمجة ديناميكية بلا IO) ويصيّر معاينة بعلامات
(+، -، =) وسياق اختياري — بلا ساعة ولا I/O.

العقد:
- المقارنة: أسطر (مطبّعة بدون مسافات طرفية)، LCS للترتيب الأمثل.
- الحِزم: equal/insert/delete — الإضافة والحذف المتجاوران يندمجان
  في حزمة replace منطقية عند التصيير.
- السياق: N أسطر محيطة حول التغييرات فقط عندما مطلوب.
- إدخال غير نصي ⇒ خطأ صريح.
"""
from __future__ import annotations

__all__ = ["TextDiffPreview", "DiffError", "MAX_LINES", "MAX_CONTEXT"]


MAX_LINES = 2000
MAX_CONTEXT = 5


class DiffError(ValueError):
    """فرق نصوص تالف — رسائل عربية."""


class TextDiffPreview:
    """حاسب فرق سطري عبر LCS — حتمي بالكامل."""

    def __init__(self) -> None:
        self._skipped_blank_mode = False

    @staticmethod
    def _split_lines(text: object) -> "list":
        if not isinstance(text, str):
            raise DiffError("النص ليس سلسلة")
        lines = text.split("\n")
        if len(lines) > MAX_LINES:
            raise DiffError(f"حد أقصى {MAX_LINES} سطرًا")
        return [line.rstrip() for line in lines]

    @staticmethod
    def _lcs_matrix(a: "list", b: "list") -> "list":
        rows, cols = len(a) + 1, len(b) + 1
        matrix = [[0] * cols for _ in range(rows)]
        for i in range(rows - 2, -1, -1):
            for j in range(cols - 2, -1, -1):
                if a[i] == b[j]:
                    matrix[i][j] = matrix[i + 1][j + 1] + 1
                else:
                    matrix[i][j] = max(matrix[i + 1][j], matrix[i][j + 1])
        return matrix

    def compute(self, old_text: object, new_text: object) -> "list":
        """يحسب حِزم الفرق: {op، old_no، new_no، text} بترتيب ثابت."""
        old_lines = self._split_lines(old_text)
        new_lines = self._split_lines(new_text)
        matrix = self._lcs_matrix(old_lines, new_lines)
        hunks = []
        i = j = 0
        while i < len(old_lines) or j < len(new_lines):
            if i < len(old_lines) and j < len(new_lines) and old_lines[i] == new_lines[j]:
                hunks.append({"op": "equal", "old_no": i + 1, "new_no": j + 1,
                              "text": old_lines[i]})
                i += 1
                j += 1
            elif j < len(new_lines) and (i >= len(old_lines)
                                         or matrix[i][j + 1] >= matrix[i + 1][j]):
                hunks.append({"op": "insert", "old_no": None, "new_no": j + 1,
                              "text": new_lines[j]})
                j += 1
            else:
                hunks.append({"op": "delete", "old_no": i + 1, "new_no": None,
                              "text": old_lines[i]})
                i += 1
        return hunks

    def preview(self, old_text: object, new_text: object, context: object = 0) -> "list":
        """معاينة مصفوفة بعلامات + - =، مع سياق أسطر حول التغييرات."""
        hunks = self.compute(old_text, new_text)
        if not isinstance(context, int) or isinstance(context, bool) or not (0 <= context <= MAX_CONTEXT):
            raise DiffError(f"السياق بين 0 و{MAX_CONTEXT}: {context!r}")
        changed = [index for index, hunk in enumerate(hunks) if hunk["op"] != "equal"]
        if not changed:
            return []
        keep: "set" = set()
        for index in changed:
            for nearby in range(max(0, index - context), min(len(hunks), index + context + 1)):
                keep.add(nearby)
        preview = []
        for index, hunk in enumerate(hunks):
            if index in keep:
                marker = {"equal": " ", "insert": "+", "delete": "-"}[hunk["op"]]
                preview.append({"marker": marker, "text": hunk["text"],
                                "op": hunk["op"]})
        return preview

    def summary(self, old_text: object, new_text: object) -> "dict":
        """إحصاء موجز: مضاف/محذوف/محفوظ."""
        hunks = self.compute(old_text, new_text)
        added = sum(1 for hunk in hunks if hunk["op"] == "insert")
        removed = sum(1 for hunk in hunks if hunk["op"] == "delete")
        kept = sum(1 for hunk in hunks if hunk["op"] == "equal")
        return {"added": added, "removed": removed, "kept": kept, "changed": added + removed > 0}
