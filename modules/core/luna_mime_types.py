"""luna_mime_types — خريطة أنواع MIME من الامتدادات والعكس.

قائمة شائعة مع تقدير آمن. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

EXT_TO_MIME = {
    "txt": "text/plain", "md": "text/markdown", "csv": "text/csv",
    "html": "text/html", "htm": "text/html", "css": "text/css",
    "js": "text/javascript", "json": "application/json",
    "xml": "application/xml", "pdf": "application/pdf",
    "zip": "application/zip", "gz": "application/gzip",
    "tar": "application/x-tar", "rar": "application/vnd.rar",
    "png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg",
    "gif": "image/gif", "svg": "image/svg+xml", "webp": "image/webp",
    "ico": "image/x-icon", "bmp": "image/bmp",
    "mp3": "audio/mpeg", "wav": "audio/wav", "ogg": "audio/ogg",
    "mp4": "video/mp4", "webm": "video/webm", "avi": "video/x-msvideo",
    "woff": "font/woff", "woff2": "font/woff2", "ttf": "font/ttf",
    "doc": "application/msword",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "xls": "application/vnd.ms-excel",
    "xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "bin": "application/octet-stream",
}

MIME_TO_EXT = {}
for _ext, _mime in EXT_TO_MIME.items():
    MIME_TO_EXT.setdefault(_mime, []).append(_ext)


def from_extension(ext):
    "نوع MIME من امتداد بلا نقطة."
    ext = str(ext or "").strip().lstrip(".").lower()
    if not ext:
        raise ValueError("empty extension")
    return EXT_TO_MIME.get(ext, "application/octet-stream")


def from_filename(filename):
    "نوع MIME من اسم ملف."
    filename = str(filename or "")
    if "." not in filename:
        return from_extension("")
    return from_extension(filename.rsplit(".", 1)[1])


def guess_extension(mime):
    "أول امتداد شائع لنوع MIME أو None."
    mime = str(mime or "").split(";")[0].strip().lower()
    exts = MIME_TO_EXT.get(mime)
    return exts[0] if exts else None


def is_textual(mime):
    "هل النوع نصي (text/* أو صيغ معروفة نصية)؟"
    mime = str(mime or "").split(";")[0].strip().lower()
    if mime.startswith("text/"):
        return True
    return mime in ("application/json", "application/xml", "application/javascript",
                    "image/svg+xml")


def is_image(mime):
    "image/*."
    return str(mime or "").lower().startswith("image/")


def is_video(mime):
    "video/*."
    return str(mime or "").lower().startswith("video/")


def is_audio(mime):
    "audio/*."
    return str(mime or "").lower().startswith("audio/")


def with_charset(mime, charset="utf-8"):
    "يضيف ترميزًا للأنواع النصية فقط."
    if is_textual(mime):
        return str(mime).split(";")[0].strip() + "; charset=" + charset
    return str(mime).split(";")[0].strip()


def parse_mime(mime):
    "يفصل النوع عن معاملاته."
    parts = str(mime or "").split(";")
    main = parts[0].strip().lower()
    params = {}
    for part in parts[1:]:
        k, sep, v = part.partition("=")
        if sep:
            params[k.strip().lower()] = v.strip().strip('"')
    return main, params


def category_of(mime):
    "الفئة الرئيسية قبل /."
    main, _ = parse_mime(mime)
    if "/" not in main:
        raise ValueError("bad mime: " + str(mime))
    return main.split("/")[0]


__all__ = [
    "EXT_TO_MIME", "MIME_TO_EXT", "from_extension", "from_filename",
    "guess_extension", "is_textual", "is_image", "is_video", "is_audio",
    "with_charset", "parse_mime", "category_of",
]
