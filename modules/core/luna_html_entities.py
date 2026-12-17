"""luna_html_entities — تحويل كيانات HTML المسماة والرقمية بالاتجاهين.

جدول الكيانات الشائعة + الكيانات الرقمية العشرية والسداسية.
مكتبة قياسية فقط، بلا اعتماديات. جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

_NAMED = {
    "&amp;": "&", "&lt;": "<", "&gt;": ">", "&quot;": '"', "&apos;": "'",
    "&nbsp;": "\u00a0", "&copy;": "\u00a9", "&reg;": "\u00ae", "&trade;": "\u2122",
    "&hellip;": "\u2026", "&mdash;": "\u2014", "&ndash;": "\u2013",
    "&laquo;": "\u00ab", "&raquo;": "\u00bb", "&larr;": "\u2190", "&rarr;": "\u2192",
    "&deg;": "\u00b0", "&plusmn;": "\u00b1", "&times;": "\u00d7", "&divide;": "\u00f7",
    "&euro;": "\u20ac", "&pound;": "\u00a3", "&yen;": "\u00a5", "&sect;": "\u00a7",
}

_TO_ENTITY = {value: key for key, value in _NAMED.items()}
_TO_ENTITY["&"] = "&amp;"
_TO_ENTITY["<"] = "&lt;"
_TO_ENTITY[">"] = "&gt;"
_TO_ENTITY['"'] = "&quot;"
_TO_ENTITY["'"] = "&apos;"


def unescape(text):
    "يفك الكيانات المسماة والرقمية في نص واحد."
    data = str(text or "")
    out = []
    i = 0
    n = len(data)
    while i < n:
        ch = data[i]
        if ch != "&":
            out.append(ch)
            i += 1
            continue
        semi = data.find(";", i + 1)
        if semi == -1 or semi - i > 12:
            out.append(ch)
            i += 1
            continue
        body = data[i + 1:semi]
        if body.startswith("#"):
            num_part = body[1:]
            try:
                if num_part[:1] in ("x", "X"):
                    code = int(num_part[1:], 16)
                else:
                    code = int(num_part, 10)
                out.append(chr(code))
                i = semi + 1
                continue
            except (ValueError, OverflowError):
                out.append(ch)
                i += 1
                continue
        key = "&" + body + ";"
        if key in _NAMED:
            out.append(_NAMED[key])
            i = semi + 1
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def escape(text, quote=True):
    "يرمز المحارف الخمسة الأساسية (الاقتباس اختياري)."
    data = str(text or "")
    out = []
    for ch in data:
        if ch == "&":
            out.append("&amp;")
        elif ch == "<":
            out.append("&lt;")
        elif ch == ">":
            out.append("&gt;")
        elif ch == '"':
            out.append("&quot;" if quote else '"')
        elif ch == "'":
            out.append("&apos;" if quote else "'")
        else:
            out.append(ch)
    return "".join(out)


def escape_all_named(text):
    "يرمز أي محرف له كيان مسمّى في الجدول."
    data = str(text or "")
    out = []
    for ch in data:
        if ch in _TO_ENTITY:
            out.append(_TO_ENTITY[ch])
        else:
            out.append(ch)
    return "".join(out)


def numeric_escape(text, skip_ascii=True):
    "يرمز كل محرف غير ASCII ككيان رقمي عشري."
    out = []
    for ch in str(text or ""):
        if skip_ascii and ord(ch) < 128:
            out.append(ch)
        else:
            out.append("&#" + str(ord(ch)) + ";")
    return "".join(out)


def strip_entities_to_text(text):
    "فك الكيانات ثم إزالة أي وسوم متبقية بعدها."
    return _remove_tags(unescape(text))


def _remove_tags(text):
    "إزالة بسيطة للوسوم <...>."
    out = []
    depth = 0
    for ch in str(text or ""):
        if ch == "<":
            depth += 1
        elif ch == ">":
            if depth:
                depth -= 1
        elif depth == 0:
            out.append(ch)
    return "".join(out)


def named_count(text):
    "عدد الكيانات المسماة المعروفة في النص."
    data = str(text or "")
    count = 0
    i = 0
    while i < len(data):
        if data[i] == "&":
            semi = data.find(";", i + 1)
            if semi != -1 and ("&" + data[i + 1:semi] + ";") in _NAMED:
                count += 1
                i = semi + 1
                continue
        i += 1
    return count


__all__ = [
    "unescape", "escape", "escape_all_named", "numeric_escape",
    "strip_entities_to_text", "named_count",
]
