# -*- coding: utf-8 -*-
"""نسخ احتياطي واستعادة لبيانات الرفيق المحلية (نظام #21) — بلا شبكة.

يحمي فئات البيانات الصغيرة الحرجة (فهارس المرفقات، سجل الإشعارات،
تفضيلات) من الفقد: أخذ نسخة، سرد النسخ، استعادة نسخة، حذف نسخة — كل
ذلك داخل مجلد نسخ واحد بأسماء مولدة داخليًا (طابع زمني + معرف عشوائي)،
ومن دون لمس أي ملف خارج نطاق المخازن المعروفة.

القواعد:
- النسخة ملف JSON واحد يضم أسماء الملفات الأصلية ومحتواها نصيًا (فهارس
  JSONL نصوص أصلا) — لا بايتات ثنائية ولا ملفات وسائط.
- الاستعادة تقيد الحجم والعدد (حد أقصى للملف المفرد وعدد الملفات)،
  وتكتب ذريًا، ولا تستعيد أسماء غير مسجلة في النسخة.
- بلا تشغيل أوامر ولا اتصالات ولا مسارات من المستخدم.

الصدق: مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
التشغيل: python -m pytest tests/test_loky_link_backups.py -q
"""
from __future__ import annotations

import datetime
import json
import os
import re
import uuid
from pathlib import Path

MAX_BACKUPS = 20
MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_FILES_PER_BACKUP = 20
SCHEMA_VERSION = 1
_NAME_RE = re.compile(r"^[0-9A-Za-z._-]{1,80}$")


class BackupError(Exception):
    """رفض عملية نسخ/استعادة بأسباب عربية واضحة."""


def create_backup(base_dir, sources: dict, label: str = "") -> dict:
    """أخذ نسخة: sources = {اسم آمن: مسار ملف نصي}.

    يعيد وصف النسخة (اسم ملفها وأحجامها). يرفض: مصدر غير موجود، اسم غير
    آمن، محتوى أكبر من الحد، أو عدد ملفات أكبر من السقف.
    """
    if not sources:
        raise BackupError("لا توجد مصادر للنسخ.")
    if len(sources) > MAX_FILES_PER_BACKUP:
        raise BackupError("أقصى عدد ملفات في نسخة " + str(MAX_FILES_PER_BACKUP) + ".")
    clean_label = " ".join(str(label or "").split())[:40]
    entries: list = []
    for name, path in sources.items():
        if not _NAME_RE.fullmatch(str(name)):
            raise BackupError("اسم مصدر غير آمن: " + str(name)[:20])
        source_path = Path(path)
        if not source_path.exists():
            raise BackupError("ملف المصدر غير موجود: " + str(name))
        try:
            content = source_path.read_text(encoding="utf-8")
        except (OSError, ValueError) as error:
            raise BackupError("تعذر قراءة المصدر: " + str(name)) from error
        if len(content.encode("utf-8")) > MAX_FILE_BYTES:
            raise BackupError("المصدر أكبر من الحد (2 ميجابايت): " + str(name))
        entries.append({"name": str(name), "content": content})

    backup_dir = Path(base_dir) / "companion-backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    file_name = "backup-" + stamp + "-" + uuid.uuid4().hex[:8] + ".json"
    payload = {
        "schema": SCHEMA_VERSION,
        "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "label": clean_label,
        "files": entries,
    }
    target = backup_dir / file_name
    staging = target.with_suffix(".json.part")
    with open(staging, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, sort_keys=True)
    os.replace(staging, target)

    _enforce_quota(backup_dir)
    return {"file": file_name, "files": len(entries), "label": clean_label}


def list_backups(base_dir) -> list:
    """سرد النسخ (الأحدث أولًا): أسماء وأوسمة وأعداد ملفات، بلا محتوى."""
    backup_dir = Path(base_dir) / "companion-backups"
    if not backup_dir.exists():
        return []
    rows: list = []
    for candidate in backup_dir.glob("backup-*.json"):
        try:
            data = json.loads(candidate.read_text(encoding="utf-8"))
            rows.append({
                "file": candidate.name,
                "created_at": str(data.get("created_at", "")),
                "label": str(data.get("label", "")),
                "files": len(data.get("files", [])),
            })
        except (ValueError, OSError):
            continue
    return sorted(rows, key=lambda row: row["file"], reverse=True)


def restore_backup(base_dir, file_name: str) -> dict:
    """استعادة نسخة إلى أماكنها الأصلية (تحت base_dir) كتابةً ذرية.

    يعيد قائمة الأسماء المستعادة. يرفض: اسم غير آمن، نسخة غير موجودة،
    مخطط مختلف، أو محتوى أكبر من الحد.
    """
    safe_name = str(file_name or "").strip()
    if not re.fullmatch(r"backup-[0-9TZ-]{16,}-[0-9a-f]{8}\.json", safe_name):
        raise BackupError("اسم نسخة غير صالح.")
    backup_dir = Path(base_dir) / "companion-backups"
    target = backup_dir / safe_name
    if not target.exists():
        raise BackupError("لا توجد نسخة بهذا الاسم.")
    try:
        payload = json.loads(target.read_text(encoding="utf-8"))
    except (ValueError, OSError) as error:
        raise BackupError("النسخة تالفة.") from error
    if payload.get("schema") != SCHEMA_VERSION:
        raise BackupError("مخطط النسخة غير مدعوم.")
    files = payload.get("files")
    if not isinstance(files, list) or not files:
        raise BackupError("النسخة بلا ملفات.")
    if len(files) > MAX_FILES_PER_BACKUP:
        raise BackupError("النسخة تتجاوز سقف الملفات.")
    restored: list = []
    for entry in files:
        if not isinstance(entry, dict):
            raise BackupError("عنصر استعادة غير صالح.")
        name = str(entry.get("name", ""))
        if not _NAME_RE.fullmatch(name):
            raise BackupError("اسم ملف داخل النسخة غير آمن.")
        content = entry.get("content")
        if not isinstance(content, str):
            raise BackupError("محتوى ملف داخل النسخة غير صالح.")
        if len(content.encode("utf-8")) > MAX_FILE_BYTES:
            raise BackupError("ملف داخل النسخة أكبر من الحد: " + name)
        restored.append(name)

    # كتابة ذرية لكل ملف (الملفات داخل مجلدات المخازن المعروفة تحت base).
    for entry, name in zip(files, restored):
        destination = Path(base_dir) / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        staging = destination.with_name(destination.name + ".restore.part")
        with open(staging, "w", encoding="utf-8") as handle:
            handle.write(entry["content"])
        os.replace(staging, destination)
    return {"restored": restored}


def delete_backup(base_dir, file_name: str) -> bool:
    """حذف نسخة بالاسم (اسم آمن فقط)؛ يعيد true إن حُذفت فعلًا."""
    safe_name = str(file_name or "").strip()
    if not re.fullmatch(r"backup-[0-9TZ-]{16,}-[0-9a-f]{8}\.json", safe_name):
        raise BackupError("اسم نسخة غير صالح.")
    target = Path(base_dir) / "companion-backups" / safe_name
    if not target.exists():
        return False
    try:
        os.remove(target)
        return True
    except OSError as error:
        raise BackupError("تعذر حذف النسخة.") from error


def _enforce_quota(backup_dir: Path) -> None:
    """دوران النسخ: إبقاء الأحدث MAX_BACKUPS فقط."""
    backups = sorted(backup_dir.glob("backup-*.json"), key=lambda path: path.name)
    while len(backups) > MAX_BACKUPS:
        oldest = backups.pop(0)
        try:
            os.remove(oldest)
        except OSError:
            break
