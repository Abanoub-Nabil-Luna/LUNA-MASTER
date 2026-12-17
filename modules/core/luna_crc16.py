"""luna_crc16 — حساب CRC-16 بعدة نماذج شائعة (CCITT, MODBUS, XMODEM).

تنفيذ جدولي بمكتبة قياسية فقط، بلا اعتماديات. جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def _build_table(poly, reflect):
    """يبني جدول 256 مدخلًا لنموذج معين."""
    table = []
    for byte in range(256):
        if reflect:
            crc = byte
            for _ in range(8):
                if crc & 1:
                    crc = (crc >> 1) ^ poly
                else:
                    crc >>= 1
        else:
            crc = byte << 8
            for _ in range(8):
                if crc & 0x8000:
                    crc = ((crc << 1) ^ poly) & 0xFFFF
                else:
                    crc = (crc << 1) & 0xFFFF
        table.append(crc)
    return table


_MODELS = {
    "ccitt-false": {"poly": 0x1021, "init": 0xFFFF, "refin": False, "refout": False, "xorout": 0x0000},
    "xmodem": {"poly": 0x1021, "init": 0x0000, "refin": False, "refout": False, "xorout": 0x0000},
    "modbus": {"poly": 0x8005, "init": 0xFFFF, "refin": True, "refout": True, "xorout": 0x0000},
    "ibm": {"poly": 0x8005, "init": 0x0000, "refin": True, "refout": True, "xorout": 0x0000},
    "kermit": {"poly": 0x1021, "init": 0x0000, "refin": True, "refout": True, "xorout": 0x0000},
}

_TABLES = {}


def _table_for(model):
    if model not in _TABLES:
        spec = _MODELS[model]
        _TABLES[model] = _build_table(spec["poly"], spec["refin"])
    return _TABLES[model]


def _reflect16(value):
    """يعكس 16 بتًا."""
    result = 0
    for _ in range(16):
        result = (result << 1) | (value & 1)
        value >>= 1
    return result


def crc16(data, model="modbus"):
    """يحسب CRC-16 لنص أو بايتات وفق نموذج مسمّى."""
    if model not in _MODELS:
        raise ValueError("unknown model: " + model)
    if isinstance(data, str):
        data = data.encode("utf-8")
    spec = _MODELS[model]
    table = _table_for(model)
    crc = spec["init"]
    for byte in data:
        if spec["refin"]:
            crc = (crc >> 8) ^ table[(crc ^ byte) & 0xFF]
        else:
            crc = ((crc << 8) & 0xFFFF) ^ table[((crc >> 8) ^ byte) & 0xFF]
    if spec["refin"] != spec["refout"]:
        crc = _reflect16(crc)
    return crc ^ spec["xorout"]


def crc16_hex(data, model="modbus"):
    """يرجع CRC كنص سداسي عشري بعرض 4."""
    return format(crc16(data, model), "04x")


def models():
    """يرجع أسماء النماذج المدعومة."""
    return sorted(_MODELS)


def verify(data, expected, model="modbus"):
    """يتحقق أن CRC للبيانات يساوي القيمة المتوقعة."""
    return crc16(data, model) == expected


def crc16_bytes(data, model="modbus"):
    """يرجع CRC كمقعتي بايتات (الأعلى ثم الأدنى)."""
    value = crc16(data, model)
    return bytes([(value >> 8) & 0xFF, value & 0xFF])


__all__ = ["crc16", "crc16_hex", "models", "verify", "crc16_bytes"]
