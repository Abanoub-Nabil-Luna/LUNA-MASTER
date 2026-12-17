"""luna_hexdump — عرض سداسي تفصيلي بأسلوب hexdump.

تنسيقات متعددة وتحليل عكسي. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import re as _re

_PRINTABLE = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 !\"#$%&'()*+,-./:;<=>?@[\\]^_" + chr(96) + "{|}~")


def dump(data, width=16, base_address=0):
    "عرض سداسي كامل."
    width = int(width)
    if width < 1 or width > 64:
        raise ValueError("width must be 1..64")
    data = bytes(data)
    out = []
    for offset in range(0, len(data), width):
        chunk = data[offset:offset + width]
        hex_part = " ".join("{:02X}".format(b) for b in chunk)
        padded = hex_part.ljust(width * 3 - 1)
        ascii_part = "".join(chr(b) if b in _PRINTABLE else "." for b in chunk)
        out.append("{:08X}  {}  |{}|".format(base_address + offset, padded, ascii_part))
    if not out:
        out.append("{:08X}".format(base_address))
    return "\n".join(out)


def dump_compact(data, width=32):
    "عرض سداسي بلا ASCII."
    width = int(width)
    if width < 1:
        raise ValueError("width must be >= 1")
    data = bytes(data)
    out = []
    for offset in range(0, len(data), width):
        chunk = data[offset:offset + width]
        out.append(" ".join("{:02X}".format(b) for b in chunk))
    return "\n".join(out)


def parse_dump(text):
    "يحلل مخرجات dump إلى بايتات."
    hex_chars = _re.findall(r"\b[0-9A-Fa-f]{2}\b", str(text or ""))
    try:
        return bytes(int(h, 16) for h in hex_chars)
    except ValueError:
        raise ValueError("invalid hex dump")


def ascii_column(data, width=16):
    "عمود ASCII فقط."
    data = bytes(data)
    width = int(width)
    out = []
    for offset in range(0, len(data), width):
        chunk = data[offset:offset + width]
        out.append("".join(chr(b) if b in _PRINTABLE else "." for b in chunk))
    return out


def hex_preview(data, limit=8, suffix="..."):
    "معاينة أول بايتات."
    limit = int(limit)
    if limit < 0:
        raise ValueError("limit must be >= 0")
    data = bytes(data)
    chunk = data[:limit]
    text = " ".join("{:02X}".format(b) for b in chunk)
    return text + (suffix if len(data) > limit else "")


def checksum_like(data):
    "مجموع بايتات بسيط (فحص سريع)."
    return sum(bytes(data)) & 0xFFFFFFFF


def diff_bytes(a, b):
    "عدد مواضع الاختلاف حتى طول الأقصر + فروق الأطوال."
    a, b = bytes(a), bytes(b)
    differing = sum(1 for x, y in zip(a, b) if x != y)
    return {"positions": differing, "length_diff": abs(len(a) - len(b))}


def to_hex(data, sep=""):
    "سلسلة سداسية صغيرة."
    return sep.join("{:02x}".format(b) for b in bytes(data))


def from_hex(text):
    "بايتات من سلسلة سداسية."
    clean = _re.sub(r"[^0-9a-fA-F]", "", str(text or ""))
    if len(clean) % 2 != 0:
        raise ValueError("hex length must be even")
    return bytes.fromhex(clean)


__all__ = [
    "dump", "dump_compact", "parse_dump", "ascii_column", "hex_preview",
    "checksum_like", "diff_bytes", "to_hex", "from_hex",
]
