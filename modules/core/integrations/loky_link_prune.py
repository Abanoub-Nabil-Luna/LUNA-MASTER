# -*- coding: utf-8 -*-
"""صيانة دورية لمخازن مرفقات الرفيق (نظام #21) — بلا شبكة.

بمرور الزمن تتراكم المرفقات المحلية (رسائل صوتية، صور، ملفات). هذه
الوحدة تقليمًا آمنًا حتميًا:

- تحذف من القرص فقط ما هو مسجل في الفهرس وأقدم من العمر المسموح
  (saved_at)، وتترك الملفات غير المسجلة (لا تحذف ما لا تفهمه).
- تضغط الفهرس (إزالة سطور تالفة/مكررة بالمعرف) بإعادة كتابة ذرية.
- ترجع تقريرًا عدديًا صريحًا (محذوف/مضغوط/مفقود) بلا مسارات.
- كل الحسابات على أزمنة ISO صريحة؛ العمر يُقاس من لقطة زمن يمررها
  المستدعي (للاختبار الحتمي) أو now افتراضيًا.

الصدق: مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
التشغيل: python -m pytest tests/test_loky_link_prune.py -q
"""
from __future__ import annotations

import datetime
import json
import os
import re
from pathlib import Path

_ID_RE = re.compile(r"[0-9a-f]{32}")
_ISO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T")


def parse_saved_at(value) -> datetime.datetime | None:
    """قراءة متسامحة لزمن الحفظ ISO؛ فاسد → None."""
    text = str(value or "").strip()
    if not _ISO_RE.match(text):
        return None
    try:
        return datetime.datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None


class PruneReport:
    """تقرير عدد موثق لجولة تقليم."""

    def __init__(self) -> None:
        self.deleted_files = 0
        self.missing_files = 0
        self.index_lines_before = 0
        self.index_lines_after = 0
        self.corrupt_lines = 0
        self.kept_young = 0

    def as_dict(self) -> dict:
        return {
            "deleted_files": self.deleted_files,
            "missing_files": self.missing_files,
            "index_lines_before": self.index_lines_before,
            "index_lines_after": self.index_lines_after,
            "corrupt_lines": self.corrupt_lines,
            "kept_young": self.kept_young,
        }


def prune_store(store, max_age_days: float, now: datetime.datetime | None = None) -> dict:
    """تقليم مخزن (LinkUploadStore أو LinkAttachmentStore متوافق الواجهة):
    يقرأ فهرسه، يحذف ملفات المسجل القديم، يضغط الفهرس، ويعيد تقريرًا.

    العقد المشترك: store.index (مسار JSONL)، store.files (مجلد الملفات)،
    وكل سطر فهرس فيه id وsaved_at وامتداد ملف يمكن اشتقاقه من mime عبر
    قاموس امتدادات يمرر المستدعي إن لم يكف store بامتداده.
    """
    if max_age_days <= 0:
        raise ValueError("العمر الأقصى يجب أن يكون موجبًا.")
    moment = now or datetime.datetime.now(datetime.timezone.utc)
    cutoff = moment - datetime.timedelta(days=max_age_days)
    report = PruneReport()

    index_path = Path(store.index)
    files_dir = Path(store.files)
    if not index_path.exists():
        return report.as_dict()

    raw_lines: list = []
    try:
        with open(index_path, "r", encoding="utf-8") as handle:
            for line in handle:
                raw_lines.append(line.strip())
    except OSError:
        return report.as_dict()

    report.index_lines_before = sum(1 for line in raw_lines if line)
    kept_rows: list = []
    seen_ids: set = set()

    for line in raw_lines:
        if not line:
            continue
        try:
            row = json.loads(line)
        except ValueError:
            report.corrupt_lines += 1
            continue
        if not isinstance(row, dict) or not _ID_RE.fullmatch(str(row.get("id", ""))):
            report.corrupt_lines += 1
            continue
        file_id = row["id"]
        if file_id in seen_ids:
            continue  # سطر مكرر: يُضغط.
        seen_ids.add(file_id)
        saved_at = parse_saved_at(row.get("saved_at"))
        if saved_at is None:
            # صف بلا زمن مفهوم: يُحذف من الفهرس لكن لا يُمس ملفه (أمان).
            report.corrupt_lines += 1
            continue
        if saved_at > cutoff:
            kept_rows.append(row)
            report.kept_young += 1
            continue
        # قديم: احذف الملف من القرص إن وجد.
        extension = _extension_for(row)
        candidate = files_dir / (file_id + extension)
        try:
            if candidate.exists():
                os.remove(candidate)
                report.deleted_files += 1
            else:
                report.missing_files += 1
        except OSError:
            report.missing_files += 1

    # إعادة كتابة الفهرس مضغوطًا (ذرية عبر .part).
    lines_out = [json.dumps(row, ensure_ascii=False, sort_keys=True) for row in kept_rows]
    staging = index_path.with_name(index_path.name + ".part")
    with open(staging, "w", encoding="utf-8") as handle:
        for line in lines_out:
            handle.write(line + "\n")
    os.replace(staging, index_path)
    report.index_lines_after = len(lines_out)
    return report.as_dict()


_EXTENSION_BY_MIME = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "application/pdf": ".pdf",
    "audio/ogg": ".ogg",
    "audio/mp4": ".m4a",
    "audio/mpeg": ".mp3",
    "audio/webm": ".webm",
}


def _extension_for(row: dict) -> str:
    mime = str(row.get("mime", "")).lower()
    if mime in _EXTENSION_BY_MIME:
        return _EXTENSION_BY_MIME[mime]
    # امتداد من meta نصي إن وجد (بدون ثقة بأي مسار).
    meta = str(row.get("extension", "")).strip()
    if re.fullmatch(r"\.[0-9a-z]{1,8}", meta):
        return meta
    return ".bin"
