"""luna_quoted_printable — ترميز Quoted-Printable (RFC 2045).

ترميز وفك مع حدود أسطر 76. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import quopri as _quopri

MAX_LINE = 76


def encode(text, max_line=MAX_LINE):
    "يرمّز نصًا إلى quoted-printable."
    max_line = int(max_line)
    if max_line < 4:
        raise ValueError("max_line must be >= 4")
    data = str(text or "").encode("utf-8")
    encoded = _quopri.encodestring(data, quotetabs=False)
    lines = encoded.decode("ascii").split("=\n")
    out = []
    for line in lines:
        while len(line) > max_line:
            cut = max_line - 1
            out.append(line[:cut] + "=")
            line = line[cut:]
        out.append(line)
    return "\r\n".join(out)


def decode(text):
    "يفك quoted-printable إلى نص."
    data = str(text or "").replace("=\r\n", "").replace("=\n", "")
    decoded = _quopri.decodestring(data.encode("utf-8", "replace"))
    try:
        return decoded.decode("utf-8")
    except UnicodeDecodeError:
        return decoded.decode("latin-1")


def encode_bytes(data):
    "يرمّز بايتات خامًا بلا تحويل أسطر."
    return _quopri.encodestring(bytes(data), quotetabs=False).decode("ascii")


def needs_encoding(char):
    "هل يحتاج المحرف ترميزًا؟"
    if len(char) != 1:
        raise ValueError("need single character")
    code = ord(char)
    if char in "\r\n":
        return False
    if 33 <= code <= 126 and char != "=":
        return False
    return True


def encode_char(char):
    "يرمّز محرفًا واحدًا =XX."
    if not needs_encoding(char):
        return char
    return "=" + format(ord(char.encode("utf-8")[0]) if ord(char) < 128 else ord(char), "02X")


def line_lengths(text):
    "أطوال أسطر الناتج."
    return [len(line) for line in str(text or "").split("\n")]


def is_valid(text):
    "هل النص صيغة صالحة؟ (كل = متبوع بـ XX أو إكمال سطر)"
    lines = str(text or "").split("\n")
    for i, line in enumerate(lines):
        stripped = line.rstrip("\r")
        index = 0
        while index < len(stripped):
            if stripped[index] == "=":
                if index == len(stripped) - 1:
                    if i == len(lines) - 1:
                        return False
                elif index + 2 >= len(stripped):
                    return False
                else:
                    hex_part = stripped[index + 1:index + 3]
                    try:
                        int(hex_part, 16)
                    except ValueError:
                        return False
                    index += 3
                    continue
            index += 1
    return True


def escape_equals(text):
    "يرمّز علامات = فقط."
    return str(text or "").replace("=", "=3D")


def count_encoded(text):
    "عدد التسلسلات المرمزة."
    import re as _re
    return len(_re.findall(r"=[0-9A-F]{2}", str(text or ""))) - len(
        _re.findall(r"=\n", str(text or ""))
    )


__all__ = [
    "encode", "decode", "encode_bytes", "needs_encoding", "encode_char",
    "line_lengths", "is_valid", "escape_equals", "count_encoded",
]
