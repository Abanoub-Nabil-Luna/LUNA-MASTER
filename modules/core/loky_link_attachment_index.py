# -*- coding: utf-8 -*-
"""فهرس مرفقات للنظام #21 (محلي فقط).

يحفظ بيانات وصفية للمرفقات (بدون محتوى)، يحدد النوع من
الامتداد، ويحسب الحجم الكلي، مع حد أقصى لعدد الإدخالات.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

ALLOWED_EXTENSIONS = {
    "jpg": "image", "jpeg": "image", "png": "image", "webp": "image",
    "pdf": "file", "txt": "file", "docx": "file",
    "mp3": "audio", "ogg": "audio", "wav": "audio",
}

MAX_ENTRIES = 10_000


class AttachmentIndexError(ValueError):
    """خطأ تحقق في فهرس المرفقات."""


def kind_from_name(name: str) -> Optional[str]:
    """نوع المرفق من الامتداد؛ غير معروف يعيد None."""
    dot = (name or "").rfind(".")
    if dot < 0 or dot == len(name) - 1:
        return None
    ext = name[dot + 1:].lower()
    return ALLOWED_EXTENSIONS.get(ext)


def add_attachment(index: List[Dict[str, Any]], att_id: str, name: str,
                   size_bytes: int, conv_id: str) -> Dict[str, Any]:
    """إضافة إدخال مرفق بعد التحقق من النوع والحجم والحد الأقصى."""
    if not att_id or not name:
        raise AttachmentIndexError("معرّف واسم مطلوبان")
    kind = kind_from_name(name)
    if kind is None:
        raise AttachmentIndexError("امتداد غير مسموح: " + name)
    if size_bytes <= 0:
        raise AttachmentIndexError("حجم غير صالح")
    if len(index) >= MAX_ENTRIES:
        raise AttachmentIndexError("بلغ الفهرس حده الأقصى")
    entry = {
        "id": att_id,
        "name": name,
        "kind": kind,
        "size_bytes": int(size_bytes),
        "conv_id": conv_id,
    }
    index.append(entry)
    return entry


def total_bytes(index: List[Dict[str, Any]], kind: Optional[str] = None) -> int:
    """حجم كلي بالبايت، لكل الأنواع أو نوع بعينه."""
    return sum(e["size_bytes"] for e in index
               if kind is None or e["kind"] == kind)


def by_conversation(index: List[Dict[str, Any]], conv_id: str) -> List[Dict[str, Any]]:
    """إدخالات محادثة بعينها بترتيب الإدراج."""
    return [e for e in index if e["conv_id"] == conv_id]


def remove_attachment(index: List[Dict[str, Any]], att_id: str) -> bool:
    """حذف إدخال بمعرّفه؛ يعيد True إن حُذف واحد."""
    for i, e in enumerate(index):
        if e["id"] == att_id:
            del index[i]
            return True
    return False
