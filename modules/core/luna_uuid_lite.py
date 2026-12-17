"""luna_uuid_lite — معرفات فريدة: UUID4/5 مبسطة وULID مصغر.

توليد، تحقق، وطوابع زمنية قابلة للترتيب. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import hashlib as _hashlib
import secrets as _secrets
import time as _time

_B32 = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"


def uuid4():
    "معرف عشوائي بصيغة UUID قياسية."
    raw = bytearray(_secrets.token_bytes(16))
    raw[6] = (raw[6] & 0x0F) | 0x40
    raw[8] = (raw[8] & 0x3F) | 0x80
    h = raw.hex()
    return "-".join([h[0:8], h[8:12], h[12:16], h[16:20], h[20:32]])


def uuid5(name, namespace="6ba7b810-9dad-11d1-80b4-00c04fd430c8"):
    "معرف مشتق من اسم (SHA-1)."
    ns = str(namespace).replace("-", "")
    digest = _hashlib.sha1(bytes.fromhex(ns) + str(name).encode("utf-8")).digest()
    raw = bytearray(digest[:16])
    raw[6] = (raw[6] & 0x0F) | 0x50
    raw[8] = (raw[8] & 0x3F) | 0x80
    h = raw.hex()
    return "-".join([h[0:8], h[8:12], h[12:16], h[16:20], h[20:32]])


def is_uuid(value, version=None):
    "تحقق صيغة UUID ونسخة اختيارية."
    data = str(value or "").lower()
    parts = data.split("-")
    if len(parts) != 5 or [len(p) for p in parts] != [8, 4, 4, 4, 12]:
        return False
    try:
        raw = bytes.fromhex("".join(parts))
    except ValueError:
        return False
    if version is None:
        return True
    return ((raw[6] >> 4) == version)


def ulid(now_ms=None):
    "معرف ULID: 10 محارف زمن + 16 عشوائية."
    if now_ms is None:
        now_ms = int(_time.time() * 1000)
    if now_ms < 0 or now_ms >= 2 ** 80:
        raise ValueError("timestamp out of range")
    time_part = _encode_base32(now_ms, 10)
    random_part = "".join(_B32[b % 32] for b in _secrets.token_bytes(16))
    return time_part + random_part


def _encode_base32(value, length):
    out = []
    for i in range(length - 1, -1, -1):
        out.append(_B32[(value >> (5 * i)) & 31])
    return "".join(out)


def ulid_timestamp(ulid_value):
    "يستخرج الطابع الزمني (مللي ثانية) من ULID."
    data = str(ulid_value or "")
    if len(data) != 26 or not set(data) <= set(_B32):
        raise ValueError("invalid ULID")
    value = 0
    for ch in data[:10]:
        value = (value << 5) | _B32.index(ch)
    return value


def ulid_monotonic_check(a, b):
    "هل ULID الأول أقدم زمنيًا؟"
    return ulid_timestamp(a) < ulid_timestamp(b)


def short_id(length=12, alphabet=None):
    "معرف نصي قصير عشوائي."
    length = int(length)
    if length < 1:
        raise ValueError("length must be >= 1")
    chars = alphabet or (_B32 + "acdefghijklmnopqrstuvwxyz")
    return "".join(_secrets.choice(chars) for _ in range(length))


def parse_uuid_parts(value):
    "أجزاء UUID: (نسخة، متغير)."
    data = str(value or "").lower()
    if not is_uuid(data):
        raise ValueError("not a UUID")
    raw = bytes.fromhex(data.replace("-", ""))
    version = raw[6] >> 4
    variant = raw[8] >> 6
    return {"version": version, "variant": variant, "hex": data.replace("-", "")}


__all__ = [
    "uuid4", "uuid5", "is_uuid", "ulid", "ulid_timestamp",
    "ulid_monotonic_check", "short_id", "parse_uuid_parts",
]
