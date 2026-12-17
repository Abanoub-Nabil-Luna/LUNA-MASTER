"""luna_hex_decode — أدوات النص السداسي.

تحويل وبيانات خام. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

HEX_DIGITS = "0123456789abcdef"


def to_hex(data):
        "نص إلى سداسي صغير."
        raw = str(data).encode("utf-8")
        return "".join(format(byte, "02x") for byte in raw)


def from_hex(text):
        "سداسي إلى نص UTF-8."
        text = str(text).strip().replace(" ", "").lower()
        if len(text) % 2 != 0:
                raise ValueError("odd hex length")
        if any(ch not in HEX_DIGITS for ch in text):
                raise ValueError("invalid hex digit")
        raw = bytes(int(text[i:i + 2], 16) for i in range(0, len(text), 2))
        return raw.decode("utf-8")


def hex_to_bytes(text):
        "سداسي إلى قائمة بايتات."
        text = str(text).strip().replace(" ", "").lower()
        if len(text) % 2 != 0:
                raise ValueError("odd hex length")
        return [int(text[i:i + 2], 16) for i in range(0, len(text), 2)]


def bytes_to_hex(byte_list):
        "بايتات إلى سداسي."
        return "".join(format(int(b) & 0xFF, "02x") for b in byte_list)


def is_hex(text):
        "فحص سداسي صالح."
        text = str(text)
        return bool(text) and len(text) % 2 == 0 and all(ch in HEX_DIGITS for ch in text.lower())


def xor_hex(text_a, text_b):
        " XOR بين سلسلتي سداسي متساويتين."
        bytes_a = hex_to_bytes(text_a)
        bytes_b = hex_to_bytes(text_b)
        if len(bytes_a) != len(bytes_b):
                raise ValueError("length mismatch")
        return bytes_to_hex(a ^ b for a, b in zip(bytes_a, bytes_b))


def hex_dump(text, width=8):
        "عرض سداسي منظم."
        text = str(text)
        raw = text.encode("utf-8")
        lines = []
        for start in range(0, len(raw), int(width)):
                chunk = raw[start:start + width]
                hex_part = " ".join(format(b, "02x") for b in chunk)
                text_part = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
                lines.append(format(start, "04x") + "  " + hex_part.ljust(width * 3 - 1) + "  " + text_part)
        return "\n".join(lines)


__all__ = [
        "to_hex", "from_hex", "hex_to_bytes", "bytes_to_hex",
        "is_hex", "xor_hex", "hex_dump",
]
