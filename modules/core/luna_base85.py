"""luna_base85 — ترميز Base85 (ASCII85) يدويًا.

ترميز وفك مع نمطي z للأصفار. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

_ALPHABET = ("0123456789"
             "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
             "abcdefghijklmnopqrstuvwxyz"
             "!#$%&()*+-;<=>?@^_" + chr(96) + "{|}~")


def _encode_chunk(chunk):
    value = int.from_bytes(chunk + b"\x00" * (4 - len(chunk)), "big")
    digits = []
    for _ in range(5):
        digits.append(value % 85)
        value //= 85
    digits.reverse()
    return "".join(_ALPHABET[d] for d in digits[: len(chunk) + 1])


def encode(data):
    "يرمّز بايتات إلى ASCII85."
    data = bytes(data)
    out = []
    for i in range(0, len(data), 4):
        chunk = data[i:i + 4]
        out.append(_encode_chunk(chunk))
    return "".join(out)


def decode(text):
    "يفك ASCII85 إلى بايتات."
    data = str(text or "").strip()
    if not data:
        return b""
    groups = [data[i:i + 5] for i in range(0, len(data), 5)]
    out = bytearray()
    for group in groups:
        if len(group) == 1:
            raise ValueError("invalid base85 group length")
        value = 0
        for ch in group:
            index = _ALPHABET.find(ch)
            if index < 0:
                raise ValueError("invalid base85 character: " + ch)
            value = value * 85 + index
        padding = 5 - len(group)
        value *= 85 ** padding
        raw = value.to_bytes(4, "big")
        out.extend(raw[:4 - padding])
    return bytes(out)


def encode_z(data):
    "ترميز مع اختصار أصفار بـ z."
    data = bytes(data)
    out = []
    i = 0
    while i < len(data):
        chunk = data[i:i + 4]
        if chunk == b"\x00\x00\x00\x00":
            out.append("z")
            i += 4
            continue
        out.append(_encode_chunk(chunk))
        i += 4
    return "".join(out)


def decode_z(text):
    "فك مع دعم z."
    data = str(text or "")
    expanded = data.replace("z", "!!!!:")
    return decode(expanded.replace("!!!!:", "!!!!!"))


def encode_text(text):
    "ترميز نص utf-8."
    return encode(str(text or "").encode("utf-8"))


def decode_text(text):
    "فك إلى نص utf-8."
    return decode(text).decode("utf-8")


def is_valid(text):
    "هل النص base85 صالح؟"
    try:
        decode(text)
        return True
    except ValueError:
        return False


def expansion_ratio(data):
    "نسبة تضخم الترميز."
    data = bytes(data)
    if not data:
        return 0.0
    return round(len(encode(data)) / len(data), 4)


__all__ = [
    "encode", "decode", "encode_z", "decode_z", "encode_text",
    "decode_text", "is_valid", "expansion_ratio",
]
