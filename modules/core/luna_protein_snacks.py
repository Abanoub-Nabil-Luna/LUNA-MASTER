"""luna_protein_snacks — سناكات البروتين.

أفضل السناكات البروتينية. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

SNACKS = {
    "greek_yogurt": {"protein": 15, "calories": 100},
    "boiled_eggs": {"protein": 12, "calories": 140},
    "cottage_cheese": {"protein": 14, "calories": 110},
    "beef_jerky": {"protein": 10, "calories": 80},
    "protein_shake": {"protein": 25, "calories": 130},
    "edamame": {"protein": 11, "calories": 120},
}


def protein_ratio(snack):
        "بروتين لكل 100 سعرات."
        if snack not in SNACKS:
                raise KeyError("unknown snack")
        info = SNACKS[snack]
        if info["calories"] <= 0:
                raise ValueError("zero calories")
        return round(info["protein"] / info["calories"] * 100, 1)


def best_snack():
        "أعلى سناك بروتينًا."
        return max(SNACKS.items(), key=lambda pair: pair[1]["protein"])[0]


def daily_snack_calories(picks):
        "سعرات سناكات اليوم."
        return sum(SNACKS[pick]["calories"] for pick in picks)


def protein_gap(target_protein, picks):
        "البروتين الناقص بعد السناكات."
        target_protein = float(target_protein)
        if target_protein < 0:
                raise ValueError("negative target")
        total = sum(SNACKS[pick]["protein"] for pick in picks)
        return round(max(target_protein - total, 0.0), 1)


def ranking_by_efficiency():
        "ترتيب بكفاءة البروتين."
        scored = [(name, protein_ratio(name)) for name in SNACKS]
        scored.sort(key=lambda pair: (-pair[1], pair[0]))
        return scored


__all__ = [
    "SNACKS", "protein_ratio", "best_snack",
    "daily_snack_calories", "protein_gap", "ranking_by_efficiency",
]
