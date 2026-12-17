"""luna_adler32 — خوارزمية Adler-32 بتنفيذ مستقل (متوافقة مع zlib.adler32).

مع تحديث تجميعي قطعة بقطعة وحد للكتلة الافتراضي. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

_MOD = 65521


def adler32(data, value=1):
    """يحسب Adler-32 بقيمة ابتدائية اختيارية (افتراضي 1)."""
    if isinstance(data, str):
        data = data.encode("utf-8")
    a = value & 0xFFFF
    b = (value >> 16) & 0xFFFF
    for byte in data:
        a = (a + byte) % _MOD
        b = (b + a) % _MOD
    return ((b << 16) | a) & 0xFFFFFFFF


def update(value, data):
    """يحدّث قيمة جارية بقطعة بيانات."""
    return adler32(data, value)


def adler32_hex(data):
    """يرجع النتيجة كنص سداسي بعرض 8 صغير."""
    return format(adler32(data), "08x")


def rolling_parts(data):
    """يرجع (a, b) الداخليتين بعد المعالجة — مفيد للتصحيح."""
    raw = adler32(data)
    return raw & 0xFFFF, (raw >> 16) & 0xFFFF


def verify(data, expected):
    """يتحقق من مطابقة القيمة المتوقعة."""
    return adler32(data) == expected


def block_update(value, data, block_size=4096):
    """يحدّث على كتل محددة الحجم مع إرجاع القيمة النهائية."""
    if block_size <= 0:
        raise ValueError("block_size must be positive")
    result = value
    for start in range(0, len(data), block_size):
        result = update(result, data[start:start + block_size])
    return result


def checksum_strength(data):
    """يرجع تقديرًا مبسطًا: عدد البايتات التي يغطيها الاختبار قبل تجاوز b."""
    a, b = rolling_parts(data)
    return (a, b)


__all__ = ["adler32", "update", "adler32_hex", "rolling_parts", "verify", "block_update", "checksum_strength"]
