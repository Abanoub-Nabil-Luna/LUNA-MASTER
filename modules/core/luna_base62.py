"""luna_base62 — ترميز وفك Base62 للأعداد الصحيحة والبايتات.

أبجدية مرتبة: أرقام ثم أحرف صغيرة ثم كبيرة (0-9a-zA-Z).
مكتبة قياسية فقط، بلا اعتماديات. جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
_INDEX = {ch: idx for idx, ch in enumerate(ALPHABET)}


def encode_int(value):
    """يرمز عددًا صحيحًا غير سالب إلى نص Base62؛ الصفر يرجع "0"."""
    if value < 0:
        raise ValueError("negative integers are not supported")
    if value == 0:
        return ALPHABET[0]
    digits = []
    base = len(ALPHABET)
    while value:
        value, rem = divmod(value, base)
        digits.append(ALPHABET[rem])
    return "".join(reversed(digits))


def decode_int(text):
    """يفك نص Base62 إلى عدد صحيح؛ يرفع خطأ لأي محرف خارج الأبجدية."""
    if not text:
        raise ValueError("empty input")
    value = 0
    base = len(ALPHABET)
    for ch in text:
        if ch not in _INDEX:
            raise ValueError("invalid base62 character: " + ch)
        value = value * base + _INDEX[ch]
    return value


def encode_bytes(data):
    """يرمز بايتات إلى نص Base62 برقم بطول ثابت (بادئة رقمية)."""
    if not data:
        return ALPHABET[0]
    value = int.from_bytes(data, "big")
    encoded = encode_int(value)
    # حرف أول من الأبجدية يمثل صفرًا؛ نستخدمه حارسًا للطول الأدنى
    return ALPHABET[0] + encoded


def decode_bytes(text):
    """يفك نصًا نتج عن encode_bytes إلى بايتات."""
    if not text:
        raise ValueError("empty input")
    if text[0] != ALPHABET[0]:
        raise ValueError("missing marker prefix")
    value = decode_int(text[1:])
    if value == 0:
        return b""
    length = (value.bit_length() + 7) // 8
    return value.to_bytes(length, "big")


def is_valid(text):
    """يتحقق أن النص كله محارف Base62 صالحة."""
    return bool(text) and all(ch in _INDEX for ch in text)


def encode_fixed(value, width):
    """يرمز عددًا بعرض ثابت (حشو بأصفار الأبجدية) مفيد للترتيب النصي."""
    encoded = encode_int(value)
    if len(encoded) > width:
        raise ValueError("value too large for width")
    return ALPHABET[0] * (width - len(encoded)) + encoded


def decode_fixed(text):
    """يفك عرضًا ثابتًا (يتجاهل أصفار البداية)."""
    stripped = text.lstrip(ALPHABET[0])
    if not stripped:
        return 0
    return decode_int(stripped)


def sequence_id(prefix, value):
    """يرجع معرفًا نصيًا مثل usr_2fX مع رقم base62."""
    return prefix + "_" + encode_int(value)


def parse_sequence_id(text):
    """يفك معرفًا بالصيغة prefix_number ويرجع (البادئة، العدد)."""
    if "_" not in text:
        raise ValueError("missing separator")
    prefix, _, body = text.partition("_")
    return prefix, decode_int(body)


__all__ = [
    "ALPHABET", "encode_int", "decode_int", "encode_bytes", "decode_bytes",
    "is_valid", "encode_fixed", "decode_fixed", "sequence_id", "parse_sequence_id",
]
