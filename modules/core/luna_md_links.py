"""luna_md_links — استخراج روابط وصور Markdown بالأنماط القياسية.

روابط [نص](url)، صور ![بديل](src)، وروابط مرجعية [نص][ref].
مكتبة قياسية فقط، بلا اعتماديات. جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import re as _re

_INLINE_LINK = _re.compile(r"(!?)\[([^\[\]]*)\]\(([^()\s]*(?:\([^()\s]*\)[^()\s]*)*)(?:\s+\"[^\"]*\")?\)")
_REF_DEF = _re.compile(r"^\s{0,3}\[([^\]]+)\]:\s+(\S+)", _re.M)
_REF_USE = _re.compile(r"(!?)\[([^\[\]]*)\]\[([^\[\]]*)\]")


def extract_inline(text):
    "يستخرج (نص، عنوان، هل صورة) من الروابط المضمّنة."
    out = []
    for match in _INLINE_LINK.finditer(str(text or "")):
        is_image = match.group(1) == "!"
        label = match.group(2)
        url = match.group(3)
        out.append((label, url, is_image))
    return out


def extract_reference_defs(text):
    "يستخرج تعريفات الروابط المرجعية: {المعرف: العنوان}."
    defs = {}
    for match in _REF_DEF.finditer(str(text or "")):
        defs[match.group(1).strip().lower()] = match.group(2)
    return defs


def extract_all(text):
    "يستخرج كل الروابط مع حل المرجعية؛ يرجع (نص، عنوان، هل صورة)."
    data = str(text or "")
    defs = extract_reference_defs(data)
    out = []
    used_refs = set()
    for match in _REF_USE.finditer(data):
        is_image = match.group(1) == "!"
        label = match.group(2)
        ref = (match.group(3) or label).strip().lower()
        if ref in defs:
            used_refs.add(ref)
            out.append((label, defs[ref], is_image))
    for label, url, is_image in extract_inline(data):
        out.append((label, url, is_image))
    return out


def images(text):
    "كل الصور كعناوين فقط."
    return [url for _label, url, is_image in extract_all(text) if is_image]


def links(text):
    "كل الروابط (غير الصور) كعناوين فقط."
    return [url for _label, url, is_image in extract_all(text) if not is_image]


def autolinks(text):
    "روابط الأقواس المائلة <http://...>."
    return _re.findall(r"<(https?://[^>\s]+)>", str(text or ""))


def bare_urls(text):
    "روابط مجردة تبدأ بـ http داخل نص."
    candidates = _re.findall(r"(?<![<(\"'])https?://[^\s<>\"')]+", str(text or ""))
    return [c.rstrip(".,;:!?") for c in candidates]


def rewrite_links(text, mapper):
    "يعيد كتابة عناوين الروابط المضمّنة بدالة؛ يرجع نصًا جديدًا."

    def repl(match):
        bang = match.group(1)
        label = match.group(2)
        url = match.group(3)
        new_url = mapper(url)
        return bang + "[" + label + "](" + new_url + ")"

    return _INLINE_LINK.sub(repl, str(text or ""))


def link_count(text):
    "عدد الروابط الكلي (روابط وصور)."
    return len(extract_all(text))


def validate_no_broken_refs(text):
    "يتحقق أن كل استخدام مرجعي له تعريف؛ يرجع قائمة المعرفات المفقودة."
    data = str(text or "")
    defs = extract_reference_defs(data)
    missing = []
    for match in _REF_USE.finditer(data):
        label = match.group(2)
        ref = (match.group(3) or label).strip().lower()
        if ref and ref not in defs and ref not in missing:
            missing.append(ref)
    return missing


__all__ = [
    "extract_inline", "extract_reference_defs", "extract_all", "images",
    "links", "autolinks", "bare_urls", "rewrite_links", "link_count",
    "validate_no_broken_refs",
]
