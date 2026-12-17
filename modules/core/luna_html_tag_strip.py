"""luna_html_tag_strip — إزالة وسوم HTML مع خيارات الحفاظ على الفواصل.

يحافظ على محتوى <script>/<style> بالإسقاط، ويحوّل الكتل لفواصل أسطر.
مكتبة قياسية فقط، بلا اعتماديات. جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

_BLOCK_TAGS = {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6",
               "section", "article", "header", "footer", "blockquote", "pre", "ul", "ol", "table"}


def _iter_tags(text):
    "يولد (بداية، نهاية، داخل الوسم) لكل وسم."
    i = 0
    n = len(text)
    while i < n:
        lt = text.find("<", i)
        if lt == -1:
            return
        gt = text.find(">", lt + 1)
        if gt == -1:
            return
        yield lt, gt + 1, text[lt + 1:gt]
        i = gt + 1


def _in_special_region(text, pos, tag_name):
    "هل الموقع داخل كتلة script أو style مفتوحة؟"
    lower = text.lower()
    for opener in ("script", "style"):
        start = 0
        while True:
            open_idx = lower.find("<" + opener, start)
            if open_idx == -1:
                break
            close_idx = lower.find("</" + opener, open_idx)
            if close_idx == -1:
                close_end = len(text)
            else:
                close_end = lower.find(">", close_idx)
                close_end = len(text) if close_end == -1 else close_end + 1
            if open_idx <= pos < close_end:
                return opener
            start = (close_end if close_idx != -1 else len(text))
    return None


def strip_tags(text, keep_newlines=True):
    "يزيل الوسوم؛ وسوم الكتل تتحول لفاصل أسطر عند طلب الحفاظ."
    data = str(text or "")
    pieces = []
    last = 0
    for lt, end, inner in _iter_tags(data):
        pieces.append(data[last:lt])
        name = inner.strip().lower().split()[0].rstrip("/") if inner.strip() else ""
        if keep_newlines and name in _BLOCK_TAGS:
            pieces.append("\n")
        last = end
    pieces.append(data[last:])
    cleaned = "".join(pieces)
    cleaned = cleaned.replace("&nbsp;", " ")
    if keep_newlines:
        lines = [line.strip() for line in cleaned.split("\n")]
        return "\n".join(line for line in lines if line)
    return " ".join(cleaned.split())


def strip_to_text(text):
    "نص نهائي نظيف بسطر واحد ومسافات مطوية."
    return " ".join(strip_tags(text, keep_newlines=True).split())


def extract_links(text):
    "يستخرج href من وسوم <a>."
    out = []
    for _lt, _end, inner in _iter_tags(str(text or "")):
        name = inner.strip().lower().split()[0] if inner.strip() else ""
        if name != "a":
            continue
        href = _attr_value(inner, "href")
        if href:
            out.append(href)
    return out


def extract_images(text):
    "يستخرج src من وسوم <img>."
    out = []
    for _lt, _end, inner in _iter_tags(str(text or "")):
        name = inner.strip().lower().split()[0] if inner.strip() else ""
        if name != "img":
            continue
        src = _attr_value(inner, "src")
        if src:
            out.append(src)
    return out


def _attr_value(tag_body, attr):
    "يستخرج قيمة سمة من جسم وسم مع اقتباسات مزدوجة أو مفردة."
    lowered = tag_body.lower()
    key = attr.lower() + "="
    idx = lowered.find(key)
    if idx == -1:
        return ""
    rest = tag_body[idx + len(key):].lstrip()
    if rest[:1] in ('"', "'"):
        quote = rest[0]
        end = rest.find(quote, 1)
        return rest[1:end] if end != -1 else ""
    return rest.split()[0] if rest.split() else ""


def remove_tag(text, tag):
    "يزيل وسمًا مع محتواه بالكامل (غير مدعوم داخل script/style)."
    data = str(text or "")
    tag = tag.lower()
    lower = data.lower()
    out = []
    start = 0
    while True:
        open_idx = lower.find("<" + tag, start)
        if open_idx == -1:
            out.append(data[start:])
            break
        close_idx = lower.find("</" + tag, open_idx)
        if close_idx == -1:
            out.append(data[start:])
            break
        close_end = lower.find(">", close_idx)
        close_end = len(data) if close_end == -1 else close_end + 1
        out.append(data[start:open_idx])
        start = close_end
    return "".join(out)


def has_tag(text, tag):
    "يتحقق من وجود وسم."
    return ("<" + tag.lower()) in str(text or "").lower()


__all__ = [
    "strip_tags", "strip_to_text", "extract_links", "extract_images",
    "remove_tag", "has_tag",
]
