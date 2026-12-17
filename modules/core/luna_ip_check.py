"""luna_ip_check — فحص عناوين IP.

تحقق IPv4 وتحويلاتها. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def is_valid_ipv4(text):
        "هل العنوان IPv4 صالحًا؟"
        parts = str(text).split(".")
        if len(parts) != 4:
                return False
        for part in parts:
                if not part.isdigit():
                        return False
                if len(part) > 1 and part[0] == "0":
                        return False
                value = int(part)
                if value > 255:
                        return False
        return True


def ipv4_to_int(text):
        "يحوّل IPv4 إلى عدد 32 بت."
        if not is_valid_ipv4(text):
                raise ValueError("invalid IPv4: " + str(text))
        total = 0
        for part in str(text).split("."):
                total = (total << 8) | int(part)
        return total


def int_to_ipv4(value):
        "يحوّل عددًا إلى IPv4."
        value = int(value)
        if value < 0 or value > 0xFFFFFFFF:
                raise ValueError("out of 32-bit range")
        parts = []
        for shift in (24, 16, 8, 0):
                parts.append(str((value >> shift) & 0xFF))
        return ".".join(parts)


def is_private_ipv4(text):
        "هل العنوان في النطاقات الخاصة؟"
        if not is_valid_ipv4(text):
                return False
        first, second = (int(p) for p in str(text).split(".")[:2])
        if first == 10:
                return True
        if first == 172 and 16 <= second <= 31:
                return True
        if first == 192 and second == 168:
                return True
        if first == 127:
                return True
        return False


def subnet_mask_to_prefix(mask):
        "يحوّل قناع شبكة إلى طول بادئة."
        if not is_valid_ipv4(mask):
                raise ValueError("invalid mask")
        value = ipv4_to_int(mask)
        bits = bin(value).count("1")
        if value & ((1 << (32 - bits)) - 1) != 0:
                raise ValueError("mask is not contiguous")
        return bits


__all__ = [
        "is_valid_ipv4", "ipv4_to_int", "int_to_ipv4",
        "is_private_ipv4", "subnet_mask_to_prefix",
]
