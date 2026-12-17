"""luna_ordinal_suffix — لواحق الأعداد الترتيبية.

إنجليزي وعربي مبسط. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations


def english_ordinal(value):
    "لواحق إنجليزية: 1st 2nd 3rd."
    value = int(value)
    if value < 0:
        raise ValueError("negative ordinals unsupported")
    if 11 <= value % 100 <= 13:
        suffix = "th"
    else:
        last = value % 10
        if last == 1:
            suffix = "st"
        elif last == 2:
            suffix = "nd"
        elif last == 3:
            suffix = "rd"
        else:
            suffix = "th"
    return str(value) + suffix


def arabic_ordinal_masculine(value):
    "ترتيبي عربي مذكر مبسط حتى عشرة."
    words = {
        1: "الأول",
        2: "الثاني",
        3: "الثالث",
        4: "الرابع",
        5: "الخامس",
        6: "السادس",
        7: "السابع",
        8: "الثامن",
        9: "التاسع",
        10: "العاشر",
    }
    value = int(value)
    if value not in words:
        raise ValueError("unsupported arabic ordinal")
    return words[value]


def arabic_ordinal_feminine(value):
    "ترتيبي عربي مؤنث مبسط حتى عشرة."
    words = {
        1: "الأولى",
        2: "الثانية",
        3: "الثالثة",
        4: "الرابعة",
        5: "الخامسة",
        6: "السادسة",
        7: "السابعة",
        8: "الثامنة",
        9: "التاسعة",
        10: "العاشرة",
    }
    value = int(value)
    if value not in words:
        raise ValueError("unsupported arabic ordinal")
    return words[value]


def position_label(value, total=None):
    "ملصق موضع مثل 3/10 أو 3 فقط."
    value = int(value)
    if value <= 0:
        raise ValueError("position must be positive")
    if total is None:
        return str(value)
    total = int(total)
    if total <= 0:
        raise ValueError("total must be positive")
    if value > total:
        raise ValueError("position exceeds total")
    return str(value) + "/" + str(total)


def rank_changes(previous, current):
    "اتجاه تغير الترتيب: up down same."
    previous = int(previous)
    current = int(current)
    if previous <= 0 or current <= 0:
        raise ValueError("ranks must be positive")
    if current < previous:
        return "up"
    if current > previous:
        return "down"
    return "same"


def podium_label(value):
    "ملصق منصة التتويج."
    labels = {1: "ذهبية", 2: "فضية", 3: "برونزية"}
    value = int(value)
    if value not in labels:
        return "لا مركز"
    return labels[value]


__all__ = [
    "english_ordinal", "arabic_ordinal_masculine",
    "arabic_ordinal_feminine", "position_label", "rank_changes",
    "podium_label",
]
