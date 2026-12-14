# -*- coding: utf-8 -*-
"""مقارنة إصدارات المستندات محليًا — بلا شبكة وبلا تنفيذ للملفات.

الميزة (بند 6 — التعامل مع الملفات): «قارن بين إصدارين لملف» تُرجع تقريرًا منظمًا:
فقرات/أسطر مضافة ومحذوفة، نسبة التغيّر، ومعاينة مقتطعة لكل تغيير.

قواعد صارمة:
- القراءة عبر DocumentReader فقط: نفس حدود الحجم والفحص الأمني لحزم OOXML
  وبوابة OCR نفسها — لا وحدة قراءة ثانية ولا تنفيذ للمستند.
- المقارنة على مستوى النص المستخرج بصدق: تقرير الوحدة يصرّح أن تغيّرات
  التنسيق البصري (خطوط/هوامش) لا تُكتشف هنا.
- بلا شبكة: كلا المسارين ملفان محليان يحددهما المستخدم.
- المعاينات مقتطعة ومحدودة العدد — التقرير يبقى قابلًا للعرض في المحادثة.
"""
from __future__ import annotations

import difflib
from pathlib import Path
from typing import Any


class DocumentDiffError(ValueError):
    """مدخل غير صالح للمقارنة (مسار/ملف/نوع غير مدعوم)."""


MAX_CHANGES = 200
PREVIEW_CHARS = 160


def _read_text(path: Path, *, ocr_enabled: bool) -> str:
    from lok_capabilities import DocumentReader

    return str(DocumentReader.read(str(path), ocr_enabled=ocr_enabled))


def _split_units(text: str) -> list[str]:
    """وحدات المقارنة: فقرات/أسطر غير فارغة — بلا أسطر فارغة مكررة."""
    return [line.rstrip() for line in str(text or "").splitlines() if line.strip()]


def compare_documents(
    old_path: str | Path,
    new_path: str | Path,
    *,
    max_changes: int = MAX_CHANGES,
    ocr_enabled: bool = False,
) -> dict[str, Any]:
    """يقارن النص المستخرج من إصدارين ويرجع تقريرًا منظمًا صادقًا."""
    old_file, new_file = Path(old_path).expanduser(), Path(new_path).expanduser()
    if not old_file.is_file():
        raise DocumentDiffError(f"ملف الإصدار القديم غير موجود: {old_file}")
    if not new_file.is_file():
        raise DocumentDiffError(f"ملف الإصدار الجديد غير موجود: {new_file}")
    if old_file.resolve() == new_file.resolve():
        raise DocumentDiffError("المسارَان نفسه — لا معنى لمقارنة ملف بنفسه.")
    max_changes = max(1, min(int(max_changes), MAX_CHANGES))

    old_units = _split_units(_read_text(old_file, ocr_enabled=ocr_enabled))
    new_units = _split_units(_read_text(new_file, ocr_enabled=ocr_enabled))

    matcher = difflib.SequenceMatcher(a=old_units, b=new_units, autojunk=False)
    changes: list[dict[str, Any]] = []
    added = removed = replaced = 0
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            continue
        if tag in ("delete", "replace"):
            for line in old_units[i1:i2]:
                removed += 1
                if len(changes) < max_changes:
                    changes.append({
                        "type": "removed", "old_line": i1 + 1,
                        "text": line[:PREVIEW_CHARS],
                    })
        if tag in ("insert", "replace"):
            for line in new_units[j1:j2]:
                added += 1
                if len(changes) < max_changes:
                    changes.append({
                        "type": "added", "new_line": j1 + 1,
                        "text": line[:PREVIEW_CHARS],
                    })
        if tag == "replace":
            replaced += min(i2 - i1, j2 - j1)

    total = added + removed
    similar = matcher.ratio()
    return {
        "old_file": old_file.name,
        "new_file": new_file.name,
        "same": total == 0,
        "added": added,
        "removed": removed,
        "replaced_pairs": replaced,
        "old_units": len(old_units),
        "new_units": len(new_units),
        "change_ratio": round(1.0 - similar, 4),
        "changes": changes,
        "changes_truncated": total > len(changes),
        "honest_note": "المقارنة على النص المستخرج: تغيّرات التنسيق البصري وحدها لا تُكتشف.",
    }


def format_diff_report(report: dict[str, Any]) -> str:
    """تقرير نصي عربي جاهز للمحادثة من نتيجة compare_documents."""
    if report.get("same"):
        return (f"الإصداران متطابقان نصيًا: {report['old_file']} و{report['new_file']} "
                f"({report['old_units']} فقرة/سطرًا).")
    lines = [
        f"## مقارنة: {report['old_file']} ← {report['new_file']}",
        f"- مضاف: {report['added']} | محذوف: {report['removed']}"
        f" | نسبة التغيّر: {round(report['change_ratio'] * 100, 1)}%",
    ]
    for change in report.get("changes", [])[:MAX_CHANGES]:
        marker = "➕" if change["type"] == "added" else "➖"
        lines.append(f"{marker} {change['text']}")
    if report.get("changes_truncated"):
        lines.append(f"… والتغييرات الباقية غير معروضة (الحد {MAX_CHANGES}).")
    lines.append(f"_{report['honest_note']}_")
    return "\n".join(lines)


__all__ = [
    "DocumentDiffError",
    "compare_documents",
    "format_diff_report",
    "MAX_CHANGES",
    "PREVIEW_CHARS",
]
