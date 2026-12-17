# -*- coding: utf-8 -*-
"""أنواع مرفقات معتمدة للرفيق (قائمة بيضاء صارمة).

الخادم المحلي لا يقبل إلا أنواعًا معروفة: امتداد ضمن قائمة
بيضاء + توقيع بايتات أولي (magic) عند توفره. القرار صريح
بسبب. لا فحص فيروسات — بوابة نوع فقط.
"""

from __future__ import annotations

from dataclasses import dataclass

MAX_ATTACHMENT_BYTES = 20 * 1024 * 1024

# امتداد → (نوع MIME مبسط، حدي حجم خاص أو None للعام)
ALLOWED_TYPES: dict[str, tuple[str, int | None]] = {
    "jpg": ("image/jpeg", None),
    "jpeg": ("image/jpeg", None),
    "png": ("image/png", None),
    "gif": ("image/gif", None),
    "webp": ("image/webp", None),
    "pdf": ("application/pdf", None),
    "txt": ("text/plain", 2 * 1024 * 1024),
    "md": ("text/markdown", 2 * 1024 * 1024),
    "csv": ("text/csv", 5 * 1024 * 1024),
    "mp3": ("audio/mpeg", None),
    "m4a": ("audio/mp4", None),
    "wav": ("audio/wav", 10 * 1024 * 1024),
    "ogg": ("audio/ogg", None),
}

# توقيعات أولية شائعة (بايتات بداية الملف)
MAGIC: dict[str, bytes] = {
    "png": b"\x89PNG",
    "jpg": b"\xff\xd8\xff",
    "gif": b"GIF8",
    "pdf": b"%PDF",
    "wav": b"RIFF",
}


@dataclass(frozen=True)
class TypeVerdict:
    """قرار نوع: مسموح، MIME، سبب الرفض."""

    allowed: bool
    mime: str = ""
    reason: str = ""


def extension_of(filename: str) -> str:
    """الامتداد الأخير بأحرف صغيرة، بلا نقطة."""
    if "." not in filename:
        return ""
    return filename.rsplit(".", 1)[-1].lower()


def check_type(filename: str, size_bytes: int, head: bytes = b"") -> TypeVerdict:
    """فحص كامل: اسم، امتداد، حجم حسب النوع، توقيع أولي اختياري.

    head: أول بايتات الملف إن توفرت — التوقيع الخاطئ يرفض،
    وغيابه لا يرفض (الرفيق قد لا يقرأ البايتات).
    """
    if not filename or len(filename) > 255:
        return TypeVerdict(False, reason="اسم ملف غير صالح")
    if "/" in filename or "\\" in filename:
        return TypeVerdict(False, reason="اسم يحتوي فاصل مسار")
    ext = extension_of(filename)
    if ext not in ALLOWED_TYPES:
        return TypeVerdict(False, reason="امتداد غير معتمد: " + (ext or "بلا"))
    if size_bytes <= 0:
        return TypeVerdict(False, reason="حجم غير صالح")
    mime, type_limit = ALLOWED_TYPES[ext]
    limit = type_limit if type_limit is not None else MAX_ATTACHMENT_BYTES
    if size_bytes > limit:
        return TypeVerdict(False, reason="حجم يتجاوز حد النوع")
    magic = MAGIC.get(ext)
    if magic is not None and head and not head.startswith(magic):
        return TypeVerdict(False, reason="توقيع بايتات لا يطابق الامتداد")
    return TypeVerdict(True, mime=mime)
