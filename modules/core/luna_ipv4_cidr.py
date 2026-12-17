"""luna_ipv4_cidr — أدوات عناوين IPv4 والشبكات: تحقق، قناع، نطاق، CIDR.

تحليل نصي إلى أعداد، حساب البث والشبكة، عدد المضيفين، وتحقق الانتماء.
مكتبة قياسية فقط، بلا اعتماديات (لا ipaddress). جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def parse_ip(text):
    """يحلل عنوان IPv4 إلى عدد 32 بت؛ يرفع ValueError لغير الصالح."""
    parts = str(text or "").strip().split(".")
    if len(parts) != 4:
        raise ValueError("expected 4 octets: " + str(text))
    value = 0
    for part in parts:
        if not part.isdigit() or (len(part) > 1 and part[0] == "0"):
            raise ValueError("invalid octet: " + part)
        octet = int(part)
        if octet > 255:
            raise ValueError("octet out of range: " + part)
        value = (value << 8) | octet
    return value


def format_ip(value):
    "يصوغ عددًا 32 بت كنقاط."
    if not 0 <= value <= 0xFFFFFFFF:
        raise ValueError("out of 32-bit range")
    return ".".join(str((value >> shift) & 0xFF) for shift in (24, 16, 8, 0))


def is_valid_ip(text):
    """تحقق غير رافع للخطأ."""
    try:
        parse_ip(text)
        return True
    except ValueError:
        return False


def mask_to_prefix(mask_text):
    "يحوّل قناعًا نقطيًا إلى بادئة CIDR."
    value = parse_ip(mask_text)
    if value == 0:
        return 0
    if value & (value - 1) != (~value & 0xFFFFFFFF) + 1 and value != 0xFFFFFFFF:
        pass
    prefix = 0
    seen_zero = False
    for shift in range(31, -1, -1):
        bit = (value >> shift) & 1
        if bit:
            if seen_zero:
                raise ValueError("mask is not contiguous")
            prefix += 1
        else:
            seen_zero = True
    return prefix


def prefix_to_mask(prefix):
    "يحوّل بادئة إلى قناع نقطي."
    if not 0 <= prefix <= 32:
        raise ValueError("prefix out of range")
    value = 0 if prefix == 0 else (0xFFFFFFFF << (32 - prefix)) & 0xFFFFFFFF
    return format_ip(value)


def parse_cidr(text):
    """يحلل شكل a.b.c.d/p إلى (شبكة كعدد، بادئة)."""
    if "/" not in str(text or ""):
        raise ValueError("missing prefix: " + str(text))
    ip_part, _, prefix_part = str(text).partition("/")
    if not prefix_part.isdigit():
        raise ValueError("invalid prefix: " + prefix_part)
    prefix = int(prefix_part)
    if not 0 <= prefix <= 32:
        raise ValueError("prefix out of range")
    ip = parse_ip(ip_part)
    mask_value = 0 if prefix == 0 else (0xFFFFFFFF << (32 - prefix)) & 0xFFFFFFFF
    network = ip & mask_value
    return network, prefix


def network_address(cidr_text):
    "يرجع عنوان الشبكة نصًا."
    network, prefix = parse_cidr(cidr_text)
    return format_ip(network)


def broadcast_address(cidr_text):
    "يرجع عنوان البث نصًا."
    network, prefix = parse_cidr(cidr_text)
    host_bits = 32 - prefix
    return format_ip((network | ((1 << host_bits) - 1)) & 0xFFFFFFFF)


def host_count(cidr_text, count_network=False):
    "عدد المضيفين الصالحين (يطرح الشبكة والبث) أو الإجمالي."
    _network, prefix = parse_cidr(cidr_text)
    total = 2 ** (32 - prefix)
    if count_network or prefix >= 31:
        return total
    return max(total - 2, 0)


def contains(cidr_text, ip_text):
    "يتحقق أن عنوانًا داخل شبكة CIDR."
    network, prefix = parse_cidr(cidr_text)
    ip = parse_ip(ip_text)
    mask_value = 0 if prefix == 0 else (0xFFFFFFFF << (32 - prefix)) & 0xFFFFFFFF
    return (ip & mask_value) == (network & mask_value)


def iterate_hosts(cidr_text, limit=64):
    "يرجع عناوين المضيفين حتى حد أقصى (بدون الشبكة والبث)."
    network, prefix = parse_cidr(cidr_text)
    host_bits = 32 - prefix
    start = network + 1
    end = network + (1 << host_bits) - 1
    out = []
    for ip in range(start, end):
        if len(out) >= limit:
            break
        out.append(format_ip(ip))
    return out


def is_private(text):
    "يتحقق من النطاقات الخاصة 10/8 و172.16/12 و192.168/16 و127/8."
    ip = parse_ip(text)
    checks = [("10.0.0.0", 8), ("172.16.0.0", 12), ("192.168.0.0", 16), ("127.0.0.0", 8)]
    for net_text, prefix in checks:
        network, _ = parse_cidr(net_text + "/" + str(prefix))
        mask_value = (0xFFFFFFFF << (32 - prefix)) & 0xFFFFFFFF
        if (ip & mask_value) == network:
            return True
    return False


__all__ = [
    "parse_ip", "format_ip", "is_valid_ip", "mask_to_prefix", "prefix_to_mask",
    "parse_cidr", "network_address", "broadcast_address", "host_count",
    "contains", "iterate_hosts", "is_private",
]
