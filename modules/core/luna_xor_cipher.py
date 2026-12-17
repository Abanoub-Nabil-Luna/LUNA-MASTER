"""luna_xor_cipher — شيفرة XOR متكررة المفتاح مع ترميز سداسي آمن.

تعليمية فقط؛ ليست تشفيرًا آمنًا. مكتبة قياسية فقط، بلا اعتماديات.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def _key_bytes(key):
    if isinstance(key, str):
        data = key.encode("utf-8")
    else:
        data = bytes(key)
    if not data:
        raise ValueError("empty key")
    return data


def xor_bytes(data, key):
    "يطبق XOR على بايتات بمفتاح متكرر."
    kb = _key_bytes(key)
    if isinstance(data, str):
        data = data.encode("utf-8")
    return bytes(b ^ kb[i % len(kb)] for i, b in enumerate(data))


def encrypt(text, key):
    "يشفر نصًا ويرجع بايتات."
    return xor_bytes(text, key)


def decrypt_bytes(cipher_bytes, key):
    "يفك بايتات مشفرة إلى بايتات."
    return xor_bytes(cipher_bytes, key)


def decrypt_text(cipher_bytes, key):
    "يفك إلى نص UTF-8."
    return decrypt_bytes(cipher_bytes, key).decode("utf-8")


def encrypt_hex(text, key):
    "يشفر ويرجع نصًا سداسيًا."
    return encrypt(text, key).hex()


def decrypt_hex(hex_text, key):
    "يفك نصًا سداسيًا إلى نص."
    raw = bytes.fromhex(str(hex_text or ""))
    return decrypt_bytes(raw, key).decode("utf-8")


def encrypt_base64ish(text, key):
    "يشفر ويرجع قائمة أعداد (لتخزين JSON بسهولة)."
    return list(encrypt(text, key))


def decrypt_base64ish(numbers, key):
    "يفك قائمة أعداد."
    return decrypt_bytes(bytes(int(n) % 256 for n in numbers), key).decode("utf-8")


def rolling_key_xor(text, key_fn):
    "XOR بمفتاح مولّد ديناميكيًا (دالة موضع->بايت)."
    if not callable(key_fn):
        raise ValueError("key_fn must be callable")
    data = str(text or "").encode("utf-8")
    return bytes(b ^ (key_fn(i) & 0xFF) for i, b in enumerate(data))


def xor_two_buffers(a, b):
    "XOR بين مخزنين بالطول الأقصر."
    if isinstance(a, str):
        a = a.encode("utf-8")
    if isinstance(b, str):
        b = b.encode("utf-8")
    n = min(len(a), len(b))
    return bytes(a[i] ^ b[i] for i in range(n))


__all__ = [
    "xor_bytes", "encrypt", "decrypt_bytes", "decrypt_text",
    "encrypt_hex", "decrypt_hex", "encrypt_base64ish",
    "decrypt_base64ish", "rolling_key_xor", "xor_two_buffers",
]
