"""luna_base64_lite — ترميز Base64 يدوي.

جدول قياسي بلا مكتبات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"

REVERSE = {char: index for index, char in enumerate(ALPHABET)}


def encode_base64(data):
        "يرمّز نص UTF-8 إلى Base64."
        raw = str(data).encode("utf-8")
        out = []
        for index in range(0, len(raw), 3):
                chunk = raw[index:index + 3]
                buffer = chunk[0] << 16
                if len(chunk) > 1:
                        buffer |= chunk[1] << 8
                if len(chunk) > 2:
                        buffer |= chunk[2]
                out.append(ALPHABET[(buffer >> 18) & 63])
                out.append(ALPHABET[(buffer >> 12) & 63])
                out.append(ALPHABET[(buffer >> 6) & 63] if len(chunk) > 1 else "=")
                out.append(ALPHABET[buffer & 63] if len(chunk) > 2 else "=")
        return "".join(out)


def decode_base64(text):
        "يفك Base64 إلى نص UTF-8."
        text = str(text).strip()
        if len(text) % 4 != 0:
                raise ValueError("invalid base64 length")
        out = bytearray()
        padding = 0
        clean = text
        while clean.endswith("="):
                padding += 1
                clean = clean[:-1]
        if padding > 2:
                raise ValueError("too much padding")
        for char in clean:
                if char not in REVERSE:
                        raise ValueError("invalid base64 character")
        buffer = 0
        bits = 0
        for char in clean:
                buffer = (buffer << 6) | REVERSE[char]
                bits += 6
                if bits >= 8:
                        bits -= 8
                        out.append((buffer >> bits) & 0xFF)
        try:
                return out.decode("utf-8")
        except UnicodeDecodeError as exc:
                raise ValueError("decoded bytes are not utf-8") from exc


def encode_base64_url(data):
        "ترميز آمن للروابط."
        standard = encode_base64(data)
        return standard.replace("+", "-").replace("/", "_").rstrip("=")


def is_base64(text):
        "فحص شكل Base64."
        text = str(text).strip()
        if not text or len(text) % 4 != 0:
                return False
        core = text.rstrip("=")
        if len(text) - len(core) > 2:
                return False
        return all(char in REVERSE for char in core)


__all__ = ["encode_base64", "decode_base64", "encode_base64_url", "is_base64"]
