"""luna_mime_lite — خريطة أنواع MIME للامتدادات الشائعة.

اكتشاف نوع، فئة، وامتداد معكوس. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

_TYPES = {
    "txt": "text/plain", "md": "text/markdown", "csv": "text/csv",
    "html": "text/html", "htm": "text/html", "css": "text/css",
    "js": "text/javascript", "mjs": "text/javascript",
    "json": "application/json", "xml": "application/xml",
    "pdf": "application/pdf", "zip": "application/zip",
    "gz": "application/gzip", "tar": "application/x-tar",
    "png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg",
    "gif": "image/gif", "svg": "image/svg+xml", "webp": "image/webp",
    "ico": "image/x-icon",
    "mp3": "audio/mpeg", "wav": "audio/wav", "ogg": "audio/ogg",
    "mp4": "video/mp4", "webm": "video/webm", "avi": "video/x-msvideo",
    "woff": "font/woff", "woff2": "font/woff2", "ttf": "font/ttf",
    "py": "text/x-python", "sh": "application/x-sh",
    "wasm": "application/wasm", "wasm2": None,
}
_REVERSE = {}
for _ext, _mime in _TYPES.items():
    if _mime:
        _REVERSE.setdefault(_mime, _ext)

_CATEGORIES = {
    "text": ["text/"],
    "image": ["image/"],
    "audio": ["audio/"],
    "video": ["video/"],
    "font": ["font/", "application/font"],
    "archive": ["application/zip", "application/gzip", "application/x-tar"],
    "document": ["application/pdf", "application/json", "application/xml"],
}


def from_extension(ext):
    "نوع MIME من تمديد."
    key = str(ext or "").lower().lstrip(".")
    return _TYPES.get(key)


def guess(filename):
    "يخمّن النوع من اسم ملف."
    name = str(filename or "").lower()
    if "." not in name:
        return None
    ext = name.rsplit(".", 1)[1]
    return from_extension(ext)


def to_extension(mime):
    "أول تمديد شائع لنوع MIME أو None."
    return _REVERSE.get(str(mime or "").lower())


def category(mime):
    "فئة النوع: text/image/audio/... أو other."
    data = str(mime or "").lower()
    for cat, prefixes in _CATEGORIES.items():
        for prefix in prefixes:
            if data.startswith(prefix):
                return cat
    return "other"


def is_text(mime):
    "هل النوع نصي؟"
    return category(mime) == "text"


def is_binary(mime):
    "هل النوع ثنائي؟"
    return not is_text(mime)


def known_extensions():
    "كل الامتدادات المعروفة."
    return sorted(k for k, v in _TYPES.items() if v)


def known_types():
    "كل الأنواع المعروفة."
    return sorted(set(v for v in _TYPES.values() if v))


def describe(filename):
    "وصف عربي مبسط لنوع ملف."
    mime = guess(filename)
    if mime is None:
        return "نوع غير معروف"
    cats = {
        "text": "ملف نصي", "image": "صورة", "audio": "صوت",
        "video": "فيديو", "font": "خط", "archive": "أرشيف مضغوط",
        "document": "مستند", "other": "ملف",
    }
    return cats[category(mime)] + " (" + mime + ")"


__all__ = [
    "from_extension", "guess", "to_extension", "category", "is_text",
    "is_binary", "known_extensions", "known_types", "describe",
]
