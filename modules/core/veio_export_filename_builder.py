# -*- coding: utf-8 -*-
"""بنّاء أسماء ملفات التصدير (S-ADJ) — أسماء آمنة حتمية قابلة للفرز.

التصدير يولّد ملفات (PDF/DOCX/CSV) تحتاج أسماء آمنة على ويندوز:
بلا محارف محجوزة، بلا تصادم، مع طابع قابل للفرز النصي — هذا
البنّاء ينتج الأسماء ويتحقق من التفرد — حتمي بلا I/O.

العقد:
- الصيغة: {أساس}_{YYYYMMDD-HHMMSS}.{امتداد} — الأساس مطبّع من العنوان.
- المحارف المحجوزة على ويندوز تُستبدل بشرطة تحتية؛ التقطيع عند 60 محرفًا.
- الامتدادات مسموحة فقط (pdf/docx/xlsx/csv/md) — غير ذلك رفض.
- التفرد: أسماء مكررة تلاحق بـ _2, _3 — حتمي بالترتيب.
"""
from __future__ import annotations

import re

from modules.core.veio_event_query import parse_ts

__all__ = ["ExportNameError", "build_export_name", "dedupe_names", "ALLOWED_EXTENSIONS",
           "RESERVED_CHARS", "MAX_BASE"]

ALLOWED_EXTENSIONS = ("pdf", "docx", "xlsx", "csv", "md")
RESERVED_CHARS = '<>:"/\\|?*'
MAX_BASE = 60
_ILLEGAL_RE = re.compile(f"[{re.escape(RESERVED_CHARS)}\u0000-\u001f]")
_WS_RE = re.compile(r"\s+")


class ExportNameError(ValueError):
    """اسم تصدير غير صالح — رسائل عربية."""


def _slugify(title: object) -> str:
    text = str(title) if isinstance(title, str) else ""
    normalized = " ".join(_WS_RE.split(text.strip()))
    if not normalized:
        raise ExportNameError("العنوان فارغ — لا أساس للاسم")
    cleaned = _ILLEGAL_RE.sub("_", normalized)
    if len(cleaned) > MAX_BASE:
        cleaned = cleaned[:MAX_BASE].rstrip(" ._")
        if not cleaned:
            raise ExportNameError("الأساس فارغ بعد التقطيع")
    return cleaned


def build_export_name(title: object, extension: object, ts_iso: object) -> str:
    """يبني اسم تصدير كاملًا — تحقق مبكر بأسباب عربية."""
    base = _slugify(title)
    ext = str(extension).strip().lower().lstrip(".") if isinstance(extension, str) else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise ExportNameError(f"امتداد غير مسموح: {extension!r}")
    stamp = parse_ts(ts_iso)
    if stamp is None:
        raise ExportNameError(f"طابع غير صالح: {ts_iso!r}")
    return f"{base}_{stamp.strftime('%Y%m%d-%H%M%S')}.{ext}"


def dedupe_names(names: "list") -> "dict":
    """يفرّد الأسماء: المتكرر يلاحق بلاحقة رقمية — يعيد النهائية والتعديلات."""
    if not isinstance(names, (list, tuple)):
        raise ExportNameError("الأسماء ليست قائمة")
    seen: "dict" = {}
    finals: "list" = []
    changes: "dict" = {}
    for original in names:
        text = str(original).strip()
        if not text or "." not in text:
            raise ExportNameError(f"اسم غير سليم: {original!r}")
        stem, _, ext = text.rpartition(".")
        candidate = text
        counter = 2
        while candidate.lower() in seen:
            candidate = f"{stem}_{counter}.{ext}"
            counter += 1
        if candidate != text:
            changes[text] = candidate
        seen[candidate.lower()] = True
        finals.append(candidate)
    return {"names": finals, "changes": changes, "renamed": len(changes)}
