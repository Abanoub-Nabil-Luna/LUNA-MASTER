"""luna_potassium_sources — مصادر البوتاسيوم.

بوتاسيوم الطعام وضغط الدم. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

K_MG_PER_100 = {
    "banana": 358.0,
    "potato": 421.0,
    "avocado": 485.0,
    "spinach": 558.0,
    "beans": 405.0,
    "yogurt": 141.0,
}

DAILY_TARGET = 3500.0


def potassium_mg(food, grams):
        "ملليغرام بوتاسيوم لكمية طعام."
        if food not in K_MG_PER_100:
                raise KeyError("unknown food")
        grams = float(grams)
        if grams < 0:
                raise ValueError("negative grams")
        return round(K_MG_PER_100[food] * grams / 100, 1)


def progress(total_mg):
        "نسبة التقدم نحو الهدف اليومي."
        total_mg = float(total_mg)
        if total_mg < 0:
                raise ValueError("negative value")
        return int(round(min(total_mg / DAILY_TARGET * 100, 100.0)))


def top_food(entries):
        "الطعام الأعلى بوتاسيومًا في القائمة أو None."
        if not entries:
                return None
        scored = [(food, potassium_mg(food, grams)) for food, grams in entries]
        return max(scored, key=lambda pair: pair[1])[0]


def banana_equivalent(total_mg):
        "كم موزة (118 جم) تكافئ الكمية."
        total_mg = float(total_mg)
        if total_mg < 0:
                raise ValueError("negative value")
        per_banana = potassium_mg("banana", 118)
        return round(total_mg / per_banana, 2)


def blood_pressure_note(total_mg):
        "ملاحظة مبسطة عن الضغط."
        total_mg = float(total_mg)
        if total_mg < 0:
                raise ValueError("negative value")
        if total_mg >= DAILY_TARGET:
            return "supportive"
        if total_mg >= DAILY_TARGET * 0.6:
            return "moderate"
        return "low"


__all__ = [
    "K_MG_PER_100", "DAILY_TARGET", "potassium_mg",
    "progress", "top_food", "banana_equivalent", "blood_pressure_note",
]
