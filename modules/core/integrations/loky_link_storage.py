# -*- coding: utf-8 -*-
"""تخزين محلي آمن المسار لمرفقات رفقاء Android (نظام #21 communication_manager).

المتطلب من سجل التدقيق: حفظ الرسائل الصوتية القادمة من الهاتف على الكمبيوتر
المحلي دون أي مساس بالشبكة، مع حدود حجم ونوع وصرامة مسار:
- لا يفتح هذا الملف أي مقبس ولا يرسل أي شيء خارج الجهاز؛ كل المسارات تحت دليل
  أساس واحد يُمرَّر عند الإنشاء، وأسماء الملفات تُولَّد داخليًا (uuid) فلا يدخل
  أي مدخل من المستخدم في أي مسار على الإطلاق.
- قائمة بيضاء للأنواع (صوت فقط افتراضيًا) وسقف حجم بعد فك الترميز وسقف مدة،
  وقص سجل الفهرس لأحدث حد ثابت.
- device_id يُطبَّع إلى [a-z0-9_-] بحد 64 حرفًا ويبقى ضمن مجلد جهازه فقط.
- الفهرس index.jsonl بصيغة JSON Lines: إلحاق ذري سطر بسطر تحت قفل خيط،
  والسطور التالفَة تُتخطى ولا تُسقط السجل كله.

الصدق: هذه الوحدة مكتوبة ولم تُشغَّل آليًا (CI محجوب بفوترة الحساب)؛ التشغيل
المحلي: python -m pytest tests/test_loky_link_storage.py -q
"""
from __future__ import annotations

import base64
import binascii
import datetime
import json
import re
import threading
import uuid
from pathlib import Path

# ثوابت مطابقة حرفيًا لقيم loky_link.py الحالية (مُدرجة عند بناء هذه الوحدة):
ALLOWED_VOICE_MIMES = {"audio/ogg", "audio/mp4", "audio/mpeg", "audio/webm"}
MAX_VOICE_B64_CHARS = 4 * 1024 * 1024
MAX_VOICE_DURATION_MS = 10 * 60 * 1000
MAX_SAVED_BYTES = MAX_VOICE_B64_CHARS // 4 * 3 + 3
INDEX_KEEP_LAST = 2000
MAX_DEVICE_ID = 64
MAX_LIST_LIMIT = 200
_DEVICE_RE = re.compile(r"[^a-z0-9_-]+")
_FILE_ID_RE = re.compile(r"[0-9a-f]{32}")

_MIME_EXT = {
    "audio/ogg": ".ogg",
    "audio/mpeg": ".mp3",
    "audio/mp4": ".m4a",
    "audio/aac": ".aac",
    "audio/wav": ".wav",
}


class AttachmentStoreError(Exception):
    """رفض تخزين/قراءة بأسباب عربية واضحة للمستخدم."""


class LinkAttachmentStore:
    """مخزن مرفقات/صوت محلي آمن المسار لأجهزة الرفيق المربوطة."""

    def __init__(self, base_dir) -> None:
        self.base = Path(base_dir)
        self.voice_dir = self.base / "voice"
        self.index_path = self.base / "index.jsonl"
        self._lock = threading.Lock()
        self.voice_dir.mkdir(parents=True, exist_ok=True)

    # ---------- أدوات تطبيع داخلية ----------

    @staticmethod
    def _clean_device_id(device_id) -> str:
        text = str(device_id or "").strip().lower()
        cleaned = _DEVICE_RE.sub("-", text)[:MAX_DEVICE_ID].strip("-")
        return cleaned or "unknown-device"

    @staticmethod
    def _ext_for_mime(mime: str) -> str:
        ext = _MIME_EXT.get(str(mime or "").strip().lower())
        if not ext:
            raise AttachmentStoreError("نوع الصوت غير مدعوم للتخزين: " + str(mime)[:60])
        return ext

    def _append_index(self, row: dict) -> None:
        line = json.dumps(row, ensure_ascii=False, sort_keys=True)
        with self._lock:
            with open(self.index_path, "a", encoding="utf-8") as handle:
                handle.write(line + "\n")

    def _read_index(self) -> list:
        if not self.index_path.exists():
            return []
        rows: list = []
        try:
            with open(self.index_path, "r", encoding="utf-8") as handle:
                for line in handle:
                    stripped = line.strip()
                    if not stripped:
                        continue
                    try:
                        rows.append(json.loads(stripped))
                    except ValueError:
                        continue  # سطر تالف يُتخطى ولا يُسقط السجل
        except OSError:
            return []
        return rows[-INDEX_KEEP_LAST:]

    @staticmethod
    def _now_utc() -> datetime.datetime:
        return datetime.datetime.now(datetime.timezone.utc)

    # ---------- الحفظ ----------

    def save_voice_note(self, payload) -> dict:
        """حفظ رسالة صوتية من جهاز رفيق: تحقق ثم كتابة ذرية ثم فهرسة.

        payload متوقع: mime، data (base64)، duration_ms، device_id.
        يعيد dict وصفية صغيرة؛ كل رفض يرفع AttachmentStoreError برسالة عربية.
        """
        data = dict(payload or {})
        mime = str(data.get("mime") or "").strip().lower()
        if mime not in ALLOWED_VOICE_MIMES:
            raise AttachmentStoreError(
                "نوع الصوت غير مسموح. الأنواع المسموحة: " + ", ".join(sorted(ALLOWED_VOICE_MIMES))
            )
        encoded = str(data.get("data") or "")
        if not encoded:
            raise AttachmentStoreError("الرسالة الصوتية فارغة.")
        if len(encoded) > MAX_VOICE_B64_CHARS:
            raise AttachmentStoreError("الرسالة الصوتية أكبر من الحد المسموح بعد الترميز.")
        try:
            raw = base64.b64decode(encoded, validate=True)
        except (binascii.Error, ValueError):
            raise AttachmentStoreError("ترميز الصوت base64 غير صالح.")
        if not raw:
            raise AttachmentStoreError("الرسالة الصوتية فارغة بعد فك الترميز.")
        if len(raw) > MAX_SAVED_BYTES:
            raise AttachmentStoreError("الرسالة الصوتية أكبر من الحد المسموح.")
        try:
            duration_ms = int(data.get("duration_ms") or 0)
        except (TypeError, ValueError):
            duration_ms = 0
        if duration_ms < 0 or duration_ms > MAX_VOICE_DURATION_MS:
            raise AttachmentStoreError("مدة الرسالة الصوتية خارج الحد المسموح.")
        device_id = self._clean_device_id(data.get("device_id"))
        file_id = uuid.uuid4().hex
        day = self._now_utc().strftime("%Y%m%d")
        target_dir = self.voice_dir / day / device_id
        target_dir.mkdir(parents=True, exist_ok=True)
        target = target_dir / (file_id + self._ext_for_mime(mime))
        staging = target.with_name(target.name + ".part")
        with open(staging, "wb") as handle:
            handle.write(raw)
        staging.replace(target)  # كتابة ذرية: لا يظهر ملف ناقص في الفهرس أبدًا
        row = {
            "file_id": file_id,
            "kind": "voice_note",
            "mime": mime,
            "bytes": len(raw),
            "duration_ms": duration_ms,
            "device_id": device_id,
            "rel_path": str(target.relative_to(self.base)),
            "saved_at": self._now_utc().isoformat(),
        }
        self._append_index(row)
        return {
            "stored": True,
            "file_id": file_id,
            "bytes": row["bytes"],
            "mime": mime,
            "duration_ms": duration_ms,
            "rel_path": row["rel_path"],
        }

    # ---------- القراءة والحذف ----------

    def list_recent(self, device_id=None, limit=50) -> list:
        """أحدث صفوف الفهرس (الأحدث أولًا) — وصفية فقط، بلا محتوى صوتي."""
        try:
            bounded = int(limit)
        except (TypeError, ValueError):
            bounded = 50
        bounded = max(1, min(bounded, MAX_LIST_LIMIT))
        rows = self._read_index()
        rows = [row for row in rows if isinstance(row, dict) and row.get("file_id") and not row.get("deleted")]
        if device_id:
            wanted = self._clean_device_id(device_id)
            rows = [row for row in rows if row.get("device_id") == wanted]
        return list(reversed(rows[-bounded:]))

    def delete(self, file_id, device_id=None) -> dict:
        """حذف ملف بمعرفه داخل حدود جهازه فقط، مع حماية مسار صريحة."""
        wanted = str(file_id or "").strip()
        if not _FILE_ID_RE.fullmatch(wanted):
            raise AttachmentStoreError("معرّف ملف غير صالح.")
        rows = self._read_index()
        target = None
        for row in rows:
            if isinstance(row, dict) and row.get("file_id") == wanted and not row.get("deleted"):
                target = row
                break
        if target is None:
            raise AttachmentStoreError("لا يوجد ملف بهذا المعرف.")
        if device_id and target.get("device_id") != self._clean_device_id(device_id):
            raise AttachmentStoreError("هذا الملف ليس لهذا الجهاز.")
        path = self.base / str(target.get("rel_path") or "")
        try:
            resolved = path.resolve()
            resolved.relative_to(self.base.resolve())
        except (ValueError, OSError):
            raise AttachmentStoreError("مسار الملف خارج الدليل المسموح.")
        deleted = False
        if resolved.is_file():
            resolved.unlink()
            deleted = True
        self._append_index({"deleted": True, "file_id": wanted, "device_id": target.get("device_id")})
        return {"deleted": deleted, "file_id": wanted}
