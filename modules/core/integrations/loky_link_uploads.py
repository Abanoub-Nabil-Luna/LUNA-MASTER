# -*- coding: utf-8 -*-
"""مخزن رفع المرفقات العامة للرفيق (نظام #21) — بلا شبكة.

يكمل مخزن الرسائل الصوتية (loky_link_storage.py) بصور وملفات PDF: العميل
يرسل base64 عبر مسار محلي، والخادم يتحقق قبل الحفظ:

- قائمة بيضاء لأنواع MIME (jpeg/png/webp/pdf) فقط — ما عدا ذلك رفض.
- حدود قبل وبعد base64 (3MB خام لكل عنصر / 4MB بعد الترميز) مطابقة لحدود
  العميل في AttachmentPickerModel/UploadPayloadBuilder.
- أسماء ملفات مولّدة داخليًا بالكامل: لا نص من المستخدم يدخل مسارًا أبدًا،
  واسم الاسم الأصلي يُنقّى (عربي/مسافات) ويُحفظ في الفهرس فقط.
- فهرس JSON Lines بحد 2000 سطر وتخطي السطور التالفة (نفس أسلوب الصوت).
- الحفظ الذري: كتابة في .part ثم os.replace.
- بلا تشغيل أوامر، بلا اتصالات، بلا أذونات: كل عملياته داخل مجلد أساس واحد.

الصدق: مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب).
التشغيل: python -m pytest tests/test_loky_link_uploads.py -q
"""
from __future__ import annotations

import base64
import binascii
import datetime
import json
import os
import re
import threading
import uuid
from pathlib import Path

MAX_UPLOAD_RAW = 3 * 1024 * 1024          # حد الخام لكل مرفق (مطابق العميل)
MAX_UPLOAD_B64 = 4 * 1024 * 1024          # حد base64 لكل مرفق (مطابق الخادم)
MAX_ATTACHMENTS_PER_BATCH = 4             # أقصى عدد في رسالة واحدة
INDEX_MAX_LINES = 2000

UPLOAD_MIMES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "application/pdf": ".pdf",
}

_MAGIC = {
    b"\xff\xd8\xff": "image/jpeg",
    b"\x89PNG\r\n\x1a\n": "image/png",
    b"RIFF": "image/webp",
    b"%PDF-": "application/pdf",
}

_NAME_SAFE = re.compile(r"[^0-9A-Za-z\u0621-\u064A ._-]+")
_INDEX_ID_RE = re.compile(r"[0-9a-f]{32}")


class UploadStoreError(Exception):
    """رفض عملية رفع بأسباب عربية واضحة."""


def sniff_mime(data: bytes) -> str | None:
    """تخمين النوع من التوقيع السحري (يُطابق تواقيع MediaSupport.kt)."""
    for prefix, mime in _MAGIC.items():
        if data.startswith(prefix):
            return mime
    return None


def sanitize_name(name) -> str:
    """تنقية اسم الأصلي للعرض فقط: إزالة المحارف الخطرة وتقصير الطول."""
    text = str(name or "").strip()
    text = " ".join(text.split())
    text = _NAME_SAFE.sub("", text)
    text = text.replace("..", "_").strip(". ")
    return text[:80]


class LinkUploadStore:
    """مخزن مرفقات عامة (صور/ملفات) داخل مجلد أساس واحد."""

    def __init__(self, base_dir) -> None:
        self.base = Path(base_dir)
        self.files = self.base / "files"
        self.index = self.base / "uploads.jsonl"
        self._lock = threading.Lock()
        self.files.mkdir(parents=True, exist_ok=True)

    # ---------- الحفظ ----------

    def save(self, b64: str, mime: str, original_name="", device_id="") -> dict:
        """حفظ مرفق واحد: تحقق نوع/حجم/توقيع ثم كتابة ذرية وتسجيل فهرس."""
        claimed = str(mime or "").strip().lower()
        if claimed not in UPLOAD_MIMES:
            raise UploadStoreError("نوع المرفق غير مدعوم.")
        text = str(b64 or "")
        if not text or not _is_base64(text):
            raise UploadStoreError("بيانات المرفق ليست base64 صالحة.")
        if len(text) > MAX_UPLOAD_B64:
            raise UploadStoreError("المرفق أكبر من حد base64 (4 ميجابايت).")
        try:
            data = base64.b64decode(text, validate=False)
        except (binascii.Error, ValueError):
            raise UploadStoreError("بيانات المرفق ليست base64 صالحة.")
        if len(data) > MAX_UPLOAD_RAW:
            raise UploadStoreError("المرفق أكبر من الحد الخام (3 ميجابايت).")
        if not data:
            raise UploadStoreError("المرفق فارغ.")
        magic = sniff_mime(data)
        if magic is None:
            raise UploadStoreError("توقيع الملف لا يطابق نوعًا معروفًا.")
        if magic != claimed:
            raise UploadStoreError("النوع المصرّح لا يطابق محتوى الملف.")
        if len(device_id) > 64:
            raise UploadStoreError("معرّف الجهاز طويل جدًا.")

        file_id = uuid.uuid4().hex
        stored = self.files / (file_id + UPLOAD_MIMES[claimed])
        with self._lock:
            staging = stored.with_suffix(UPLOAD_MIMES[claimed] + ".part")
            with open(staging, "wb") as handle:
                handle.write(data)
            os.replace(staging, stored)

        row = {
            "id": file_id,
            "mime": claimed,
            "size": len(data),
            "name": sanitize_name(original_name),
            "device_id": str(device_id)[:64],
            "saved_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        }
        self._append_index(row)
        return dict(row)

    def save_batch(self, items, device_id="") -> list:
        """حفظ مجموعة مرفقات (رسالة شات واحدة): كل عنصر (b64, mime, name)."""
        items = list(items or [])
        if not items:
            raise UploadStoreError("لا توجد مرفقات للحفظ.")
        if len(items) > MAX_ATTACHMENTS_PER_BATCH:
            raise UploadStoreError("أقصى عدد مرفقات في رسالة واحدة " + str(MAX_ATTACHMENTS_PER_BATCH) + ".")
        rows = []
        for item in items:
            if not isinstance(item, dict):
                raise UploadStoreError("عنصر مرفق غير صالح.")
            rows.append(self.save(
                item.get("b64", ""),
                item.get("mime", ""),
                item.get("name", ""),
                device_id,
            ))
        return rows

    # ---------- الفهرس ----------

    def recent(self, limit=50, mime=None) -> list:
        """أحدث الفهرس (الأحدث أولًا) بحد 1..200 وفلتر نوع اختياري."""
        try:
            bounded = int(limit)
        except (TypeError, ValueError):
            bounded = 50
        bounded = max(1, min(bounded, 200))
        rows = self._read_rows()
        if mime is not None:
            wanted = str(mime).strip().lower()
            rows = [row for row in rows if row.get("mime") == wanted]
        return [dict(row) for row in reversed(rows[-bounded:])]

    def get_meta(self, file_id: str) -> dict | None:
        wanted = str(file_id or "").strip()
        if not _INDEX_ID_RE.fullmatch(wanted):
            raise UploadStoreError("معرّف مرفق غير صالح.")
        for row in reversed(self._read_rows()):
            if row.get("id") == wanted:
                return dict(row)
        return None

    def unread_path(self, file_id: str):
        """مسار الملف الفعلي بعد التحقق من الفهرس (لا مسارات من المستخدم)."""
        meta = self.get_meta(file_id)
        if meta is None:
            raise UploadStoreError("لا يوجد مرفق بهذا المعرف.")
        stored = self.files / (meta["id"] + UPLOAD_MIMES[meta["mime"]])
        if not stored.exists():
            raise UploadStoreError("ملف المرفق مفقود من التخزين.")
        return stored

    def _read_rows(self) -> list:
        if not self.index.exists():
            return []
        rows: list = []
        try:
            with open(self.index, "r", encoding="utf-8") as handle:
                for line in handle:
                    stripped = line.strip()
                    if not stripped:
                        continue
                    try:
                        row = json.loads(stripped)
                        if isinstance(row, dict) and row.get("id"):
                            rows.append(row)
                    except ValueError:
                        continue
        except OSError:
            return []
        return rows[-INDEX_MAX_LINES:]

    def _append_index(self, row: dict) -> None:
        line = json.dumps(row, ensure_ascii=False, sort_keys=True)
        with self._lock:
            with open(self.index, "a", encoding="utf-8") as handle:
                handle.write(line + "\n")


def _is_base64(text: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z0-9+/=\s]+", text))
