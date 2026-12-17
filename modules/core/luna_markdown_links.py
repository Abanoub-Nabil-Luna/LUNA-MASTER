"""luna_markdown_links — استخراج وفحص روابط ماركداون.

أنماط [نص](رابط) ومراجع. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import re as _re

INLINE_RE = _re.compile(r"(!?)\[([^\]\n]*)\]\(([^)\s]+)(?:\s+\"([^\"]*)\")?\)")
REF_DEF_RE = _re.compile(r"^\s{0,3}\[([^\]]+)\]:\s*(\S+)", _re.MULTILINE)


def extract_inline(text):
    "كل الروابط السطرية: قائمة قواميس."
    out = []
    for match in INLINE_RE.finditer(str(text or "")):
        out.append({
            "text": match.group(2),
            "url": match.group(3),
            "title": match.group(4) or "",
            "image": match.group(1) == "!",
        })
    return out


def extract_reference_defs(text):
    "تعريفات المراجع: [id]: url."
    out = []
    for match in REF_DEF_RE.finditer(str(text or "")):
        out.append({"id": match.group(1), "url": match.group(2)})
    return out


def all_urls(text):
    "روابط فريدة بترتيب الظهور (سطرية + مراجع)."
    seen = []
    for link in extract_inline(text):
        if link["url"] not in seen:
            seen.append(link["url"])
    for ref in extract_reference_defs(text):
        if ref["url"] not in seen:
            seen.append(ref["url"])
    return seen


def is_external(url):
    "هل الرابط خارجي (http/https)؟"
    return str(url or "").lower().startswith(("http://", "https://"))


def is_internal_anchor(url):
    "هل الرابط مرساة داخلية (#...)؟"
    return str(url or "").startswith("#")


def anchor_of(url):
    "المرساة من رابط أو فارغ."
    url = str(url or "")
    if "#" not in url:
        return ""
    return url.rsplit("#", 1)[1]


def make_link(text, url, title=None):
    "يبني رابطًا سطريًا."
    text = str(text or "").replace("[", "").replace("]", "")
    if title:
        return "[" + text + "](" + str(url) + " \"" + str(title) + "\")"
    return "[" + text + "](" + str(url) + ")"


def make_image(alt, url):
    "يبني صورة."
    alt = str(alt or "").replace("[", "").replace("]", "")
    return "![" + alt + "](" + str(url) + ")"


def make_reference_def(identifier, url):
    "يبني تعريف مرجع."
    return "[" + str(identifier) + "]: " + str(url)


def autolink_urls(text):
    "روابط HTTP عارية في نص عادي."
    return _re.findall(r"https?://[^\s<>\"']+", str(text or ""))


def rewrite_relative(text, base):
    "يحوّل الروابط النسبية إلى مطلقة بأساس."
    base = str(base or "").rstrip("/")
    out = []
    last = 0
    for match in INLINE_RE.finditer(str(text or "")):
        out.append(text[last:match.start()])
        url = match.group(3)
        if is_external(url) or is_internal_anchor(url) or "://" in url:
            new_url = url
        else:
            new_url = base + "/" + url.lstrip("/")
        prefix = match.group(1)
        title_part = " \"" + match.group(4) + "\"" if match.group(4) else ""
        out.append(prefix + "[" + match.group(2) + "](" + new_url + title_part + ")")
        last = match.end()
    out.append(text[last:])
    return "".join(out)


def count_links(text):
    "عدّ الروابط (بلا صور)."
    return sum(1 for link in extract_inline(text) if not link["image"])


def count_images(text):
    "عدّ الصور."
    return sum(1 for link in extract_inline(text) if link["image"])


__all__ = [
    "extract_inline", "extract_reference_defs", "all_urls", "is_external",
    "is_internal_anchor", "anchor_of", "make_link", "make_image",
    "make_reference_def", "autolink_urls", "rewrite_relative",
    "count_links", "count_images",
]
