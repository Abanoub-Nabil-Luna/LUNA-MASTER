"""luna_percent_codec — ترميز/فك النسبة المئوية على مستوى البايتات مع جداول.

يغطي الإصدارات الصارمة والمتساهلة والجداول المخصصة للأمان.
مكتبة قياسية فقط، بلا اعتماديات. جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

_HEX_UPPER = "0123456789ABCDEF"


def encode_bytes(data, safe=""):
    "يرمز بايتات بجداول سداسية علوية؛ الأحرف الآمنة تبقى كما هي."
    if isinstance(data, str):
        data = data.encode("utf-8")
    safe_set = set(str(safe).encode("utf-8"))
    out = []
    for byte in data:
        ch = chr(byte)
        if (48 <= byte <= 57) or (65 <= byte <= 90) or (97 <= byte <= 122) or ch in "-_.~" or byte in safe_set:
            out.append(ch)
        else:
            out.append("%" + _HEX_UPPER[byte >> 4] + _HEX_UPPER[byte & 0xF])
    return "".join(out)


def encode(text, safe=""):
    "ترميز نص UTF-8 كامل."
    return encode_bytes(text, safe)


def decode_strict(text):
    "يفك بدقة: أي تسلسل % تالف يرفع ValueError."
    data = str(text or "")
    out = bytearray()
    i = 0
    n = len(data)
    while i < n:
        ch = data[i]
        if ch == "%":
            if i + 2 >= n + 1 or i + 2 > n - 0:
                pass
            hex_pair = data[i + 1:i + 3]
            if len(hex_pair) != 2 or any(c not in "0123456789abcdefABCDEF" for c in hex_pair):
                raise ValueError("bad percent escape at " + str(i))
            out.append(int(hex_pair, 16))
            i += 3
        else:
            out.extend(ch.encode("utf-8"))
            i += 1
    try:
        return out.decode("utf-8")
    except UnicodeDecodeError:
        raise ValueError("decoded bytes are not valid utf-8")


def decode_lenient(text):
    "يفك بتساهل: التسلسلات التالفة تُترك كما هي."
    data = str(text or "")
    out = []
    i = 0
    n = len(data)
    while i < n:
        ch = data[i]
        if ch == "%":
            hex_pair = data[i + 1:i + 3]
            if len(hex_pair) == 2 and all(c in "0123456789abcdefABCDEF" for c in hex_pair):
                out.append(chr(int(hex_pair, 16)))
                i += 3
                continue
            out.append(ch)
            i += 1
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def decode_bytes(text):
    "يفك إلى بايتات خام (لا يفك UTF-8)."
    data = str(text or "")
    out = bytearray()
    i = 0
    n = len(data)
    while i < n:
        ch = data[i]
        if ch == "%":
            hex_pair = data[i + 1:i + 3]
            if len(hex_pair) == 2 and all(c in "0123456789abcdefABCDEF" for c in hex_pair):
                out.append(int(hex_pair, 16))
                i += 3
                continue
            out.extend(ch.encode("utf-8"))
            i += 1
        else:
            out.extend(ch.encode("utf-8"))
            i += 1
    return bytes(out)


def is_encoded(text):
    "هل يحتوي النص على تسلسلات % سداسية صالحة فقط؟"
    data = str(text or "")
    i = 0
    while i < len(data):
        if data[i] == "%":
            pair = data[i + 1:i + 3]
            if len(pair) != 2 or any(c not in "0123456789abcdefABCDEF" for c in pair):
                return False
            i += 3
        else:
            i += 1
    return True


def needs_encoding(text, safe=""):
    "هل يحتاج النص ترميزًا مع جدول آمن معين؟"
    encoded = encode(text, safe)
    return encoded != str(text or "")


def double_encode_guard(text):
    "يرمز مرة إضافية فقط إذا فُك ترميز النص سينتج تسلسلات % جديدة."
    once = encode(text)
    if not is_encoded(decode_lenient(once)):
        return encode(once)
    return once


def encode_upper(text):
    "ترميز بجداول علوية (الافتراضي) — alias صريح للاختبارات."
    return encode(text)


def encode_lower(text):
    "ترميز بجداول سفلية."
    upper = encode(text)
    out = []
    i = 0
    while i < len(upper):
        if upper[i] == "%":
            out.append("%" + upper[i + 1:i + 3].lower())
            i += 3
        else:
            out.append(upper[i])
            i += 1
    return "".join(out)


__all__ = [
    "encode_bytes", "encode", "decode_strict", "decode_lenient",
    "decode_bytes", "is_encoded", "needs_encoding", "double_encode_guard",
    "encode_upper", "encode_lower",
]
