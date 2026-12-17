"""luna_mac_address — تحليل وتنسيق عناوين MAC بأنماطها الشائعة.

تطبيع ( ":" أو "-" أو نقاط Cisco )، تحقق، OUI، وعناوين خاصة.
مكتبة قياسية فقط، بلا اعتماديات. جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def normalize(text):
    """يطبّع عنوان MAC إلى صيغة aa:bb:cc:dd:ee:ff صغيرة."""
    cleaned = "".join(ch for ch in str(text or "") if ch.isalnum())
    if len(cleaned) != 12 or any(ch not in "0123456789abcdefABCDEF" for ch in cleaned):
        raise ValueError("invalid mac address: " + str(text))
    return ":".join(cleaned[i:i + 2].lower() for i in range(0, 12, 2))


def is_valid(text):
    """تحقق غير رافع للخطأ بأي صيغة شائعة."""
    try:
        normalize(text)
        return True
    except ValueError:
        return False


def to_colon(text):
    "صيغة نقطتين: aa:bb:cc:dd:ee:ff."
    return normalize(text)


def to_dash(text):
    "صيغة شرطة: aa-bb-cc-dd-ee-ff."
    return normalize(text).replace(":", "-")


def to_dot(text):
    "صيغة Cisco: aabb.ccdd.eeff."
    hexed = normalize(text).replace(":", "")
    return ".".join(hexed[i:i + 4] for i in range(0, 12, 4))


def to_bare(text, upper=False):
    "صيغة مجردة 12 محرفًا."
    hexed = normalize(text).replace(":", "")
    return hexed.upper() if upper else hexed


def to_int(text):
    "يحوّل العنوان إلى عدد صحيح 48 بت."
    return int(to_bare(text), 16)


def from_int(value):
    "يبني عنوان MAC من عدد صحيح 48 بت."
    if not 0 <= value <= 0xFFFFFFFFFFFF:
        raise ValueError("out of 48-bit range")
    hexed = format(value, "012x")
    return ":".join(hexed[i:i + 2] for i in range(0, 12, 2))


def oui(text, sep=":"):
    "يرجع أول 3 بايتات (معرف المنشئ)."
    hexed = to_bare(text)
    return sep.join([hexed[0:2], hexed[2:4], hexed[4:6]])


def nic(text):
    "يرجع آخر 3 بايتات (معرف البطاقة)."
    hexed = to_bare(text)
    return ":".join([hexed[6:8], hexed[8:10], hexed[10:12]])


def is_multicast(text):
    "البث المتعدد إذا كان البت الأدنى من أول بايت 1."
    first = int(to_bare(text)[:2], 16)
    return bool(first & 1)


def is_unicast(text):
    "أحادي البث = ليس متعددًا."
    return not is_multicast(text)


def is_locally_administered(text):
    "عنوان محلي الإدارة إذا كان البت الثاني من أول بايت 1."
    first = int(to_bare(text)[:2], 16)
    return bool(first & 2)


def is_broadcast(text):
    "عنوان البث العام ff:ff:ff:ff:ff:ff."
    return to_bare(text).lower() == "ffffffffffff"


def next_mac(text, step=1):
    "يرجع العنوان التالي بعد زيادة عددية محددة."
    return from_int((to_int(text) + step) & 0xFFFFFFFFFFFF)


__all__ = [
    "normalize", "is_valid", "to_colon", "to_dash", "to_dot", "to_bare",
    "to_int", "from_int", "oui", "nic", "is_multicast", "is_unicast",
    "is_locally_administered", "is_broadcast", "next_mac",
]
