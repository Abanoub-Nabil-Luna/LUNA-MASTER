"""luna_dice_roller — نردينات وقذف نردات احتمالي ببذرة.

نردات قياسية ومركبة مع إحصاء نتائج. مكتبة قياسية فقط.
جزء من دفعة w6 في LUNA.
"""
from __future__ import annotations

import random as _random


def roll_dice(sides=6, count=1, rng=None, seed=None):
    "يقذف نردات ويرجع قائمة نتائج."
    sides = int(sides)
    count = int(count)
    if sides < 2:
        raise ValueError("sides must be >= 2")
    if count < 1 or count > 100:
        raise ValueError("count must be 1..100")
    generator = rng or (_random.Random(seed) if seed is not None else _random)
    return [generator.randint(1, sides) for _ in range(count)]


def roll_sum(sides=6, count=1, seed=None):
    "مجموع قذفة."
    return sum(roll_dice(sides, count, seed=seed))


def roll_expression(expression, seed=None):
    "يقيّد صيغة نرد مثل 2d6+3 أو d20."
    import re as _re
    data = str(expression or "").strip().lower().replace(" ", "")
    match = _re.fullmatch(r"(\d*)d(\d+)([+-]\d+)?", data)
    if not match:
        raise ValueError("invalid dice expression: " + data)
    count = int(match.group(1) or 1)
    sides = int(match.group(2))
    modifier = int(match.group(3) or 0)
    if count > 100:
        raise ValueError("too many dice")
    rolls = roll_dice(sides, count, seed=seed)
    return {
        "rolls": rolls,
        "modifier": modifier,
        "total": sum(rolls) + modifier,
    }


def d20(style="plain", seed=None):
    "قذفة d20 بأنماط: plain/advantage/disadvantage."
    if style == "plain":
        return roll_dice(20, 1, seed=seed)[0]
    if style == "advantage":
        return max(roll_dice(20, 2, seed=seed))
    if style == "disadvantage":
        return min(roll_dice(20, 2, seed=seed))
    raise ValueError("unknown style: " + str(style))


def coin_flip(times=1, seed=None):
    "قذف عملة: نتيجة عربية."
    times = int(times)
    if times < 1 or times > 1000:
        raise ValueError("times must be 1..1000")
    rng = _random.Random(seed) if seed is not None else _random
    return ["صورة" if rng.random() < 0.5 else "كتابة" for _ in range(times)]


def distribution(sides=6, trials=10000, seed=42):
    "يقيس توزيع قذف نرد."
    sides = int(sides)
    if sides < 2:
        raise ValueError("sides must be >= 2")
    rng = _random.Random(seed)
    counts = {face: 0 for face in range(1, sides + 1)}
    for _ in range(trials):
        counts[rng.randint(1, sides)] += 1
    return {face: round(c / trials, 4) for face, c in counts.items()}


def expected_value(sides=6, count=1):
    "القيمة المتوقعة نظريًا."
    sides = int(sides)
    count = int(count)
    if sides < 2 or count < 1:
        raise ValueError("invalid sides/count")
    return round((sides + 1) / 2 * count, 3)


def keep_highest(sides=6, count=4, keep=3, seed=None):
    "يقذف ويبقي أعلى k (نمط 4d6k3)."
    rolls = roll_dice(sides, count, seed=seed)
    kept = sorted(rolls, reverse=True)[:keep]
    return {"rolls": rolls, "kept": kept, "total": sum(kept)}


__all__ = [
    "roll_dice", "roll_sum", "roll_expression", "d20", "coin_flip",
    "distribution", "expected_value", "keep_highest",
]
