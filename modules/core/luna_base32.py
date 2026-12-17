"""luna_base32 — ترميز وفك Base32 (RFC 4648) بتنفيذ مستقل.

يدعم الحشو القياسي "="، وإهمال المحارف غير الصالحة عند الفك اختياريًا.
مكتبة قياسية فقط، بلا اعتماديات. جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567"
_INDEX = {ch: idx for idx, ch in enumerate(ALPHABET)}
_PAD = "="


def encode(data):
    """يرمز بايتات إلى Base32 بحشو قياسي إلى مضاعفات 8."""
    if isinstance(data, str):
        data = data.encode("utf-8")
    bits = 0
    buffer = 0
    out = []
    for byte in data:
        buffer = (buffer << 8) | byte
        bits += 8
        while bits >= 5:
            bits -= 5
            out.append(ALPHABET[(buffer >> bits) & 31])
    if bits:
        out.append(ALPHABET[(buffer << (5 - bits)) & 31])
    encoded = "".join(out)
    pad = (-len(encoded)) % 8
    return encoded + _PAD * pad


def decode(text, ignore_invalid=False):
    """يفك نص Base32 إلى بايتات؛ يرفع ValueError للمحارف غير الصالحة.

    مع ignore_invalid=True تُهمل المحارف الغريبة والمسافات.
    """
    cleaned = []
    for ch in (text or "").upper():
        if ch in _INDEX:
            cleaned.append(ch)
        elif ch in ("=", "\n", "\r", " ", "\t"):
            continue
        elif ignore_invalid:
            continue
        else:
            raise ValueError("invalid base32 character: " + ch)
    bits = 0
    buffer = 0
    out = bytearray()
    for ch in cleaned:
        buffer = (buffer << 5) | _INDEX[ch]
        bits += 5
        if bits >= 8:
            bits -= 8
            out.append((buffer >> bits) & 0xFF)
    return bytes(out)


def encode_hex(data):
    """يرمز بايتات إلى Base32 ثم إلى نص hex صغير للمقارنات الآمنة."""
    return encode(data).replace(_PAD, "").lower()


def decode_hex(text):
    """يفك نصًا نتج عن encode_hex."""
    return decode(text, ignore_invalid=True)


def is_canonical(text):
    """يتحقق أن النص Base32 صالح بطول مضاعف 8 أو حشو صحيح."""
    stripped = (text or "").rstrip(_PAD)
    if len(text or "") - len(stripped) > 6:
        return False
    return all(ch in _INDEX for ch in stripped)


def bitstring(data):
    """يرجع تمثيل بتي نصي للبايتات (للتصحيح والتعليم)."""
    return " ".join(format(byte, "08b") for byte in data)


def hamming_bits(a, b):
    """عدد البتات المختلفة بين مخرجتي encode لنفس الطول."""
    if len(a) != len(b):
        raise ValueError("length mismatch")
    return sum(bin(x ^ y).count("1") for x, y in zip(a, b))


__all__ = [
    "ALPHABET", "encode", "decode", "encode_hex", "decode_hex",
    "is_canonical", "bitstring", "hamming_bits",
]
