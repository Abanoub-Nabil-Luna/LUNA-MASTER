"""luna_varint — ترميز LEB128 للأعداد الصحيحة (varint بأسلوب protobuf).

يدعم الترميز والفك مع حد أقصى للقراءة ومنع الأعداد السالبة.
مكتبة قياسية فقط، بلا اعتماديات. جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

_CONT = 0x80
_MASK7 = 0x7F


def encode(value):
    """يرمز عددًا صحيحًا غير سالب إلى بايتات LEB128."""
    if value < 0:
        raise ValueError("negative values are not supported")
    out = bytearray()
    while True:
        byte = value & _MASK7
        value >>= 7
        if value:
            out.append(byte | _CONT)
        else:
            out.append(byte)
            break
    return bytes(out)


def decode(data, max_bytes=10):
    """يفك بايتات LEB128؛ يرجع (القيمة، عدد البايتات المستهلكة).

    يرفع ValueError عند بيانات ناقصة أو تجاوز الحد أو مساحة صفرية.
    """
    if not data:
        raise ValueError("empty input")
    value = 0
    shift = 0
    for idx, byte in enumerate(data):
        if idx >= max_bytes:
            raise ValueError("varint too long")
        value |= (byte & _MASK7) << shift
        if not byte & _CONT:
            return value, idx + 1
        shift += 7
    raise ValueError("truncated varint")


def encode_many(values):
    """يرمز سلسلة أعداد إلى سلسلة بايتات واحدة."""
    out = bytearray()
    for value in values:
        out.extend(encode(value))
    return bytes(out)


def decode_many(data, count=None):
    """يفك سلسلة varints؛ يرجع قائمة القيم.

    مع count يوقف عند العدد؛ وإلا حتى نفاد البيانات.
    """
    values = []
    offset = 0
    while offset < len(data):
        if count is not None and len(values) >= count:
            break
        value, used = decode(data[offset:])
        values.append(value)
        offset += used
    return values


def encode_signed(value):
    """يرمز عددًا صحيحًا بإشارة عبر zigzag ثم LEB128."""
    if value >= 0:
        return encode(value * 2)
    return encode(-value * 2 - 1)


def decode_signed(data):
    """يفك عددًا مُرمزًا بـ zigzag؛ يرجع (القيمة، المستهلك)."""
    raw, used = decode(data)
    if raw % 2 == 0:
        return raw // 2, used
    return -((raw + 1) // 2), used


def size_of(value):
    """عدد البايتات اللازمة لترميز قيمة."""
    return len(encode(value))


def encode_prefixed(value):
    """يرمز عددًا مع بادئة طول varint لقيم البايتات التابعة."""
    return encode(value)


__all__ = [
    "encode", "decode", "encode_many", "decode_many",
    "encode_signed", "decode_signed", "size_of", "encode_prefixed",
]
