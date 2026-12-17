"""luna_ip_address — عناوين IPv4: تحويل وتحقق وشبكات CIDR.

بدون مكتبات خارجية؛ حسابات أعداد صحيحة فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def to_int(address):
    "يحوّل عنوان IPv4 إلى عدد صحيح."
    parts = str(address or "").split(".")
    if len(parts) != 4:
        raise ValueError("bad ipv4: " + str(address))
    value = 0
    for part in parts:
        if not part.isdigit():
            raise ValueError("bad octet: " + part)
        octet = int(part)
        if octet > 255:
            raise ValueError("octet out of range: " + part)
        value = (value << 8) | octet
    return value


def from_int(value):
    "يحوّل عددًا صحيحًا إلى عنوان IPv4."
    value = int(value)
    if value < 0 or value > 0xFFFFFFFF:
        raise ValueError("int out of ipv4 range")
    return ".".join(str((value >> shift) & 0xFF) for shift in (24, 16, 8, 0))


def is_valid(address):
    "هل العنوان صالح؟"
    try:
        to_int(address)
        return True
    except ValueError:
        return False


def is_private(address):
    "هل العنوان في نطاق خاص؟"
    value = to_int(address)
    ranges = (
        (0x0A000000, 0x0AFFFFFF),
        (0xAC100000, 0xAC1FFFFF),
        (0xC0A80000, 0xC0A8FFFF),
        (0x7F000000, 0x7FFFFFFF),
        (0x0A000000, 0x0AFFFFFF),
    )
    return any(lo <= value <= hi for lo, hi in ranges)


def is_loopback(address):
    "هل العنوان 127.x؟"
    return to_int(address) >> 24 == 127


def prefix_to_mask(prefix):
    "قناع شبكة من طول البادئة."
    prefix = int(prefix)
    if prefix < 0 or prefix > 32:
        raise ValueError("bad prefix: " + str(prefix))
    return from_int(0xFFFFFFFF << (32 - prefix) & 0xFFFFFFFF)


def mask_to_prefix(mask):
    "طول البادئة من قناع شبكة."
    value = to_int(mask)
    prefix = bin(value).count("1")
    if value | ((1 << (32 - prefix)) - 1) != 0xFFFFFFFF:
        raise ValueError("non-contiguous mask: " + str(mask))
    return prefix


def network_of(address, prefix):
    "عنوان الشبكة لعنوان وبادئة."
    value = to_int(address)
    prefix = int(prefix)
    if prefix < 0 or prefix > 32:
        raise ValueError("bad prefix")
    mask_value = 0xFFFFFFFF << (32 - prefix) & 0xFFFFFFFF
    return from_int(value & mask_value)


def broadcast_of(address, prefix):
    "عنوان البث."
    value = to_int(address)
    prefix = int(prefix)
    mask_value = 0xFFFFFFFF << (32 - prefix) & 0xFFFFFFFF
    return from_int((value & mask_value) | (~mask_value & 0xFFFFFFFF))


def hosts_count(prefix):
    "عدد المضيفين الصالحين في الشبكة."
    prefix = int(prefix)
    if prefix < 0 or prefix > 32:
        raise ValueError("bad prefix")
    if prefix >= 31:
        return 1 << (32 - prefix)
    return (1 << (32 - prefix)) - 2


def cidr_contains(cidr, address):
    "هل العنوان داخل شبكة CIDR مثل 10.0.0.0/8؟"
    base, sep, prefix_text = str(cidr or "").partition("/")
    if not sep:
        raise ValueError("cidr must include /prefix")
    prefix = int(prefix_text)
    network_value = to_int(network_of(base, prefix))
    return to_int(address) >> (32 - prefix) == network_value >> (32 - prefix)


def cidr_range(cidr):
    "أول وآخر عنوان في شبكة CIDR."
    base, sep, prefix_text = str(cidr or "").partition("/")
    if not sep:
        raise ValueError("cidr must include /prefix")
    prefix = int(prefix_text)
    return network_of(base, prefix), broadcast_of(base, prefix)


def iterate_cidr(cidr, limit=256):
    "يعيد أول عناوين الشبكة حتى حد أقصى."
    first, last = cidr_range(cidr)
    start = to_int(first)
    end = to_int(last)
    out = []
    for value in range(start, min(start + limit, end + 1)):
        out.append(from_int(value))
    return out


def reverse_ptr(address):
    "اسم PTR لعنوان."
    parts = str(address or "").split(".")
    if len(parts) != 4:
        raise ValueError("bad ipv4")
    return ".".join(reversed(parts)) + ".in-addr.arpa"


__all__ = [
    "to_int", "from_int", "is_valid", "is_private", "is_loopback",
    "prefix_to_mask", "mask_to_prefix", "network_of", "broadcast_of",
    "hosts_count", "cidr_contains", "cidr_range", "iterate_cidr",
    "reverse_ptr",
]
