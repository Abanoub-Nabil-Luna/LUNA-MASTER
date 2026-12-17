"""luna_url_encode — ترميز وفك ترميز الروابط.

percent-encoding يدوي. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

SAFE = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_.~"


def _to_bytes(text):
    "يحول نصًا إلى بايتات UTF-8."
    return str(text).encode("utf-8")


def quote(text, safe=""):
    "يرمّز نصًا بنسب مئوية."
    extra_safe = set(safe)
    out = []
    for byte in _to_bytes(text):
        char = chr(byte)
        if char in SAFE or char in extra_safe:
            out.append(char)
        else:
            out.append("%" + format(byte, "02X"))
    return "".join(out)


def unquote(text):
    "يفك ترميز النسب المئوية."
    text = str(text)
    out = bytearray()
    index = 0
    while index < len(text):
        char = text[index]
        if char == "%" and index + 2 < len(text) + 1 and index + 2 <= len(text) - 1 + 1:
            hex_pair = text[index + 1:index + 3]
            if len(hex_pair) == 2 and all(c in "0123456789abcdefABCDEF" for c in hex_pair):
                out.append(int(hex_pair, 16))
                index += 3
                continue
        out.extend(char.encode("utf-8"))
        index += 1
    return out.decode("utf-8")


def quote_plus(text):
    "يرمّز مع تحويل المسافة إلى +."
    return quote(text).replace("%20", "+")


def unquote_plus(text):
    "يفك مع تحويل + إلى مسافة."
    return unquote(str(text).replace("+", "%20"))


def build_query(params):
    "يبني سلسلة استعلام."
    parts = []
    for key, value in params:
        parts.append(quote_plus(str(key)) + "=" + quote_plus(str(value)))
    return "&".join(parts)


def parse_query(text):
    "يحلل سلسلة استعلام."
    out = []
    text = str(text).lstrip("?")
    if not text:
        return out
    for part in text.split("&"):
        if not part:
            continue
        if "=" in part:
            key, value = part.split("=", 1)
        else:
            key, value = part, ""
        out.append((unquote_plus(key), unquote_plus(value)))
    return out


def url_encode_arabic(text):
    "ترميز نص عربي للاستخدام في روابط."
    return quote(text)


__all__ = [
    "quote", "unquote", "quote_plus", "unquote_plus", "build_query",
    "parse_query", "url_encode_arabic",
]
