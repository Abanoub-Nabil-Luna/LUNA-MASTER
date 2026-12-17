"""luna_zodiac_sign — الأبراج الفلكية الغربية.

حسب تاريخ الميلاد. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

SIGNS = [
    (1, 20, "الجدي"),
    (2, 19, "الدلو"),
    (3, 21, "الحوت"),
    (4, 20, "الحمل"),
    (5, 21, "الثور"),
    (6, 21, "الجوزاء"),
    (7, 23, "السرطان"),
    (8, 23, "الأسد"),
    (9, 23, "العذراء"),
    (10, 23, "الميزان"),
    (11, 22, "العقرب"),
    (12, 22, "القوس"),
    (12, 32, "الجدي"),
]


def zodiac_sign(month, day):
    "برج التاريخ الميلادي."
    month = int(month)
    day = int(day)
    if not (1 <= month <= 12):
        raise ValueError("month must be 1..12")
    if not (1 <= day <= 31):
        raise ValueError("day must be 1..31")
    for boundary_month, boundary_day, name in SIGNS:
        if (month, day) < (boundary_month, boundary_day):
            return name
    return "الجدي"


def element_of(sign):
    "عنصر البرج."
    fire = {"الحمل", "الأسد", "القوس"}
    earth = {"الثور", "العذراء", "الجدي"}
    air = {"الجوزاء", "الميزان", "الدلو"}
    water = {"السرطان", "العقرب", "الحوت"}
    if sign in fire:
        return "نار"
    if sign in earth:
        return "تراب"
    if sign in air:
        return "هواء"
    if sign in water:
        return "ماء"
    raise ValueError("unknown sign")


def ruling_planet(sign):
    "الكوكب الحاكم (مبسط)."
    planets = {
        "الحمل": "المريخ",
        "الثور": "الزهرة",
        "الجوزاء": "عطارد",
        "السرطان": "القمر",
        "الأسد": "الشمس",
        "العذراء": "عطارد",
        "الميزان": "الزهرة",
        "العقرب": "بلوتو",
        "القوس": "المشتري",
        "الجدي": "زحل",
        "الدلو": "أورانوس",
        "الحوت": "نبتون",
    }
    if sign not in planets:
        raise ValueError("unknown sign")
    return planets[sign]


def zodiac_date_range(sign):
    "نطاق تواريخ البرج تقريبًا."
    ranges = {
        "الحمل": "21/3 - 20/4",
        "الثور": "21/4 - 21/5",
        "الجوزاء": "22/5 - 21/6",
        "السرطان": "22/6 - 23/7",
        "الأسد": "24/7 - 23/8",
        "العذراء": "24/8 - 23/9",
        "الميزان": "24/9 - 23/10",
        "العقرب": "24/10 - 22/11",
        "القوس": "23/11 - 22/12",
        "الجدي": "23/12 - 20/1",
        "الدلو": "21/1 - 19/2",
        "الحوت": "20/2 - 20/3",
    }
    if sign not in ranges:
        raise ValueError("unknown sign")
    return ranges[sign]


__all__ = ["zodiac_sign", "element_of", "ruling_planet", "zodiac_date_range"]
