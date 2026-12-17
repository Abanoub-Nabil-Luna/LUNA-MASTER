"""luna_uuid_lite — مولدات معرفات فريدة.

معرفات نصية بلا اعتماديات. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import random
import time

ALPHABET = "0123456789abcdefghijklmnopqrstuvwxyz"


def uuid_lite(length=12):
    "معرف عشوائي قصير."
    length = int(length)
    if length <= 0:
        raise ValueError("length must be positive")
    return "".join(random.choice(ALPHABET) for _ in range(length))


def uuid_with_prefix(prefix, length=8):
    "معرف بادئة مثل usr_ab12cd34."
    prefix = str(prefix)
    if not prefix:
        raise ValueError("prefix must be non-empty")
    return prefix + "_" + uuid_lite(length)


def sortable_id():
    "معرف مرتب زمنيًا ثم عشوائي."
    stamp = format(int(time.time() * 1000), "x")
    return stamp + uuid_lite(6)


def batch_ids(count, length=12):
    "دفعة معرفات مضمونة التفرد."
    count = int(count)
    if count <= 0:
        raise ValueError("count must be positive")
    out = set()
    while len(out) < count:
        out.add(uuid_lite(length))
    return sorted(out)


def short_code(length=6, groups=0):
    "كود قصير مقروء مثل AB3-9KZ."
    length = int(length)
    if length <= 0:
        raise ValueError("length must be positive")
    code = "".join(random.choice(ALPHABET[10:].upper()) for _ in range(length))
    if int(groups) > 0:
        parts = [code[index:index + 3] for index in range(0, len(code), 3)]
        return "-".join(parts)
    return code


def is_valid_lite_id(text, length=12):
    "فحص صيغة المعرف."
    text = str(text)
    if len(text) != int(length):
        return False
    return all(char in ALPHABET for char in text)


def entropy_bits(length):
    "عدد بتات العشوائية التقريبية."
    length = int(length)
    if length <= 0:
        raise ValueError("length must be positive")
    import math
    return round(length * math.log2(len(ALPHABET)), 1)


__all__ = [
    "uuid_lite", "uuid_with_prefix", "sortable_id", "batch_ids",
    "short_code", "is_valid_lite_id", "entropy_bits",
]
