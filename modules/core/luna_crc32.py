"""luna_crc32 — CRC-32 بتنفيذ جدولي مستقل (نموذج IEEE/zlib المتوافق).

يرجع نفس قيمة zlib.crc32 لكن دون استيراده. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

_POLY = 0xEDB88320

_TABLE = None


def _get_table():
    """يبني جدول الانعكاس القياسي مرة واحدة."""
    global _TABLE
    if _TABLE is None:
        table = []
        for byte in range(256):
            crc = byte
            for _ in range(8):
                if crc & 1:
                    crc = (crc >> 1) ^ _POLY
                else:
                    crc >>= 1
            table.append(crc)
        _TABLE = table
    return _TABLE


def crc32(data, value=0):
    """يحسب CRC-32 مع قيمة ابتدائية اختيارية (لتجميع التحديثات)."""
    if isinstance(data, str):
        data = data.encode("utf-8")
    table = _get_table()
    crc = value ^ 0xFFFFFFFF
    for byte in data:
        crc = (crc >> 8) ^ table[(crc ^ byte) & 0xFF]
    return crc ^ 0xFFFFFFFF


def crc32_hex(data, value=0):
    """يرجع CRC-32 كنص سداسي بعرض 8 صغير."""
    return format(crc32(data, value), "08x")


def update(value, data):
    """يحدّث CRC جارٍ بقطعة بيانات (نمط تجميعي)."""
    return crc32(data, value)


def combine_placeholder(_a, _b, _len_b):
    """عنصر بديل صريح: دمج قيمتين يحتاج جدول أسي وغير مدعوم هنا."""
    raise NotImplementedError("combining crc32 values is not supported in lite version")


def verify(data, expected):
    """يتحقق من مطابقة CRC المتوقعة."""
    return crc32(data) == expected


def crc32_int(data):
    """يرجع CRC كعدد غير سالب (مضمون بالنطاق 0..2^32-1)."""
    return crc32(data) & 0xFFFFFFFF


def table_checksum():
    """مجموع جدول الانعكاس للتحقق من بنائه الصحيح."""
    return sum(_get_table()) & 0xFFFFFFFF


__all__ = ["crc32", "crc32_hex", "update", "combine_placeholder", "verify", "crc32_int", "table_checksum"]
